import json
from uuid import UUID

import httpx
from django.conf import settings
from django.db.models import OuterRef, Prefetch, Subquery
from django.http import StreamingHttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from pydantic import ValidationError as ContractError
from rest_framework import serializers
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from ai_service.security import issue_context
from packages.contracts import AnswerData, AskRequest
from packages.providers import ABSTENTION, GeneratedAnswer

from ..evidence import active_chunks
from ..models import (
    Answer,
    AuditEvent,
    Citation,
    DocumentVersion,
    Feedback,
    Organization,
    Question,
)
from ..policy import accessible_documents, tenant, visible_questions
from ..tenancy import WorkspaceView, tenant_atomic


def validated_question(data):
    try:
        body = AskRequest.model_validate(data)
        if "top_k" not in body.model_fields_set:
            body.top_k = settings.TOP_K
        return body
    except ContractError as exc:
        raise ValidationError(
            "Provide a question of 3–2000 characters and top_k between 1 and 10. No tenant override is allowed."
        ) from exc


def service_headers(request, org):
    return {
        "Authorization": "Bearer " + issue_context(request.user.pk, org.pk),
        "X-Request-ID": request.request_id,
    }


def questions_today(org):
    return org.questions.filter(created_at__date=timezone.now().date()).count()


def internal_call(path, request, org, body):
    try:
        response = httpx.post(
            settings.AI_SERVICE_URL + path,
            json=body.model_dump(mode="json"),
            headers=service_headers(request, org),
            timeout=75,
        )
        response.raise_for_status()
        return response.json()
    except (httpx.HTTPError, ValueError) as exc:
        error = APIException("The intelligence service is temporarily unavailable. Please retry.")
        error.status_code = 503
        raise error from exc


def answer_data(answer):
    from ai_service.rag import citation

    citations = []
    sources = getattr(answer, "history_sources", None)
    if sources is None:
        sources = answer.citations.select_related("chunk__version__document")
    for item in sources:
        data = citation(item.chunk).model_dump()
        data["snippet"] = item.snippet
        citations.append(data)
    return {
        "id": str(answer.pk),
        "answer": answer.text,
        "mode": answer.mode,
        "used_model": answer.used_model,
        "latency_ms": answer.latency_ms,
        "insufficient_evidence": answer.insufficient_evidence,
        "degraded": answer.degraded,
        "citations": citations,
    }


def permitted_chunks(org, body, ids, user_id):
    chunks = active_chunks(org.pk, body.document_ids, user_id=user_id)
    try:
        keys = [UUID(chunk_id) for chunk_id in ids]
    except ValueError:
        return chunks.none()
    return chunks.filter(pk__in=keys)


class Ask(APIView):
    throttle_scope = "ask"

    def post(self, request):
        with tenant_atomic(request.session.get("organization_id")):
            org = tenant(request)
            body = validated_question(request.data)
            Organization.objects.select_for_update().get(pk=org.pk)
            if questions_today(org) >= settings.MAX_QUESTIONS_PER_DAY:
                raise ValidationError("Daily question limit reached for this organization.")
            AuditEvent.objects.create(organization=org, actor=request.user, action="ai.ask")
            question = Question.objects.create(
                organization=org, user=request.user, text=body.question
            )
        if request.headers.get("X-Answer-Stream") == "1":
            return StreamingHttpResponse(
                self.stream(request, org, question, body),
                content_type="application/x-ndjson",
                headers={"X-Accel-Buffering": "no", "Cache-Control": "no-store"},
            )
        try:
            result = AnswerData.model_validate(internal_call("/internal/ask/", request, org, body))
        except ContractError as exc:
            raise APIException("Invalid intelligence service response.") from exc
        return Response(self.save_answer(request, org, question, body, result), status=201)

    def stream(self, request, org, question, body):
        yield '{"status":"searching"}\n'
        try:
            with httpx.stream(
                "POST",
                settings.AI_SERVICE_URL + "/internal/ask/stream/",
                json=body.model_dump(mode="json"),
                headers=service_headers(request, org),
                timeout=75,
            ) as response:
                response.raise_for_status()
                for line in response.iter_lines():
                    event = json.loads(line)
                    if "citations" in event:
                        result = AnswerData.model_validate(event)
                        saved = self.save_answer(request, org, question, body, result)
                        yield json.dumps({"result": saved}) + "\n"
                        return
                    draft = GeneratedAnswer.model_validate(event)
                    ids = set(draft.chunk_ids)
                    with tenant_atomic(org.pk):
                        tenant(request)
                        allowed = ids and permitted_chunks(
                            org, body, ids, request.user.pk
                        ).count() == len(ids)
                    if allowed:
                        yield json.dumps({"draft": draft.answer}) + "\n"
        except (httpx.HTTPError, ValueError, APIException):
            pass
        yield '{"error":"Answer interrupted. Please try again."}\n'

    def save_answer(self, request, org, question, body, result):
        with tenant_atomic(org.pk):
            # Recheck access after the potentially slow provider call.
            tenant(request)
            Organization.objects.select_for_update().get(pk=org.pk)
            ids = set(result.context_ids) | {c.chunk_id for c in result.citations}
            permitted = permitted_chunks(org, body, ids, request.user.pk)
            by_id = {str(c.pk): c for c in permitted}
            if (
                result.insufficient_evidence
                or len(by_id) != len(ids)
                or not result.citations
                or any(
                    c.chunk_id not in by_id
                    or not c.snippet.strip()
                    or c.snippet not in by_id[c.chunk_id].text
                    for c in result.citations
                )
            ):
                result.answer = ABSTENTION
                result.citations = []
                result.insufficient_evidence = True
            answer = Answer.objects.create(
                question=question,
                text=result.answer,
                mode=result.mode,
                used_model=result.used_model,
                latency_ms=result.latency_ms,
                insufficient_evidence=result.insufficient_evidence,
                degraded=result.degraded,
            )
            if result.citations:
                answer.sources.add(*{c.version.document_id for c in by_id.values()})
            Citation.objects.bulk_create(
                [
                    Citation(answer=answer, chunk=by_id[c.chunk_id], snippet=c.snippet)
                    for c in result.citations
                ]
            )
            return answer_data(answer)


class Search(APIView):
    throttle_scope = "ask"

    def post(self, request):
        from ai_service.rag import citation

        with tenant_atomic(request.session.get("organization_id")):
            org = tenant(request)
            body = validated_question(request.data)
            AuditEvent.objects.create(organization=org, actor=request.user, action="ai.search")
        result = internal_call("/internal/search/", request, org, body)
        ids = [item["chunk_id"] for item in result["results"]]
        with tenant_atomic(org.pk):
            allowed = {str(c.pk): c for c in permitted_chunks(org, body, ids, request.user.pk)}
        return Response(
            {
                "results": [citation(allowed[key]).model_dump() for key in ids if key in allowed],
                "degraded": result.get("degraded", False),
            }
        )


class History(WorkspaceView):
    def get(self, request):
        org = tenant(request)
        personal_vote = Feedback.objects.filter(
            answer_id=OuterRef("answer__pk"), user=request.user
        ).values("helpful")
        rows = (
            visible_questions(org, request.user.pk)
            .filter(answer__isnull=False)
            .select_related("answer")
            .annotate(my_feedback=Subquery(personal_vote[:1]))
            .prefetch_related(
                Prefetch(
                    "answer__citations",
                    queryset=Citation.objects.select_related("chunk__version__document").order_by(
                        "pk"
                    ),
                    to_attr="history_sources",
                )
            )[:50]
        )
        return Response(
            [
                {
                    "my_feedback": q.my_feedback,
                    "question": q.text,
                    "created_at": q.created_at,
                    **answer_data(q.answer),
                }
                for q in rows
            ]
        )


class AnswerFeedback(WorkspaceView):
    def post(self, request, answer_id):
        class Input(serializers.Serializer):
            helpful = serializers.BooleanField()
            reason = serializers.CharField(
                max_length=500, required=False, allow_blank=True, default=""
            )

        data = Input(data=request.data)
        data.is_valid(raise_exception=True)
        answer = get_object_or_404(
            Answer, pk=answer_id, question__in=visible_questions(tenant(request), request.user.pk)
        )
        Feedback.objects.update_or_create(
            answer=answer, user=request.user, defaults=data.validated_data
        )
        return Response({"ok": True})


class Dashboard(WorkspaceView):
    def get(self, request):
        org = tenant(request)
        from .documents import document_data, library_documents

        latest_status = (
            DocumentVersion.objects.filter(organization=org, document_id=OuterRef("pk"))
            .order_by("-number")
            .values("status")[:1]
        )
        docs = accessible_documents(org.pk, request.user.pk)
        questions = visible_questions(org, request.user.pk)
        failed = docs.alias(latest_status=Subquery(latest_status)).filter(
            latest_status=DocumentVersion.Status.FAILED
        )
        return Response(
            {
                "documents": docs.count(),
                "ready": docs.filter(active_version__isnull=False).count(),
                "failed": failed.count(),
                "questions": questions.count(),
                "insufficient_evidence": questions.filter(
                    answer__insufficient_evidence=True
                ).count(),
                "recent_documents": [
                    document_data(d) for d in library_documents(org, request.user.pk)[:5]
                ],
            }
        )


class Configuration(WorkspaceView):
    def get(self, request):
        org = tenant(request)
        return Response(
            {
                "mode": settings.AI_MODE,
                "model": settings.OPENAI_MODEL if settings.AI_MODE == "real" else "extractive-v1",
                "embedding_model": settings.EMBEDDING_MODEL
                if settings.AI_MODE == "real"
                else "hash-v1",
                "max_upload_bytes": settings.MAX_UPLOAD_BYTES,
                "documents_used": accessible_documents(org.pk, request.user.pk).count(),
                "questions_today": questions_today(org),
                "max_documents": settings.MAX_DOCUMENTS,
                "max_questions_per_day": settings.MAX_QUESTIONS_PER_DAY,
                "max_output_tokens": settings.MAX_OUTPUT_TOKENS,
                "provider_timeout_seconds": settings.PROVIDER_TIMEOUT,
            }
        )

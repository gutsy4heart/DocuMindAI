from django.db import IntegrityError, transaction
from django.db.models import Prefetch
from django.http import FileResponse
from django.shortcuts import get_object_or_404
from rest_framework import serializers
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from packages.processing import DOCUMENT_TYPES

from ..documents import delete_document, dispatch, upload
from ..models import Document, DocumentCollection, DocumentVersion
from ..policy import current_membership, tenant
from ..storage import object_store


def version_data(v):
    return {
        "id": str(v.pk),
        "number": v.number,
        "filename": v.filename,
        "size": v.size,
        "checksum": v.checksum,
        "status": v.status,
        "error": v.error,
        "created_at": v.created_at,
        "progress": v.job.progress,
        "embedding_fingerprint": v.embedding_fingerprint,
    }


def library_documents(org):
    # Django applies the slice per document using a window over revision numbers.
    latest = (
        DocumentVersion.objects.filter(organization=org)
        .select_related("job")
        .order_by("-number")[:1]
    )
    return org.documents.select_related("active_version").prefetch_related(
        Prefetch("versions", queryset=latest, to_attr="latest_versions")
    )


def document_data(doc, detail=False):
    if detail:
        versions = list(
            doc.versions.filter(organization_id=doc.organization_id).select_related("job")
        )
    else:
        versions = doc.latest_versions
    latest = versions[0] if versions else None
    data = {
        "id": str(doc.pk),
        "title": doc.title,
        "created_at": doc.created_at,
        "active_version": doc.active_version.number if doc.active_version else None,
        "latest_version": version_data(latest) if latest else None,
    }
    if detail:
        data["versions"] = [version_data(v) for v in versions]
    return data


class UploadAction(APIView):
    @property
    def throttle_scope(self):
        return "upload" if self.request.method == "POST" else None


class Documents(UploadAction):
    def get(self, request):
        org = tenant(request)
        docs = library_documents(org)
        query = request.query_params.get("q", "")[:200]
        if query:
            docs = docs.filter(title__icontains=query)
        return Response([document_data(doc) for doc in docs[:100]])

    def post(self, request):
        org = tenant(request, ["owner", "editor"])
        if "file" not in request.FILES:
            raise ValidationError("Choose a file to upload.")
        document, duplicate = upload(org, request.user, request.FILES["file"])
        return Response(
            {**document_data(document, True), "deduplicated": duplicate},
            status=200 if duplicate else 201,
        )


class DocumentDetail(APIView):
    def get(self, request, document_id):
        doc = get_object_or_404(Document, pk=document_id, organization=tenant(request))
        return Response(document_data(doc, True))

    def delete(self, request, document_id):
        doc = get_object_or_404(
            Document, pk=document_id, organization=tenant(request, ["owner", "editor"])
        )
        delete_document(doc)
        return Response(status=204)


class Versions(UploadAction):
    def post(self, request, document_id):
        org = tenant(request, ["owner", "editor"])
        doc = get_object_or_404(Document, pk=document_id, organization=org)
        if "file" not in request.FILES:
            raise ValidationError("Choose a file to upload.")
        doc, duplicate = upload(org, request.user, request.FILES["file"], doc)
        return Response(
            {**document_data(doc, True), "deduplicated": duplicate},
            status=200 if duplicate else 201,
        )


class Status(UploadAction):
    def get(self, request, document_id):
        doc = get_object_or_404(Document, pk=document_id, organization=tenant(request))
        return Response(document_data(doc, True))

    def post(self, request, document_id):
        doc = get_object_or_404(
            Document, pk=document_id, organization=tenant(request, ["owner", "editor"])
        )
        with transaction.atomic():
            version = doc.versions.select_for_update().order_by("-number").first()
            if not version or version.status != "FAILED":
                raise ValidationError("Only a failed version can be retried.")
            version.status = "QUEUED"
            version.error = ""
            version.save(update_fields=["status", "error"])
            job = version.job
            job.requested_by = request.user
            job.attempts = 0
            job.progress = 0
            job.save()
            transaction.on_commit(lambda: dispatch(version.pk))
        return Response({"status": "QUEUED"})


class Download(APIView):
    def get(self, request, document_id, number):
        org = tenant(request)
        version = get_object_or_404(
            DocumentVersion,
            document_id=document_id,
            document__organization=org,
            organization=org,
            number=number,
        )
        suffix = version.filename.rsplit(".", 1)[-1].lower()
        try:
            stream = object_store().open(version.storage_key)
        except OSError:
            return Response(
                {
                    "error": "Source file unavailable. Please retry later.",
                    "request_id": request.request_id,
                },
                status=503,
                headers={"Cache-Control": "private, no-store"},
            )
        response = FileResponse(
            stream,
            content_type=DOCUMENT_TYPES.get(suffix, "application/octet-stream"),
            as_attachment=suffix != "pdf",
            filename=version.filename,
        )
        response["X-Content-Type-Options"] = "nosniff"
        response["Content-Security-Policy"] = "default-src 'none'; sandbox"
        response["Cache-Control"] = "private, no-store"
        return response


class CollectionInput(serializers.Serializer):
    name = serializers.CharField(max_length=80)
    document_ids = serializers.ListField(
        child=serializers.UUIDField(), min_length=1, max_length=100
    )


def collection_data(collection):
    return {
        "id": str(collection.pk),
        "name": collection.name,
        "document_ids": [str(doc.pk) for doc in collection.documents.all()],
    }


class Collections(APIView):
    def get(self, request):
        member = current_membership(request)
        documents = Document.objects.filter(
            organization=member.organization, active_version__isnull=False
        ).only("id")
        collections = DocumentCollection.objects.filter(membership=member).prefetch_related(
            Prefetch("documents", queryset=documents)
        )
        return Response([collection_data(collection) for collection in collections])

    @transaction.atomic
    def post(self, request):
        member = current_membership(request)
        serializer = CollectionInput(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        ids = set(data["document_ids"])
        documents = list(
            Document.objects.select_for_update()
            .filter(pk__in=ids, organization=member.organization, active_version__isnull=False)
            .order_by("pk")
        )
        if len(documents) != len(ids):
            raise ValidationError("Select indexed documents from this workspace.")
        try:
            collection = DocumentCollection.objects.create(membership=member, name=data["name"])
        except IntegrityError as exc:
            if exc.__cause__.diag.constraint_name != "unique_member_collection_name":
                raise
            raise ValidationError("You already have a collection with this name.") from exc
        collection.documents.add(*documents)
        return Response(collection_data(collection), status=201)


class CollectionDetail(APIView):
    def delete(self, request, collection_id):
        collection = get_object_or_404(
            DocumentCollection, membership=current_membership(request), pk=collection_id
        )
        collection.delete()
        return Response(status=204)

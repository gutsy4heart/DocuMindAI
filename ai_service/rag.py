import threading
import time

from django.conf import settings
from django.contrib.postgres.search import SearchQuery, SearchRank, SearchVector
from pgvector.django import CosineDistance

from backend.core.evidence import active_chunks
from backend.core.tenancy import tenant_atomic
from packages.contracts import AnswerData, CitationData
from packages.providers import ABSTENTION, DemoResponder, GeneratedAnswer, OpenAIResponder
from packages.search import DATE_PATTERN, asks_for_date, terms
from worker.tasks import embedding_provider

_lock = threading.Lock()
_failures = 0
_open_until = 0.0


def citation(chunk):
    document = chunk.version.document
    location = f"Page {chunk.page}" if chunk.page else chunk.section or "File"
    url = f"/api/v1/documents/{document.pk}/versions/{chunk.version.number}/download/"
    if chunk.page:
        url += f"#page={chunk.page}"
    return CitationData(
        document_id=str(document.pk),
        document_title=document.title,
        version=chunk.version.number,
        page_or_section=location,
        snippet=chunk.text,
        chunk_id=str(chunk.pk),
        url=url,
    )


def retrieve(organization_id, question, top_k=5, document_ids=None, *, user_id=None):
    provider = embedding_provider()
    # Tenant, publication state and provider fingerprint are constrained before ranking.
    base = (
        active_chunks(organization_id, document_ids, user_id=user_id)
        .defer("embedding")
        .filter(embedding_fingerprint=provider.fingerprint)
    )
    query_terms = terms(question)
    if settings.AI_MODE == "demo" and asks_for_date(query_terms):
        # A date can be printed without the literal word "date".
        with tenant_atomic(organization_id):
            dated = base.filter(text__iregex=DATE_PATTERN).order_by("pk")
            return limit_context(dated[: min(10, max(1, top_k))]), False
    tokens = sorted(query_terms)[:30]
    if not tokens:
        return [], False
    query = SearchQuery(" | ".join(tokens), search_type="raw", config="english")
    with tenant_atomic(organization_id):
        lexical = list(
            base.alias(search=SearchVector("text", config="english"))
            .filter(search=query)
            .annotate(rank=SearchRank(SearchVector("text", config="english"), query))
            .order_by("-rank", "pk")[:50]
        )
    degraded = False
    semantic = []
    try:
        vector = provider.embed([question])[0]
        with tenant_atomic(organization_id):
            semantic = list(
                base.annotate(distance=CosineDistance("embedding", vector)).order_by(
                    "distance", "pk"
                )[:30]
            )
    except Exception:
        # Keyword-only retrieval uses the same fingerprint and active tenant scope.
        degraded = True
    # Keep the distance annotation when both searches return the same passage.
    merged = {c.pk: c for c in lexical}
    merged.update({c.pk: c for c in semantic})
    scored = []
    for item in merged.values():
        matched = len(set(tokens) & terms(item.text))
        coverage = matched / len(tokens)
        similarity = max(0, 1 - getattr(item, "distance", 1))
        sufficient = matched >= min(2, len(tokens)) and coverage >= 0.4
        if settings.AI_MODE == "real":
            sufficient = sufficient or similarity >= 0.4
        if sufficient:
            scored.append((coverage * 0.7 + similarity * 0.3, item))
    scored.sort(key=lambda row: (-row[0], str(row[1].pk)))
    return limit_context(item for _, item in scored[: min(10, max(1, top_k))]), degraded


def limit_context(items):
    # Hard bound on context regardless of source file size.
    selected = []
    length = 0
    for item in items:
        if length + len(item.text) > 12000:
            break
        selected.append(item)
        length += len(item.text)
    return selected


def answer_question(organization_id, question, top_k=5, document_ids=None, *, user_id=None):
    return next(
        answer_events(organization_id, question, top_k, document_ids, stream=False, user_id=user_id)
    )


def answer_events(organization_id, question, top_k, document_ids, *, stream=True, user_id=None):
    start = time.monotonic()
    chunks, degraded = retrieve(organization_id, question, top_k, document_ids, user_id=user_id)
    return generate_events(question, chunks, degraded, start, stream)


def generate_events(question, chunks, degraded, start, stream):
    global _failures, _open_until
    context_ids = [str(c.pk) for c in chunks]
    evidence = [{"chunk_id": str(c.pk), "text": c.text} for c in chunks]
    mode, model = "demo", "extractive-v1"
    if not chunks:
        generated = GeneratedAnswer(answer=ABSTENTION, insufficient_evidence=True)
        mode = settings.AI_MODE
        model = settings.OPENAI_MODEL if mode == "real" else model
    elif settings.AI_MODE == "real":
        with _lock:
            circuit_open = time.monotonic() < _open_until
        try:
            if circuit_open:
                raise ConnectionError("Provider circuit open")
            provider = OpenAIResponder(
                settings.OPENAI_API_KEY,
                settings.OPENAI_MODEL,
                settings.PROVIDER_TIMEOUT,
                settings.MAX_OUTPUT_TOKENS,
            )
            next_preview = 0.0
            for generated in provider.generate(question, evidence, stream=stream):
                if (
                    stream
                    and not generated.insufficient_evidence
                    and time.monotonic() >= next_preview
                ):
                    next_preview = time.monotonic() + 0.1
                    yield generated.model_copy(update={"chunk_ids": context_ids})
            mode, model = "real", settings.OPENAI_MODEL
            with _lock:
                _failures = 0
        except Exception:
            with _lock:
                _failures += 1
                if _failures >= 3:
                    _open_until = time.monotonic() + 60
            generated = DemoResponder().answer(question, evidence)
            degraded = True
    else:
        generated = DemoResponder().answer(question, evidence)
    selected = [citation(c) for c in chunks if str(c.pk) in generated.chunk_ids]
    if stream and mode == "demo" and selected:
        yield generated.model_copy(update={"chunk_ids": context_ids})
    yield AnswerData(
        context_ids=context_ids,
        answer=generated.answer,
        citations=selected,
        mode=mode,
        used_model=model,
        latency_ms=round((time.monotonic() - start) * 1000),
        insufficient_evidence=generated.insufficient_evidence,
        degraded=degraded,
    )

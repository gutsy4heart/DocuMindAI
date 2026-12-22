import threading
import time

from django.conf import settings
from django.contrib.postgres.search import SearchQuery, SearchRank, SearchVector
from django.db.models import F
from pgvector.django import CosineDistance

from backend.core.models import DocumentChunk
from packages.contracts import AnswerData, CitationData
from packages.providers import ABSTENTION, DemoResponder, GeneratedAnswer, OpenAIResponder, terms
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


def retrieve(organization_id, question, top_k=5, document_ids=None):
    provider = embedding_provider()
    # Tenant, publication state and provider fingerprint are constrained before ranking.
    base = DocumentChunk.objects.filter(
        organization_id=organization_id,
        version__organization_id=organization_id,
        version__document__organization_id=organization_id,
        version__status="READY",
        version_id=F("version__document__active_version_id"),
        embedding_fingerprint=provider.fingerprint,
    ).select_related("version__document")
    if document_ids is not None:
        base = base.filter(version__document_id__in=document_ids)
    tokens = sorted(terms(question))[:30]
    if not tokens:
        return [], False
    query = SearchQuery(" | ".join(tokens), search_type="raw", config="english")
    lexical = list(
        base.annotate(search=SearchVector("text", config="english"))
        .filter(search=query)
        .annotate(rank=SearchRank(SearchVector("text", config="english"), query))
        .order_by("-rank", "pk")[:50]
    )
    degraded = False
    semantic = []
    try:
        vector = provider.embed([question])[0]
        semantic = list(
            base.annotate(distance=CosineDistance("embedding", vector)).order_by("distance", "pk")[
                :30
            ]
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
    # Hard bound on context regardless of source file size.
    selected = []
    length = 0
    for _, item in scored[: min(10, max(1, top_k))]:
        if length + len(item.text) > 12000:
            break
        selected.append(item)
        length += len(item.text)
    return selected, degraded


def answer_question(organization_id, question, top_k=5, document_ids=None):
    return next(answer_events(organization_id, question, top_k, document_ids, stream=False))


def answer_events(organization_id, question, top_k, document_ids, *, stream=True):
    start = time.monotonic()
    chunks, degraded = retrieve(organization_id, question, top_k, document_ids)
    return generate_events(question, chunks, degraded, start, stream)


def generate_events(question, chunks, degraded, start, stream):
    global _failures, _open_until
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
                    yield generated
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
        yield generated
    yield AnswerData(
        answer=generated.answer,
        citations=selected,
        mode=mode,
        used_model=model,
        latency_ms=round((time.monotonic() - start) * 1000),
        insufficient_evidence=generated.insufficient_evidence,
        degraded=degraded,
    )

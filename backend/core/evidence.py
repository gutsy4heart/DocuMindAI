"""Shared scope for retrieval and validation of newly generated answers."""

from collections.abc import Iterable
from uuid import UUID

from django.db.models import F, QuerySet

from .models import DocumentChunk, DocumentVersion
from .policy import accessible_documents


def active_chunks(
    organization_id: UUID | str,
    document_ids: Iterable[UUID] | None = None,
    *,
    user_id: int | None = None,
) -> QuerySet[DocumentChunk]:
    chunks = DocumentChunk.objects.filter(
        organization_id=organization_id,
        version__organization_id=organization_id,
        version__document__organization_id=organization_id,
        version__status=DocumentVersion.Status.READY,
        version_id=F("version__document__active_version_id"),
        embedding_fingerprint=F("version__embedding_fingerprint"),
    )
    if user_id is None:
        # Offline evaluations without a signed principal only see shared sources.
        chunks = chunks.filter(version__document__restricted=False)
    else:
        chunks = chunks.filter(version__document__in=accessible_documents(organization_id, user_id))
    if document_ids is not None:
        chunks = chunks.filter(version__document_id__in=document_ids)
    return chunks.select_related("version__document")

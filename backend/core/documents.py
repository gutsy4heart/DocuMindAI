import hashlib
from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from packages.processing import validate_bytes

from .models import (
    AuditEvent,
    Document,
    DocumentVersion,
    IngestionJob,
    Membership,
    Organization,
    PendingObjectDeletion,
    Question,
)
from .policy import accessible_documents
from .storage import object_store
from .tenancy import tenant_atomic, version_organization


def dispatch(version_id):
    from worker.tasks import ingest

    try:
        ingest.apply_async(args=[str(version_id)], retry=False)
    except Exception:
        # Durable QUEUED row is an outbox; beat retries it even if Redis is temporarily down.
        with tenant_atomic(version_organization(version_id)):
            DocumentVersion.objects.filter(pk=version_id, status__in=["UPLOADED", "QUEUED"]).update(
                error="Waiting for the processing queue. Automatic retry is scheduled."
            )


def upload(organization, user, uploaded, document=None, *, restricted=False):
    data = uploaded.read(settings.MAX_UPLOAD_BYTES + 1)
    filename = Path(uploaded.name.replace("\\", "/")).name[:200]
    try:
        suffix = validate_bytes(
            filename, uploaded.content_type or "", data, settings.MAX_UPLOAD_BYTES
        )
    except ValueError as exc:
        raise ValidationError(str(exc)) from exc
    checksum = hashlib.sha256(data).hexdigest()
    store = object_store()
    key = None
    try:
        with tenant_atomic(organization.pk):
            Organization.objects.select_for_update().get(pk=organization.pk)
            roles = ["owner"] if restricted else ["owner", "editor"]
            if not Membership.objects.filter(
                organization=organization, user=user, user__is_active=True, role__in=roles
            ).exists():
                raise PermissionDenied("Upload permission expired.")
            writable = accessible_documents(organization.pk, user.pk, write=True)
            existing = DocumentVersion.objects.filter(
                organization=organization, checksum=checksum
            ).first()
            if existing:
                if not writable.filter(pk=existing.document_id).exists() or (
                    restricted and not existing.document.restricted
                ):
                    raise ValidationError("Cannot add this file.")
                if document and existing.document_id != document.pk:
                    raise ValidationError(
                        "This file already belongs to another document in your organization."
                    )
                return existing.document, True
            if document is None:
                if organization.documents.count() >= settings.MAX_DOCUMENTS:
                    raise ValidationError("Organization document limit reached.")
                document = Document.objects.create(
                    organization=organization,
                    created_by=user,
                    restricted=restricted,
                    title=Path(filename).stem[:200],
                )
            else:
                document = writable.select_for_update().filter(pk=document.pk).first()
                if not document:
                    raise ValidationError("Cannot update this document.")
            latest = document.versions.order_by("-number").first()
            key = store.put(data, suffix)
            version = DocumentVersion.objects.create(
                document=document,
                organization=organization,
                number=latest.number + 1 if latest else 1,
                checksum=checksum,
                storage_key=key,
                filename=filename,
                content_type=uploaded.content_type or "application/octet-stream",
                size=len(data),
                status="QUEUED",
            )
            AuditEvent.objects.create(
                organization=organization,
                actor=user,
                document_id=document.pk,
                action="version.upload",
            )
            IngestionJob.objects.create(version=version, requested_by=user)
            transaction.on_commit(lambda: dispatch(version.pk))
    except Exception:
        if key:
            store.delete(key)
        raise
    return document, False


def delete_document(document, *, actor=None):
    with transaction.atomic():
        document = Document.objects.select_for_update().get(pk=document.pk)
        AuditEvent.objects.create(
            organization_id=document.organization_id,
            actor=actor,
            document_id=document.pk,
            action="document.delete",
        )
        Question.objects.filter(
            Q(answer__citations__chunk__version__document=document) | Q(answer__sources=document)
        ).delete()
        for key in document.versions.values_list("storage_key", flat=True):
            PendingObjectDeletion.objects.get_or_create(storage_key=key)
        document.delete()
        transaction.on_commit(cleanup, robust=True)


def delete_organization(organization):
    with transaction.atomic():
        Organization.objects.select_for_update().get(pk=organization.pk)
        for key in DocumentVersion.objects.filter(organization=organization).values_list(
            "storage_key", flat=True
        ):
            PendingObjectDeletion.objects.get_or_create(storage_key=key)
        organization.delete()
        transaction.on_commit(cleanup, robust=True)


def cleanup():
    # Object keys are unique and deletion is idempotent, including after a crash
    # between removing the file and acknowledging its durable queue entry.
    now = timezone.now()
    pending = PendingObjectDeletion.objects.filter(next_attempt_at__lte=now)
    store = object_store()
    for item in pending.order_by("next_attempt_at", "pk")[:100]:
        try:
            store.delete(item.storage_key)
        except OSError:
            # Defer failed keys so they cannot monopolize every sweep.
            PendingObjectDeletion.objects.filter(pk=item.pk).update(
                next_attempt_at=timezone.now() + timedelta(minutes=1)
            )
        else:
            item.delete()

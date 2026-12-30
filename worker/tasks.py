import hashlib
import logging
from contextlib import contextmanager
from datetime import timedelta

from billiard.exceptions import SoftTimeLimitExceeded
from django.conf import settings
from django.db import InterfaceError, OperationalError, connection, transaction
from django.utils import timezone
from openai import APIConnectionError, APITimeoutError, InternalServerError, RateLimitError

from backend.core.demo import permitted_memberships
from backend.core.models import Document, DocumentChunk, DocumentVersion, IngestionJob, Membership
from backend.core.policy import accessible_documents
from backend.core.storage import object_store
from backend.core.tenancy import tenant_atomic, version_organization
from packages.processing import DocumentError, chunk
from packages.providers import DemoEmbedding, OpenAIEmbedding
from worker.parser import parse_upload

from .celery_app import app

logger = logging.getLogger(__name__)
TRANSIENT = (
    APIConnectionError,
    APITimeoutError,
    RateLimitError,
    InternalServerError,
    ConnectionError,
    TimeoutError,
    SoftTimeLimitExceeded,
)


def embedding_provider():
    if settings.AI_MODE == "real":
        return OpenAIEmbedding(
            settings.OPENAI_API_KEY, settings.EMBEDDING_MODEL, settings.PROVIDER_TIMEOUT
        )
    return DemoEmbedding()


def can_index(organization_id, user_id, *, document_id=None, lock=False):
    members = permitted_memberships(Membership.objects).filter(
        organization_id=organization_id,
        user_id=user_id,
        user__is_active=True,
        role__in=["owner", "editor"],
    )
    if lock:
        members = members.select_for_update()
    if not members.exists():
        return False
    return (
        document_id is None
        or accessible_documents(organization_id, user_id, write=True)
        .filter(pk=document_id)
        .exists()
    )


def may_index(version, job, *, lock=False):
    if can_index(
        version.organization_id, job.requested_by_id, document_id=version.document_id, lock=lock
    ):
        return True
    DocumentVersion.objects.filter(pk=version.pk).update(
        status="FAILED", error="Indexing permission expired. An editor can retry this version."
    )
    return False


def ingestion_lock_id(version_id):
    return int.from_bytes(hashlib.sha256(str(version_id).encode()).digest()[:8], "big", signed=True)


@contextmanager
def ingestion_lock(version_id):
    # Session advisory lock survives short state transactions; duplicates return without doing work.
    lock_id = ingestion_lock_id(version_id)
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_try_advisory_lock(%s)", [lock_id])
        acquired = cursor.fetchone()[0]
    try:
        yield acquired
    finally:
        if acquired:
            with connection.cursor() as cursor:
                cursor.execute("SELECT pg_advisory_unlock(%s)", [lock_id])


def process(version_id):
    with ingestion_lock(version_id) as acquired:
        if acquired:
            index_version(version_id, retry_failed=True)


def read_passages(version):
    data = object_store().read(version.storage_key)
    if hashlib.sha256(data).hexdigest() != version.checksum:
        raise ValueError("Stored file checksum mismatch.")
    return chunk(
        parse_upload(
            data, version.filename.rsplit(".", 1)[-1].lower(), settings.MAX_EXTRACTED_CHARS
        ),
        settings.CHUNK_SIZE,
        settings.CHUNK_OVERLAP,
    )


def index_version(version_id, *, retry_failed=False):
    org = version_organization(version_id)
    if org is None:
        return
    with tenant_atomic(org):
        version = DocumentVersion.objects.filter(pk=version_id).first()
        if (
            version is None
            or version.status == "READY"
            or (version.status == "FAILED" and not retry_failed)
        ):
            return
        job = version.job
        if not may_index(version, job):
            return
        if job.attempts >= 4:
            DocumentVersion.objects.filter(pk=version_id).update(
                status="FAILED", error="Processing retry limit reached. You can retry this version."
            )
            return
        job.attempts += 1
        job.progress = 10
        job.save(update_fields=["attempts", "progress", "updated_at"])
        DocumentVersion.objects.filter(pk=version_id).update(status="PROCESSING", error="")
    passages = read_passages(version)
    with tenant_atomic(org):
        IngestionJob.objects.filter(pk=job.pk).update(progress=40, updated_at=timezone.now())
    provider = embedding_provider()
    vectors = provider.embed([p.text for p in passages])
    with tenant_atomic(org):
        document = Document.objects.select_for_update().filter(pk=version.document_id).first()
        if document is None:
            return
        version = DocumentVersion.objects.select_for_update().get(pk=version_id)
        if not may_index(version, job, lock=True):
            return
        DocumentChunk.objects.filter(version=version).delete()
        DocumentChunk.objects.bulk_create(
            [
                DocumentChunk(
                    version=version,
                    organization_id=version.organization_id,
                    chunk_index=i,
                    text=p.text,
                    page=p.page,
                    section=p.section,
                    embedding=vectors[i],
                    embedding_fingerprint=provider.fingerprint,
                )
                for i, p in enumerate(passages)
            ]
        )
        version.status = "READY"
        version.error = ""
        version.embedding_fingerprint = provider.fingerprint
        version.save(update_fields=["status", "error", "embedding_fingerprint"])
        if document.active_version is None or document.active_version.number <= version.number:
            document.active_version = version
            document.save(update_fields=["active_version"])
        IngestionJob.objects.filter(pk=job.pk).update(progress=100, updated_at=timezone.now())
    logger.info(
        "ingestion_complete organization_id=%s document_id=%s",
        version.organization_id,
        version.document_id,
    )


@app.task(bind=True, max_retries=3, name="worker.tasks.ingest")
def ingest(self, version_id):
    # Keep the lock through failure handling so a late failure cannot undo publication.
    with ingestion_lock(version_id) as acquired:
        if not acquired:
            # Redis can redeliver before PostgreSQL notices the dead worker's disconnect.
            # A fresh message gets one delayed check without consuming a provider retry.
            if (self.request.delivery_info or {}).get("redelivered"):
                self.apply_async(args=[version_id], countdown=5, retry=False)
            return
        run_attempt(self, version_id)


def run_attempt(task, version_id):
    try:
        index_version(version_id)
    except (OperationalError, InterfaceError):
        # The commit outcome may be unknown. Leave durable state for the recovery sweep.
        raise
    except TRANSIENT as exc:
        with tenant_atomic(version_organization(version_id)):
            job = IngestionJob.objects.filter(version_id=version_id).first()
            retry = job and job.attempts < 4
            DocumentVersion.objects.filter(pk=version_id).update(
                status="QUEUED" if retry else "FAILED",
                error="Temporary provider failure. Retrying automatically."
                if retry
                else "Processing timed out or the provider is unavailable. Retry later.",
            )
        if retry:
            raise task.retry(exc=exc, countdown=min(60, 2**job.attempts)) from exc
    except Exception as exc:
        # Do not expose parser/provider details, filesystem paths or API credentials.
        safe = (
            str(exc)
            if isinstance(exc, DocumentError)
            else "Document could not be processed. Check the file and retry."
        )
        with tenant_atomic(version_organization(version_id)):
            DocumentVersion.objects.filter(pk=version_id).update(status="FAILED", error=safe[:300])
        logger.warning(
            "ingestion_failed version_id=%s error_type=%s", version_id, type(exc).__name__
        )


@app.task(name="worker.tasks.recover_jobs")
def recover_jobs():
    stale = timezone.now() - timedelta(minutes=5)
    with connection.cursor() as cursor:
        cursor.execute("SELECT * FROM public.documind_stale_orgs(%s)", [stale])
        organizations = cursor.fetchall()
    remaining = 100
    for (org,) in organizations:
        remaining -= recover_workspace(org, stale, remaining)
        if not remaining:
            break


def recover_workspace(org, stale, limit):
    from backend.core.documents import dispatch

    with tenant_atomic(org):
        jobs = list(
            IngestionJob.objects.select_for_update(skip_locked=True, of=("self",))
            .filter(
                version__organization_id=org,
                version__status__in=["QUEUED", "PROCESSING", "UPLOADED"],
                updated_at__lt=stale,
            )
            .order_by("updated_at", "pk")[:limit]
        )
        # Never wait for a worker while holding its job row. Transaction locks are
        # released before the on_commit callbacks enqueue the next attempt.
        if not jobs:
            return 0
        keys = [ingestion_lock_id(job.version_id) for job in jobs]
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT k FROM unnest(%s::bigint[]) AS locks(k) WHERE pg_try_advisory_xact_lock(k)",
                [keys],
            )
            acquired = {row[0] for row in cursor.fetchall()}
        recoverable = [job for job, key in zip(jobs, keys, strict=True) if key in acquired]
        IngestionJob.objects.filter(pk__in=[job.pk for job in recoverable]).update(
            updated_at=timezone.now()
        )
        for job in recoverable:
            transaction.on_commit(lambda version_id=job.version_id: dispatch(version_id))
        return len(jobs)


@app.task(name="worker.tasks.cleanup_objects")
def cleanup_objects():
    from backend.core.documents import cleanup

    cleanup()

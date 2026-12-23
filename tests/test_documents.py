import io
from unittest.mock import patch

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, connection, transaction
from django.utils import timezone
from docx import Document as DocxDocument
from reportlab.pdfgen.canvas import Canvas

from backend.core.documents import cleanup, delete_document, delete_organization
from backend.core.models import (
    Document,
    DocumentChunk,
    DocumentVersion,
    Membership,
    Organization,
    PendingObjectDeletion,
)
from packages.processing import Passage, chunk, parse, validate_bytes
from packages.providers import DemoEmbedding
from worker.tasks import ingest, process

pytestmark = pytest.mark.django_db


def upload_txt(client, content=b"Employees receive 25 days of annual leave.", name="handbook.txt"):
    with patch("backend.core.documents.dispatch"):
        return client.post(
            "/api/v1/documents/",
            {"file": SimpleUploadedFile(name, content, content_type="text/plain")},
        )


@pytest.mark.django_db(transaction=True)
def test_upload_index_download_delete(client):
    response = upload_txt(client)
    assert response.status_code == 201
    doc = Document.objects.get(pk=response.json()["id"])
    version = doc.versions.get()
    process(version.pk)
    doc.refresh_from_db()
    assert doc.active_version_id == version.pk
    assert doc.active_version.status == "READY"
    assert doc.active_version.chunks.count() == 1
    assert client.get(f"/api/v1/documents/{doc.pk}/versions/1/download/").status_code == 200
    assert (
        client.get(f"/api/v1/documents/{doc.pk}/status/").json()["latest_version"]["progress"]
        == 100
    )
    assert client.delete(f"/api/v1/documents/{doc.pk}/").status_code == 204
    assert not DocumentChunk.objects.exists()
    assert not PendingObjectDeletion.objects.exists()


def test_deduplication_and_repeat_processing(client):
    first = upload_txt(client)
    second = upload_txt(client)
    assert second.status_code == 200
    assert second.json()["id"] == first.json()["id"]
    assert DocumentVersion.objects.count() == 1
    version = DocumentVersion.objects.get()
    process(version.pk)
    ids = list(version.chunks.values_list("pk", flat=True))
    process(version.pk)
    assert list(version.chunks.values_list("pk", flat=True)) == ids


def test_atomic_version_switch_and_failure(client):
    result = upload_txt(client)
    document = Document.objects.get(pk=result.json()["id"])
    original = document.versions.get()
    process(original.pk)
    with patch("backend.core.documents.dispatch"):
        result = client.post(
            f"/api/v1/documents/{document.pk}/versions/",
            {
                "file": SimpleUploadedFile(
                    "new.txt", b"Updated leave is 30 days.", content_type="text/plain"
                )
            },
        )
    assert result.status_code == 201
    pending = document.versions.order_by("-number").first()
    with patch("worker.tasks.embedding_provider", side_effect=ValueError("Invalid test data")):
        ingest(str(pending.pk))
    document.refresh_from_db()
    assert document.active_version_id == original.pk
    pending.refresh_from_db()
    assert pending.status == "FAILED"
    assert not pending.chunks.exists()
    process(pending.pk)
    document.refresh_from_db()
    assert document.active_version_id == pending.pk


@pytest.mark.parametrize("path", ["", "status/", "versions/1/download/"])
def test_cross_tenant_document_denial(client, path):
    response = upload_txt(client)
    document = Document.objects.get(pk=response.json()["id"])
    foreign = Organization.objects.create(name="Other")
    document.organization = foreign
    document.save()
    document.versions.update(organization=foreign)
    assert client.get(f"/api/v1/documents/{document.pk}/{path}").status_code == 404
    assert client.delete(f"/api/v1/documents/{document.pk}/").status_code == 404
    assert client.get("/api/v1/documents/").json() == []


def test_viewer_read_only(client, owner):
    response = upload_txt(client)
    Membership.objects.filter(user=owner).update(role="viewer")
    assert client.get("/api/v1/documents/").status_code == 200
    assert upload_txt(client, b"Other content").status_code == 403
    assert client.delete(f"/api/v1/documents/{response.json()['id']}/").status_code == 403
    assert client.post(f"/api/v1/documents/{response.json()['id']}/versions/").status_code == 403


@pytest.mark.parametrize(
    ("name", "data", "mime"),
    [
        ("empty.txt", b"", "text/plain"),
        ("fake.pdf", b"fake", "application/pdf"),
        (
            "fake.docx",
            b"PKfake",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ),
        ("evil.exe", b"executable", "application/octet-stream"),
        ("binary.txt", b"\x00\xff", "text/plain"),
        ("bad.txt", b"normal text", "application/pdf"),
    ],
)
def test_invalid_uploads(client, name, data, mime):
    result = client.post(
        "/api/v1/documents/", {"file": SimpleUploadedFile(name, data, content_type=mime)}
    )
    assert result.status_code == 400
    assert Document.objects.count() == 0


def test_oversize_upload(client, settings):
    settings.MAX_UPLOAD_BYTES = 4
    assert upload_txt(client, b"12345").status_code == 400


def test_document_quota(client, settings):
    settings.MAX_DOCUMENTS = 1
    assert upload_txt(client).status_code == 201
    assert upload_txt(client, b"Another unique document").status_code == 400


def test_constraint_rejects_duplicate_checksum(client):
    upload_txt(client)
    version = DocumentVersion.objects.get()
    version.pk = None
    version.number = 2
    with pytest.raises(IntegrityError), transaction.atomic():
        version.save()


@pytest.mark.django_db(transaction=True)
def test_cleanup_retries_after_filesystem_failure(client, tmp_path):
    result = upload_txt(client)
    stored = tmp_path / DocumentVersion.objects.get().storage_key
    with patch("backend.core.storage.LocalObjectStore.delete", side_effect=OSError) as delete:
        assert client.delete(f"/api/v1/documents/{result.json()['id']}/").status_code == 204
        cleanup()
        delete.assert_called_once()
    assert stored.exists()
    connection.close()
    pending = PendingObjectDeletion.objects.get()
    assert pending.next_attempt_at > timezone.now()
    PendingObjectDeletion.objects.update(next_attempt_at=timezone.now())
    cleanup()
    assert not stored.exists()
    assert not PendingObjectDeletion.objects.exists()


@pytest.mark.parametrize("whole_workspace", [False, True])
@pytest.mark.django_db(transaction=True)
def test_rollback_keeps_source_file(client, org, tmp_path, whole_workspace):
    upload_txt(client)
    version = DocumentVersion.objects.get()
    stored = tmp_path / version.storage_key
    with transaction.atomic():
        if whole_workspace:
            delete_organization(org)
        else:
            delete_document(version.document)
        assert PendingObjectDeletion.objects.filter(storage_key=version.storage_key).exists()
        transaction.set_rollback(True)
    assert stored.exists()
    assert DocumentVersion.objects.filter(pk=version.pk).exists()
    assert not PendingObjectDeletion.objects.exists()


def test_cleanup_defers_failed_batch_to_reach_later_keys():
    PendingObjectDeletion.objects.bulk_create(
        [PendingObjectDeletion(storage_key=f"key-{i}") for i in range(101)]
    )
    with patch("backend.core.storage.LocalObjectStore.delete", side_effect=OSError):
        cleanup()
    cleanup()
    assert PendingObjectDeletion.objects.count() == 100
    assert not PendingObjectDeletion.objects.filter(storage_key="key-100").exists()


@pytest.mark.django_db(transaction=True)
def test_delete_org_cleans_objects(client, org):
    upload_txt(client)
    assert client.delete(f"/api/v1/organizations/{org.pk}/").status_code == 204
    assert Document.objects.count() == 0


def test_pdf_pages_and_docx_sections():
    stream = io.BytesIO()
    canvas = Canvas(stream)
    canvas.drawString(40, 700, "First page vacation rules.")
    canvas.showPage()
    canvas.drawString(40, 700, "Second page security rules.")
    canvas.save()
    pages = parse(stream.getvalue(), "pdf")
    assert [p.page for p in pages] == [1, 2]
    doc = DocxDocument()
    doc.add_heading("Shipping", 1)
    doc.add_paragraph("Shipping takes three days.")
    stream = io.BytesIO()
    doc.save(stream)
    validate_bytes("a.docx", "", stream.getvalue(), 20 * 1024 * 1024)
    passages = parse(stream.getvalue(), "docx")
    assert passages[0].section == "Shipping"
    assert passages[0].page is None


def test_chunk_overlap_and_metadata():
    result = chunk([Passage("one two three four five six seven", page=2)], 4, 1)
    assert [p.text for p in result] == ["one two three four", "four five six seven"]
    assert all(p.page == 2 for p in result)
    with pytest.raises(ValueError):
        chunk([], 4, 4)


def test_hash_embeddings_repeatable_and_fixed_dimensions():
    provider = DemoEmbedding()
    a = provider.embed(["vacation leave", "vacation leave", "shipping"])
    assert a[0] == a[1] and a[0] != a[2]
    assert len(a[0]) == 1536
    assert sum(v * v for v in a[0]) == pytest.approx(1)


def test_retry_budget_terminal_failure(client):
    upload_txt(client)
    version = DocumentVersion.objects.get()
    version.job.attempts = 4
    version.job.save()
    process(version.pk)
    version.refresh_from_db()
    assert version.status == "FAILED"


def test_transient_retry_is_bounded(client):
    from celery.exceptions import Retry

    upload_txt(client)
    version = DocumentVersion.objects.get()
    with (
        patch("worker.tasks.embedding_provider", side_effect=TimeoutError),
        patch.object(ingest, "retry", side_effect=Retry) as retry,
    ):
        with pytest.raises(Retry):
            ingest(str(version.pk))
        assert retry.call_args.kwargs["countdown"] == 2
    version.refresh_from_db()
    assert version.status == "QUEUED"


def test_downgrade_during_embedding_blocks_publication(client, org, owner):
    upload_txt(client)
    version = DocumentVersion.objects.get()

    class RevokingProvider(DemoEmbedding):
        def embed(self, texts):
            Membership.objects.filter(organization=org, user=owner).update(role="viewer")
            return super().embed(texts)

    with patch("worker.tasks.embedding_provider", return_value=RevokingProvider()):
        process(version.pk)
    version.refresh_from_db()
    assert version.status == "FAILED"
    assert not version.chunks.exists()
    assert version.document.active_version_id is None


def test_editor_can_retry_legacy_job_without_requester(client):
    upload_txt(client)
    version = DocumentVersion.objects.get()
    job = version.job
    job.requested_by = None
    job.save()
    process(version.pk)
    version.refresh_from_db()
    assert version.status == "FAILED"
    response = client.post(f"/api/v1/documents/{version.document_id}/status/")
    assert response.status_code == 200
    process(version.pk)
    version.refresh_from_db()
    assert version.status == "READY"


def test_polling_library_does_not_spend_upload_budget(client):
    for _ in range(31):
        assert client.get("/api/v1/documents/").status_code == 200
    assert upload_txt(client).status_code == 201


@pytest.mark.django_db(transaction=True)
def test_recover_interrupted_index_once(client):
    from datetime import timedelta

    from django.utils import timezone

    from backend.core.models import IngestionJob
    from worker.tasks import recover_jobs

    upload_txt(client)
    version = DocumentVersion.objects.get()
    DocumentVersion.objects.filter(pk=version.pk).update(status="PROCESSING")
    IngestionJob.objects.filter(version=version).update(
        attempts=1, progress=40, updated_at=timezone.now() - timedelta(minutes=6)
    )
    with patch("backend.core.documents.dispatch") as dispatch:
        recover_jobs()
        recover_jobs()
        dispatch.assert_called_once_with(version.pk)
    ingest(str(version.pk))
    ingest(str(version.pk))
    version.refresh_from_db()
    assert version.status == "READY"
    assert version.job.attempts == 2
    assert version.chunks.count() == 1


def test_redelivery_respects_terminal_failure(client):
    upload_txt(client)
    version = DocumentVersion.objects.get()
    with patch("worker.tasks.embedding_provider", side_effect=ValueError("bad file")):
        ingest(str(version.pk))
    ingest(str(version.pk))
    version.refresh_from_db()
    assert version.status == "FAILED"
    assert version.job.attempts == 1


@pytest.mark.parametrize(
    ("suffix", "mime", "disposition"),
    [
        ("pdf", "application/pdf", "inline"),
        ("txt", "text/plain", "attachment"),
        (
            "docx",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "attachment",
        ),
    ],
)
def test_private_version_download(client, org, suffix, mime, disposition):
    buffer = io.BytesIO()
    if suffix == "pdf":
        canvas = Canvas(buffer)
        canvas.drawString(40, 700, "Terms of service")
        canvas.save()
    elif suffix == "docx":
        document = DocxDocument()
        document.add_paragraph("Terms of service")
        document.save(buffer)
    else:
        buffer.write(b"Terms of service")
    data = buffer.getvalue()
    file = SimpleUploadedFile(f"terms.{suffix}", data, "application/octet-stream")
    result = client.post("/api/v1/documents/", {"file": file})
    assert result.status_code == 201
    url = f"/api/v1/documents/{result.json()['id']}/versions/1/download/"
    org.memberships.update(role="viewer")
    response = client.get(url)
    assert response.status_code == 200
    assert response["Content-Type"] == mime
    assert response["Content-Disposition"].startswith(disposition)
    assert response["Cache-Control"] == "private, no-store"
    assert response["X-Content-Type-Options"] == "nosniff"
    assert "sandbox" in response["Content-Security-Policy"]
    assert b"".join(response.streaming_content) == data

    # Even an inconsistent version row must not grant access to a foreign document.
    Document.objects.update(organization=Organization.objects.create(name="Other"))
    assert client.get(url).status_code == 404


def test_storage_failure_does_not_expose_private_path(client):
    doc_id = upload_txt(client).json()["id"]
    with patch("backend.core.views.documents.object_store") as store:
        store.return_value.open.side_effect = PermissionError("/private/key")
        response = client.get(f"/api/v1/documents/{doc_id}/versions/1/download/")
    assert response.status_code == 503
    assert response.json()["request_id"] == response["X-Request-ID"]
    assert "/private/key" not in response.json()["error"]


@pytest.mark.parametrize("endpoint", ["documents", "dashboard"])
def test_library_query_count_is_independent_of_document_count(client, endpoint):
    from django.test.utils import CaptureQueriesContext

    def measure():
        with CaptureQueriesContext(connection) as queries:
            response = client.get(f"/api/v1/{endpoint}/")
        assert response.status_code == 200
        rows = response.json() if endpoint == "documents" else response.json()["recent_documents"]
        assert all(row["latest_version"]["progress"] == 0 for row in rows)
        return len(rows), len(queries)

    upload_txt(client)
    count, baseline = measure()
    assert count == 1
    for i in range(4):
        upload_txt(client, f"Policy {i}".encode())
    count, current = measure()
    assert count == 5
    assert current == baseline


def test_fragment_limit_prevents_embedding(client, monkeypatch):
    monkeypatch.setattr("packages.processing.MAX_CHUNKS", 1)
    response = upload_txt(client, b"first\n\nsecond")
    version = DocumentVersion.objects.get(document_id=response.json()["id"])
    with patch.object(DemoEmbedding, "embed") as embed:
        ingest(str(version.pk))
    embed.assert_not_called()
    version.refresh_from_db()
    assert version.status == "FAILED"
    assert "fragment limit" in version.error
    assert not version.chunks.exists()


def test_provider_value_error_is_private(client):
    response = upload_txt(client)
    version = DocumentVersion.objects.get(document_id=response.json()["id"])
    with patch.object(DemoEmbedding, "embed", side_effect=ValueError("private detail")):
        ingest(str(version.pk))
    version.refresh_from_db()
    assert version.status == "FAILED"
    assert "private detail" not in version.error


def test_retry_uses_upload_budget_but_status_polling_is_free(client, monkeypatch):
    from rest_framework.throttling import ScopedRateThrottle

    monkeypatch.setitem(ScopedRateThrottle.THROTTLE_RATES, "upload", "1/hour")
    doc = upload_txt(client).json()
    endpoint = f"/api/v1/documents/{doc['id']}/"
    assert client.get(endpoint + "status/").status_code == 200
    assert client.get("/api/v1/documents/").status_code == 200
    assert client.post(endpoint + "status/").status_code == 429
    assert client.post(endpoint + "versions/").status_code == 429


def test_dashboard_counts_only_latest_failed_revision(client):
    doc_id = upload_txt(client).json()["id"]
    url = f"/api/v1/documents/{doc_id}/versions/"
    for revision in (2, 3):
        DocumentVersion.objects.filter(document_id=doc_id).update(status="FAILED")
        assert client.get("/api/v1/dashboard/").json()["failed"] == 1
        file = SimpleUploadedFile("update.txt", f"Revision {revision}".encode(), "text/plain")
        with patch("backend.core.documents.dispatch"):
            assert client.post(url, {"file": file}).status_code == 201
        assert client.get("/api/v1/dashboard/").json()["failed"] == 0

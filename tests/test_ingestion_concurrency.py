from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier
from unittest.mock import patch

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import OperationalError, connections
from django.utils import timezone
from rest_framework.test import APIClient

from backend.core.models import Document, DocumentChunk, DocumentVersion, IngestionJob
from worker.tasks import ingest, ingestion_lock, recover_jobs

pytestmark = pytest.mark.django_db(transaction=True)


def upload(client, content=b"Returns are accepted within 30 days."):
    file = SimpleUploadedFile("policy.txt", content, "text/plain")
    return client.post("/api/v1/documents/", {"file": file})


def run_on_connection(action):
    try:
        return action()
    finally:
        connections.close_all()


def race(action):
    start = Barrier(2, timeout=10)

    def run():
        start.wait()
        return action()

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(run_on_connection, run) for _ in range(2)]
        return [future.result(timeout=15) for future in futures]


def test_simultaneous_identical_uploads(client, tmp_path):
    def request():
        api = APIClient()
        api.cookies.update(client.cookies)
        return upload(api)

    with patch("backend.core.documents.dispatch") as dispatch:
        responses = race(request)
    assert sorted(r.status_code for r in responses) == [200, 201]
    assert {r.json()["id"] for r in responses} == {str(Document.objects.get().pk)}
    dispatch.assert_called_once_with(IngestionJob.objects.get().version_id)
    assert len(list(tmp_path.iterdir())) == 1


def test_database_interruption_during_publication(client):
    with patch("backend.core.documents.dispatch"):
        upload(client)
    version = DocumentVersion.objects.get()
    with (
        patch.object(Document, "save", side_effect=OperationalError("connection lost")),
        pytest.raises(OperationalError),
    ):
        ingest(str(version.pk))

    version.refresh_from_db()
    assert version.status == "PROCESSING"
    assert version.document.active_version_id is None
    assert not DocumentChunk.objects.exists()
    IngestionJob.objects.update(updated_at=timezone.now() - timedelta(minutes=6))
    with patch("backend.core.documents.dispatch") as dispatch:
        race(recover_jobs)
        dispatch.assert_called_once_with(version.pk)

    race(lambda: ingest(str(version.pk)))
    version.refresh_from_db()
    assert version.status == "READY"
    assert version.document.active_version_id == version.pk
    assert version.job.attempts == 2
    assert version.chunks.count() == 1


def test_recovery_skips_live_worker_until_lock_released(client):
    with patch("backend.core.documents.dispatch"):
        upload(client)
    version = DocumentVersion.objects.get()
    with patch("backend.core.documents.dispatch"):
        upload(client, b"Exchange requests are accepted within 14 days.")
    other = DocumentVersion.objects.exclude(pk=version.pk).get()
    DocumentVersion.objects.update(status="PROCESSING")
    IngestionJob.objects.update(updated_at=timezone.now() - timedelta(minutes=6))
    with patch("backend.core.documents.dispatch") as dispatch:
        with ingestion_lock(str(version.pk)) as acquired, ThreadPoolExecutor(1) as pool:
            assert acquired
            pool.submit(run_on_connection, recover_jobs).result(timeout=10)
            dispatch.assert_called_once_with(other.pk)
        dispatch.reset_mock()
        recover_jobs()
        dispatch.assert_called_once_with(version.pk)


@pytest.mark.parametrize("redelivered", [True, False])
def test_only_broker_redelivery_defers_on_busy_lock(client, redelivered):
    with patch("backend.core.documents.dispatch"):
        upload(client)
    version = DocumentVersion.objects.get()

    def deliver():
        ingest.push_request(delivery_info={"redelivered": redelivered})
        try:
            ingest.run(str(version.pk))
        finally:
            ingest.pop_request()

    with ingestion_lock(version.pk) as acquired, patch.object(ingest, "apply_async") as send:
        assert acquired
        with ThreadPoolExecutor(1) as pool:
            pool.submit(run_on_connection, deliver).result(timeout=10)
        if redelivered:
            send.assert_called_once_with(args=[str(version.pk)], countdown=5, retry=False)
        else:
            send.assert_not_called()
    assert version.job.attempts == 0

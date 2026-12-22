"""Run via test_worker_recovery.sh in a disposable Compose project."""

import subprocess
import time
from contextlib import contextmanager
from datetime import timedelta

import django
from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import transaction
from django.utils import timezone


@contextmanager
def worker():
    # A solo worker executes the task in the exact process that receives SIGKILL.
    with subprocess.Popen(
        ["celery", "-A", "worker.celery_app", "worker", "--pool=solo", "--without-mingle"]
    ) as process:
        try:
            yield process
        finally:
            if process.poll() is None:
                process.kill()
            process.wait(timeout=10)


def wait_for(job, progress, process):
    deadline = time.monotonic() + 45
    while time.monotonic() < deadline:
        job.refresh_from_db()
        if job.progress == progress:
            return
        if process.poll() is not None or job.version.status == "FAILED":
            break
        time.sleep(0.1)
    raise RuntimeError(f"Expected progress {progress}, got {job.progress}")


def main():
    django.setup()
    from backend.core.documents import upload
    from backend.core.models import Document, IngestionJob, Membership, Organization, User
    from worker.tasks import recover_jobs

    if settings.AI_MODE != "demo" or Organization.objects.exists():
        raise RuntimeError("Expected an empty demo database")
    user = User.objects.create_user(username="recovery", email="recovery@example.test")
    org = Organization.objects.create(name="Recovery")
    Membership.objects.create(user=user, organization=org, role="owner")
    document, _ = upload(org, user, SimpleUploadedFile("sample.txt", b"One passage.", "text/plain"))
    job = IngestionJob.objects.get()
    with transaction.atomic():
        # Block publication after parsing, so even a fast worker cannot finish first.
        Document.objects.select_for_update().get(pk=document.pk)
        with worker() as process:
            wait_for(job, 40, process)
            assert job.version.status == "PROCESSING" and job.attempts == 1
        assert process.returncode == -9
    assert not job.version.chunks.exists()
    IngestionJob.objects.filter(pk=job.pk).update(updated_at=timezone.now() - timedelta(minutes=6))
    recover_jobs()
    with worker() as process:
        wait_for(job, 100, process)
        document.refresh_from_db()
        assert document.active_version_id == job.version_id
        assert job.version.status == "READY" and job.attempts == 2
        assert job.version.chunks.count() == 1
        process.terminate()
        process.wait(timeout=15)
    print("Recovered after SIGKILL with two attempts and one published chunk.")


if __name__ == "__main__":
    main()

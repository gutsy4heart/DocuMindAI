"""Run via test_worker_recovery.sh in a disposable Compose project."""

import os
import signal
import subprocess
import time
from contextlib import contextmanager
from datetime import timedelta
from pathlib import Path

import django
from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import transaction
from django.utils import timezone


@contextmanager
def worker(pool="solo"):
    with subprocess.Popen(
        [
            "celery",
            "-A",
            "worker.celery_app",
            "worker",
            f"--pool={pool}",
            "--concurrency=2",
            "--without-mingle",
        ],
        env={**os.environ, "DATABASE_URL": os.environ["TEST_WORKER_URL"]},
    ) as process:
        try:
            yield process
        finally:
            if process.poll() is None:
                process.kill()
            process.wait(timeout=10)


def wait_for(job, progress, process, *, attempt=None):
    deadline = time.monotonic() + 45
    while time.monotonic() < deadline:
        job.refresh_from_db()
        if job.progress == progress and (attempt is None or job.attempts == attempt):
            return
        if process.poll() is not None or job.version.status == "FAILED":
            break
        time.sleep(0.1)
    raise RuntimeError(
        f"Expected progress {progress} on attempt {attempt}, got {job.progress} on {job.attempts}"
    )


def kill_indexing_child(process, version_id):
    from worker.celery_app import app

    active = app.control.inspect(timeout=2).active() or {}
    tasks = [
        task
        for tasks in active.values()
        for task in tasks
        if task["name"] == "worker.tasks.ingest" and task["args"] == [str(version_id)]
    ]
    if len(tasks) != 1:
        raise RuntimeError("Expected exactly one active ingestion task")
    pid = int(tasks[0]["worker_pid"])
    children = Path(f"/proc/{process.pid}/task/{process.pid}/children").read_text().split()
    if str(pid) not in children:
        raise RuntimeError("Task process does not belong to this test worker")
    os.kill(pid, signal.SIGKILL)


def wait_for_redelivery(job):
    from worker.celery_app import app

    # A dead child's session may retain the lock until its blocked query returns.
    # Require evidence of immediate redelivery or a scheduled retry before unlocking.
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        scheduled = app.control.inspect(timeout=1).scheduled() or {}
        for tasks in scheduled.values():
            for entry in tasks:
                request = entry["request"]
                if request["name"] == "worker.tasks.ingest" and request["args"] == [
                    str(job.version_id)
                ]:
                    print("Observed delayed ingestion after Redis redelivery.")
                    return
        job.refresh_from_db()
        if job.attempts == 2:
            return
    raise RuntimeError("No redelivery or delayed attempt after child exit")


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
    print("Solo worker recovered after SIGKILL with two attempts and one published chunk.")

    # Keep the parent alive. Only Redis redelivery can start the second attempt here.
    document, _ = upload(org, user, SimpleUploadedFile("pool.txt", b"Pool recovery.", "text/plain"))
    job = IngestionJob.objects.get(version__document=document)
    with worker("prefork") as process:
        with transaction.atomic():
            Document.objects.select_for_update().get(pk=document.pk)
            wait_for(job, 40, process, attempt=1)
            kill_indexing_child(process, job.version_id)
            wait_for_redelivery(job)
            assert not job.version.chunks.exists()
        wait_for(job, 100, process, attempt=2)
        document.refresh_from_db()
        assert document.active_version_id == job.version_id
        assert job.version.status == "READY" and job.version.chunks.count() == 1
        process.terminate()
        process.wait(timeout=15)
    print("Prefork child killed. Redis redelivered the task and one chunk was published.")


if __name__ == "__main__":
    main()

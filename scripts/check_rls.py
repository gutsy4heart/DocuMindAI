"""Exercise real PostgreSQL policies in the disposable workspace stack."""

from contextlib import contextmanager

import django
from django.core.management import call_command
from django.db import DatabaseError, connection, transaction
from psycopg import sql

django.setup()

from backend.core import models as m  # noqa: E402
from backend.core.documents import delete_organization  # noqa: E402
from backend.core.tenancy import tenant_atomic, version_organization  # noqa: E402

TABLES = (
    "membership",
    "organization",
    "document",
    "documentversion",
    "documentchunk",
    "ingestionjob",
    "documentgrant",
    "documentcollection",
    "documentcollection_documents",
    "question",
    "answer",
    "answer_sources",
    "citation",
    "feedback",
    "auditevent",
)


def check_counts(expected):
    with connection.cursor() as cursor:
        for name in TABLES:
            cursor.execute(
                sql.SQL("SELECT count(*) FROM {}").format(sql.Identifier("core_" + name))
            )
            assert cursor.fetchone()[0] == expected, name


@contextmanager
def denied():
    try:
        with transaction.atomic():
            yield
    except DatabaseError as exc:
        assert exc.__cause__.sqlstate == "42501", exc
    else:
        raise AssertionError("Expected a row security violation")


def populate(org, user):
    with tenant_atomic(org.pk):
        org.save(force_insert=True)
        member = m.Membership.objects.create(organization=org, user=user, role="editor")
        doc = m.Document.objects.create(organization=org, title=org.name, restricted=True)
        m.DocumentGrant.objects.create(document=doc, membership=member)
        group = m.DocumentCollection.objects.create(name="Saved", membership=member)
        group.documents.add(doc)
        version = m.DocumentVersion.objects.create(document=doc, organization=org, number=1, size=3)
        m.IngestionJob.objects.create(version=version, requested_by=user)
        chunk = m.DocumentChunk.objects.create(
            organization=org, version=version, chunk_index=0, text="ABC", embedding=[0.0] * 1536
        )
        question = m.Question.objects.create(organization=org, user=user, text="ABC?")
        answer = m.Answer.objects.create(
            question=question, text="ABC", mode="demo", used_model="demo", latency_ms=1
        )
        answer.sources.add(doc)
        m.Citation.objects.create(answer=answer, chunk=chunk, snippet="ABC")
        m.Feedback.objects.create(answer=answer, user=user, helpful=True)
        m.AuditEvent.objects.create(organization=org, actor=user, action="test")
        return doc, version, answer


call_command("check_runtime_role")
assert not m.User.objects.exists(), "Run only before disposable workspace tests"
with transaction.atomic():
    user = m.User.objects.create_user(username="probe", email="probe@example.test")
    a, b = [m.Organization(name=name) for name in ("A", "B")]
    doc, version, answer = populate(a, user)
    outsider = m.User.objects.create_user(username="outside", email="outside@example.test")
    other, _, _ = populate(b, outsider)
    with tenant_atomic(None, directory_user=user.pk):
        assert m.Organization.objects.get() == a
        assert m.Membership.objects.get().user_id == user.pk
        assert not m.Document.objects.exists()
        with denied():
            m.Organization.objects.create(name="not allowed")
    check_counts(0)
    assert version_organization(version.pk) == a.pk
    with denied():
        m.Document.objects.create(organization=a, title="no context")
    with tenant_atomic(a.pk):
        check_counts(1)
        assert m.Document.objects.get() == doc
        with connection.cursor() as cursor:
            cursor.execute("UPDATE core_document SET title='hidden' WHERE id=%s", [other.pk])
            assert cursor.rowcount == 0
            cursor.execute("DELETE FROM core_document WHERE id=%s", [other.pk])
            assert cursor.rowcount == 0
        with denied():
            m.Document.objects.filter(pk=doc.pk).update(organization=b)
        with denied():
            answer.sources.add(other)
        with denied():
            m.DocumentVersion.objects.create(
                document=other, organization=a, number=2, size=3, checksum="other"
            )
    check_counts(0)
    with tenant_atomic(b.pk):
        check_counts(1)
        assert m.Document.objects.get() == other
        assert not m.DocumentVersion.objects.filter(pk=version.pk).exists()
        delete_organization(m.Organization.objects.get(pk=b.pk))
        check_counts(0)
        with connection.cursor() as cursor:
            cursor.execute("SET CONSTRAINTS ALL IMMEDIATE")
    with tenant_atomic(a.pk):
        check_counts(1)
    transaction.set_rollback(True)

# Reuse the same PostgreSQL backend across successful and aborted transactions.
with connection.cursor() as cursor:
    cursor.execute("SELECT pg_backend_pid()")
    pid = cursor.fetchone()
for org, rollback in [(a, False), (b, True)]:
    with tenant_atomic(org.pk):
        with connection.cursor() as cursor:
            cursor.execute("SELECT current_setting('documind.tenant')")
            assert cursor.fetchone()[0] == str(org.pk)
        transaction.set_rollback(rollback)
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_backend_pid(), current_setting('documind.tenant',true)")
        backend, scope = cursor.fetchone()
        assert (backend,) == pid and not scope
print(f"RLS passed on {len(TABLES)} tables, including cross-workspace writes and connection reuse.")

from io import StringIO
from unittest.mock import patch

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.core.management.base import CommandError

from backend.core.documents import upload
from backend.core.models import Answer, Citation, Document, Membership, Organization, Question
from packages.providers import DemoEmbedding
from worker.tasks import process

pytestmark = pytest.mark.django_db


@pytest.fixture
def version(org, owner):
    doc, _ = upload(
        org, owner, SimpleUploadedFile("policy.txt", b"Return within thirty days.", "text/plain")
    )
    version = doc.versions.get()
    process(version.pk)
    version.refresh_from_db()
    version.embedding_fingerprint = "old"
    version.save()
    version.chunks.update(embedding_fingerprint="old", embedding=[0.0] * 1536)
    return version


def run(org, owner, *args):
    output = StringIO()
    call_command(
        "reindex", "--organization", str(org.pk), "--user-id", str(owner.pk), *args, stdout=output
    )
    return output.getvalue()


def test_reindex_preserves_citations_and_skips_current(version, org, owner):
    question = Question.objects.create(organization=org, user=owner, text="When?")
    answer = Answer.objects.create(
        question=question, text="Thirty days", mode="demo", used_model="demo", latency_ms=1
    )
    row = version.chunks.get()
    citation = Citation.objects.create(answer=answer, chunk=row, snippet="thirty days")
    with patch.object(DemoEmbedding, "embed") as embed:
        assert "Would reindex 1" in run(org, owner, "--dry-run")
        embed.assert_not_called()
    assert "Reindexed 1" in run(org, owner, "--document", str(version.document_id))
    version.refresh_from_db()
    citation.refresh_from_db()
    assert citation.chunk_id == row.pk
    assert (
        citation.chunk.embedding_fingerprint
        == version.embedding_fingerprint
        == DemoEmbedding.fingerprint
    )
    assert citation.chunk.embedding.any()
    assert version.job.attempts == 1
    assert "Reindexed 0" in run(org, owner)
    assert "Reindexed 1" in run(org, owner, "--force")


def test_reindex_scoped_to_writable_workspace(version, org, owner):
    other = Organization.objects.create(name="Other")
    Membership.objects.create(organization=other, user=owner, role="editor")
    assert "Reindexed 0" in run(other, owner)
    with pytest.raises(CommandError):
        run(other, owner, "--document", str(version.document_id))
    org.memberships.update(role="viewer")
    with pytest.raises(CommandError):
        run(org, owner)


@pytest.mark.parametrize("change", ["role", "active", "provider"])
def test_reindex_interrupted_before_publish(version, org, owner, change):
    embed = DemoEmbedding().embed

    def interrupted(texts):
        if change == "role":
            org.memberships.update(role="viewer")
        elif change == "active":
            Document.objects.filter(pk=version.document_id).update(active_version=None)
        else:
            raise TimeoutError("private provider details")
        return embed(texts)

    with (
        patch.object(DemoEmbedding, "embed", side_effect=interrupted),
        pytest.raises(CommandError) as error,
    ):
        run(org, owner)
    assert "private" not in str(error.value)
    version.refresh_from_db()
    assert version.status == "READY"
    assert version.embedding_fingerprint == version.chunks.get().embedding_fingerprint == "old"


def test_reindex_refuses_changed_passages(version, org, owner):
    version.chunks.update(text="Different passage")
    with (
        patch.object(DemoEmbedding, "embed") as embed,
        pytest.raises(CommandError, match="passages changed"),
    ):
        run(org, owner)
    embed.assert_not_called()


def test_reindex_rolls_back_partial_update(version, org, owner):
    from django.db.models import QuerySet

    with patch.object(QuerySet, "bulk_update", return_value=0), pytest.raises(CommandError):
        run(org, owner)
    version.refresh_from_db()
    assert version.embedding_fingerprint == version.chunks.get().embedding_fingerprint == "old"


def test_reindex_checks_retained_file(version, org, owner, tmp_path):
    (tmp_path / version.storage_key).write_bytes(b"Tampered file.")
    with patch.object(DemoEmbedding, "embed") as embed, pytest.raises(CommandError):
        run(org, owner)
    embed.assert_not_called()


def test_provider_migration_preserves_history_and_isolates_search(org, owner, settings):
    from ai_service.rag import retrieve
    from backend.core.views.rag import answer_data

    class OfflineProvider:
        fingerprint = "offline:refunds:1536"

        def embed(self, texts):
            return [
                ([1.0, 0.0] if "refund" in text.lower() else [0.0, 1.0]) + [0.0] * 1534
                for text in texts
            ]

    def index(text, document=None):
        file = SimpleUploadedFile("terms.txt", text.encode(), "text/plain")
        doc, _ = upload(org, owner, file, document=document)
        process(doc.versions.latest("number").pk)
        doc.refresh_from_db()
        return doc

    policy = index("Refund within ten days.")
    old = policy.active_version.chunks.get()
    policy = index("Refund within thirty days.", policy)
    current = policy.active_version.chunks.get()
    shipping = index("Shipping takes five days.")
    question = Question.objects.create(organization=org, user=owner, text="Refund terms?")
    answer = Answer.objects.create(
        question=question, text="Ten days", mode="demo", used_model="demo", latency_ms=1
    )
    Citation.objects.create(answer=answer, chunk=old, snippet="ten days")
    history = answer_data(answer)

    provider = OfflineProvider()
    with (
        patch("backend.core.management.commands.reindex.embedding_provider", return_value=provider),
        patch("ai_service.rag.embedding_provider", return_value=provider),
    ):
        assert retrieve(org.pk, "refund schedule") == ([], False)
        assert "Reindexed 1" in run(org, owner, "--document", str(policy.pk))
        assert retrieve(org.pk, "shipping days") == ([], False)
        assert "Reindexed 1" in run(org, owner)
        assert "Reindexed 0" in run(org, owner)
        settings.AI_MODE = (
            "real"  # Exercise the similarity threshold using only the offline provider.
        )
        matches, degraded = retrieve(org.pk, "refund schedule")
        assert not degraded
        assert [item.pk for item in matches] == [current.pk]
        matches, _ = retrieve(org.pk, "shipping days")
        assert [item.version_id for item in matches] == [shipping.active_version_id]

    old.refresh_from_db()
    assert old.embedding_fingerprint == DemoEmbedding.fingerprint
    assert answer_data(answer) == history

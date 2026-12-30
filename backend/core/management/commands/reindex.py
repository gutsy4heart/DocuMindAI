from uuid import UUID

from django.core.management.base import BaseCommand, CommandError
from django.db.models import F

from backend.core.models import Document, DocumentChunk, DocumentVersion
from backend.core.policy import accessible_documents
from backend.core.tenancy import tenant_atomic
from worker.tasks import can_index, embedding_provider, ingestion_lock, read_passages


class Command(BaseCommand):
    help = "Refresh embeddings in place for active, ready versions in one organization."

    def add_arguments(self, parser):
        parser.add_argument("--organization", required=True, type=UUID)
        parser.add_argument("--user-id", required=True, type=int)
        parser.add_argument("--document", type=UUID)
        parser.add_argument("--dry-run", action="store_true", help="Only list candidate versions.")
        parser.add_argument("--force", action="store_true", help="Include matching fingerprints.")

    def handle(self, **options):
        org, user = options["organization"], options["user_id"]
        with tenant_atomic(org):
            if not can_index(org, user):
                raise CommandError("An active owner or editor of this organization is required.")
        versions = DocumentVersion.objects.filter(
            organization_id=org,
            document__in=accessible_documents(org, user, write=True),
            document__active_version_id=F("pk"),
            status="READY",
        ).order_by("pk")
        if options["document"]:
            versions = versions.filter(document_id=options["document"])
            with tenant_atomic(org):
                if not versions.exists():
                    raise CommandError("No active ready version in this organization.")
        provider = embedding_provider()
        candidates = versions
        if not options["force"]:
            candidates = versions.exclude(embedding_fingerprint=provider.fingerprint)
        count = 0
        with tenant_atomic(org):
            version_ids = list(candidates.values_list("pk", flat=True))
        for version_id in version_ids:
            with ingestion_lock(version_id) as acquired:
                if not acquired:
                    raise CommandError(f"Version {version_id} is busy. Retry later.")
                with tenant_atomic(org):
                    current = versions.filter(pk=version_id).first()
                if not current:
                    raise CommandError("Active version changed. Run the command again.")
                if not options["force"] and current.embedding_fingerprint == provider.fingerprint:
                    continue
                if not options["dry_run"]:
                    self.rebuild(current, provider, user)
                self.stdout.write(f"document={current.document_id} version={current.pk}")
                count += 1
        action = "Would reindex" if options["dry_run"] else "Reindexed"
        self.stdout.write(f"{action} {count} version(s) with {provider.fingerprint}.")

    def rebuild(self, version, provider, user):
        org = version.organization_id
        with tenant_atomic(org):
            if not can_index(org, user, document_id=version.document_id):
                raise CommandError("Indexing permission expired.")
        try:
            passages = read_passages(version)
            with tenant_atomic(org):
                chunks = list(version.chunks.defer("embedding").order_by("chunk_index"))
            if not passages or len(passages) != len(chunks):
                raise CommandError("Chunk count changed. Existing citations must be preserved.")
            for i, (row, passage) in enumerate(zip(chunks, passages, strict=True)):
                if (
                    row.organization_id != org
                    or row.chunk_index != i
                    or (row.text, row.page, row.section)
                    != (passage.text, passage.page, passage.section)
                ):
                    raise CommandError(
                        "Source passages changed. Existing citations must be preserved."
                    )
            vectors = provider.embed([p.text for p in passages])
            for row, vector in zip(chunks, vectors, strict=True):
                row.embedding = vector
                row.embedding_fingerprint = provider.fingerprint
        except CommandError:
            raise
        except Exception as exc:
            raise CommandError(f"Cannot rebuild {version.pk} ({type(exc).__name__}).") from None

        with tenant_atomic(org):
            if (
                not Document.objects.select_for_update()
                .filter(pk=version.document_id, organization_id=org, active_version=version)
                .exists()
            ):
                raise CommandError("Active version changed during reindexing.")
            if not can_index(org, user, document_id=version.document_id, lock=True):
                raise CommandError("Indexing permission expired.")
            updated = DocumentVersion.objects.filter(
                pk=version.pk,
                organization_id=org,
                status="READY",
                checksum=version.checksum,
                embedding_fingerprint=version.embedding_fingerprint,
            ).update(embedding_fingerprint=provider.fingerprint)
            if updated != 1:
                raise CommandError("Version changed during reindexing.")
            rows = DocumentChunk.objects.filter(version=version, organization_id=org)
            written = rows.bulk_update(
                chunks, ["embedding", "embedding_fingerprint"], batch_size=64
            )
            if written != len(chunks):
                raise CommandError("Index changed during reindexing.")

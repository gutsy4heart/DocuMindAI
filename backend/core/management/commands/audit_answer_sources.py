"""Report incomplete evidence without reading answer bodies or changing data."""

import json
from uuid import UUID

from django.core.management.base import BaseCommand, CommandError
from django.db.models import Count, Q

from backend.core.models import Answer, Organization
from backend.core.tenancy import tenant_atomic


class Command(BaseCommand):
    help = "Count non-abstaining answers missing recorded context or citations in one workspace."

    def add_arguments(self, parser):
        parser.add_argument("--organization", type=UUID, required=True)

    def handle(self, **options):
        org = options["organization"]
        with tenant_atomic(org):
            if not Organization.objects.filter(pk=org).exists():
                raise CommandError("Workspace unavailable.")
            rows = Answer.objects.filter(question__organization_id=org, insufficient_evidence=False)
            missing = Q(sources__isnull=True)
            uncited = Q(citations__isnull=True)
            counts = rows.aggregate(
                missing_context=Count("pk", distinct=True, filter=missing),
                missing_citations=Count("pk", distinct=True, filter=uncited),
                hidden_incomplete=Count("pk", distinct=True, filter=missing | uncited),
            )
        self.stdout.write(json.dumps(counts))

from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management.base import BaseCommand, CommandError

from backend.core.demo import DEMO_EMAIL, DEMO_USERNAME, demo_enabled
from backend.core.documents import upload
from backend.core.models import Membership, Organization, User
from backend.core.tenancy import tenant_atomic

DEMO_ORG = "cd758970-3201-4b09-9178-64bc288b214a"
DEMO_PASSWORD = "Demo-DocuMind-2026!"


class Command(BaseCommand):
    help = "Create a local demo login and queue synthetic documents for indexing."

    def handle(self, *args, **options):
        if not demo_enabled():
            raise CommandError("Demo seeding requires debug and demo mode.")

        with tenant_atomic(DEMO_ORG):
            user, created = User.objects.get_or_create(
                username=DEMO_USERNAME,
                defaults={"email": DEMO_EMAIL, "first_name": "Alex"},
            )
            if created:
                user.set_password(DEMO_PASSWORD)
                user.save(update_fields=["password"])
            elif user.email != DEMO_EMAIL or not user.check_password(DEMO_PASSWORD):
                raise CommandError("The reserved demo username is already in use.")
            org, created = Organization.objects.get_or_create(
                pk=DEMO_ORG, defaults={"name": "Northstar Demo"}
            )
            if created:
                Membership.objects.create(organization=org, user=user, role="owner")
            elif not org.memberships.filter(user=user, role="owner").exists():
                raise CommandError("The demo owner no longer manages the reserved workspace.")

        for filenames in (
            ["Employee Handbook.txt"],
            ["Returns Policy.txt"],
            ["Service Agreement v1.txt", "Service Agreement v2.txt"],
        ):
            document = None
            for filename in filenames:
                data = (settings.BASE_DIR / "demo_data" / filename).read_bytes()
                file = SimpleUploadedFile(filename, data, content_type="text/plain")
                document, _ = upload(org, user, file, document=document)
        self.stdout.write("Demo workspace seeded. Use Explore demo workspace to sign in.")

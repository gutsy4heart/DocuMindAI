import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from backend.core.models import DocumentVersion, User


@pytest.mark.django_db
def test_seed_is_repeatable(settings, django_capture_on_commit_callbacks):
    settings.DEBUG = True
    with django_capture_on_commit_callbacks(execute=True):
        call_command("seed_demo")
        call_command("seed_demo")
    versions = DocumentVersion.objects.all()
    assert versions.count() == versions.filter(status="READY").count() == 4
    latest = versions.get(number=2)
    assert latest.document.active_version == latest
    assert latest.document.organization.documents.count() == 3


@pytest.mark.django_db
@pytest.mark.parametrize(("debug", "mode"), [(False, "demo"), (True, "real")])
def test_seed_requires_local_demo(settings, debug, mode):
    settings.DEBUG = debug
    settings.AI_MODE = mode
    with pytest.raises(CommandError):
        call_command("seed_demo")
    assert not User.objects.exists()

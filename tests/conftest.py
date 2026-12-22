import pytest
from django.core.cache import cache
from rest_framework.test import APIClient

from backend.core.models import Membership, Organization, User


@pytest.fixture(autouse=True)
def isolated_settings(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    settings.CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
    settings.CELERY_TASK_ALWAYS_EAGER = True
    settings.AI_MODE = "demo"
    settings.OPENAI_API_KEY = ""
    cache.clear()


@pytest.fixture
def owner(db):
    return User.objects.create_user(
        username="owner", email="owner@example.test", password="Strong-demo-2026", first_name="Alex"
    )


@pytest.fixture
def org(owner):
    organization = Organization.objects.create(name="Northstar")
    Membership.objects.create(organization=organization, user=owner, role="owner")
    return organization


@pytest.fixture
def client(owner, org):
    api = APIClient()
    api.force_login(owner)
    session = api.session
    session["organization_id"] = str(org.pk)
    session.save()
    return api

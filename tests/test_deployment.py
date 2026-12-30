import secrets

import pytest
from django.core.exceptions import ImproperlyConfigured
from fastapi import HTTPException
from rest_framework.test import APIClient

from ai_service.security import issue_context, verify_context
from backend.config.validation import validate_production
from backend.core.demo import DEMO_EMAIL, DEMO_USERNAME
from backend.core.management.commands.seed_demo import DEMO_PASSWORD
from backend.core.models import Membership, User
from worker.tasks import can_index


@pytest.mark.parametrize(
    "field,value",
    [
        ("hosts", []),
        ("hosts", ["*"]),
        ("hosts", [".example.org"]),
        ("hosts", ["https://example.org"]),
        ("origins", ["http://example.org"]),
        ("origins", ["https://*.example.org"]),
        ("origins", ["https://example.org/path"]),
        ("origins", ["https://example.org:70000"]),
        ("origins", ["https://user@example.org"]),
        ("secret", "dev-" + "secret" * 10),
        ("internal", "x" * 50),
    ],
)
def test_reject_invalid_production_setting(field, value):
    config = dict(
        secret=secrets.token_urlsafe(48),
        internal=secrets.token_urlsafe(48),
        hosts=["example.org"],
        origins=["https://example.org:8443"],
    )
    validate_production(**config)
    config[field] = value
    with pytest.raises(ImproperlyConfigured):
        validate_production(**config)


def test_separate_signing_keys():
    key = secrets.token_urlsafe(48)
    with pytest.raises(ImproperlyConfigured, match="distinct"):
        validate_production(key, key, ["example.org"], [])


@pytest.mark.django_db
@pytest.mark.parametrize("debug,mode", [(False, "demo"), (True, "real")])
def test_mode_change_blocks_existing_demo_identity(settings, org, debug, mode):
    settings.DEBUG = True
    api = APIClient()
    credentials = {"email": DEMO_EMAIL, "password": DEMO_PASSWORD}
    assert api.post("/api/v1/auth/register/", credentials).status_code == 400
    user = User.objects.create_user(username=DEMO_USERNAME, **credentials)
    Membership.objects.create(user=user, organization=org, role="editor")
    assert api.post("/api/v1/auth/login/", credentials).status_code == 200
    header = "Bearer " + issue_context(user.pk, org.pk)
    assert verify_context(header) == str(org.pk)
    assert can_index(org.pk, user.pk)
    settings.DEBUG = debug
    settings.AI_MODE = mode
    assert not api.get("/api/v1/auth/csrf/").json()["demo_enabled"]
    assert api.get("/api/v1/auth/me/").status_code == 403
    assert api.post("/api/v1/auth/login/", credentials).status_code == 400
    with pytest.raises(HTTPException) as error:
        verify_context(header)
    assert error.value.status_code == 401
    assert not can_index(org.pk, user.pk)


@pytest.mark.parametrize(
    "flags",
    [(True, False, False), (False, True, False), (False, False, True), None, (False, False, False)],
)
def test_database_role_preflight(flags):
    from unittest.mock import patch

    from django.core.management import call_command
    from django.core.management.base import CommandError

    with patch("backend.core.management.commands.check_runtime_role.connection") as database:
        database.cursor.return_value.__enter__.return_value.fetchone.return_value = flags
        if flags and not any(flags):
            call_command("check_runtime_role")
        else:
            with pytest.raises(CommandError, match="Unsafe database role"):
                call_command("check_runtime_role")

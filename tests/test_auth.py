import pytest
from rest_framework.test import APIClient

from backend.core.models import Membership, Organization, User

pytestmark = pytest.mark.django_db


def test_anonymous_denied():
    assert APIClient().get("/api/v1/auth/me/").status_code == 403


def test_login_and_register_require_csrf():
    api = APIClient(enforce_csrf_checks=True)
    assert api.post("/api/v1/auth/login/", {}).status_code == 403
    assert api.post("/api/v1/auth/register/", {}).status_code == 403
    token = api.get("/api/v1/auth/csrf/").json()["csrfToken"]
    result = api.post(
        "/api/v1/auth/register/",
        {"email": "new@example.test", "password": "Strong-test-2026", "name": "New"},
        HTTP_X_CSRFTOKEN=token,
    )
    assert result.status_code == 201
    token = result.json()["csrfToken"]
    assert (
        api.post("/api/v1/organizations/", {"name": "New org"}, HTTP_X_CSRFTOKEN=token).status_code
        == 201
    )
    assert api.post("/api/v1/auth/logout/", HTTP_X_CSRFTOKEN=token).status_code == 200
    token = api.get("/api/v1/auth/csrf/").json()["csrfToken"]
    assert (
        api.post(
            "/api/v1/auth/login/",
            {"email": "NEW@example.test", "password": "Strong-test-2026"},
            HTTP_X_CSRFTOKEN=token,
        ).status_code
        == 200
    )


def test_organization_isolation(client, owner):
    other = Organization.objects.create(name="Private")
    assert client.post(f"/api/v1/organizations/{other.pk}/").status_code == 404
    assert client.get(f"/api/v1/organizations/{other.pk}/members/").status_code == 404
    assert len(client.get("/api/v1/organizations/").json()) == 1


def test_last_owner_protected(client, owner, org):
    assert (
        client.post(
            f"/api/v1/organizations/{org.pk}/members/", {"email": owner.email, "role": "viewer"}
        ).status_code
        == 400
    )
    assert client.delete(f"/api/v1/organizations/{org.pk}/members/{owner.pk}/").status_code == 400


def test_editor_cannot_manage_members(client, owner, org):
    Membership.objects.filter(user=owner).update(role="editor")
    assert (
        client.post(
            f"/api/v1/organizations/{org.pk}/members/", {"email": owner.email, "role": "owner"}
        ).status_code
        == 403
    )


def test_profile_update_and_revoked_membership(client, owner, org):
    assert client.patch("/api/v1/auth/me/", {"name": "Updated"}).status_code == 200
    assert client.get("/api/v1/auth/me/").json()["user"]["name"] == "Updated"
    Membership.objects.filter(user=owner).delete()
    assert client.get("/api/v1/organizations/").json() == []


def test_duplicate_email_and_weak_password(client):
    assert (
        client.post(
            "/api/v1/auth/register/",
            {"email": "owner@example.test", "password": "Strong-test-2026"},
        ).status_code
        == 400
    )
    assert (
        client.post(
            "/api/v1/auth/register/", {"email": "weak@example.test", "password": "123"}
        ).status_code
        == 400
    )
    assert not User.objects.filter(email="weak@example.test").exists()

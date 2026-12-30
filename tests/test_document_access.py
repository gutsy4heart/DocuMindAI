from unittest.mock import patch

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from fastapi.testclient import TestClient
from rest_framework.test import APIClient

from ai_service.app import app
from ai_service.rag import answer_question
from ai_service.security import issue_context
from backend.core.models import AuditEvent, Document, Membership, Question, User
from worker.tasks import process

pytestmark = pytest.mark.django_db(transaction=True)
BASE = "/api/v1/documents/"
ASK = {"question": "annual leave"}


def file(content=b"Annual leave is 25 days per year."):
    return SimpleUploadedFile("confidential.txt", content, content_type="text/plain")


@pytest.fixture
def doc(client):
    with patch("backend.core.documents.dispatch"):
        response = client.post(BASE, {"file": file(), "restricted": "true"})
    assert response.status_code == 201
    doc = Document.objects.get(pk=response.json()["id"], restricted=True)
    process(doc.versions.get().pk)
    return doc


@pytest.fixture
def editor(org):
    user = User.objects.create_user(username="edit", email="edit@example.test")
    Membership.objects.create(user=user, organization=org, role="editor")
    api = APIClient()
    api.force_login(user)
    session = api.session
    session["organization_id"] = str(org.pk)
    session.save()
    return api, user


def access(client, doc, user=None, write=False):
    grants = [{"user_id": user.pk, "can_write": write}] if user else []
    return client.put(
        f"{BASE}{doc.pk}/access/", {"restricted": True, "grants": grants}, format="json"
    )


def test_restricted_document_is_hidden_even_on_duplicate_and_direct_urls(client, doc, editor):
    api, user = editor
    url = f"{BASE}{doc.pk}/"
    assert api.get(BASE + "?q=confidential").json() == []
    assert api.get("/api/v1/dashboard/").json()["recent_documents"] == []
    for suffix in ("", "status/", "versions/1/download/"):
        assert api.get(url + suffix).status_code == 404
    assert api.post(url + "status/").status_code == 404
    assert api.post(url + "versions/", {"file": file()}).status_code == 404
    assert api.delete(url).status_code == 404
    assert api.post(BASE, {"file": file()}).status_code == 400
    assert access(api, doc, user, True).status_code == 403
    assert access(client, doc, user).status_code == 200
    assert api.get(url).json()["can_write"] is False
    assert api.get(url + "versions/1/download/").status_code == 200
    assert api.delete(url).status_code == 404
    assert access(client, doc, user, True).status_code == 200
    assert api.get(url).json()["can_write"] is True
    user.memberships.update(role="viewer")
    assert access(client, doc, user, True).status_code == 400
    assert api.delete(url).status_code == 403
    user.memberships.all().delete()
    assert not doc.grants.exists()
    Membership.objects.create(user=user, organization=doc.organization, role="editor")
    assert api.get(url).status_code == 404


def test_revocation_filters_service_and_history_and_collections(client, doc, editor, org):
    api, user = editor
    assert access(client, doc, user).status_code == 200
    body = {**ASK, "document_ids": [str(doc.pk)]}
    headers = {"Authorization": "Bearer " + issue_context(user.pk, org.pk)}
    with TestClient(app) as service:
        result = service.post("/internal/ask/", json=body, headers=headers).json()
        assert result["citations"]
        with patch("backend.core.views.rag.internal_call", return_value=result):
            answer = api.post("/api/v1/ask/", body, format="json").json()
        assert api.get("/api/v1/questions/").json()[0]["id"] == answer["id"]
        collection = {"name": "Saved", "document_ids": body["document_ids"]}
        assert api.post("/api/v1/collections/", collection, format="json").status_code == 201
        access(client, doc)
        assert service.post("/internal/search/", json=body, headers=headers).json()["results"] == []
        assert service.post("/internal/ask/", json=ASK, headers=headers).json()[
            "insufficient_evidence"
        ]
        assert api.get("/api/v1/questions/").json() == []
        assert api.get("/api/v1/collections/").json()[0]["document_ids"] == []
        assert (
            api.post(f"/api/v1/answers/{answer['id']}/feedback/", {"helpful": True}).status_code
            == 404
        )
        with patch(
            "backend.core.views.rag.internal_call", return_value={"results": result["citations"]}
        ):
            assert api.post("/api/v1/search/", body, format="json").json()["results"] == []
        with patch("backend.core.views.rag.internal_call", return_value=result):
            assert api.post("/api/v1/ask/", body, format="json").json()["insufficient_evidence"]


def test_revoke_before_worker_starts(client, doc, editor):
    api, user = editor
    access(client, doc, user, True)
    with patch("backend.core.documents.dispatch"):
        assert (
            api.post(
                f"{BASE}{doc.pk}/versions/", {"file": file(b"Annual leave increases to 30 days.")}
            ).status_code
            == 201
        )
    access(client, doc)
    version = doc.versions.get(number=2)
    with patch("worker.tasks.read_passages") as read:
        process(version.pk)
        read.assert_not_called()
    version.refresh_from_db()
    assert version.status == "FAILED"


def test_delete_purges_answer_even_when_only_context_used(client, doc, org, owner):
    assert not answer_question(org.pk, "annual leave").citations
    result = answer_question(org.pk, "annual leave", user_id=owner.pk).model_dump()
    with patch("backend.core.views.rag.internal_call", return_value=result):
        assert client.post("/api/v1/ask/", ASK, format="json").status_code == 201
    question = Question.objects.get()
    assert question.answer.sources.get() == doc
    question.answer.citations.all().delete()
    assert client.delete(f"{BASE}{doc.pk}/").status_code == 204
    assert not Question.objects.exists()
    assert set(AuditEvent.objects.filter(actor=owner).values_list("action", flat=True)) == {
        "version.upload",
        "ai.ask",
        "document.delete",
    }


def test_incomplete_context_hidden_without_deleting_legacy_data(client, doc, org, owner):
    import json
    from io import StringIO

    from django.core.management import call_command

    result = answer_question(org.pk, "annual leave", user_id=owner.pk).model_dump()
    with patch("backend.core.views.rag.internal_call", return_value=result):
        response = client.post("/api/v1/ask/", ASK, format="json")
    answer = Question.objects.get().answer
    assert response.status_code == 201 and answer.citations.exists()
    answer.sources.clear()
    assert client.get("/api/v1/questions/").json() == []
    assert (
        client.post(f"/api/v1/answers/{answer.pk}/feedback/", {"helpful": True}).status_code == 404
    )
    output = StringIO()
    call_command("audit_answer_sources", organization=org.pk, stdout=output)
    assert json.loads(output.getvalue()) == {
        "missing_context": 1,
        "missing_citations": 0,
        "hidden_incomplete": 1,
    }
    answer.refresh_from_db()
    assert answer.citations.exists() and answer.text == result["answer"]

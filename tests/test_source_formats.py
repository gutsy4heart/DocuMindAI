"""Verify source locations through upload, ingestion, retrieval and history."""

from io import BytesIO
from unittest.mock import patch

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from docx import Document
from fastapi.testclient import TestClient
from reportlab.pdfgen.canvas import Canvas

from ai_service.app import app
from backend.core.models import DocumentVersion
from packages.processing import DOCUMENT_TYPES
from worker.tasks import ingest

INTRO = "Warehouse opening hours vary by location."
FACT = "The cobalt dispatch deadline is 14 October 2031."


@pytest.fixture
def handbook_pdf():
    data = BytesIO()
    pdf = Canvas(data, invariant=1)
    for paragraph in (INTRO, FACT):
        pdf.drawString(48, 740, paragraph)
        pdf.showPage()
    pdf.save()
    return data.getvalue()


@pytest.fixture
def handbook_docx():
    data = BytesIO()
    document = Document()
    document.add_heading("Opening hours", 1)
    document.add_paragraph(INTRO)
    document.add_heading("Shipping schedule", 1)
    document.add_paragraph(FACT)
    document.save(data)
    return data.getvalue()


@pytest.fixture
def handbook_txt():
    return f"{INTRO}\n\n{FACT}".encode("utf-8-sig")


@pytest.mark.django_db(transaction=True)
@pytest.mark.parametrize(
    ("suffix", "location", "fragment"),
    [
        ("pdf", "Page 2", "#page=2"),
        ("docx", "Shipping schedule", ""),
        ("txt", "Section 2", ""),
    ],
)
def test_source_round_trip(client, request, suffix, location, fragment):
    content = request.getfixturevalue(f"handbook_{suffix}")
    upload = SimpleUploadedFile(f"handbook.{suffix}", content, DOCUMENT_TYPES[suffix])
    with patch("backend.core.documents.dispatch"):
        created = client.post("/api/v1/documents/", {"file": upload})
    assert created.status_code == 201
    document_id = created.json()["id"]
    version = DocumentVersion.objects.get(document_id=document_id)
    ingest(str(version.pk))
    version.refresh_from_db()
    assert version.status == DocumentVersion.Status.READY, version.error

    with TestClient(app) as service:

        def forward(url, **kwargs):
            return service.post(url, json=kwargs["json"], headers=kwargs["headers"])

        with patch("backend.core.views.rag.httpx.post", side_effect=forward):
            result = client.post(
                "/api/v1/ask/", {"question": "What is the cobalt dispatch deadline?"}, format="json"
            )
    assert result.status_code == 201
    answer = result.json()
    assert FACT in answer["answer"]
    (citation,) = answer["citations"]
    assert citation["page_or_section"] == location
    assert citation["snippet"] == FACT
    path = f"/api/v1/documents/{document_id}/versions/1/download/"
    assert citation["url"] == path + fragment
    history = client.get("/api/v1/questions/").json()
    assert history[0]["citations"] == [citation]
    source = client.get(path)
    assert source.status_code == 200
    assert b"".join(source.streaming_content) == content

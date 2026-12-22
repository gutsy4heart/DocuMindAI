import io
import subprocess
from unittest.mock import Mock, patch

import pytest
from docx import Document
from reportlab.pdfgen.canvas import Canvas

from packages.processing import DocumentError, Passage, chunk, parse
from worker.parser import parse_upload


def test_normalization_expansion_counts_toward_limit():
    with pytest.raises(DocumentError, match="safety limit"):
        parse("ﬃ".encode(), "txt", 2)


def test_fragment_budget_applies_to_sections_and_windows(monkeypatch):
    monkeypatch.setattr("packages.processing.MAX_CHUNKS", 2)
    with pytest.raises(DocumentError, match="fragment"):
        parse(b"a\n\nb\n\nc", "txt")
    with pytest.raises(DocumentError, match="fragment"):
        chunk([Passage("a b c d")], 2, 1)


def test_cumulative_pdf_stream_limit(monkeypatch):
    monkeypatch.setattr("packages.processing.MAX_STREAM_BYTES", 10)
    page = Mock()
    page.get_contents.return_value.get_data.return_value = b"123456"
    page.extract_text.return_value = "Text"
    with patch(
        "packages.processing.PdfReader", return_value=Mock(is_encrypted=False, pages=[page, page])
    ):
        with pytest.raises(DocumentError, match="stream limit"):
            parse(b"", "pdf")
    page.extract_text.assert_called_once()


def test_pdf_process_retains_page_and_enforces_limit():
    stream = io.BytesIO()
    canvas = Canvas(stream)
    canvas.drawString(10, 700, "Page content")
    canvas.save()
    assert parse_upload(stream.getvalue(), "pdf", 100) == [Passage("Page content", 1, "")]
    with pytest.raises(DocumentError, match="safety limit"):
        parse_upload(stream.getvalue(), "pdf", 2)


def test_docx_process_retains_unicode_heading():
    stream = io.BytesIO()
    doc = Document()
    doc.add_heading("Доставка", 1)
    doc.add_paragraph("Три дня")
    doc.save(stream)
    assert parse_upload(stream.getvalue(), "docx", 100) == [Passage("Три дня", section="Доставка")]


def test_parser_timeout_and_crash_are_safe():
    with patch(
        "worker.parser.subprocess.run", side_effect=subprocess.TimeoutExpired("private", 30)
    ):
        with pytest.raises(DocumentError, match="time limit"):
            parse_upload(b"", "pdf", 100)
    with pytest.raises(DocumentError, match="parsing failed"):
        parse_upload(b"%PDF-invalid", "pdf", 100)

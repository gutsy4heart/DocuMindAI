"""Bounded parsing and deterministic, page-preserving chunking."""

import io
import re
import unicodedata
import zipfile
from collections.abc import Iterator
from dataclasses import dataclass

from docx import Document as DocxDocument
from pypdf import PdfReader

MAX_CHUNKS = 2048
MAX_STREAM_BYTES = 40 * 1024 * 1024


class DocumentError(ValueError):
    """A validation message safe to show to the uploader."""


@dataclass(frozen=True)
class Passage:
    text: str
    page: int | None = None
    section: str = "File"


DOCUMENT_TYPES = {
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "txt": "text/plain",
}


def validate_bytes(name: str, content_type: str, data: bytes, limit: int) -> str:
    suffix = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    if suffix not in DOCUMENT_TYPES:
        raise DocumentError("Supported formats: PDF, DOCX and TXT.")
    if not data or len(data) > limit:
        raise DocumentError("File is empty or exceeds the configured upload limit.")
    if content_type not in (DOCUMENT_TYPES[suffix], "application/octet-stream", ""):
        raise DocumentError("File type does not match its extension.")
    if suffix == "pdf" and not data.startswith(b"%PDF-"):
        raise DocumentError("Invalid PDF signature.")
    if suffix == "docx":
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                entries = archive.infolist()
                if len(entries) > 1000 or sum(i.file_size for i in entries) > MAX_STREAM_BYTES:
                    raise DocumentError("DOCX expanded size exceeds the safety limit.")
                if len(set(archive.namelist())) != len(entries):
                    raise DocumentError("Duplicate DOCX archive entries.")
                if not {"[Content_Types].xml", "word/document.xml"}.issubset(archive.namelist()):
                    raise DocumentError("Invalid DOCX structure.")
                if any(
                    i.flag_bits & 1
                    or i.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)
                    or i.file_size > max(i.compress_size, 1) * 200
                    for i in entries
                ):
                    raise DocumentError("Unsupported compressed document.")
        except zipfile.BadZipFile as exc:
            raise DocumentError("Invalid DOCX archive.") from exc
    if suffix == "txt":
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise DocumentError("TXT files must use UTF-8 encoding.") from exc
        if "\x00" in text or not text.strip():
            raise DocumentError("TXT file is empty or contains binary data.")
    return suffix


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", text)).strip()


def _extract(data: bytes, suffix: str, max_chars: int) -> Iterator[Passage]:
    if suffix == "txt":
        text = data.decode("utf-8-sig")
        if len(text) > max_chars:
            raise DocumentError("Extracted text exceeds the configured safety limit.")
        start = 0
        section_number = 1
        for separator in re.finditer(r"\n\s*\n", text):
            yield Passage(text[start : separator.start()], section=f"Section {section_number}")
            start = separator.end()
            section_number += 1
        yield Passage(text[start:], section=f"Section {section_number}")
    elif suffix == "docx":
        validate_bytes("file.docx", "", data, len(data))
        document = DocxDocument(io.BytesIO(data))
        section = "Document"
        for paragraph in document.paragraphs:
            if paragraph.style and paragraph.style.name.startswith("Heading"):
                section = paragraph.text[:200]
            else:
                yield Passage(paragraph.text, section=section)
        for table_index, table in enumerate(document.tables, 1):
            for row in table.rows:
                yield Passage(" | ".join(c.text for c in row.cells), section=f"Table {table_index}")
    elif suffix == "pdf":
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            raise DocumentError("Encrypted PDFs are not supported.")
        if len(reader.pages) > 300:
            raise DocumentError("PDF exceeds the 300-page limit.")
        remaining = MAX_STREAM_BYTES
        for page_number, page in enumerate(reader.pages, 1):
            stream = page.get_contents()
            if stream is not None:
                length = len(stream.get_data())
                remaining -= length
                if length > 10 * 1024 * 1024 or remaining < 0:
                    raise DocumentError("PDF exceeds the decompressed stream limit.")
            yield Passage(page.extract_text() or "", page=page_number, section="")
    else:
        raise DocumentError("Unsupported document format.")


def parse(data: bytes, suffix: str, max_chars: int = 500000) -> list[Passage]:
    clean: list[Passage] = []
    remaining = max_chars
    for passage in _extract(data, suffix, max_chars):
        if len(passage.text) > remaining:
            raise DocumentError("Extracted text exceeds the configured safety limit.")
        text = normalize(passage.text)
        remaining -= max(len(text), len(passage.text))
        if remaining < 0:
            raise DocumentError("Extracted text exceeds the configured safety limit.")
        if text:
            if len(clean) >= MAX_CHUNKS:
                raise DocumentError("Document exceeds the fragment limit.")
            clean.append(Passage(text, passage.page, passage.section))
    if not clean:
        raise DocumentError(
            "No readable text found. Scanned PDFs require OCR, which is not available."
        )
    return clean


def chunk(passages: list[Passage], size: int = 180, overlap: int = 30) -> list[Passage]:
    if not 0 <= overlap < size:
        raise DocumentError("Overlap must be smaller than chunk size.")
    result: list[Passage] = []
    for passage in passages:
        words = passage.text.split()
        for start in range(0, len(words), size - overlap):
            if len(result) >= MAX_CHUNKS:
                raise DocumentError("Document exceeds the fragment limit.")
            result.append(
                Passage(" ".join(words[start : start + size]), passage.page, passage.section)
            )
            if start + size >= len(words):
                break
    return result

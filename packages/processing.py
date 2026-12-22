"""Bounded parsing and deterministic, page-preserving chunking."""

import io
import re
import unicodedata
import zipfile
from dataclasses import dataclass

from docx import Document as DocxDocument
from pypdf import PdfReader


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
        raise ValueError("Supported formats: PDF, DOCX and TXT.")
    if not data or len(data) > limit:
        raise ValueError("File is empty or exceeds the configured upload limit.")
    if content_type not in (DOCUMENT_TYPES[suffix], "application/octet-stream", ""):
        raise ValueError("File type does not match its extension.")
    if suffix == "pdf" and not data.startswith(b"%PDF-"):
        raise ValueError("Invalid PDF signature.")
    if suffix == "docx":
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                entries = archive.infolist()
                if len(entries) > 1000 or sum(i.file_size for i in entries) > 40 * 1024 * 1024:
                    raise ValueError("DOCX expanded size exceeds the safety limit.")
                if not {"[Content_Types].xml", "word/document.xml"}.issubset(archive.namelist()):
                    raise ValueError("Invalid DOCX structure.")
                if any(
                    i.flag_bits & 1 or i.file_size > max(i.compress_size, 1) * 200 for i in entries
                ):
                    raise ValueError("Unsupported compressed document.")
        except zipfile.BadZipFile as exc:
            raise ValueError("Invalid DOCX archive.") from exc
    if suffix == "txt":
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise ValueError("TXT files must use UTF-8 encoding.") from exc
        if "\x00" in text or not text.strip():
            raise ValueError("TXT file is empty or contains binary data.")
    return suffix


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", text)).strip()


def parse(data: bytes, suffix: str, max_chars: int = 500000) -> list[Passage]:
    passages: list[Passage] = []
    if suffix == "txt":
        passages = [
            Passage(p, section=f"Section {i + 1}")
            for i, p in enumerate(re.split(r"\n\s*\n", data.decode("utf-8-sig")))
            if p.strip()
        ]
    elif suffix == "docx":
        document = DocxDocument(io.BytesIO(data))
        section = "Document"
        for paragraph in document.paragraphs:
            if paragraph.style and paragraph.style.name.startswith("Heading"):
                section = paragraph.text[:200]
            elif paragraph.text.strip():
                passages.append(Passage(paragraph.text, section=section))
        for table_index, table in enumerate(document.tables, 1):
            for row in table.rows:
                passages.append(
                    Passage(" | ".join(c.text for c in row.cells), section=f"Table {table_index}")
                )
    elif suffix == "pdf":
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            raise ValueError("Encrypted PDFs are not supported.")
        if len(reader.pages) > 300:
            raise ValueError("PDF exceeds the 300-page limit.")
        for page_number, page in enumerate(reader.pages, 1):
            stream = page.get_contents()
            if stream is not None and len(stream.get_data()) > 10 * 1024 * 1024:
                raise ValueError("PDF page exceeds the decompressed stream limit.")
            passages.append(Passage(page.extract_text() or "", page=page_number, section=""))
    else:
        raise ValueError("Unsupported document format.")
    if sum(len(p.text) for p in passages) > max_chars:
        raise ValueError("Extracted text exceeds the configured safety limit.")
    clean = [Passage(normalize(p.text), p.page, p.section) for p in passages if normalize(p.text)]
    if not clean:
        raise ValueError(
            "No readable text found. Scanned PDFs require OCR, which is not available."
        )
    return clean


def chunk(passages: list[Passage], size: int = 180, overlap: int = 30) -> list[Passage]:
    if not 0 <= overlap < size:
        raise ValueError("Overlap must be smaller than chunk size.")
    result: list[Passage] = []
    for passage in passages:
        words = passage.text.split()
        for start in range(0, len(words), size - overlap):
            result.append(
                Passage(" ".join(words[start : start + size]), passage.page, passage.section)
            )
            if start + size >= len(words):
                break
    return result

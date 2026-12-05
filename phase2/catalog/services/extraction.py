"""Turn an uploaded course file into clean text and numbered sections."""

import io
import re
from pathlib import Path

MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MIN_TEXT_CHARS = 200
MAX_SECTION_CHARS = 6000
ALLOWED_SUFFIXES = {".pdf", ".docx", ".txt", ".md", ".text"}


class ExtractionError(Exception):
    """The uploaded file cannot be turned into usable course text."""


def extract_text(uploaded_file):
    """Read an uploaded PDF, DOCX, TXT or MD file and return clean text."""
    name = (getattr(uploaded_file, "name", "") or "").lower()
    suffix = Path(name).suffix
    if suffix not in ALLOWED_SUFFIXES:
        raise ExtractionError(
            "Unsupported file type. Upload a PDF, DOCX, TXT or MD file."
        )

    data = uploaded_file.read()
    if not data:
        raise ExtractionError("That file is empty.")
    if len(data) > MAX_UPLOAD_BYTES:
        raise ExtractionError("That file is larger than 10 MB.")

    if suffix == ".pdf":
        text = _pdf_text(data)
    elif suffix == ".docx":
        text = _docx_text(data)
    else:
        text = data.decode("utf-8", errors="replace")

    text = _clean(text)
    if len(text) < MIN_TEXT_CHARS:
        raise ExtractionError(
            "The file has almost no readable text. If it is a scanned PDF, "
            "export it with a text layer first."
        )
    return text


def split_into_sections(text, max_chars=MAX_SECTION_CHARS):
    """Split text into numbered sections that each fit inside one prompt chunk."""
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    blocks = []
    for paragraph in paragraphs:
        if len(paragraph) <= max_chars:
            blocks.append(paragraph)
        else:
            blocks.extend(_split_long(paragraph, max_chars))

    sections = []
    current = []
    size = 0
    for block in blocks:
        is_heading = block.lstrip().startswith("#")
        if current and (is_heading or size + len(block) + 2 > max_chars):
            sections.append(_make_section(len(sections) + 1, current))
            current = []
            size = 0
        current.append(block)
        size += len(block) + 2
    if current:
        sections.append(_make_section(len(sections) + 1, current))

    if not sections:
        raise ExtractionError("The file did not contain readable text.")
    return sections


def _pdf_text(data):
    try:
        from pypdf import PdfReader
    except ImportError:  # pragma: no cover - dependency is in requirements
        raise ExtractionError("PDF support needs the pypdf package.") from None
    reader = PdfReader(io.BytesIO(data))
    return "\n\n".join(page.extract_text() or "" for page in reader.pages)


def _docx_text(data):
    try:
        from docx import Document
    except ImportError:  # pragma: no cover - dependency is in requirements
        raise ExtractionError("DOCX support needs the python-docx package.") from None
    document = Document(io.BytesIO(data))
    parts = [paragraph.text for paragraph in document.paragraphs]
    for table in document.tables:
        for row in table.rows:
            parts.append(" | ".join(cell.text for cell in row.cells))
    return "\n\n".join(parts)


def _clean(text):
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _split_long(paragraph, max_chars):
    sentences = re.split(r"(?<=[.!?])\s+", paragraph)
    chunks = []
    current = ""
    for sentence in sentences:
        if len(sentence) > max_chars:
            if current.strip():
                chunks.append(current.strip())
                current = ""
            chunks.extend(
                sentence[i : i + max_chars]
                for i in range(0, len(sentence), max_chars)
            )
            continue
        if current and len(current) + len(sentence) + 1 > max_chars:
            chunks.append(current.strip())
            current = ""
        current += sentence + " "
    if current.strip():
        chunks.append(current.strip())
    return chunks or [paragraph[:max_chars]]


def _make_section(number, blocks):
    body = "\n\n".join(blocks)
    first_line = blocks[0].lstrip("# ").splitlines()[0].strip()
    title = first_line[:80] or f"Section {number}"
    return {"id": f"S{number}", "title": title, "text": body}

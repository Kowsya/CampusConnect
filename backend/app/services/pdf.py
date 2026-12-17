"""Safe PDF handling: validate -> extract text in memory. Uploaded files are never written to disk."""
import io
import os
import re

from pypdf import PdfReader

from ..config import settings
from ..errors import DomainError

MAX_CHARS = 60_000


def safe_filename(name: str | None) -> str:
    base = os.path.basename(name or "lecture.pdf")
    base = re.sub(r"[^A-Za-z0-9._ -]", "_", base)[:120]
    return base or "lecture.pdf"


def validate_pdf_bytes(filename: str | None, data: bytes) -> None:
    if not (filename or "").lower().endswith(".pdf"):
        raise DomainError("Only .pdf files are accepted", 415)
    if not data.startswith(b"%PDF-"):  # magic bytes: don't trust extension or Content-Type
        raise DomainError("File is not a valid PDF", 415)


def extract_text(data: bytes) -> tuple[str, int]:
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            raise DomainError("Encrypted PDFs are not supported", 422)
        pages = len(reader.pages)
        if pages > settings.max_pdf_pages:
            raise DomainError(f"PDF has too many pages (max {settings.max_pdf_pages})", 413)
        chunks: list[str] = []
        for page in reader.pages:
            chunks.append(page.extract_text() or "")
            if sum(map(len, chunks)) > MAX_CHARS:
                break
    except DomainError:
        raise
    except Exception:  # malformed / hostile PDF: fail closed with a generic message
        raise DomainError("Could not read this PDF", 422)
    text = "\n".join(chunks)[:MAX_CHARS].strip()
    if len(text) < 80:
        raise DomainError("No readable text found (is this a scanned PDF?)", 422)
    return text, pages

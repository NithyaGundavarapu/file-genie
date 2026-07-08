"""Read helper for PDF documents.

PDF corrections never edit the original file in place (its internal layout can't be
reliably reconstructed) — a correction pass on a PDF produces a new .docx via
docx_editor.write_docx instead. This module only extracts text for search previews.
"""
from __future__ import annotations

import io

from pypdf import PdfReader

MAX_CHARS = 200_000


def read_pdf_text(data: bytes) -> str:
    reader = PdfReader(io.BytesIO(data))
    text = ""
    for page in reader.pages:
        text += page.extract_text() or ""
        if len(text) > MAX_CHARS:
            return text[:MAX_CHARS]
    return text

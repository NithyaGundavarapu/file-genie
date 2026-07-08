"""Read/write helpers for Word (.docx) documents.

v1 write-back does not preserve original rich formatting (bold, headings, styles) —
it regenerates a plain document from the corrected text, one paragraph per line.
"""
from __future__ import annotations

import io

from docx import Document


def read_docx(data: bytes) -> str:
    doc = Document(io.BytesIO(data))
    return "\n".join(p.text for p in doc.paragraphs)


def write_docx(corrected_text: str) -> bytes:
    doc = Document()
    for line in corrected_text.split("\n"):
        doc.add_paragraph(line)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()

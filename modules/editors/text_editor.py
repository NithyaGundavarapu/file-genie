"""Read/write helpers for plain text and Markdown documents."""
from __future__ import annotations


def read_text(data: bytes) -> str:
    return data.decode("utf-8", errors="replace")


def write_text(corrected_text: str) -> bytes:
    return corrected_text.encode("utf-8")

"""Wraps files the user uploads this session into a source-agnostic document shape."""
from __future__ import annotations

import uuid
from typing import Any


def store_uploads(uploaded_files: list, session_state: dict) -> None:
    """Store newly uploaded files into session_state['local_docs'], keyed by id."""
    docs: dict[str, dict[str, Any]] = session_state.setdefault("local_docs", {})
    existing_names = {d["name"] for d in docs.values()}
    for f in uploaded_files:
        if f.name in existing_names:
            continue
        doc_id = f"local-{uuid.uuid4().hex[:8]}"
        docs[doc_id] = {
            "id": doc_id,
            "name": f.name,
            "source": "local",
            "mime_type": f.type or "application/octet-stream",
            "size": f.size,
            "data": f.getvalue(),
        }


def list_local_files(session_state: dict) -> list[dict[str, Any]]:
    docs = session_state.get("local_docs", {})
    return [
        {"id": d["id"], "name": d["name"], "mime_type": d["mime_type"], "size": d["size"]}
        for d in docs.values()
    ]


def get_local_file(session_state: dict, doc_id: str) -> dict[str, Any] | None:
    return session_state.get("local_docs", {}).get(doc_id)

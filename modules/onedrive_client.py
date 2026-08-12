"""Microsoft OneDrive wrapper via the Graph API — no Streamlit imports, plain functions."""
from __future__ import annotations

from typing import Any

import httpx

GRAPH_BASE = "https://graph.microsoft.com/v1.0"


def _headers(tokens: dict[str, Any]) -> dict[str, str]:
    return {"Authorization": f"Bearer {tokens['access_token']}"}


def search_files(tokens: dict[str, Any], query: str) -> list[dict[str, Any]]:
    escaped = query.replace("'", "''")
    url = f"{GRAPH_BASE}/me/drive/root/search(q='{escaped}')"
    with httpx.Client(timeout=30) as client:
        resp = client.get(
            url,
            headers=_headers(tokens),
            params={"$select": "id,name,file,lastModifiedDateTime", "$top": 15},
        )
        resp.raise_for_status()
    items = resp.json().get("value", [])
    return [
        {
            "id": item["id"],
            "name": item["name"],
            "mimeType": item.get("file", {}).get("mimeType", ""),
            "modifiedTime": item.get("lastModifiedDateTime"),
        }
        for item in items
        if "file" in item  # exclude folders
    ]


def download_file(tokens: dict[str, Any], file_id: str) -> tuple[str, str, bytes]:
    meta_url = f"{GRAPH_BASE}/me/drive/items/{file_id}"
    content_url = f"{GRAPH_BASE}/me/drive/items/{file_id}/content"
    with httpx.Client(timeout=60, follow_redirects=True) as client:
        meta_resp = client.get(meta_url, headers=_headers(tokens), params={"$select": "name,file"})
        meta_resp.raise_for_status()
        meta = meta_resp.json()
        content_resp = client.get(content_url, headers=_headers(tokens))
        content_resp.raise_for_status()
    name = meta["name"]
    mime_type = meta.get("file", {}).get("mimeType", "application/octet-stream")
    return name, mime_type, content_resp.content


def upload_file_content(tokens: dict[str, Any], file_id: str, data: bytes) -> None:
    """Overwrite a file's content in place (simple upload — files under ~4MB)."""
    url = f"{GRAPH_BASE}/me/drive/items/{file_id}/content"
    with httpx.Client(timeout=60) as client:
        resp = client.put(url, headers=_headers(tokens), content=data)
        resp.raise_for_status()

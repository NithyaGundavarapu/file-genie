"""Google Drive + Docs API wrapper — no Streamlit imports, plain functions."""
from __future__ import annotations

import io
from typing import Any

from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload

from modules import auth_google

GOOGLE_DOC_MIME = "application/vnd.google-apps.document"
EXPORT_MIME = "text/plain"


def _drive_service(tokens: dict[str, Any]):
    creds = auth_google.credentials_from_tokens(tokens)
    return build("drive", "v3", credentials=creds)


def _docs_service(tokens: dict[str, Any]):
    creds = auth_google.credentials_from_tokens(tokens)
    return build("docs", "v1", credentials=creds)


def search_files(tokens: dict[str, Any], query: str) -> list[dict[str, Any]]:
    service = _drive_service(tokens)
    escaped = query.replace("'", "\\'")
    q = f"(fullText contains '{escaped}' or name contains '{escaped}') and trashed = false"
    results = (
        service.files()
        .list(q=q, pageSize=20, fields="files(id, name, mimeType, modifiedTime)")
        .execute()
    )
    return results.get("files", [])


def download_file(tokens: dict[str, Any], file_id: str) -> tuple[str, str, bytes, bool]:
    """Returns (name, mime_type, data, is_google_doc). Google Docs are exported as plain text."""
    service = _drive_service(tokens)
    meta = service.files().get(fileId=file_id, fields="name, mimeType").execute()
    name, mime_type = meta["name"], meta["mimeType"]

    if mime_type == GOOGLE_DOC_MIME:
        data = service.files().export(fileId=file_id, mimeType=EXPORT_MIME).execute()
        return f"{name}.txt", EXPORT_MIME, data, True

    request = service.files().get_media(fileId=file_id)
    buf = io.BytesIO()
    downloader = MediaIoBaseDownload(buf, request)
    done = False
    while not done:
        _, done = downloader.next_chunk()
    return name, mime_type, buf.getvalue(), False


def write_google_doc(tokens: dict[str, Any], file_id: str, text: str) -> None:
    """Replace a Google Doc's body content with corrected text (loses rich formatting)."""
    service = _docs_service(tokens)
    doc = service.documents().get(documentId=file_id).execute()
    end_index = doc["body"]["content"][-1]["endIndex"]

    requests = []
    if end_index > 1:
        requests.append(
            {"deleteContentRange": {"range": {"startIndex": 1, "endIndex": end_index - 1}}}
        )
    requests.append({"insertText": {"location": {"index": 1}, "text": text}})

    service.documents().batchUpdate(documentId=file_id, body={"requests": requests}).execute()

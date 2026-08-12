"""Claude tool-use agent that searches across connected file sources to find
the one file matching a natural-language description, then a separate
one-shot call that proposes text corrections for a chosen document.
"""
from __future__ import annotations

import json
from typing import Any

from anthropic import Anthropic, beta_tool

from modules.editors import docx_editor, pdf_editor, text_editor

MODEL = "claude-opus-4-8"
PREVIEW_CHARS = 3000

SEARCH_SYSTEM_PROMPT = """\
You are file-genie, an assistant that finds a specific file the user is describing \
in plain English, across their connected Google Drive, connected OneDrive, and any \
files they've uploaded this session.

Search efficiently: call each search_*/list_* tool at most once or twice per source \
with a well-chosen query, rather than issuing many broad or repeated searches — every \
extra search or preview call adds real latency the user is waiting on, and sweeps in \
irrelevant results that don't match what they described. Only preview a small number \
(2-4) of the most promising candidates, not every result.

Once you're confident which single file the user means, call select_file exactly \
once with its id, source, and a one-sentence reason. If several files could match \
and you can't tell which one, or nothing matches at all, do not call select_file — \
instead explain what you found (name only the few most likely candidates, not the \
full list) and ask a short clarifying question."""


def _extract_preview(name: str, mime_type: str, data: bytes) -> str:
    lower_name = name.lower()
    try:
        if lower_name.endswith(".pdf") or mime_type == "application/pdf":
            text = pdf_editor.read_pdf_text(data)
        elif lower_name.endswith(".docx"):
            text = docx_editor.read_docx(data)
        elif lower_name.endswith((".txt", ".md")) or mime_type.startswith("text/"):
            text = text_editor.read_text(data)
        else:
            return f"(no text preview available for this file type: {mime_type})"
    except Exception as exc:  # noqa: BLE001 - surfaced to Claude as tool content
        return f"(could not read this file: {exc})"

    text = text.strip()
    if len(text) > PREVIEW_CHARS:
        return text[:PREVIEW_CHARS] + "\n...(truncated)"
    return text or "(file appears to be empty)"


def build_tools(
    session_state: dict, drive_client_module=None, onedrive_client_module=None
) -> tuple[list, dict[str, dict[str, Any]]]:
    """Build Claude tool functions bound to this session's file sources via closure.

    Returns (tools, candidates) — candidates is filled in as a side effect of the list_*/
    search_* tools running, keyed by "source:id", so the caller can offer every file Claude
    saw as a manual pick even if it never called select_file.
    """
    from modules import local_files

    tools: list[Any] = []
    candidates: dict[str, dict[str, Any]] = {}

    def _record(source: str, items: list[dict[str, Any]]) -> None:
        for item in items:
            candidates[f"{source}:{item['id']}"] = {
                "id": item["id"],
                "name": item["name"],
                "source": source,
            }

    @beta_tool
    def list_uploaded_files() -> str:
        """List files the user has uploaded this session, with id, name, and type."""
        files = local_files.list_local_files(session_state)
        _record("local", files)
        return json.dumps(files)

    @beta_tool
    def preview_uploaded_file(file_id: str) -> str:
        """Return a text preview of an uploaded file's content.

        Args:
            file_id: The id of the uploaded file, from list_uploaded_files.
        """
        doc = local_files.get_local_file(session_state, file_id)
        if doc is None:
            return "No uploaded file with that id."
        return _extract_preview(doc["name"], doc["mime_type"], doc["data"])

    tools.extend([list_uploaded_files, preview_uploaded_file])

    if drive_client_module is not None and session_state.get("drive_tokens"):
        tokens = session_state["drive_tokens"]

        @beta_tool
        def search_drive_files(query: str) -> str:
            """Search the user's Google Drive for files matching a query.

            Args:
                query: Keywords to search for in file names and content.
            """
            files = drive_client_module.search_files(tokens, query)
            _record("drive", files)
            return json.dumps(files)

        @beta_tool
        def preview_drive_file(file_id: str) -> str:
            """Return a text preview of a Google Drive file's content.

            Args:
                file_id: The Drive file id, from search_drive_files.
            """
            try:
                name, mime_type, data, _ = drive_client_module.download_file(tokens, file_id)
            except Exception as exc:  # noqa: BLE001
                return f"(could not read this file: {exc})"
            return _extract_preview(name, mime_type, data)

        tools.extend([search_drive_files, preview_drive_file])

    if onedrive_client_module is not None and session_state.get("onedrive_tokens"):
        onedrive_tokens = session_state["onedrive_tokens"]

        @beta_tool
        def search_onedrive_files(query: str) -> str:
            """Search the user's Microsoft OneDrive for files matching a query.

            Args:
                query: Keywords to search for in file names and content.
            """
            files = onedrive_client_module.search_files(onedrive_tokens, query)
            _record("onedrive", files)
            return json.dumps(files)

        @beta_tool
        def preview_onedrive_file(file_id: str) -> str:
            """Return a text preview of a OneDrive file's content.

            Args:
                file_id: The OneDrive item id, from search_onedrive_files.
            """
            try:
                name, mime_type, data = onedrive_client_module.download_file(onedrive_tokens, file_id)
            except Exception as exc:  # noqa: BLE001
                return f"(could not read this file: {exc})"
            return _extract_preview(name, mime_type, data)

        tools.extend([search_onedrive_files, preview_onedrive_file])

    @beta_tool
    def select_file(file_id: str, source: str, reason: str) -> str:
        """Call this once you have identified the single best-matching file.

        Args:
            file_id: The id of the matched file.
            source: One of "local" (an uploaded file), "drive" (Google Drive), or
                "onedrive" (Microsoft OneDrive).
            reason: One sentence explaining why this file matches the request.
        """
        return "Selection recorded."

    tools.append(select_file)
    return tools, candidates


def run_file_search(client: Anthropic, tools: list, query: str) -> tuple[dict[str, Any] | None, str]:
    """Run the search agent loop. Returns (selection or None, final assistant text)."""
    runner = client.beta.messages.tool_runner(
        model=MODEL,
        max_tokens=4096,
        system=SEARCH_SYSTEM_PROMPT,
        tools=tools,
        messages=[{"role": "user", "content": query}],
    )

    selection: dict[str, Any] | None = None
    final_text = ""
    for message in runner:
        for block in message.content:
            if block.type == "tool_use" and block.name == "select_file":
                selection = dict(block.input)
            elif block.type == "text":
                final_text = block.text

    return selection, final_text


CORRECTION_SYSTEM_PROMPT = """\
You proofread and improve documents. Fix spelling, grammar, punctuation, and clarity \
issues. Preserve the author's meaning, tone, and structure — do not rewrite content \
that isn't broken. Return ONLY the corrected full text of the document, with no \
preamble, no explanation, and no markdown code fences."""


def propose_correction(client: Anthropic, name: str, mime_type: str, data: bytes) -> str:
    """Ask Claude to produce corrected text for a document. Returns the corrected text."""
    lower_name = name.lower()

    if lower_name.endswith(".pdf") or mime_type == "application/pdf":
        import base64

        content = [
            {
                "type": "document",
                "source": {
                    "type": "base64",
                    "media_type": "application/pdf",
                    "data": base64.standard_b64encode(data).decode("utf-8"),
                },
            },
            {"type": "text", "text": "Proofread and correct this document."},
        ]
    else:
        if lower_name.endswith(".docx"):
            original_text = docx_editor.read_docx(data)
        else:
            original_text = text_editor.read_text(data)
        content = [
            {
                "type": "text",
                "text": f"Proofread and correct this document:\n\n{original_text}",
            }
        ]

    response = client.messages.create(
        model=MODEL,
        max_tokens=16000,
        system=CORRECTION_SYSTEM_PROMPT,
        messages=[{"role": "user", "content": content}],
    )
    return next((b.text for b in response.content if b.type == "text"), "")

"""The search box + result card: finds the file the user described."""
from __future__ import annotations

import streamlit as st

from modules import claude_agent, local_files, local_open
from modules.ui import correction_view

SOURCE_LABELS = {"drive": "Google Drive", "onedrive": "OneDrive", "local": "Uploaded file"}
MAX_CANDIDATES_SHOWN = 12


def _resolve_selected_doc(selection: dict) -> dict | None:
    if selection["source"] == "local":
        return local_files.get_local_file(st.session_state, selection["file_id"])
    if selection["source"] == "drive":
        drive_client = st.session_state.get("drive_client_module")
        tokens = st.session_state.get("drive_tokens")
        if drive_client is None or tokens is None:
            return None
        name, mime_type, data, is_google_doc = drive_client.download_file(
            tokens, selection["file_id"]
        )
        return {
            "id": selection["file_id"],
            "name": name,
            "mime_type": mime_type,
            "data": data,
            "source": "drive",
            "is_google_doc": is_google_doc,
        }
    if selection["source"] == "onedrive":
        onedrive_client = st.session_state.get("onedrive_client_module")
        tokens = st.session_state.get("onedrive_tokens")
        if onedrive_client is None or tokens is None:
            return None
        name, mime_type, data = onedrive_client.download_file(tokens, selection["file_id"])
        return {
            "id": selection["file_id"],
            "name": name,
            "mime_type": mime_type,
            "data": data,
            "source": "onedrive",
        }
    return None


def render_search(client) -> None:
    st.markdown(
        """
        <div class="hero-wrap">
            <div class="hero-badge">Powered by Claude</div>
            <div class="hero-title">Find that file.</div>
            <div class="hero-sub">Describe the document you're looking for &mdash; file-genie searches your connected sources and fetches it for you.</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    uploaded = local_files.list_local_files(st.session_state)
    drive_connected = bool(st.session_state.get("drive_tokens"))
    onedrive_connected = bool(st.session_state.get("onedrive_tokens"))
    if not uploaded and not drive_connected and not onedrive_connected:
        st.info("Upload files or connect a cloud drive from the sidebar to start searching.")
        return

    with st.form(key="search_form", clear_on_submit=False):
        query = st.text_input(
            "What are you looking for?",
            placeholder="e.g. the internship report PDF, or my cloud computing slides",
            label_visibility="collapsed",
        )
        go = st.form_submit_button("Find it", type="primary")

    if go and query.strip():
        drive_module = st.session_state.get("drive_client_module") if drive_connected else None
        onedrive_module = (
            st.session_state.get("onedrive_client_module") if onedrive_connected else None
        )
        tools, candidates = claude_agent.build_tools(
            st.session_state, drive_client_module=drive_module, onedrive_client_module=onedrive_module
        )

        with st.spinner("Searching your files..."):
            selection, message = claude_agent.run_file_search(client, tools, query)

        st.session_state["search_selection"] = selection
        st.session_state["search_message"] = message
        st.session_state["search_candidates"] = candidates
        st.session_state.pop("correction_doc", None)
        st.session_state.pop("correction_text", None)

    if "search_selection" in st.session_state:
        _render_result(client)


def _render_result(client) -> None:
    selection = st.session_state.get("search_selection")
    message = st.session_state.get("search_message", "")
    candidates: dict = st.session_state.get("search_candidates") or {}

    if selection is None:
        if message:
            st.warning(message)
        if candidates:
            items = list(candidates.items())
            shown, remaining = items[:MAX_CANDIDATES_SHOWN], items[MAX_CANDIDATES_SHOWN:]
            st.markdown("##### Or pick one directly:")
            for key, candidate in shown:
                label = f"📄 {candidate['name']} — {SOURCE_LABELS.get(candidate['source'], candidate['source'])}"
                if st.button(label, key=f"pick::{key}"):
                    st.session_state["search_selection"] = {
                        "file_id": candidate["id"],
                        "source": candidate["source"],
                        "reason": "Selected directly from the search results.",
                    }
                    st.rerun()
            if remaining:
                st.caption(f"+{len(remaining)} more — try a more specific search to narrow it down.")
        return

    doc = _resolve_selected_doc(selection)
    if doc is None:
        st.error("Found a match, but couldn't open it. It may no longer be available.")
        return

    st.markdown(
        f"""
        <div class="result-card">
            <div class="fname">{doc['name']}</div>
            <div class="fmeta">{SOURCE_LABELS.get(doc['source'], 'Uploaded file')}</div>
            <div class="freason">{selection.get('reason', '')}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col_open, col_download = st.columns(2)
    with col_open:
        if st.button("Open", key=f"open::{doc['id']}", type="primary"):
            try:
                local_open.open_bytes_locally(doc["name"], doc["data"])
            except Exception as exc:  # noqa: BLE001
                st.error(f"Couldn't open it automatically: {exc}")
    with col_download:
        st.download_button(
            "Download this file",
            data=doc["data"],
            file_name=doc["name"],
            mime=doc.get("mime_type") or "application/octet-stream",
        )

    if st.button("Help me fix this document"):
        st.session_state["correction_doc"] = doc
        st.session_state.pop("correction_text", None)

    if st.session_state.get("correction_doc", {}).get("id") == doc["id"]:
        correction_view.render_correction(client, doc)

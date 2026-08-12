"""Shows AI-proposed corrections for a selected document and lets the user save them."""
from __future__ import annotations

import streamlit as st

from modules import claude_agent, local_open
from modules.editors import docx_editor, text_editor


def _is_pdf(doc: dict) -> bool:
    return doc["name"].lower().endswith(".pdf") or doc.get("mime_type") == "application/pdf"


def _is_docx(doc: dict) -> bool:
    return doc["name"].lower().endswith(".docx")


def _corrected_filename(doc: dict) -> str:
    base = doc["name"].rsplit(".", 1)[0]
    if _is_pdf(doc):
        return f"{base} (corrected).docx"
    if _is_docx(doc):
        return f"{base} (corrected).docx"
    return f"{base} (corrected).txt"


def render_correction(client, doc: dict) -> None:
    st.markdown("---")
    st.markdown("#### Suggested corrections")

    if _is_pdf(doc):
        st.caption(
            "PDFs can't be edited in place — corrections are delivered as a new "
            "Word document so formatting can be regenerated cleanly."
        )
    elif _is_docx(doc):
        st.caption(
            "Rich formatting (bold, headings, styles) isn't guaranteed to survive "
            "this round-trip — the corrected copy is plain text laid out as a new document."
        )

    cache_key = f"correction_text::{doc['id']}"
    if cache_key not in st.session_state:
        with st.spinner("Reading and proofreading..."):
            corrected = claude_agent.propose_correction(
                client, doc["name"], doc.get("mime_type", ""), doc["data"]
            )
        st.session_state[cache_key] = corrected

    corrected_text = st.text_area(
        "Corrected text (you can edit before saving)",
        value=st.session_state[cache_key],
        height=300,
        key=f"correction_area::{doc['id']}",
    )

    if _is_pdf(doc) or _is_docx(doc):
        output_bytes = docx_editor.write_docx(corrected_text)
        mime = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    else:
        output_bytes = text_editor.write_text(corrected_text)
        mime = "text/plain"

    corrected_filename = _corrected_filename(doc)
    col_open, col_download = st.columns(2)
    with col_open:
        if st.button("Open corrected file", key=f"open_corrected::{doc['id']}", type="primary"):
            try:
                local_open.open_bytes_locally(corrected_filename, output_bytes)
            except Exception as exc:  # noqa: BLE001
                st.error(f"Couldn't open it automatically: {exc}")
    with col_download:
        st.download_button(
            "Download corrected file",
            data=output_bytes,
            file_name=corrected_filename,
            mime=mime,
        )

    if doc.get("source") == "drive" and doc.get("is_google_doc"):
        st.caption(
            "This came from a Google Doc — you can also save the correction straight "
            "back to it in Drive (this replaces its content and loses rich formatting)."
        )
        if st.button("Save directly to this Google Doc", key=f"save_gdoc::{doc['id']}"):
            drive_client = st.session_state.get("drive_client_module")
            tokens = st.session_state.get("drive_tokens")
            drive_client.write_google_doc(tokens, doc["id"], corrected_text)
            st.success("Saved. Your Google Doc has been updated.")

    if doc.get("source") == "onedrive" and _is_docx(doc):
        st.caption(
            "This came from OneDrive — you can also overwrite it in place there "
            "(this replaces its content and loses rich formatting)."
        )
        if st.button("Save directly to this OneDrive file", key=f"save_onedrive::{doc['id']}"):
            onedrive_client = st.session_state.get("onedrive_client_module")
            tokens = st.session_state.get("onedrive_tokens")
            onedrive_client.upload_file_content(tokens, doc["id"], output_bytes)
            st.success("Saved. Your OneDrive file has been updated.")

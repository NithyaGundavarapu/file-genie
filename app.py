"""file-genie: describe a document in plain English, get it found and fixed."""
from __future__ import annotations

import os

import truststore

truststore.inject_into_ssl()  # use the OS trust store — some networks/antivirus break the bundled CA list

import streamlit as st
from anthropic import Anthropic
from dotenv import load_dotenv

from modules import auth_google, drive_client, local_files
from modules.ui import search_view
from modules.ui.theme import CSS

load_dotenv()

st.set_page_config(page_title="file-genie", page_icon="🧞", layout="wide")
st.markdown(CSS, unsafe_allow_html=True)


def get_secret(name: str) -> str | None:
    value = os.environ.get(name)
    if value:
        return value
    try:
        return st.secrets.get(name)
    except Exception:  # noqa: BLE001 - no secrets.toml present locally
        return None


def handle_oauth_callback() -> None:
    """Complete the Google OAuth exchange in one script run, before anything else renders."""
    params = st.query_params
    code = params.get("code")
    state = params.get("state")
    if not code:
        return

    if state != st.session_state.get("oauth_state"):
        st.error("Google sign-in could not be verified. Please try connecting again.")
        st.query_params.clear()
        return

    client_id = get_secret("GOOGLE_CLIENT_ID")
    client_secret = get_secret("GOOGLE_CLIENT_SECRET")
    redirect_uri = get_secret("GOOGLE_REDIRECT_URI")
    try:
        tokens = auth_google.exchange_code(client_id, client_secret, redirect_uri, code)
        st.session_state["drive_tokens"] = tokens
    except Exception as exc:  # noqa: BLE001
        st.error(f"Google sign-in failed: {exc}")
    st.query_params.clear()


def render_sidebar() -> None:
    with st.sidebar:
        st.markdown("### 🧞 file-genie")
        st.caption("AI-powered document finder & corrector")
        st.markdown("---")

        st.markdown("#### Local files")
        uploaded = st.file_uploader(
            "Upload files to search this session",
            accept_multiple_files=True,
            label_visibility="collapsed",
        )
        if uploaded:
            local_files.store_uploads(uploaded, st.session_state)

        for f in local_files.list_local_files(st.session_state):
            st.markdown(f'<span class="file-pill">📄 {f["name"]}</span>', unsafe_allow_html=True)

        st.markdown("---")
        st.markdown("#### Google Drive")

        client_id = get_secret("GOOGLE_CLIENT_ID")
        client_secret = get_secret("GOOGLE_CLIENT_SECRET")
        redirect_uri = get_secret("GOOGLE_REDIRECT_URI")

        if not (client_id and client_secret and redirect_uri):
            st.caption("Not configured yet — see the README for setup steps.")
        elif st.session_state.get("drive_tokens"):
            st.success("Connected")
            if st.button("Disconnect"):
                st.session_state.pop("drive_tokens", None)
                st.rerun()
        else:
            auth_url, state = auth_google.build_authorization_url(
                client_id, client_secret, redirect_uri
            )
            st.session_state["oauth_state"] = state
            st.link_button("Connect Google Drive", auth_url)


def main() -> None:
    handle_oauth_callback()
    st.session_state["drive_client_module"] = drive_client

    api_key = get_secret("ANTHROPIC_API_KEY")
    render_sidebar()

    if not api_key:
        st.markdown(
            """
            <div class="hero-wrap">
                <div class="hero-badge">Powered by Claude</div>
                <div class="hero-title">Find that file.</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.error("ANTHROPIC_API_KEY is not configured. Add it to Streamlit secrets or a local .env file.")
        st.stop()

    client = Anthropic(api_key=api_key)
    search_view.render_search(client)


if __name__ == "__main__":
    main()

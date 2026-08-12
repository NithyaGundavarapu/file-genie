"""file-genie: describe a document in plain English, get it found and fixed."""
from __future__ import annotations

import os

import truststore

truststore.inject_into_ssl()  # use the OS trust store — some networks/antivirus break the bundled CA list

import secrets as secrets_module

import streamlit as st
from anthropic import Anthropic
from dotenv import load_dotenv

from modules import auth_google, auth_microsoft, drive_client, local_files, onedrive_client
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
    """Complete whichever provider's OAuth exchange in one script run, before anything renders.

    Google and Microsoft both redirect back to this same app URL with ?code=&state=. The
    consent page often opens in a new browser tab, which gets its own Streamlit session —
    so the provider can't be recovered from session_state on the way back. Instead each
    provider's state value is generated with a "google:" / "microsoft:" prefix up front,
    and that prefix (not a session_state lookup) is what routes the callback.
    """
    params = st.query_params
    code = params.get("code")
    state = params.get("state") or ""
    if not code:
        return

    if state.startswith("google:"):
        client_id = get_secret("GOOGLE_CLIENT_ID")
        client_secret = get_secret("GOOGLE_CLIENT_SECRET")
        redirect_uri = get_secret("GOOGLE_REDIRECT_URI")
        try:
            tokens = auth_google.exchange_code(client_id, client_secret, redirect_uri, code)
            st.session_state["drive_tokens"] = tokens
        except Exception as exc:  # noqa: BLE001
            st.error(f"Google sign-in failed: {exc}")
        st.session_state.pop("oauth_url_google", None)
    elif state.startswith("microsoft:"):
        client_id = get_secret("MICROSOFT_CLIENT_ID")
        client_secret = get_secret("MICROSOFT_CLIENT_SECRET")
        redirect_uri = get_secret("MICROSOFT_REDIRECT_URI") or get_secret("GOOGLE_REDIRECT_URI")
        try:
            tokens = auth_microsoft.exchange_code(client_id, client_secret, redirect_uri, code)
            st.session_state["onedrive_tokens"] = tokens
        except Exception as exc:  # noqa: BLE001
            st.error(f"Microsoft sign-in failed: {exc}")
        st.session_state.pop("oauth_url_microsoft", None)
    else:
        st.error("Sign-in could not be verified. Please try connecting again.")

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

        g_client_id = get_secret("GOOGLE_CLIENT_ID")
        g_client_secret = get_secret("GOOGLE_CLIENT_SECRET")
        g_redirect_uri = get_secret("GOOGLE_REDIRECT_URI")

        if not (g_client_id and g_client_secret and g_redirect_uri):
            st.caption("Not configured yet — see the README for setup steps.")
        elif st.session_state.get("drive_tokens"):
            st.session_state["drive_tokens"] = auth_google.refresh_if_needed(
                st.session_state["drive_tokens"], g_client_id, g_client_secret
            )
            st.success("Connected")
            if st.button("Sign out", key="disconnect_drive"):
                st.session_state.pop("drive_tokens", None)
                st.rerun()
        else:
            if "oauth_url_google" not in st.session_state:
                auth_url, _state = auth_google.build_authorization_url(
                    g_client_id, g_client_secret, g_redirect_uri
                )
                st.session_state["oauth_url_google"] = auth_url
            st.link_button("Connect Google Drive", st.session_state["oauth_url_google"])

        st.markdown("---")
        st.markdown("#### OneDrive")

        m_client_id = get_secret("MICROSOFT_CLIENT_ID")
        m_client_secret = get_secret("MICROSOFT_CLIENT_SECRET")
        m_redirect_uri = get_secret("MICROSOFT_REDIRECT_URI") or get_secret("GOOGLE_REDIRECT_URI")

        if not (m_client_id and m_client_secret and m_redirect_uri):
            st.caption("Not configured yet — see the README for setup steps.")
        elif st.session_state.get("onedrive_tokens"):
            st.session_state["onedrive_tokens"] = auth_microsoft.refresh_if_needed(
                st.session_state["onedrive_tokens"], m_client_id, m_client_secret
            )
            st.success("Connected")
            if st.button("Sign out", key="disconnect_onedrive"):
                st.session_state.pop("onedrive_tokens", None)
                st.rerun()
        else:
            if "oauth_url_microsoft" not in st.session_state:
                state = f"microsoft:{secrets_module.token_urlsafe(20)}"
                auth_url = auth_microsoft.build_authorization_url(
                    m_client_id, m_client_secret, m_redirect_uri, state
                )
                st.session_state["oauth_url_microsoft"] = auth_url
            st.link_button("Connect OneDrive", st.session_state["oauth_url_microsoft"])


def main() -> None:
    handle_oauth_callback()
    st.session_state["drive_client_module"] = drive_client
    st.session_state["onedrive_client_module"] = onedrive_client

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

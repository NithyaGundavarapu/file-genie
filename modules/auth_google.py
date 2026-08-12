"""Google OAuth 2.0 web flow — no Streamlit imports, session_state only via caller."""
from __future__ import annotations

import secrets as secrets_module
from typing import Any

from google_auth_oauthlib.flow import Flow
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials

SCOPES = [
    "https://www.googleapis.com/auth/drive.readonly",
    "https://www.googleapis.com/auth/documents",
]


def _flow(client_id: str, client_secret: str, redirect_uri: str) -> Flow:
    client_config = {
        "web": {
            "client_id": client_id,
            "client_secret": client_secret,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": [redirect_uri],
        }
    }
    return Flow.from_client_config(client_config, scopes=SCOPES, redirect_uri=redirect_uri)


def build_authorization_url(client_id: str, client_secret: str, redirect_uri: str) -> tuple[str, str]:
    """Returns (authorization_url, state). Store state in session_state and verify on return."""
    flow = _flow(client_id, client_secret, redirect_uri)
    state = f"google:{secrets_module.token_urlsafe(20)}"
    auth_url, state = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="consent",
        state=state,
    )
    return auth_url, state


def exchange_code(
    client_id: str, client_secret: str, redirect_uri: str, code: str
) -> dict[str, Any]:
    """Exchange an authorization code for tokens. Returns a plain, session_state-storable dict."""
    flow = _flow(client_id, client_secret, redirect_uri)
    flow.fetch_token(code=code)
    creds = flow.credentials
    return _credentials_to_dict(creds)


def refresh_if_needed(tokens: dict[str, Any], client_id: str, client_secret: str) -> dict[str, Any]:
    creds = Credentials(
        token=tokens.get("token"),
        refresh_token=tokens.get("refresh_token"),
        token_uri="https://oauth2.googleapis.com/token",
        client_id=client_id,
        client_secret=client_secret,
        scopes=SCOPES,
    )
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        return _credentials_to_dict(creds)
    return tokens


def credentials_from_tokens(tokens: dict[str, Any]) -> Credentials:
    return Credentials(
        token=tokens.get("token"),
        refresh_token=tokens.get("refresh_token"),
        token_uri="https://oauth2.googleapis.com/token",
        client_id=tokens.get("client_id"),
        client_secret=tokens.get("client_secret"),
        scopes=SCOPES,
    )


def _credentials_to_dict(creds: Credentials) -> dict[str, Any]:
    return {
        "token": creds.token,
        "refresh_token": creds.refresh_token,
        "client_id": creds.client_id,
        "client_secret": creds.client_secret,
        "expiry": creds.expiry.isoformat() if creds.expiry else None,
    }

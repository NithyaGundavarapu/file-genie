"""Microsoft OAuth 2.0 flow for OneDrive — no Streamlit imports, session_state via caller."""
from __future__ import annotations

from typing import Any

import msal

AUTHORITY = "https://login.microsoftonline.com/common"
SCOPES = ["Files.ReadWrite"]


def _app(client_id: str, client_secret: str) -> msal.ConfidentialClientApplication:
    return msal.ConfidentialClientApplication(
        client_id, authority=AUTHORITY, client_credential=client_secret
    )


def build_authorization_url(
    client_id: str, client_secret: str, redirect_uri: str, state: str
) -> str:
    app = _app(client_id, client_secret)
    return app.get_authorization_request_url(SCOPES, redirect_uri=redirect_uri, state=state)


def exchange_code(
    client_id: str, client_secret: str, redirect_uri: str, code: str
) -> dict[str, Any]:
    app = _app(client_id, client_secret)
    result = app.acquire_token_by_authorization_code(
        code, scopes=SCOPES, redirect_uri=redirect_uri
    )
    if "access_token" not in result:
        raise RuntimeError(result.get("error_description", "Microsoft sign-in failed."))
    return {
        "access_token": result["access_token"],
        "refresh_token": result.get("refresh_token"),
    }


def refresh_if_needed(tokens: dict[str, Any], client_id: str, client_secret: str) -> dict[str, Any]:
    if not tokens.get("refresh_token"):
        return tokens
    app = _app(client_id, client_secret)
    result = app.acquire_token_by_refresh_token(tokens["refresh_token"], scopes=SCOPES)
    if "access_token" not in result:
        return tokens
    return {
        "access_token": result["access_token"],
        "refresh_token": result.get("refresh_token", tokens.get("refresh_token")),
    }

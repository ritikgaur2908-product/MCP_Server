"""
Google OAuth 2.0 Authentication Module

Handles credential loading, token refresh, and browser-based OAuth flow
for Google Docs and Gmail API access.

Supports two modes:
  - LOCAL:  File-based (credentials.json / token.json) with browser OAuth flow
  - CLOUD:  Environment variable-based (GOOGLE_TOKEN_JSON) for headless servers
"""

import os
import json
import base64
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

# Required OAuth scopes for Google Docs and Gmail
SCOPES = [
    "https://www.googleapis.com/auth/documents",
    "https://www.googleapis.com/auth/gmail.compose",
]

# Paths relative to this file's directory
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CREDENTIALS_PATH = os.path.join(BASE_DIR, "credentials.json")
TOKEN_PATH = os.path.join(BASE_DIR, "token.json")


def _get_credentials_from_env() -> Credentials:
    """
    Load credentials from the GOOGLE_TOKEN_JSON environment variable.

    Used in cloud deployments (Railway, etc.) where there is no browser
    and no local filesystem for token storage.

    The env var should contain the base64-encoded contents of token.json.

    Returns:
        google.oauth2.credentials.Credentials: Authenticated credentials object.

    Raises:
        RuntimeError: If the env var is missing or contains invalid data.
    """
    token_b64 = os.environ.get("GOOGLE_TOKEN_JSON")
    if not token_b64:
        raise RuntimeError(
            "GOOGLE_TOKEN_JSON environment variable is not set.\n"
            "Base64-encode your token.json and set it as an env var."
        )

    try:
        token_data = json.loads(base64.b64decode(token_b64))
    except Exception as e:
        raise RuntimeError(f"Failed to decode GOOGLE_TOKEN_JSON: {e}")

    creds = Credentials.from_authorized_user_info(token_data, SCOPES)

    # Auto-refresh if expired
    if creds and creds.expired and creds.refresh_token:
        print("[Auth] Refreshing expired token (cloud mode)...")
        creds.refresh(Request())

    return creds


def _get_credentials_from_file() -> Credentials:
    """
    Load or generate credentials using local files.

    Used in local development where a browser is available for the
    OAuth consent flow.

    Flow:
      1. If token.json exists and is valid -> use it directly.
      2. If token.json exists but is expired -> refresh it automatically.
      3. If no token.json -> launch browser OAuth consent flow, then save the new token.

    Returns:
        google.oauth2.credentials.Credentials: Authenticated credentials object.

    Raises:
        FileNotFoundError: If credentials.json is missing.
    """
    creds = None

    # Step 1: Try loading existing token
    if os.path.exists(TOKEN_PATH):
        creds = Credentials.from_authorized_user_file(TOKEN_PATH, SCOPES)

    # Step 2: Refresh or re-authenticate if needed
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            print("[Auth] Refreshing expired token...")
            creds.refresh(Request())
        else:
            if not os.path.exists(CREDENTIALS_PATH):
                raise FileNotFoundError(
                    f"credentials.json not found at {CREDENTIALS_PATH}.\n"
                    "   Download it from Google Cloud Console > APIs & Services > Credentials."
                )
            print("[Auth] Launching browser for OAuth consent...")
            flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_PATH, SCOPES)
            creds = flow.run_local_server(port=0)

        # Step 3: Persist the token for future runs
        with open(TOKEN_PATH, "w") as token_file:
            token_file.write(creds.to_json())
        print(f"[Auth] Token saved to {TOKEN_PATH}")

    return creds


def get_credentials() -> Credentials:
    """
    Get Google OAuth credentials, auto-detecting the environment.

    - If GOOGLE_TOKEN_JSON env var is set -> cloud mode (env-based)
    - Otherwise -> local mode (file-based with browser OAuth)

    Returns:
        google.oauth2.credentials.Credentials: Authenticated credentials object.
    """
    if os.environ.get("GOOGLE_TOKEN_JSON"):
        print("[Auth] Using cloud mode (environment variable)")
        return _get_credentials_from_env()
    else:
        print("[Auth] Using local mode (file-based)")
        return _get_credentials_from_file()

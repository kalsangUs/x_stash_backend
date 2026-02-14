"""
Twitter/X OAuth 2.0 Authorization Code with PKCE.
Required for endpoints that need user context (e.g. bookmarks).
"""
import base64
import hashlib
import os
import secrets
from urllib.parse import urlencode

import httpx

# Official X API OAuth 2.0 endpoints
TWITTER_AUTHORIZE_URL = "https://twitter.com/i/oauth2/authorize"
TWITTER_TOKEN_URL = "https://api.twitter.com/2/oauth2/token"

# Scopes needed for reading the authenticated user's bookmarks
BOOKMARK_SCOPES = ["tweet.read", "users.read", "bookmark.read"]


def generate_pkce_pair() -> tuple[str, str]:
    """Generate code_verifier and code_challenge for PKCE (S256)."""
    code_verifier = base64.urlsafe_b64encode(secrets.token_bytes(32)).decode("utf-8").rstrip("=")
    digest = hashlib.sha256(code_verifier.encode("utf-8")).digest()
    code_challenge = base64.urlsafe_b64encode(digest).decode("utf-8").rstrip("=")
    return code_verifier, code_challenge


def get_authorization_url(redirect_uri: str, state: str | None = None) -> tuple[str, str, str]:
    """
    Build the Twitter OAuth 2.0 authorization URL and return (url, code_verifier, state).
    Caller must store code_verifier keyed by state and use it in the callback.
    """
    client_id = os.getenv("TWITTER_CLIENT_ID")
    if not client_id:
        raise ValueError("TWITTER_CLIENT_ID is not set")

    code_verifier, code_challenge = generate_pkce_pair()
    state = state or secrets.token_urlsafe(24)
    params = {
        "response_type": "code",
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "scope": " ".join(BOOKMARK_SCOPES),
        "code_challenge": code_challenge,
        "code_challenge_method": "S256",
        "state": state,
    }
    url = f"{TWITTER_AUTHORIZE_URL}?{urlencode(params)}"
    return url, code_verifier, state


def exchange_code_for_tokens(
    code: str,
    redirect_uri: str,
    code_verifier: str,
) -> dict:
    """
    Exchange authorization code for access_token and refresh_token.
    Returns the token response JSON (access_token, refresh_token, expires_in, etc.).
    """
    client_id = os.getenv("TWITTER_CLIENT_ID")
    client_secret = os.getenv("TWITTER_CLIENT_SECRET")
    if not client_id or not client_secret:
        raise ValueError("TWITTER_CLIENT_ID and TWITTER_CLIENT_SECRET must be set")

    auth = base64.b64encode(f"{client_id}:{client_secret}".encode()).decode()
    data = {
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": redirect_uri,
        "code_verifier": code_verifier,
    }
    headers = {
        "Content-Type": "application/x-www-form-urlencoded",
        "Authorization": f"Basic {auth}",
    }
    with httpx.Client() as client:
        resp = client.post(TWITTER_TOKEN_URL, data=data, headers=headers)
        resp.raise_for_status()
        return resp.json()


def refresh_access_token(refresh_token: str) -> dict:
    """
    Get a new access_token using a refresh_token.
    Returns the same shape as exchange_code_for_tokens (new access_token, refresh_token, expires_in).
    """
    client_id = os.getenv("TWITTER_CLIENT_ID")
    client_secret = os.getenv("TWITTER_CLIENT_SECRET")
    if not client_id or not client_secret:
        raise ValueError("TWITTER_CLIENT_ID and TWITTER_CLIENT_SECRET must be set")

    auth = base64.b64encode(f"{client_id}:{client_secret}".encode()).decode()
    data = {
        "grant_type": "refresh_token",
        "refresh_token": refresh_token,
    }
    headers = {
        "Content-Type": "application/x-www-form-urlencoded",
        "Authorization": f"Basic {auth}",
    }
    with httpx.Client() as client:
        resp = client.post(TWITTER_TOKEN_URL, data=data, headers=headers)
        resp.raise_for_status()
        return resp.json()

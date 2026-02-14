"""
FastAPI app: Twitter/X OAuth 2.0 login and fetch all bookmarked tweets.
"""
import secrets
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import RedirectResponse

from twitter_auth import (
    exchange_code_for_tokens,
    get_authorization_url,
)
from twitter_bookmarks import fetch_all_bookmarks

load_dotenv()

# Supabase client for persisting bookmarks (optional: set SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY or SUPBASE_PUBLISHABLE_KEY)
try:
    from create_client import supabase
except Exception:
    supabase = None

app = FastAPI(
    title="X Bookmarks API",
    description="Sign in with Twitter and fetch all your bookmarked tweets.",
)

# In-memory store for OAuth state -> code_verifier (single-user demo).
# For production, use Redis or a DB and key by session/user.
_pkce_store: dict[str, str] = {}

# In-memory store for the current user's tokens (single-user demo).
# For production, store per user_id in a secure backend.
_current_tokens: dict[str, Any] = {}


def _get_redirect_uri() -> str:
    import os
    base = os.getenv("TWITTER_REDIRECT_URI", "http://localhost:8000/auth/callback")
    return base.rstrip("/")


@app.get("/")
def root():
    """Links to auth and bookmarks."""
    return {
        "message": "X Bookmarks API",
        "auth": "GET /auth/login to sign in with Twitter",
        "bookmarks": "GET /bookmarks to fetch all bookmarked tweets (requires auth first)",
    }


@app.get("/auth/login")
def auth_login():
    """
    Start Twitter OAuth 2.0 (PKCE). Redirects the user to Twitter to authorize.
    After approval, Twitter redirects to /auth/callback.
    """
    redirect_uri = _get_redirect_uri()
    try:
        url, code_verifier, state = get_authorization_url(redirect_uri)
    except ValueError as e:
        raise HTTPException(status_code=500, detail=str(e))
    _pkce_store[state] = code_verifier
    return RedirectResponse(url=url)


@app.get("/auth/callback")
def auth_callback(
    code: str = Query(..., description="Authorization code from Twitter"),
    state: str = Query(..., description="State passed to Twitter"),
):
    """
    OAuth callback. Exchanges the code for access and refresh tokens,
    stores them, and redirects to a simple success message.
    """
    code_verifier = _pkce_store.pop(state, None)
    if not code_verifier:
        raise HTTPException(status_code=400, detail="Invalid or expired state")
    redirect_uri = _get_redirect_uri()
    try:
        tokens = exchange_code_for_tokens(code, redirect_uri, code_verifier)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Token exchange failed: {e}")
    _current_tokens["access_token"] = tokens["access_token"]
    _current_tokens["refresh_token"] = tokens.get("refresh_token")
    _current_tokens["expires_in"] = tokens.get("expires_in")
    return {
        "message": "Successfully signed in with Twitter.",
        "next": "GET /bookmarks to fetch all your bookmarked tweets.",
    }


@app.get("/bookmarks")
def get_bookmarks():
    """
    Fetch all bookmarked tweets for the authenticated user.
    Requires having completed /auth/login and /auth/callback first.
    """
    access = _current_tokens.get("access_token")
    refresh = _current_tokens.get("refresh_token")
    if not access:
        raise HTTPException(
            status_code=401,
            detail="Not authenticated. Call GET /auth/login and complete the Twitter sign-in first.",
        )
    try:
        tweets, user_id, new_access, new_refresh = fetch_all_bookmarks(access, refresh_token=refresh)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Twitter API error: {e}")
    _current_tokens["access_token"] = new_access
    if new_refresh is not None:
        _current_tokens["refresh_token"] = new_refresh

    # Persist bookmarks to Supabase when authenticated
    if supabase is not None:
        rows = [{"user_id": user_id, "tweet_id": t["id"]} for t in tweets if t.get("id")]
        if rows:
            try:
                supabase.table("bookmarked_tweets").upsert(
                    rows,
                    on_conflict="user_id,tweet_id",
                    ignore_duplicates=True,
                ).execute()
            except Exception as e:
                # Log but don't fail the request; bookmarks still returned from API
                pass

    return {
        "count": len(tweets),
        "bookmarks": tweets,
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

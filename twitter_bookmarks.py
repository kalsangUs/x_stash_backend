"""
Fetch all bookmarked tweets for the authenticated user via X API v2.
Uses OAuth 2.0 user access token; supports pagination and token refresh.
"""
from typing import Any

import httpx

from twitter_auth import refresh_access_token

TWITTER_API_BASE = "https://api.twitter.com/2"
MAX_RESULTS_PER_PAGE = 100  # API allows 1–100


def _ensure_valid_token(access_token: str, refresh_token: str | None) -> tuple[str, str | None]:
    """
    If request fails with 401, refresh and return new access_token and refresh_token.
    Caller should retry the request with the new access_token and persist refresh_token.
    """
    new = refresh_access_token(refresh_token)
    return new["access_token"], new.get("refresh_token") or refresh_token


def get_me(access_token: str) -> dict[str, Any]:
    """Get the authenticated user's ID and basic info (GET /2/users/me)."""
    url = f"{TWITTER_API_BASE}/users/me"
    with httpx.Client() as client:
        resp = client.get(
            url,
            headers={"Authorization": f"Bearer {access_token}"},
        )
        resp.raise_for_status()
        return resp.json()


def get_bookmarks_page(
    access_token: str,
    user_id: str,
    *,
    pagination_token: str | None = None,
    max_results: int = MAX_RESULTS_PER_PAGE,
) -> dict[str, Any]:
    """
    Fetch one page of bookmarks for the given user (must be the authenticated user).
    Returns API response with data, meta (next_token), includes, etc.
    """
    url = f"{TWITTER_API_BASE}/users/{user_id}/bookmarks"
    params: dict[str, str | int] = {"max_results": max_results}
    if pagination_token:
        params["pagination_token"] = pagination_token
    with httpx.Client() as client:
        resp = client.get(
            url,
            params=params,
            headers={"Authorization": f"Bearer {access_token}"},
        )
        resp.raise_for_status()
        return resp.json()


def fetch_all_bookmarks(
    access_token: str,
    refresh_token: str | None = None,
) -> tuple[list[dict[str, Any]], str, str, str | None]:
    """
    Fetch all bookmarked tweets for the authenticated user.
    Uses /2/users/me to get user id, then paginates /2/users/:id/bookmarks.
    If access_token is expired and refresh_token is provided, refreshes and retries.
    Returns (tweets, user_id, access_token, refresh_token) so the caller can persist tokens and user.
    """
    token = access_token
    refresh = refresh_token

    # Resolve user id (refresh if 401 and we have refresh_token)
    try:
        me = get_me(token)
    except httpx.HTTPStatusError as e:
        if e.response.status_code == 401 and refresh:
            token, refresh = _ensure_valid_token(token, refresh)
            me = get_me(token)
        else:
            raise
    user_id = me["data"]["id"]

    all_tweets: list[dict[str, Any]] = []
    next_token: str | None = None

    while True:
        try:
            page = get_bookmarks_page(token, user_id, pagination_token=next_token)
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 401 and refresh:
                token, refresh = _ensure_valid_token(token, refresh)
                continue
            raise

        data = page.get("data") or []
        all_tweets.extend(data)

        meta = page.get("meta") or {}
        next_token = meta.get("next_token")
        if not next_token:
            break

    return all_tweets, user_id, token, refresh

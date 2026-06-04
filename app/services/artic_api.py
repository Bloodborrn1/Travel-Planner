from typing import Optional

import httpx

ARTIC_BASE_URL = "https://api.artic.edu/api/v1/artworks"

# Simple in-memory cache: external_id -> artwork title (None means confirmed not found)
_cache: dict[int, Optional[str]] = {}


class ArticUnavailableError(Exception):
    """Raised when the Art Institute API cannot be reached or returns an unexpected error.

    This is distinct from a confirmed 404 (artwork does not exist), so callers can
    return 502/503 instead of a misleading "not found" response.
    """


async def fetch_artwork_title(external_id: int) -> Optional[str]:
    """Return the artwork title from the Art Institute of Chicago API.

    Returns ``None`` only when the API confirms the artwork does not exist (HTTP 404).
    Raises :class:`ArticUnavailableError` on network failures or unexpected responses.
    Successful lookups (and confirmed 404s) are cached in memory.
    """
    if external_id in _cache:
        return _cache[external_id]

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(
                f"{ARTIC_BASE_URL}/{external_id}",
                params={"fields": "id,title"},
            )
    except httpx.RequestError as exc:
        raise ArticUnavailableError(
            "Could not reach the Art Institute of Chicago API"
        ) from exc

    if response.status_code == 404:
        _cache[external_id] = None
        return None

    if response.status_code != 200:
        raise ArticUnavailableError(
            f"Art Institute of Chicago API returned HTTP {response.status_code}"
        )

    data = response.json().get("data", {})
    title = data.get("title") or f"Artwork #{external_id}"
    _cache[external_id] = title
    return title

from typing import Optional

import httpx

ARTIC_BASE_URL = "https://api.artic.edu/api/v1/artworks"

# Simple in-memory cache: external_id -> artwork title (None means not found)
_cache: dict[int, Optional[str]] = {}


async def fetch_artwork_title(external_id: int) -> Optional[str]:
    """Return artwork title from the Art Institute of Chicago API, or None if not found.

    Results are cached in memory to avoid redundant requests.
    """
    if external_id in _cache:
        return _cache[external_id]

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(
                f"{ARTIC_BASE_URL}/{external_id}",
                params={"fields": "id,title"},
            )
    except httpx.RequestError:
        # Network failure — don't cache, let caller decide
        return None

    if response.status_code == 404:
        _cache[external_id] = None
        return None

    if response.status_code != 200:
        return None

    data = response.json().get("data", {})
    title = data.get("title") or f"Artwork #{external_id}"
    _cache[external_id] = title
    return title

"""
HTTP client for UPCitemdb.

Separating this logic makes it easier to test and to swap APIs later if needed.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional

import requests

from .config import HTTP_USER_AGENT, UPCITEMDB_BASE_URL, UPCITEMDB_KEY_TYPE, UPCITEMDB_USER_KEY


@dataclass(frozen=True)
class UpcItem:
    """
    A minimal representation of an item returned by UPCitemdb.

    The API returns many more fields. We only model the parts we actually use.
    """
    title: str
    brand: str
    images: list[str]
    raw: Dict[str, Any]


class UpcItemDbClient:
    """
    Thin wrapper over the UPCitemdb REST API.

    Notes on the endpoint:
    - Trial endpoint is commonly used as:
      https://api.upcitemdb.com/prod/trial/lookup?upc=<UPC>
    - Paid plans may require additional headers like user_key/key_type.

    This client supports both by making headers optional and letting the base URL
    be configured via environment variables.
    """

    def __init__(self, session: Optional[requests.Session] = None, timeout_seconds: int = 30) -> None:
        # Use a session to reuse TCP connections, which is faster and more polite.
        self._session = session or requests.Session()
        self._timeout_seconds = timeout_seconds

    def lookup(self, upc: str) -> Optional[UpcItem]:
        """
        Look up product metadata by UPC.

        Args:
            upc: UPC/GTIN string (digits preferred).

        Returns:
            UpcItem if found, otherwise None.
        """
        # Build the request URL safely. UPCitemdb expects a query parameter `upc`.
        url = f"{UPCITEMDB_BASE_URL}?upc={upc}"

        headers: Dict[str, str] = {
            "User-Agent": HTTP_USER_AGENT,
            "Accept": "application/json",
        }

        # Attach optional paid-plan headers if they were configured.
        if UPCITEMDB_USER_KEY:
            headers["user_key"] = UPCITEMDB_USER_KEY
        if UPCITEMDB_KEY_TYPE:
            headers["key_type"] = UPCITEMDB_KEY_TYPE

        resp = self._session.get(url, headers=headers, timeout=self._timeout_seconds)

        # Raise for network-level HTTP errors (4xx/5xx). We'll let the caller decide
        # whether to retry or fail fast.
        resp.raise_for_status()

        payload: Dict[str, Any] = resp.json()

        # UPCitemdb returns a top-level "code". "OK" means at least one item matched.
        if payload.get("code") != "OK":
            return None

        items = payload.get("items") or []
        if not items:
            return None

        first = items[0]

        # Some fields may be missing; keep defaults safe.
        title = str(first.get("title") or "")
        brand = str(first.get("brand") or "")
        images = [str(u) for u in (first.get("images") or []) if u]

        return UpcItem(title=title, brand=brand, images=images, raw=first)

"""Fetch and extract ricardo.ch listings.

NOTE ON ROBUSTNESS
------------------
ricardo.ch is a client-rendered app protected by anti-bot measures, and its
exact HTML/JSON shape changes over time. Rather than hard-coding fragile CSS
selectors, the extractor:

  1. pulls the page (live URL or a locally saved file),
  2. finds the embedded application-state JSON (e.g. ``__NEXT_DATA__``),
  3. walks it generically for objects that look like a listing
     (a title + a price + an id/url).

If the live fetch is blocked (HTTP 403) you can always save the search page
in your browser (Ctrl+S) and run the tracker with ``--from-file``.
"""

from __future__ import annotations

import json
import re
import urllib.parse
import urllib.request
from typing import Iterable, Optional

from .models import Listing

_USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)

_BASE = "https://www.ricardo.ch"

# Keys we look for when walking the embedded JSON.
_TITLE_KEYS = ("title", "name", "articleName")
_PRICE_KEYS = ("buyNowPrice", "startPrice", "currentBidPrice", "price", "amount")
_ID_KEYS = ("id", "articleId", "articleNr", "slug")
_URL_KEYS = ("url", "link", "href", "slug")

_NEXT_DATA_RE = re.compile(
    r'<script[^>]+id="__NEXT_DATA__"[^>]*>(.*?)</script>', re.DOTALL
)
_JSON_BLOB_RE = re.compile(r'<script[^>]*type="application/json"[^>]*>(.*?)</script>', re.DOTALL)


def search_url(term: str, page: int = 1) -> str:
    """Build a ricardo.ch search URL for a term (newest first)."""
    slug = urllib.parse.quote(term)
    return f"{_BASE}/de/s/{slug}?sort=newest&page={page}"


def fetch_html(url: str, timeout: int = 20) -> str:
    req = urllib.request.Request(url, headers={
        "User-Agent": _USER_AGENT,
        "Accept-Language": "de-CH,de;q=0.9,en;q=0.8",
        "Accept": "text/html,application/xhtml+xml",
    })
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        charset = resp.headers.get_content_charset() or "utf-8"
        return resp.read().decode(charset, errors="replace")


# --- generic JSON walking -----------------------------------------------------

def _first_key(d: dict, keys: Iterable[str]):
    for k in keys:
        if k in d and d[k] not in (None, "", {}, []):
            return d[k]
    return None


def _coerce_price(val) -> Optional[float]:
    if isinstance(val, (int, float)):
        # ricardo amounts are sometimes in cents
        return float(val) / 100 if val > 10000 else float(val)
    if isinstance(val, dict):
        return _coerce_price(_first_key(val, ("amount", "value", "chf")))
    if isinstance(val, str):
        m = re.search(r"(\d+(?:[.,]\d+)?)", val.replace("'", ""))
        if m:
            return float(m.group(1).replace(",", "."))
    return None


def _looks_like_listing(d: dict) -> bool:
    return (
        _first_key(d, _TITLE_KEYS) is not None
        and _first_key(d, _PRICE_KEYS) is not None
        and _first_key(d, _ID_KEYS) is not None
    )


def _walk(obj, found: dict) -> None:
    if isinstance(obj, dict):
        if _looks_like_listing(obj):
            lid = str(_first_key(obj, _ID_KEYS))
            if lid not in found:
                found[lid] = _build_listing(lid, obj)
        for v in obj.values():
            _walk(v, found)
    elif isinstance(obj, list):
        for v in obj:
            _walk(v, found)


def _build_listing(lid: str, d: dict) -> Listing:
    title = str(_first_key(d, _TITLE_KEYS) or "").strip()
    desc = str(d.get("description") or d.get("subtitle") or "")
    price = _coerce_price(_first_key(d, _PRICE_KEYS))
    raw_url = _first_key(d, _URL_KEYS) or ""
    if isinstance(raw_url, str) and raw_url and not raw_url.startswith("http"):
        url = f"{_BASE}/de/a/{raw_url.lstrip('/')}"
    else:
        url = raw_url or f"{_BASE}/de/a/{lid}"
    return Listing(id=lid, title=title, url=url, price_chf=price, description=desc)


def extract_listings(html: str) -> list[Listing]:
    """Extract listings from a ricardo.ch HTML page (best-effort)."""
    found: dict[str, Listing] = {}

    blobs: list[str] = []
    m = _NEXT_DATA_RE.search(html)
    if m:
        blobs.append(m.group(1))
    blobs.extend(_JSON_BLOB_RE.findall(html))

    for blob in blobs:
        try:
            data = json.loads(blob)
        except (json.JSONDecodeError, ValueError):
            continue
        _walk(data, found)

    return list(found.values())

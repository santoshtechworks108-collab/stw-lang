"""Standard Library - Web & Networking module for STW Lang 2.0."""

from __future__ import annotations

import urllib.parse
import webbrowser

import requests

from stw_lang.errors import STWError

DEFAULT_USER_AGENT = "STW-Lang/2.0 (+https://santoshtechworks.com)"
TIMEOUT = (5, 20)


def srch_web(query: str) -> bool:
    """Open web browser search for query (DuckDuckGo)."""
    encoded = urllib.parse.quote_plus(query)
    url = f"https://duckduckgo.com/?q={encoded}"
    return webbrowser.open(url)


def yt_search(query: str) -> bool:
    """Open YouTube video search in default web browser."""
    encoded = urllib.parse.quote_plus(query)
    url = f"https://www.youtube.com/results?search_query={encoded}"
    return webbrowser.open(url)


def fetch_url(url: str, headers: dict[str, str] | None = None) -> str:
    """Fetch text content from a URL."""
    req_headers = {"User-Agent": DEFAULT_USER_AGENT}
    if headers:
        req_headers.update(headers)
    try:
        response = requests.get(url, headers=req_headers, timeout=TIMEOUT)
        response.raise_for_status()
        return response.text
    except requests.RequestException as exc:
        raise STWError(f"Failed to fetch {url}: {exc}") from exc


def fetch_json(url: str, headers: dict[str, str] | None = None) -> dict:
    """Fetch JSON data from a URL."""
    req_headers = {"User-Agent": DEFAULT_USER_AGENT, "Accept": "application/json"}
    if headers:
        req_headers.update(headers)
    try:
        response = requests.get(url, headers=req_headers, timeout=TIMEOUT)
        response.raise_for_status()
        return response.json()
    except (requests.RequestException, ValueError) as exc:
        raise STWError(f"Failed to fetch JSON from {url}: {exc}") from exc

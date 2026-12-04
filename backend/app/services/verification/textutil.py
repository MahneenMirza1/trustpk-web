"""Small text helpers shared by the verification agents."""

import hashlib
import re
from urllib.parse import urlparse

_STOP = {
    "the", "and", "for", "with", "from", "this", "that", "your", "you", "are", "was",
    "were", "have", "has", "will", "not", "but", "its", "into", "about", "only", "all",
    "official", "pakistan", "pakistani", "government", "govt", "scheme", "schemes",
    "news", "website", "http", "https", "www", "com", "org", "pk",
}


def content_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def keywords(text: str) -> set[str]:
    tokens = re.findall(r"[a-z0-9]{4,}", (text or "").lower())
    return {token for token in tokens if token not in _STOP}


def name_coverage(name: str, query: str) -> float:
    """How much of an official name appears in the user's text."""
    name_tokens = keywords(name)
    if len(name_tokens) < 2:
        return 0.0
    query_tokens = keywords(query)
    return len(name_tokens & query_tokens) / len(name_tokens)


def clip(text: str, limit: int = 280) -> str:
    text = " ".join((text or "").split())
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"


def host_of(url: str) -> str:
    raw = (url or "").strip()
    if not raw:
        return ""
    if "://" not in raw:
        raw = "https://" + raw
    host = urlparse(raw).hostname or ""
    return host.lower().removeprefix("www.")


def normalize_url(url: str) -> str:
    raw = (url or "").strip()
    if not raw:
        return ""
    if "://" not in raw:
        raw = "https://" + raw
    return raw

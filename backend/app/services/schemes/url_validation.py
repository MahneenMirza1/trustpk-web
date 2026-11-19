"""Official-URL validation and page-content safety checks for government schemes."""

from urllib.parse import urlparse

# Government top-level suffixes used by Pakistani federal, provincial and regional governments.
GOVERNMENT_SUFFIXES = (
    ".gov.pk",  # federal + many provincial portals (e.g. punjab.gov.pk, kp.gov.pk)
    ".gop.pk",  # Government of Punjab
    ".gos.pk",  # Government of Sindh
    ".gob.pk",  # Government of Balochistan
    ".gkp.pk",  # Government of Khyber Pakhtunkhwa
)

# Statutory bodies created by government acts that use non-.gov domains.
# Only add a domain here after confirming the body's founding act / official listing.
STATUTORY_DOMAINS = {
    "peef.org.pk",  # Punjab Educational Endowment Fund (Govt. of Punjab)
    "beef.org.pk",  # Balochistan Education Endowment Fund (Govt. of Balochistan)
}

# Aggregators/blogs that frequently copy scheme information. Never accepted as a source.
BLOCKED_DOMAINS = {
    "facebook.com", "youtube.com", "tiktok.com", "wikipedia.org", "blogspot.com",
    "pkportals.pk", "apkischeme.com", "bisp8171.com", "pakbenefits.com",
    "schemesalert.pk", "cmpunjabschemes.pk", "pkschemes.pk",
}

# Phrases that indicate an official page has been defaced or hijacked (e.g. SEO gambling spam).
SUSPICIOUS_PHRASES = (
    "togel", "slot gacor", "judi online", "casino online", "situs slot", "bandar",
    "daftar sekarang", "deposit minimal", "maxwin", "betting tips",
)


def hostname(url: str | None) -> str:
    if not url:
        return ""
    try:
        return (urlparse(url).hostname or "").lower()
    except ValueError:
        return ""


def _matches(host: str, domain: str) -> bool:
    return host == domain or host.endswith("." + domain)


def classify_url(url: str | None) -> tuple[bool, str]:
    """Return (is_official, reason). HTTPS and a government/statutory domain are required."""
    if not url:
        return False, "No URL provided."
    try:
        parsed = urlparse(url)
    except ValueError:
        return False, "Malformed URL."
    if parsed.scheme != "https":
        return False, "Official links must use HTTPS."
    host = (parsed.hostname or "").lower()
    if not host:
        return False, "URL has no hostname."
    if any(_matches(host, d) for d in BLOCKED_DOMAINS):
        return False, f"{host} is a third-party/aggregator site, not an official source."
    if host.endswith(GOVERNMENT_SUFFIXES):
        return True, "Government domain."
    if any(_matches(host, d) for d in STATUTORY_DOMAINS):
        return True, "Recognised statutory body domain."
    return False, f"{host} is not on the official government domain allowlist."


def is_official_url(url: str | None) -> bool:
    return classify_url(url)[0]


def find_suspicious_content(text: str) -> list[str]:
    """Return suspicious phrases found in page text (case-insensitive)."""
    lowered = text.lower()
    return [p for p in SUSPICIOUS_PHRASES if p in lowered]

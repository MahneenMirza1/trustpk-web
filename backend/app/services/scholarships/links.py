"""Official-link validation for scholarships.

A link is official when it is HTTPS and either:
  * on a government / academic domain suffix, or
  * on a known scholarship-provider domain, or
  * vouched for by an official source page that links to it (e.g. the EU Erasmus Mundus catalogue
    linking to a consortium website). The vouching page itself must be official.
"""

from urllib.parse import urlparse

from app.services.schemes.url_validation import BLOCKED_DOMAINS, find_suspicious_content  # noqa: F401 (re-export)

OFFICIAL_SUFFIXES = (
    ".gov.pk", ".gop.pk", ".gos.pk", ".gob.pk", ".gkp.pk", ".edu.pk",
    ".gov", ".gov.uk", ".gov.au", ".gov.tr", ".gov.cn", ".go.jp", ".go.kr", ".gouv.fr", ".admin.ch",
    ".edu", ".ac.uk", ".ac.jp", ".ac.kr", ".edu.au", ".edu.cn", ".edu.tr",
    ".europa.eu", ".int",
)

# Scholarship providers with their own non-government domains (official programme owners).
PROVIDER_DOMAINS = {
    "usefp.org",                 # US-Pakistan Educational Foundation (Fulbright Pakistan)
    "chevening.org",             # UK FCDO Chevening
    "daad.de",                   # German Academic Exchange Service
    "humboldt-foundation.de",    # Alexander von Humboldt Foundation
    "campuschina.org",           # China Scholarship Council
    "csc.edu.cn",
    "stipendiumhungaricum.hu",   # Tempus Public Foundation (Hungary)
    "gatescambridge.org",
    "the.akdn", "akdn.org",      # Aga Khan Development Network
    "adb.org",                   # Asian Development Bank
    "worldbank.org", "thedocs.worldbank.org",
    "jds-scholarship.org",       # JICA JDS
    "isdb.org",                  # Islamic Development Bank
    "schwarzmanscholars.org",
    "campusfrance.org",          # Campus France (Eiffel)
    "turkiyeburslari.gov.tr",
    "studyinkorea.go.kr",
    "studyinjapan.go.jp",
}

LINK_STATUS_OK = "official"


def _host(url: str) -> str:
    try:
        return (urlparse(url).hostname or "").lower()
    except ValueError:
        return ""


def _matches(host: str, domain: str) -> bool:
    return host == domain or host.endswith("." + domain)


def classify_link(url: str | None, vouched_by: str | None = None) -> tuple[bool, str]:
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
        return False, f"{host} is a third-party/aggregator site."
    if host.endswith(OFFICIAL_SUFFIXES):
        return True, "Government or academic domain."
    if any(_matches(host, d) for d in PROVIDER_DOMAINS):
        return True, "Official scholarship provider domain."
    if vouched_by:
        ok, _ = classify_link(vouched_by)
        if ok:
            return True, f"Linked from official source {_host(vouched_by)}."
    return False, f"{host} is not a recognised official provider domain."


def is_official_link(url: str | None, vouched_by: str | None = None) -> bool:
    return classify_link(url, vouched_by)[0]

"""Live web search. Verification uses these results and does not read the stored source list."""

import logging
from urllib.parse import parse_qs, unquote, urlparse

import httpx
from bs4 import BeautifulSoup

from app.services.verification.domains import registered_domain
from app.services.verification.textutil import clip, keywords, name_coverage

logger = logging.getLogger(__name__)

_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
)
_OFFICIAL_SUFFIXES = (".gov.pk", ".gop.pk", ".gob.pk", ".mil.pk")
HEC_RECOGNISED_LIST = "https://www.hec.gov.pk/english/universities/pages/recognised.aspx"
_SKIP_HOSTS = ("hec.gov.pk", "google.", "gstatic.", "googleapis.", "cloudflare.", "facebook.", "youtube.", "schema.org", "w3.org")
_hec_cards: list[dict] | None = None
_ENDPOINTS = (
    "https://html.duckduckgo.com/html/",
    "https://lite.duckduckgo.com/lite/",
)


def is_official_domain(domain: str) -> bool:
    """Pakistan government domains only. University sites count after HEC names them."""
    domain = (domain or "").lower().strip(".")
    return any(domain == suffix.lstrip(".") or domain.endswith(suffix) for suffix in _OFFICIAL_SUFFIXES)


def _unwrap(href: str) -> str:
    if not href:
        return ""
    if href.startswith("//"):
        href = "https:" + href
    if "uddg=" in href:
        parsed = urlparse(href)
        target = parse_qs(parsed.query).get("uddg", [""])[0]
        return unquote(target)
    if href.startswith("http") and "duckduckgo.com" not in href:
        return href
    return ""


def _parse(html: str, query: str, limit: int) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    query_tokens = keywords(query)
    results: list[dict] = []
    seen: set[str] = set()
    for anchor in soup.find_all("a"):
        url = _unwrap(anchor.get("href") or "")
        title = " ".join(anchor.get_text(" ").split())
        if not url or len(title) < 3 or url in seen:
            continue
        if "duckduckgo.com" in url:
            continue
        seen.add(url)
        snippet = title
        parent = anchor.find_parent("tr") or anchor.find_parent("div")
        if parent is not None:
            extra = " ".join(parent.get_text(" ").split())
            if extra and len(extra) > len(title) + 10:
                snippet = extra
        domain = registered_domain(urlparse(url).hostname or "")
        official = is_official_domain(domain)
        overlap = 0.0
        if query_tokens:
            overlap = len(query_tokens & keywords(f"{title} {snippet}")) / len(query_tokens)
        score = min(1.0, (0.58 if official else 0.22) + 0.4 * overlap)
        results.append({
            "title": clip(title, 140),
            "url": url,
            "snippet": clip(snippet, 320),
            "score": round(score, 4),
            "origin": "web_search",
            "source_name": domain,
            "official": official,
        })
        if len(results) >= limit:
            break
    return results


def search_web(query: str, limit: int = 6) -> tuple[list[dict], str]:
    """Return (results, status). Status is duckduckgo, no_results, or unavailable."""
    query = " ".join((query or "").split())[:180]
    if len(query) < 3:
        return [], "no_results"
    headers = {"User-Agent": _UA, "Accept": "text/html"}
    last_error = ""
    try:
        with httpx.Client(timeout=12.0, follow_redirects=True, headers=headers) as client:
            for endpoint in _ENDPOINTS:
                try:
                    response = client.post(endpoint, data={"q": query})
                    response.raise_for_status()
                except Exception as exc:
                    last_error = str(exc)
                    continue
                found = _parse(response.text, query, limit)
                if found:
                    return found, "duckduckgo"
    except Exception as exc:
        last_error = str(exc)
    if last_error:
        logger.info("Live search unavailable: %s", last_error)
        return [], "unavailable"
    return [], "no_results"


def _item(title: str, url: str, snippet: str, score: float, source_name: str, **extra) -> dict:
    record = {
        "title": clip(title, 140) or url,
        "url": url,
        "snippet": clip(snippet, 360),
        "score": round(score, 4),
        "origin": "web_search",
        "source_name": source_name,
        "official": True,
    }
    record.update(extra)
    return record


def _overlap(query: str, text: str) -> float:
    tokens = keywords(query)
    if not tokens:
        return 0.0
    return len(tokens & keywords(text)) / len(tokens)


def _read_page(client: httpx.Client, url: str) -> dict | None:
    if not url.startswith("http"):
        return None
    try:
        response = client.get(url)
        response.raise_for_status()
    except Exception as exc:
        logger.info("Official page unavailable %s: %s", url, exc)
        return None
    content_type = (response.headers.get("content-type") or "").lower()
    if content_type and "html" not in content_type and "text" not in content_type:
        return None
    soup = BeautifulSoup(response.text[:400_000], "html.parser")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    title = " ".join((soup.title.get_text(" ") if soup.title else "").split())
    text = " ".join(soup.get_text(" ").split())
    return {"url": str(response.url), "title": title, "text": text}


def _hec_university_cards(client: httpx.Client) -> list[dict]:
    global _hec_cards
    if _hec_cards is not None:
        return _hec_cards
    cards: list[dict] = []
    try:
        response = client.get(HEC_RECOGNISED_LIST)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
    except Exception as exc:
        logger.info("HEC list unavailable: %s", exc)
        return cards
    for item in soup.select("li.university-content-control"):
        desc = item.select_one("div.desc")
        link = item.select_one("a.read-more-arrow")
        if desc is None or link is None:
            continue
        href = (link.get("href") or "").strip()
        if href.startswith("//"):
            href = "https:" + href
        elif href.startswith("/"):
            href = "https://www.hec.gov.pk" + href
        name = " ".join(desc.get_text(" ").split())
        if name and "hec.gov.pk" in href:
            cards.append({"name": name, "hec_url": href})
    if cards:
        _hec_cards = cards
    return cards


def _match_hec_card(query: str, cards: list[dict]) -> dict | None:
    import re

    query_norm = re.sub(r"[^a-z0-9]+", " ", (query or "").lower()).strip()
    best = None
    best_score = 0.0
    for card in cards:
        name = card["name"]
        name_norm = re.sub(r"[^a-z0-9]+", " ", name.lower()).strip()
        score = name_coverage(name, query)
        if name_norm and name_norm in query_norm:
            score = max(score, 1.0)
        elif len(query_norm) >= 12 and query_norm in name_norm:
            score = max(score, 0.85)
        for acronym in re.findall(r"\(([A-Za-z]{2,10})\)", name):
            if re.search(rf"\b{re.escape(acronym.lower())}\b", query_norm):
                score = max(score, 0.92)
        if score > best_score:
            best_score = score
            best = card
    if best is None or best_score < 0.6:
        return None
    return best


def _website_from_hec_page(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for anchor in soup.find_all("a", href=True):
        href = anchor["href"].strip()
        host = (urlparse(href).hostname or "").lower()
        if not href.startswith("http") or not host:
            continue
        if any(skip in host for skip in _SKIP_HOSTS):
            continue
        return href
    return ""


def _university_evidence(client: httpx.Client, query: str) -> list[dict]:
    cards = _hec_university_cards(client)
    card = _match_hec_card(query, cards) if cards else None
    if card is None and "." in query and " " not in query:
        return _university_by_host(client, query, cards)
    if card is None:
        if not cards:
            return []
        return [_item(
            "HEC Recognised Universities",
            HEC_RECOGNISED_LIST,
            "This university was not found on the HEC recognised universities list, so its own website was not opened.",
            0.25,
            "HEC recognised list",
            not_listed=True,
        )]
    try:
        detail = client.get(card["hec_url"])
        detail.raise_for_status()
        detail_html = detail.text
    except Exception as exc:
        logger.info("HEC university page unavailable %s: %s", card["hec_url"], exc)
        return [_item(card["name"], card["hec_url"], "HEC lists this university, but the HEC page did not open.", 0.7, "HEC recognised list")]
    soup = BeautifulSoup(detail_html, "html.parser")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    detail_text = " ".join(soup.get_text(" ").split())
    evidence = [_item(
        card["name"],
        str(detail.url),
        detail_text or f"HEC recognised list entry for {card['name']}.",
        0.9 if name_coverage(card["name"], query) >= 0.6 else 0.72,
        "HEC recognised list",
    )]
    website = _website_from_hec_page(detail_html)
    if not website:
        return evidence
    page = _read_page(client, website)
    if page is None:
        evidence.append(_item(card["name"], website, "HEC names this official website, but the page did not open.", 0.55, "Official university website"))
        return evidence
    overlap = _overlap(query, f"{page['title']} {page['text']}")
    evidence.append(_item(
        page["title"] or card["name"],
        page["url"],
        page["text"],
        max(0.5, min(0.94, 0.5 + 0.45 * overlap)) if overlap else 0.58,
        "Official university website",
    ))
    return evidence


def _university_by_host(client: httpx.Client, host: str, cards: list[dict]) -> list[dict]:
    from app.services.verification.domains import registered_domain

    found, _status = search_web(f"{host} site:hec.gov.pk", limit=5)
    for item in found:
        if "hec.gov.pk" not in item["url"] or "/universit" not in item["url"].lower():
            continue
        try:
            detail = client.get(item["url"])
            detail.raise_for_status()
        except Exception:
            continue
        website = _website_from_hec_page(detail.text)
        if not website or registered_domain(urlparse(website).hostname or "") != host:
            continue
        soup = BeautifulSoup(detail.text, "html.parser")
        for tag in soup(["script", "style", "noscript"]):
            tag.decompose()
        title = next((card["name"] for card in cards if card["hec_url"].rstrip("/") == str(detail.url).rstrip("/")), host)
        evidence = [_item(title, str(detail.url), " ".join(soup.get_text(" ").split()), 0.9, "HEC recognised list")]
        page = _read_page(client, website)
        if page is None:
            evidence.append(_item(title, website, "HEC names this official website, but the page did not open.", 0.55, "Official university website"))
        else:
            evidence.append(_item(page["title"] or title, page["url"], page["text"], 0.86, "Official university website"))
        return evidence
    if not cards and not found:
        return []
    return [_item(
        "HEC Recognised Universities",
        HEC_RECOGNISED_LIST,
        "This address was not found on an HEC recognised university page, so a university website was not opened.",
        0.25,
        "HEC recognised list",
        not_listed=True,
    )]


def _government_evidence(client: httpx.Client, query: str) -> tuple[list[dict], str]:
    from app.services.verification.domains import registered_domain
    scoped = f"{query} site:gov.pk"
    found, status = search_web(scoped, limit=6)
    official = [item for item in found if item.get("official")]
    if not official and status == "duckduckgo":
        return [], "no_results"
    if not official:
        return [], status
    pages: list[dict] = []
    for item in official[:3]:
        page = _read_page(client, item["url"])
        if page is None:
            continue
        if not is_official_domain(registered_domain(urlparse(page["url"]).hostname or "")):
            continue
        overlap = _overlap(query, f"{page['title']} {page['text']}")
        pages.append(_item(
            page["title"] or item["title"],
            page["url"],
            page["text"],
            max(0.42, min(0.94, 0.48 + 0.46 * overlap)),
            "Official Government of Pakistan website",
        ))
    if pages:
        return pages, "gov.pk"
    return [], "no_results" if status == "duckduckgo" else status


def collect_official_evidence(kind: str, text: str, url: str) -> tuple[list[dict], str]:
    """Read Pakistan government pages. Universities start on the HEC list."""
    from app.services.verification.domains import registered_domain
    from app.services.verification.textutil import host_of

    text = " ".join((text or "").split())
    url = (url or "").strip()
    host = registered_domain(host_of(url)) if url else ""
    query = text or host
    if len(query) < 3:
        return [], "no_results"
    headers = {"User-Agent": _UA, "Accept": "text/html"}
    try:
        with httpx.Client(timeout=16.0, follow_redirects=True, headers=headers) as client:
            university_check = kind == "website" and host and not is_official_domain(host)
            if not university_check and kind == "website" and is_official_domain(host):
                page = _read_page(client, url if url.startswith("http") else f"https://{host}")
                if page is None:
                    return [], "unavailable"
                return [_item(page["title"] or host, page["url"], page["text"], 0.9, "Official Government of Pakistan website")], "gov.pk"
            if university_check or (kind == "website" and "university" in query.lower()):
                evidence = _university_evidence(client, query)
                if evidence:
                    return evidence, "hec"
                return [], "no_results"
            if kind == "scheme":
                query = f"{query} official scheme"
            pages, status = _government_evidence(client, query)
            cards = _hec_university_cards(client)
            if _match_hec_card(query, cards):
                listed = [item for item in _university_evidence(client, query) if not item.get("not_listed")]
                if listed:
                    return (listed + pages)[:5], "hec"
            return pages, status
    except Exception as exc:
        logger.info("Official source check failed: %s", exc)
        return [], "unavailable"

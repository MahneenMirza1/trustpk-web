"""Verdicts come from the live web results, not from stored records.

Unable to Verify is used when the search does not return a page that confirms
or rejects the claim.
"""


def _clamp(value: float) -> float:
    return round(max(0.15, min(0.96, value)), 2)


def decide(
    kind: str,
    text: str,
    url: str,
    domain: dict,
    evidence: list[dict],
    news: dict,
) -> dict:
    web = [item for item in evidence if item.get("origin") == "web_search"]
    official_hits = [item for item in web if item.get("official")]
    best_official = max((item["score"] for item in official_hits), default=0.0)
    scam = float(news.get("scam_score") or 0.0)
    links = _links(official_hits)

    if kind == "website":
        return _website(url, domain, web, official_hits, links, scam)

    if scam >= 0.55:
        if links:
            summary = "The live search found an official page, but this message asks for money, a CNIC photo, or a WhatsApp signup. That is not an official notice."
        else:
            summary = "The live search did not find an official notice for this, and the message asks for money, a CNIC photo, or a WhatsApp signup."
        return _result("fake", _clamp(0.74 + 0.2 * scam), summary, web, links)

    not_listed = _missing_from_hec(official_hits, web)
    if not_listed is not None and best_official < 0.4:
        return not_listed

    if best_official >= 0.62:
        return _result(
            "verified",
            _clamp(0.55 + 0.4 * best_official),
            "An official Government of Pakistan page matches this.",
            web,
            links,
        )

    if best_official >= 0.4:
        return _result(
            "suspicious",
            0.6,
            "A related official Government of Pakistan page was found, but it does not clearly confirm this wording.",
            web,
            links,
        )

    if web:
        return _result(
            "unable_to_verify",
            0.38,
            "No official Government of Pakistan page confirmed this.",
            web,
            links,
        )

    return _result(
        "unable_to_verify",
        0.3,
        "No official Government of Pakistan page confirmed or rejected this.",
        web,
        links,
    )


def _website(url: str, domain: dict, web: list[dict], official_hits: list[dict], links: list[dict], scam: float) -> dict:
    host = (domain.get("registered_domain") or domain.get("host") or "").lower()
    own = [item for item in web if host and host in (item.get("url") or "").lower()]
    own_official = [item for item in own if item.get("official")]
    if scam >= 0.55:
        return _result(
            "fake",
            _clamp(0.74 + 0.2 * scam),
            "This page is being shared with a request for money, a CNIC photo, or a WhatsApp signup. The official pages do not support that.",
            web,
            links,
        )
    not_listed = _missing_from_hec(official_hits, web)
    if not_listed is not None and not own_official:
        return not_listed
    if own_official and any("hec.gov.pk" in (item.get("url") or "") for item in official_hits):
        return _result(
            "verified",
            0.9,
            "HEC's recognised list includes this university, and TrustPK opened the official website named there.",
            official_hits,
            links,
        )
    if own_official:
        return _result(
            "verified",
            0.9,
            f"{host} is an official Government of Pakistan website, and TrustPK read that page.",
            own_official,
            _links(own_official),
        )
    if official_hits:
        return _result(
            "suspicious",
            0.68,
            "HEC or another official Government of Pakistan page was found, but it is not this address.",
            web,
            links,
        )
    if web:
        return _result(
            "unable_to_verify",
            0.36,
            "This address is not an official Government of Pakistan website, and it is not named on the HEC recognised list.",
            web,
            [],
        )
    return _result(
        "unable_to_verify",
        0.3,
        "No official Government of Pakistan page or HEC university page confirmed this address.",
        [],
        [],
    )


def _missing_from_hec(official_hits: list[dict], web: list[dict]) -> dict | None:
    if not any(item.get("not_listed") for item in official_hits):
        return None
    return _result(
        "unable_to_verify",
        0.34,
        "This was not on the HEC recognised universities list, so TrustPK did not open a university website.",
        web,
        [],
    )


def _links(items: list[dict]) -> list[dict]:
    links = []
    seen = set()
    for item in items:
        if item["url"] in seen:
            continue
        seen.add(item["url"])
        links.append({"name": item.get("title") or item.get("source_name") or item["url"], "url": item["url"]})
    return links[:4]


def _result(verdict: str, confidence: float, summary: str, evidence: list[dict], links: list[dict]) -> dict:
    public_evidence = []
    for item in evidence[:5]:
        public_evidence.append({
            "title": item["title"],
            "url": item["url"],
            "snippet": item["snippet"],
            "score": round(float(item["score"]), 2),
            "origin": "web_search",
            "source_name": item.get("source_name") or "",
        })
    return {
        "verdict": verdict,
        "confidence": confidence,
        "summary": summary,
        "evidence": public_evidence,
        "official_links": links[:4],
    }

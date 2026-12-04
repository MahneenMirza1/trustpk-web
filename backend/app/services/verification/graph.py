"""Coordinate a live-web verification. Stored records are not consulted."""

import logging
from typing import TypedDict
from sqlalchemy.orm import Session

from app.services.verification.classify import classify_news
from app.services.verification.domains import registered_domain
from app.services.verification.textutil import host_of, normalize_url
from app.services.verification.verdict import decide
from app.services.verification.websearch import collect_official_evidence

logger = logging.getLogger(__name__)


class VerifyState(TypedDict, total=False):
    kind: str
    text: str
    url: str
    query: str
    domain: dict
    evidence: list
    news: dict
    search_used: str
    result: dict
    coordination: str


def _query_for(kind: str, text: str, url: str) -> str:
    if kind == "website":
        return host_of(url) or text
    if kind == "scheme":
        return f"{text} official scheme Pakistan"
    return f"{text} Pakistan official"


def _domain_report(url: str) -> dict:
    host = host_of(url)
    return {
        "host": host,
        "registered_domain": registered_domain(host) if host else "",
        "trusted": False,
        "trusted_name": "",
        "lookalike_of": "",
        "spoof_of": "",
        "official_name": "",
        "risk": 0.0,
        "signals": [],
    }


def run_verification(db: Session, *, kind: str, text: str, url: str) -> dict:
    del db  # The check does not read stored sources.
    url = normalize_url(url)
    text = text.strip()
    query = " ".join(_query_for(kind, text, url).split())
    state: VerifyState = {
        "kind": kind,
        "text": text,
        "url": url,
        "query": query,
        "domain": _domain_report(url),
        "evidence": [],
        "news": {"label": "unclear", "scam_score": 0.0, "method": "not_used"},
        "search_used": "not_used",
        "coordination": "sequential",
    }

    def search_agent(current: VerifyState) -> dict:
        found, status = collect_official_evidence(
            current["kind"],
            current.get("text") or "",
            current.get("url") or "",
        )
        found.sort(key=lambda item: (0 if item.get("source_name") == "HEC recognised list" else 1, -item["score"]))
        return {"evidence": found[:6], "search_used": status}

    def classify_agent(current: VerifyState) -> dict:
        if current["kind"] == "website" and not current.get("text"):
            return {"news": {"label": "unclear", "scam_score": 0.0, "method": "not_used"}}
        return {"news": classify_news(current.get("text") or "")}

    def verdict_agent(current: VerifyState) -> dict:
        decided = decide(
            current["kind"],
            current.get("text") or "",
            current.get("url") or "",
            current.get("domain") or {},
            current.get("evidence") or [],
            current.get("news") or {},
        )
        status = current.get("search_used") or "not_used"
        if status == "hec":
            steps = ["Opened the HEC recognised universities list first."]
            steps.append("Then opened the official website named on that university's HEC page.")
        elif status == "gov.pk":
            steps = ["Read the page on the official Government of Pakistan website."]
            steps.append("Pages outside official Government of Pakistan websites were left out.")
        elif status == "unavailable":
            steps = ["Tried to open an official Government of Pakistan page, but it did not respond."]
        else:
            steps = ["No matching page was found on an official Government of Pakistan website or the HEC recognised list."]
        if current.get("news", {}).get("method") not in ("", "not_used"):
            steps.append("Checked the wording for payment, CNIC, and urgency scams.")
        decided["steps"] = steps
        decided["methods"] = {
            "coordination": current.get("coordination") or "sequential",
            "retrieval": "not used",
            "storage": "not used",
            "news_classifier": current.get("news", {}).get("method") or "not_used",
            "url_model": "not used",
            "search": status,
        }
        decided["domain"] = current.get("domain") or {}
        return {"result": decided}

    def apply(current: VerifyState, patch: dict) -> VerifyState:
        nxt = dict(current)
        nxt.update(patch)
        return nxt  # type: ignore[return-value]

    try:
        from langgraph.graph import END, StateGraph

        graph = StateGraph(VerifyState)
        graph.add_node("search", search_agent)
        graph.add_node("classify", classify_agent)
        graph.add_node("verdict", verdict_agent)
        graph.set_entry_point("search")
        graph.add_edge("search", "classify")
        graph.add_edge("classify", "verdict")
        graph.add_edge("verdict", END)
        final = graph.compile().invoke(state)
        if isinstance(final.get("result"), dict):
            final["result"].setdefault("methods", {})["coordination"] = "langgraph"
            return final["result"]
    except Exception as exc:
        logger.info("LangGraph path skipped: %s", exc)

    state = apply(state, search_agent(state))
    state = apply(state, classify_agent(state))
    state = apply(state, verdict_agent(state))
    return state["result"]

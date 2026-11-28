"""Weekly scholarship data collector.

1. Checks every active scholarship's official page (robots.txt honoured, 1 request/sec/host):
   unreachable pages, off-domain redirects, hijacked content, content changes, and date wording that
   differs from the stored deadline -> admin review items (facts are never rewritten automatically).
2. Applies date rules: closes windows whose verified deadline passed, opens windows whose verified
   opening date arrived, expires programmes whose verified end date passed.
3. Discovers programmes on official listings (EU Erasmus Mundus catalogue, HEC listing) into the
   candidate queue, flagging likely duplicates. Candidates are published only after admin approval.
"""

import asyncio
import difflib
import logging
import re
from datetime import date, datetime, timezone
from urllib.parse import urljoin

import httpx
from bs4 import BeautifulSoup
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.tls import ssl_context
from app.data.scholarships_seed import DISCOVERY_SOURCES
from app.models.scholarship import (
    Scholarship,
    ScholarshipCandidate,
    ScholarshipChangeLog,
    ScholarshipReviewItem,
    ScholarshipSyncLog,
)
from app.services.scholarships.links import classify_link, is_official_link
from app.services.scholarships.status import compute_statuses
from app.services.schemes.monitor import USER_AGENT, _PoliteFetcher, analyze_page, page_text

logger = logging.getLogger(__name__)

RUN_LOCK = asyncio.Lock()

_MONTHS = "january|february|march|april|may|june|july|august|september|october|november|december"
_DATE_RES = [
    re.compile(rf"\b(\d{{1,2}})(?:st|nd|rd|th)?\s+({_MONTHS}),?\s+(20\d\d)\b", re.I),
    re.compile(rf"\b({_MONTHS})\s+(\d{{1,2}})(?:st|nd|rd|th)?,?\s+(20\d\d)\b", re.I),
]


def extract_dates(text: str) -> list[date]:
    """Full dates (day, month, year) mentioned in text. Year-less dates are ignored on purpose."""
    found: set[date] = set()
    for rx in _DATE_RES:
        for m in rx.finditer(text):
            parts = m.groups()
            if parts[0].isdigit():
                day, month, year = parts
            else:
                month, day, year = parts
            try:
                found.add(datetime.strptime(f"{day} {month} {year}", "%d %B %Y").date())
            except ValueError:
                continue
    return sorted(found)


def normalise_name(name: str) -> str:
    return re.sub(r"[^a-z0-9 ]", "", name.lower()).strip()


def find_duplicate(name: str, url: str, scholarships: list[tuple[int, str, str, str | None]]) -> int | None:
    """Return id of an existing scholarship that is very likely the same programme."""
    target = normalise_name(name)
    clean_url = url.rstrip("/").lower()
    for sid, sname, official, apply in scholarships:
        if clean_url in {(official or "").rstrip("/").lower(), (apply or "").rstrip("/").lower()}:
            return sid
        if difflib.SequenceMatcher(None, target, normalise_name(sname)).ratio() >= 0.9:
            return sid
    return None


def parse_erasmus_catalogue(html: str, page_url: str) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    out = []
    for card in soup.select("article.ecl-card"):
        link = card.select_one(".ecl-content-block__title a[href]")
        if not link:
            continue
        name = link.get_text(" ", strip=True)
        desc = card.select_one(".ecl-content-block__description")
        project = desc.select_one("a[href]")["href"] if desc and desc.select_one("a[href]") else None
        out.append({
            "name": name, "url": link["href"].strip(), "source_url": page_url,
            "evidence": desc.get_text(" ", strip=True) if desc else None,
            "suggested": {"provider": "Erasmus Mundus consortium (EU-funded)", "provider_type": "international_org",
                          "country": "Multiple", "degree_levels": ["masters"], "funding_type": "varies",
                          "project_page": project},
        })
    return out


_HEC_NON_SCHOLARSHIP = ("alumni", "/hag/", "approved-phd-supervisors", "contactus", "guidelines", "/arl-fs/", "/cafc/", "/amisp/",
                        "/pbkc/", "/pshecp/", "ipfp", "/tag/")


def parse_hec_listing(html: str, page_url: str) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    out, seen = [], set()
    for a in soup.find_all("a", href=True):
        url = urljoin(page_url, a["href"]).split("#")[0]
        text = a.get_text(" ", strip=True)
        low = url.lower()
        if "/scholarshipsgrants/" not in low or not low.endswith("/pages/default.aspx") or len(text) < 8:
            continue
        if low.endswith("/scholarshipsgrants/pages/default.aspx") or any(x in low for x in _HEC_NON_SCHOLARSHIP):
            continue
        if url in seen:
            continue
        seen.add(url)
        out.append({"name": text, "url": url, "source_url": page_url, "evidence": "Listed on HEC Scholarships & Grants.",
                    "suggested": {"provider": "Higher Education Commission (HEC) Pakistan", "provider_type": "government",
                                  "country": "Pakistan"}})
    return out


PARSERS = {"erasmus_catalogue": parse_erasmus_catalogue, "hec_listing": parse_hec_listing}


class ScholarshipCollector:
    def __init__(self, db: Session):
        self.db = db
        self.review_created = 0
        self.log: list[str] = []

    def _review(self, kind: str, message: str, *, scholarship_id: int | None, severity: str = "medium",
                source_url: str | None = None, details: dict | None = None):
        exists = self.db.scalar(select(ScholarshipReviewItem.id).where(
            ScholarshipReviewItem.status == "open", ScholarshipReviewItem.kind == kind,
            ScholarshipReviewItem.scholarship_id == scholarship_id,
            ScholarshipReviewItem.source_url == source_url).limit(1))
        if exists:
            return
        self.db.add(ScholarshipReviewItem(scholarship_id=scholarship_id, kind=kind, severity=severity, message=message,
                                          source_url=source_url, details=details))
        self.review_created += 1

    def apply_date_rules(self, today: date | None = None) -> int:
        updated = 0
        for s in self.db.scalars(select(Scholarship)).all():
            r = compute_statuses(s.program_status, s.application_status, s.opening_date, s.deadline,
                                 s.program_end_date, today)
            if r.changed_fields:
                s.program_status, s.application_status = r.program_status, r.application_status
                self.db.add(ScholarshipChangeLog(scholarship_id=s.id, actor="collector", action="status_auto_update",
                                                 changes=r.changed_fields,
                                                 note="Applied from verified opening/deadline/end dates."))
                updated += 1
        self.db.commit()
        return updated

    async def _check(self, fetcher: _PoliteFetcher, s: Scholarship) -> tuple[bool, bool]:
        resp, error = await fetcher.get(s.official_url)
        s.last_checked_at = datetime.now(timezone.utc)
        if resp is None:
            s.last_http_status = None
            if error == "Disallowed by robots.txt":
                self._review("robots_disallowed", "Official page cannot be checked automatically (robots.txt).",
                             scholarship_id=s.id, severity="low", source_url=s.official_url)
                return False, False
            self._review("unreachable", f"Official page could not be fetched: {error}", scholarship_id=s.id,
                         source_url=s.official_url)
            return True, False
        s.last_http_status = resp.status_code
        if resp.status_code >= 400:
            self._review("unreachable", f"Official page returned HTTP {resp.status_code}.", scholarship_id=s.id,
                         severity="low" if resp.status_code in (403, 412) else "medium", source_url=s.official_url)
            return True, False
        final = str(resp.url)
        if not is_official_link(final, s.link_vouched_by):
            self._review("link_not_official", f"Official link now leads to {final}: {classify_link(final)[1]}",
                         scholarship_id=s.id, severity="high", source_url=s.official_url)
        text = page_text(resp.text)
        analysis = analyze_page(text, s.content_hash)
        if analysis.suspicious:
            self._review("suspicious_content", "Page contains content typical of a hijacked site: " + ", ".join(analysis.suspicious),
                         scholarship_id=s.id, severity="high", source_url=final)
        if analysis.changed:
            self.db.add(ScholarshipChangeLog(scholarship_id=s.id, actor="collector", action="source_changed",
                                             changes={"content_hash": [s.content_hash, analysis.content_hash]},
                                             evidence_url=final, note="Official page content changed."))
            dates = [d for d in extract_dates(text) if d >= date.today()]
            msg = "Official page changed. Re-check eligibility, funding, dates and status."
            if analysis.status_keywords:
                msg += " Status wording found: " + ", ".join(analysis.status_keywords) + "."
            kind = "content_changed"
            if dates and s.deadline not in dates:
                kind = "deadline_change"
                msg += f" Upcoming dates on the page: {', '.join(d.isoformat() for d in dates[:6])} (stored deadline: {s.deadline or 'none'})."
            self._review(kind, msg, scholarship_id=s.id, source_url=final,
                         details={"dates": [d.isoformat() for d in dates[:10]], "keywords": analysis.status_keywords})
        s.content_hash = analysis.content_hash
        return False, analysis.changed

    async def _discover(self, fetcher: _PoliteFetcher) -> int:
        existing = [(s.id, s.name, s.official_url, s.apply_url) for s in self.db.scalars(select(Scholarship)).all()]
        known_urls = set(self.db.scalars(select(ScholarshipCandidate.url)).all())
        added = 0
        for source in DISCOVERY_SOURCES:
            parser = PARSERS[source["key"]]
            for page in range(source["pages"]):
                url = source["url"] if page == 0 else f"{source['url']}?page={page}"
                resp, error = await fetcher.get(url)
                if resp is None or resp.status_code >= 400:
                    self.log.append(f"{source['name']} page {page}: {error or resp.status_code}")
                    break
                found = parser(resp.text, url)
                if not found:
                    break
                for item in found:
                    if item["url"] in known_urls or not item["url"].startswith("https://"):
                        continue
                    known_urls.add(item["url"])
                    dup = find_duplicate(item["name"], item["url"], existing)
                    self.db.add(ScholarshipCandidate(
                        source=source["key"], name=item["name"][:300], url=item["url"][:500], source_url=item["source_url"],
                        evidence=item["evidence"], suggested=item["suggested"], duplicate_of_id=dup,
                        note="Likely duplicate of an existing scholarship." if dup else None))
                    added += 1
                self.db.commit()
            self.log.append(f"{source['name']}: scanned")
        return added

    async def run(self, trigger: str = "scheduled", discover: bool = True) -> ScholarshipSyncLog:
        async with RUN_LOCK:
            return await self._run(trigger, discover)

    async def _run(self, trigger: str, discover: bool) -> ScholarshipSyncLog:
        log = ScholarshipSyncLog(trigger=trigger, status="running", started_at=datetime.now(timezone.utc))
        self.db.add(log)
        self.db.commit()
        checked = changed = failures = candidates = updates = 0
        try:
            rows = self.db.scalars(select(Scholarship).where(Scholarship.is_active.is_(True))).all()
            async with httpx.AsyncClient(timeout=20.0, follow_redirects=True, verify=ssl_context(), headers={"User-Agent": USER_AGENT}) as client:
                fetcher = _PoliteFetcher(client)
                for s in rows:
                    try:
                        failed, was_changed = await self._check(fetcher, s)
                    except Exception as exc:
                        self.log.append(f"{s.slug}: {type(exc).__name__}: {exc}"[:300])
                        failed, was_changed = True, False
                    checked += 1
                    failures += int(failed)
                    changed += int(was_changed)
                    self.db.commit()
                if discover:
                    candidates = await self._discover(fetcher)
            updates = self.apply_date_rules()
            log.status = "success" if failures == 0 else "partial"
        except Exception as exc:
            self.db.rollback()
            logger.error("Scholarship collector failed: %s", exc, exc_info=True)
            log.status = "failed"
            log.error_message = f"{type(exc).__name__}: {exc}"[:1000]
        log.checked, log.changed, log.failures = checked, changed, failures
        log.candidates_found, log.status_updates = candidates, updates
        log.review_items_created = self.review_created
        log.log = self.log[-100:]
        log.completed_at = datetime.now(timezone.utc)
        self.db.commit()
        return log


def close_interrupted_runs(db: Session) -> int:
    stale = db.scalars(select(ScholarshipSyncLog).where(ScholarshipSyncLog.status == "running")).all()
    for log in stale:
        log.status = "failed"
        log.error_message = "Interrupted: backend restarted before the run finished."
        log.completed_at = datetime.now(timezone.utc)
    db.commit()
    return len(stale)

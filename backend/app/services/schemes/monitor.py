"""Weekly verification agent for government schemes.

For every active scheme it:
  1. Fetches the official page (honouring robots.txt, one request per host per second).
  2. Detects unreachable pages, redirects off official domains, and defaced/hijacked content.
  3. Hashes the visible page text; a changed hash is logged and sent to admin review together with
     any status/deadline keywords found. Facts are NEVER rewritten automatically from page text.
  4. Applies only date-driven status rules (verified closing/expiry dates) — see status.py.
  5. Scans official listing pages for programmes TrustPK does not list yet (sent to admin review).
"""

import asyncio
import hashlib
import logging
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import httpx
from bs4 import BeautifulSoup
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.tls import ssl_context
from app.data.schemes_seed import DISCOVERY_SOURCES
from app.models.government_scheme import GovernmentScheme, SchemeChangeLog, SchemeReviewItem, SchemeSyncLog
from app.services.schemes.status import compute_statuses
from app.services.schemes.url_validation import classify_url, find_suspicious_content, is_official_url

logger = logging.getLogger(__name__)

USER_AGENT = "TrustPK-SchemeVerifier/1.0 (public-information verification bot)"
REQUEST_TIMEOUT = 20.0
PER_HOST_DELAY = 1.0

# One verification run at a time, whether scheduled or manual.
RUN_LOCK = asyncio.Lock()

# Links on listing pages that are documents/notices rather than programmes.
_NON_PROGRAMME_EXTENSIONS = (".pdf", ".xls", ".xlsx", ".doc", ".docx", ".rar", ".zip", ".jpg", ".jpeg", ".png", ".mp4")
_NON_PROGRAMME_WORDS = (
    "procurement", "tender", "bid", "itb", "evaluation", "testimonial", "report", "logo", "campsite",
    "registration process", "notice", "advertisement", "kahani", "gallery", "video", "news", "annual",
)

_NON_PROGRAMME_RE = re.compile(r"\b(" + "|".join(re.escape(w) for w in _NON_PROGRAMME_WORDS) + r")s?\b")

STATUS_KEYWORDS = (
    "applications closed", "registration closed", "registration is closed", "last date", "deadline",
    "extended till", "suspended", "discontinued", "now open", "registration is now live", "apply now",
)


@dataclass
class PageAnalysis:
    content_hash: str
    changed: bool
    suspicious: list[str] = field(default_factory=list)
    status_keywords: list[str] = field(default_factory=list)


def is_candidate_link(text: str, url: str, keywords: list[str]) -> bool:
    """Heuristic filter for programme links on official listing pages (unit-tested)."""
    lowered = text.lower()
    path = urlparse(url).path.lower()
    if len(text) < 6 or not any(k in lowered for k in keywords):
        return False
    if path.endswith(_NON_PROGRAMME_EXTENSIONS) or path in ("", "/"):
        return False
    if any(seg in path for seg in ("news", "press", "event", "gallery", "tender", "procurement")):
        return False
    return not _NON_PROGRAMME_RE.search(lowered)


def page_text(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript", "svg"]):
        tag.decompose()
    return re.sub(r"\s+", " ", soup.get_text(" ")).strip()


def analyze_page(text: str, previous_hash: str | None) -> PageAnalysis:
    """Pure analysis of extracted page text (unit-tested)."""
    digest = hashlib.sha256(text.lower().encode("utf-8")).hexdigest()
    lowered = text.lower()
    return PageAnalysis(
        content_hash=digest,
        changed=previous_hash is not None and previous_hash != digest,
        suspicious=find_suspicious_content(text),
        status_keywords=[k for k in STATUS_KEYWORDS if k in lowered],
    )


class _PoliteFetcher:
    """HTTP client wrapper that honours robots.txt and rate-limits per host."""

    def __init__(self, client: httpx.AsyncClient):
        self.client = client
        self._robots: dict[str, RobotFileParser | None] = {}
        self._last_hit: dict[str, float] = {}

    async def _robots_for(self, url: str) -> RobotFileParser | None:
        parsed = urlparse(url)
        origin = f"{parsed.scheme}://{parsed.netloc}"
        if origin not in self._robots:
            parser: RobotFileParser | None = None
            try:
                resp = await self.client.get(f"{origin}/robots.txt")
                if resp.status_code == 200:
                    parser = RobotFileParser()
                    parser.parse(resp.text.splitlines())
            except httpx.HTTPError:
                parser = None  # no robots.txt reachable -> allowed
            self._robots[origin] = parser
        return self._robots[origin]

    async def get(self, url: str) -> tuple[httpx.Response | None, str | None]:
        robots = await self._robots_for(url)
        if robots is not None and not robots.can_fetch(USER_AGENT, url):
            return None, "Disallowed by robots.txt"
        host = urlparse(url).netloc
        loop = asyncio.get_running_loop()
        wait = PER_HOST_DELAY - (loop.time() - self._last_hit.get(host, 0))
        if wait > 0:
            await asyncio.sleep(wait)
        self._last_hit[host] = loop.time()
        try:
            return await self.client.get(url), None
        except httpx.HTTPError as exc:
            return None, f"{type(exc).__name__}: {exc}"[:300]


class SchemeMonitor:
    def __init__(self, db: Session):
        self.db = db
        self.review_created = 0

    # ---------------------------------------------------------------- helpers
    def _review(self, kind: str, message: str, *, scheme_id: int | None = None, severity: str = "medium",
                source_url: str | None = None, details: dict | None = None) -> None:
        """Create a review item unless an identical open one already exists."""
        stmt = select(SchemeReviewItem.id).where(
            SchemeReviewItem.status == "open", SchemeReviewItem.kind == kind,
            SchemeReviewItem.scheme_id.is_(None) if scheme_id is None else SchemeReviewItem.scheme_id == scheme_id,
        )
        if source_url:
            stmt = stmt.where(SchemeReviewItem.source_url == source_url)
        if self.db.scalar(stmt.limit(1)):
            return
        self.db.add(SchemeReviewItem(scheme_id=scheme_id, kind=kind, severity=severity, message=message,
                                     source_url=source_url, details=details))
        self.review_created += 1

    def apply_date_rules(self) -> int:
        """Apply verified-date status transitions to every scheme. Returns number of schemes updated."""
        updated = 0
        for scheme in self.db.scalars(select(GovernmentScheme)).all():
            result = compute_statuses(scheme.program_status, scheme.application_status, scheme.opening_date,
                                      scheme.closing_date, scheme.expiry_date)
            if result.changed_fields:
                scheme.program_status = result.program_status
                scheme.application_status = result.application_status
                self.db.add(SchemeChangeLog(scheme_id=scheme.id, actor="monitor", action="status_auto_update",
                                            changes=result.changed_fields,
                                            note="Applied from verified opening/closing/expiry dates."))
                updated += 1
        return updated

    # ---------------------------------------------------------------- checks
    async def _check_scheme(self, fetcher: _PoliteFetcher, scheme: GovernmentScheme) -> tuple[bool, bool]:
        """Returns (failed, changed)."""
        resp, error = await fetcher.get(scheme.official_url)
        scheme.last_checked_at = datetime.now(timezone.utc)

        if resp is None:
            scheme.last_http_status = None
            if error == "Disallowed by robots.txt":
                self._review("robots_disallowed", "Official page cannot be checked automatically (robots.txt). Verify manually.",
                             scheme_id=scheme.id, severity="low", source_url=scheme.official_url)
                return False, False
            self._review("unreachable", f"Official page could not be fetched: {error}", scheme_id=scheme.id,
                         source_url=scheme.official_url)
            return True, False

        scheme.last_http_status = resp.status_code
        if resp.status_code >= 400:
            self._review("unreachable", f"Official page returned HTTP {resp.status_code}.", scheme_id=scheme.id,
                         severity="low" if resp.status_code == 403 else "medium", source_url=scheme.official_url)
            return True, False

        final_url = str(resp.url)
        if not is_official_url(final_url):
            self._review("domain_not_official", f"Official link now redirects to {final_url}: {classify_url(final_url)[1]}",
                         scheme_id=scheme.id, severity="high", source_url=scheme.official_url)

        analysis = analyze_page(page_text(resp.text), scheme.content_hash)
        if analysis.suspicious:
            self._review("suspicious_content",
                         "Official page contains content typical of a hijacked/defaced site: " + ", ".join(analysis.suspicious),
                         scheme_id=scheme.id, severity="high", source_url=final_url)

        if analysis.changed:
            self.db.add(SchemeChangeLog(scheme_id=scheme.id, actor="monitor", action="source_changed",
                                        changes={"content_hash": [scheme.content_hash, analysis.content_hash]},
                                        note="Official page content changed since the last check."))
            message = "Official page content changed. Review benefits, eligibility, dates and status."
            if analysis.status_keywords:
                message += " Status-related wording found: " + ", ".join(analysis.status_keywords) + "."
            self._review("content_changed", message, scheme_id=scheme.id, source_url=final_url,
                         details={"status_keywords": analysis.status_keywords})
        scheme.content_hash = analysis.content_hash
        return False, analysis.changed

    async def _discover(self, fetcher: _PoliteFetcher) -> int:
        known = set()
        for official, apply in self.db.execute(select(GovernmentScheme.official_url, GovernmentScheme.apply_url)).all():
            known.update(u.rstrip("/").lower() for u in (official, apply) if u)
        found = 0
        for source in DISCOVERY_SOURCES:
            resp, _ = await fetcher.get(source["url"])
            if resp is None or resp.status_code >= 400:
                continue
            soup = BeautifulSoup(resp.text, "html.parser")
            per_source = 0
            for a in soup.find_all("a", href=True):
                text = a.get_text(" ", strip=True)
                url = urljoin(str(resp.url), a["href"]).split("#")[0]
                if not is_candidate_link(text, url, source["keywords"]):
                    continue
                if not is_official_url(url) or url.rstrip("/").lower() in known:
                    continue
                known.add(url.rstrip("/").lower())
                self._review("discovered_scheme", f"Possible programme on {source['name']} not listed in TrustPK: \"{text[:150]}\"",
                             severity="low", source_url=url, details={"source": source["name"], "link_text": text[:200]})
                found += 1
                per_source += 1
                if per_source >= 15:
                    break
        return found

    async def run(self, trigger: str = "scheduled", discover: bool = True) -> SchemeSyncLog:
        async with RUN_LOCK:
            return await self._run(trigger, discover)

    async def _run(self, trigger: str, discover: bool) -> SchemeSyncLog:
        log = SchemeSyncLog(trigger=trigger, status="running", started_at=datetime.now(timezone.utc))
        self.db.add(log)
        self.db.commit()

        checked = changed = failures = discovered = 0
        error_message = None
        try:
            schemes = self.db.scalars(select(GovernmentScheme).where(GovernmentScheme.is_active.is_(True))).all()
            async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT, follow_redirects=True, verify=ssl_context(),
                                         headers={"User-Agent": USER_AGENT}) as client:
                fetcher = _PoliteFetcher(client)
                for scheme in schemes:
                    try:
                        failed, was_changed = await self._check_scheme(fetcher, scheme)
                    except Exception as exc:  # one bad page must not stop the run
                        logger.warning("Scheme check failed for %s: %s", scheme.slug, exc)
                        failed, was_changed = True, False
                    checked += 1
                    failures += int(failed)
                    changed += int(was_changed)
                    self.db.commit()
                if discover:
                    discovered = await self._discover(fetcher)
            status_updates = self.apply_date_rules()
            log.status = "success" if failures == 0 else "partial"
        except Exception as exc:
            self.db.rollback()
            logger.error("Scheme monitor run failed: %s", exc, exc_info=True)
            status_updates = 0
            error_message = f"{type(exc).__name__}: {exc}"[:1000]
            log.status = "failed"

        log.schemes_checked = checked
        log.schemes_changed = changed
        log.status_updates = status_updates
        log.review_items_created = self.review_created
        log.failures = failures
        log.discovered = discovered
        log.error_message = error_message
        log.completed_at = datetime.now(timezone.utc)
        self.db.commit()
        return log


def close_interrupted_runs(db: Session) -> int:
    """Mark runs left 'running' by a previous process (e.g. container restart) as failed."""
    stale = db.scalars(select(SchemeSyncLog).where(SchemeSyncLog.status == "running")).all()
    for log in stale:
        log.status = "failed"
        log.error_message = "Interrupted: backend restarted before the run finished."
        log.completed_at = datetime.now(timezone.utc)
    db.commit()
    return len(stale)

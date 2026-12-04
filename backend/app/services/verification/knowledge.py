"""Build and refresh the official-source knowledge base."""

import logging
from datetime import datetime, timezone

import httpx
from bs4 import BeautifulSoup
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.data.trusted_catalog import TRUSTED_CATALOG
from app.models.government_scheme import GovernmentScheme
from app.models.scholarship import Scholarship
from app.models.university import University
from app.models.verification import KnowledgeChunk, TrustedSource
from app.services.scholarships.embeddings import get_embedder
from app.services.verification.domains import registered_domain
from app.services.verification.textutil import clip, content_hash, host_of

logger = logging.getLogger(__name__)


def _upsert_source(
    db: Session,
    *,
    key: str,
    name: str,
    category: str,
    url: str,
    summary: str,
) -> TrustedSource | None:
    domain = registered_domain(host_of(url))
    if not domain or "." not in domain:
        return None
    source = db.scalar(select(TrustedSource).where(TrustedSource.external_key == key))
    if source is None:
        source = TrustedSource(
            external_key=key,
            name=name[:255],
            category=category,
            official_url=url[:500],
            domain=domain,
            summary=summary,
        )
        db.add(source)
        db.flush()
    else:
        source.name = name[:255]
        source.category = category
        source.official_url = url[:500]
        source.domain = domain
        source.summary = summary
        source.is_active = True
    _upsert_chunk(db, source, title="Record", body=summary, url=url, origin="catalog" if key.startswith("catalog:") else "registry")
    return source


def _upsert_chunk(db: Session, source: TrustedSource, *, title: str, body: str, url: str, origin: str) -> None:
    body = " ".join(body.split())
    if len(body) < 40:
        return
    digest = content_hash(body)
    chunk = db.scalar(
        select(KnowledgeChunk).where(
            KnowledgeChunk.source_id == source.id,
            KnowledgeChunk.origin == origin,
            KnowledgeChunk.title == title,
        )
    )
    if chunk is None:
        db.add(KnowledgeChunk(
            source_id=source.id,
            url=url[:500],
            title=title[:300],
            body=body,
            content_hash=digest,
            origin=origin,
        ))
        return
    if chunk.content_hash != digest:
        chunk.body = body
        chunk.url = url[:500]
        chunk.content_hash = digest
        chunk.embedding = None
        chunk.embedding_model = None


def sync_knowledge(db: Session) -> int:
    """Insert official publishers and passages already stored in TrustPK. No network calls."""
    count = 0
    for item in TRUSTED_CATALOG:
        if _upsert_source(
            db,
            key=item["key"],
            name=item["name"],
            category=item["category"],
            url=item["url"],
            summary=item["summary"],
        ):
            count += 1

    universities = db.scalars(select(University)).all()
    for uni in universities:
        if not uni.website:
            continue
        status = uni.hec_recognition_status or "not stated"
        summary = (
            f"{uni.name} is a {uni.sector} university in {uni.city}, {uni.province}. "
            f"HEC recognition status on record: {status}. Official website: {uni.website}."
        )
        if _upsert_source(
            db,
            key=f"university:{uni.id}",
            name=uni.name,
            category="university",
            url=uni.website,
            summary=summary,
        ):
            count += 1

    schemes = db.scalars(select(GovernmentScheme).where(GovernmentScheme.is_active.is_(True))).all()
    for scheme in schemes:
        summary = (
            f"{scheme.name} is a {scheme.region} government scheme run by {scheme.department}. "
            f"Status: {scheme.program_status}. {scheme.short_description} "
            f"Official page: {scheme.official_url}."
        )
        if _upsert_source(
            db,
            key=f"scheme:{scheme.id}",
            name=scheme.name,
            category="scheme",
            url=scheme.official_url,
            summary=clip(summary, 900),
        ):
            count += 1

    scholarships = db.scalars(select(Scholarship).where(Scholarship.is_active.is_(True))).all()
    for scholarship in scholarships:
        summary = (
            f"{scholarship.name} is a scholarship from {scholarship.provider}. "
            f"{clip(scholarship.description or '', 500)} Official page: {scholarship.official_url}."
        )
        if _upsert_source(
            db,
            key=f"scholarship:{scholarship.id}",
            name=scholarship.name,
            category="scholarship",
            url=scholarship.official_url,
            summary=clip(summary, 900),
        ):
            count += 1

    db.commit()
    return count


def embed_pending(db: Session, batch_size: int = 64) -> int:
    pending = db.scalars(select(KnowledgeChunk).where(KnowledgeChunk.embedding.is_(None))).all()
    if not pending:
        return 0
    embedder = get_embedder()
    updated = 0
    for start in range(0, len(pending), batch_size):
        group = pending[start : start + batch_size]
        vectors = embedder.embed_documents([chunk.body for chunk in group])
        for chunk, vector in zip(group, vectors):
            chunk.embedding = vector
            chunk.embedding_model = embedder.name
            updated += 1
        db.commit()
    return updated


def _page_text(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript", "svg"]):
        tag.decompose()
    return " ".join(soup.get_text(" ").split())


def _chunks_of(text: str, size: int = 700, overlap: int = 120) -> list[str]:
    if len(text) <= size:
        return [text] if len(text) >= 80 else []
    parts = []
    start = 0
    while start < len(text) and len(parts) < 3:
        parts.append(text[start : start + size])
        start += size - overlap
    return parts


def refresh_official_pages(db: Session, limit: int = 8) -> int:
    """Fetch a small batch of official homepages and store their visible text."""
    sources = db.scalars(
        select(TrustedSource)
        .where(TrustedSource.is_active.is_(True), TrustedSource.external_key.like("catalog:%"))
        .order_by(TrustedSource.last_fetched_at.asc().nullsfirst())
        .limit(limit)
    ).all()
    headers = {"User-Agent": "TrustPKVerifier/1.0 (official-source refresh)"}
    refreshed = 0
    with httpx.Client(timeout=12.0, follow_redirects=True, headers=headers) as client:
        for source in sources:
            try:
                response = client.get(source.official_url)
                response.raise_for_status()
                text = _page_text(response.text)[:6000]
            except Exception as exc:
                logger.info("Skipped %s: %s", source.official_url, exc)
                source.last_fetched_at = datetime.now(timezone.utc)
                continue
            parts = _chunks_of(text)
            for index, part in enumerate(parts, start=1):
                _upsert_chunk(
                    db,
                    source,
                    title=f"Official page {index}",
                    body=f"{source.name}. {part}",
                    url=source.official_url,
                    origin="scrape",
                )
            source.last_fetched_at = datetime.now(timezone.utc)
            refreshed += 1
    db.commit()
    return refreshed

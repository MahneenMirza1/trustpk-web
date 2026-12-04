"""Retrieve official evidence from the stored knowledge base.

Sentence embeddings (the local BAAI/bge model, via pgvector when Postgres is the
database) rank passages. Name overlap is always included so a check still works
before embeddings have been filled in.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.verification import KnowledgeChunk, TrustedSource
from app.services.scholarships.embeddings import cosine, get_embedder, normalise_similarity
from app.services.verification.domains import registered_domain
from app.services.verification.textutil import clip, host_of, keywords, name_coverage


def _name_rank(source: TrustedSource) -> tuple[int, int, int]:
    """Prefer the organisation's own site over a programme hosted on the same domain."""
    host = host_of(source.official_url)
    exact = 0 if host == source.domain else 1
    primary = 0 if source.category in {"government", "hec", "university"} else 1
    return (exact, primary, len(source.name))


def trusted_lookup(db: Session) -> tuple[set[str], dict[str, str]]:
    domains: set[str] = set()
    chosen: dict[str, TrustedSource] = {}
    rows = db.scalars(select(TrustedSource).where(TrustedSource.is_active.is_(True))).all()
    for source in rows:
        domains.add(source.domain)
        current = chosen.get(source.domain)
        if current is None or _name_rank(source) < _name_rank(current):
            chosen[source.domain] = source
    return domains, {domain: source.name for domain, source in chosen.items()}


def _lexical_hits(db: Session, query: str) -> list[dict]:
    query_tokens = keywords(query)
    if len(query_tokens) < 2:
        return []
    hits: list[dict] = []
    sources = db.scalars(select(TrustedSource).where(TrustedSource.is_active.is_(True))).all()
    for source in sources:
        score = name_coverage(source.name, query)
        if score < 0.6:
            continue
        hits.append({
            "title": source.name,
            "url": source.official_url,
            "snippet": clip(source.summary),
            "score": round(0.55 + 0.4 * score, 4),
            "origin": "knowledge_base",
            "source_name": source.name,
            "official": True,
        })
    hits.sort(key=lambda item: item["score"], reverse=True)
    return hits[:4]


def _vector_hits(db: Session, query: str) -> tuple[list[dict], str]:
    try:
        embedder = get_embedder()
        query_vec = embedder.embed_query(query)
    except Exception:
        return [], ""

    model_name = embedder.name
    hits: list[dict] = []
    dialect = db.bind.dialect.name if db.bind is not None else ""
    if dialect == "postgresql":
        distance = KnowledgeChunk.embedding.cosine_distance(query_vec)
        rows = db.execute(
            select(KnowledgeChunk, distance.label("distance"))
            .where(
                KnowledgeChunk.embedding.is_not(None),
                KnowledgeChunk.embedding_model == model_name,
            )
            .order_by(distance)
            .limit(6)
        ).all()
        for chunk, dist in rows:
            similarity = normalise_similarity(1.0 - float(dist), embedder)
            hits.append(_hit_from_chunk(chunk, similarity))
        return hits, model_name

    chunks = db.scalars(
        select(KnowledgeChunk).where(
            KnowledgeChunk.embedding.is_not(None),
            KnowledgeChunk.embedding_model == model_name,
        )
    ).all()
    scored = []
    for chunk in chunks:
        if not chunk.embedding:
            continue
        similarity = normalise_similarity(cosine(query_vec, chunk.embedding), embedder)
        scored.append((similarity, chunk))
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [_hit_from_chunk(chunk, score) for score, chunk in scored[:6]], model_name


def _hit_from_chunk(chunk: KnowledgeChunk, score: float) -> dict:
    source = chunk.source
    domain = registered_domain(source.domain if source else "")
    official = bool(source and source.is_active)
    return {
        "title": chunk.title if chunk.title != "Record" else (source.name if source else chunk.title),
        "url": chunk.url,
        "snippet": clip(chunk.body),
        "score": round(float(score), 4),
        "origin": "knowledge_base",
        "source_name": source.name if source else "",
        "official": official,
        "domain": domain,
    }


def retrieve(db: Session, query: str) -> tuple[list[dict], str]:
    merged: dict[str, dict] = {}
    for item in _lexical_hits(db, query):
        merged[item["url"]] = item
    vector_hits, model_name = _vector_hits(db, query)
    for item in vector_hits:
        current = merged.get(item["url"])
        if current is None or item["score"] > current["score"]:
            merged[item["url"]] = item
    ranked = sorted(merged.values(), key=lambda item: item["score"], reverse=True)
    return ranked[:6], model_name

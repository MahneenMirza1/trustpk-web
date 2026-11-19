"""Semantic discovery/ranking (embeddings + pgvector) combined with rule-based eligibility.

Ranking blends: semantic relevance of the scholarship to the student's field, interests and goals;
the explicit eligibility outcome; application window; preferred countries; and funding.
Qualification decisions come ONLY from the eligibility engine — similarity never approves anyone.
"""

import hashlib
import logging
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.scholarship import Scholarship
from app.services.scholarships.eligibility import LEVEL_LABELS, evaluate
from app.services.scholarships.embeddings import cosine, get_embedder, normalise_similarity
from app.services.schemes.status import deadline_info

logger = logging.getLogger(__name__)

ELIGIBILITY_WEIGHT = {"Eligible": 35, "Potentially Eligible": 22, "Insufficient Information": 10, "Not Eligible": -100}
STATUS_WEIGHT = {"Open": 12, "Upcoming": 8, "Unknown": 2, "Closed": -6}


def scholarship_document(s: Scholarship) -> str:
    levels = ", ".join(LEVEL_LABELS.get(level, level) for level in s.degree_levels or [])
    fields = ", ".join(s.fields or ["All fields"])
    parts = [
        f"{s.name}. Provider: {s.provider}. Host country: {s.country}.",
        f"Degree levels: {levels}. Academic fields: {fields}.",
        s.description or "",
    ]
    if s.university:
        parts.insert(1, f"University: {s.university}.")
    return " ".join(p for p in parts if p)


def _hash(text: str, model: str) -> str:
    return hashlib.sha256(f"{model}|{text}".encode()).hexdigest()


def refresh_embeddings(db: Session, force: bool = False) -> int:
    """(Re)compute embeddings whose text or model changed. Returns number updated."""
    embedder = get_embedder()
    rows = db.scalars(select(Scholarship)).all()
    stale, docs = [], []
    for s in rows:
        doc = scholarship_document(s)
        digest = _hash(doc, embedder.name)
        if force or s.embedding is None or s.embedding_hash != digest:
            stale.append((s, digest))
            docs.append(doc)
    if not stale:
        return 0
    for (s, digest), vec in zip(stale, embedder.embed_documents(docs)):
        s.embedding = vec
        s.embedding_model = embedder.name
        s.embedding_hash = digest
    db.commit()
    logger.info("Embedded %d scholarships with %s", len(stale), embedder.name)
    return len(stale)


def similarities(db: Session, query_vec: list[float], ids: list[int] | None = None) -> dict[int, float]:
    """Cosine similarity of every (or the given) active scholarship to the query vector.
    Uses pgvector's <=> operator (HNSW index) on PostgreSQL; Python cosine elsewhere."""
    model = get_embedder().name
    base = select(Scholarship.id, Scholarship.embedding).where(
        Scholarship.is_active.is_(True), Scholarship.embedding_model == model)
    if ids is not None:
        base = base.where(Scholarship.id.in_(ids or [-1]))
    if db.bind.dialect.name == "postgresql":
        distance = Scholarship.embedding.cosine_distance(query_vec)
        rows = db.execute(select(Scholarship.id, (1 - distance).label("sim")).where(
            Scholarship.is_active.is_(True), Scholarship.embedding_model == model,
            *( [Scholarship.id.in_(ids or [-1])] if ids is not None else [] ),
        ).order_by(distance)).all()
        return {r.id: float(r.sim) for r in rows}
    return {sid: cosine(query_vec, emb) for sid, emb in db.execute(base).all() if emb is not None}


def profile_query_text(profile: dict) -> str:
    parts = []
    if profile.get("field_of_study"):
        parts.append(f"Student of {profile['field_of_study']}.")
    if profile.get("research_interests"):
        parts.append(f"Research interests: {profile['research_interests']}.")
    if profile.get("desired_degree"):
        parts.append(f"Seeking a {LEVEL_LABELS.get(profile['desired_degree'], profile['desired_degree'])} scholarship.")
    if profile.get("preferred_countries"):
        parts.append(f"Preferred countries: {', '.join(profile['preferred_countries'])}.")
    if profile.get("career_goals"):
        parts.append(f"Career goals: {profile['career_goals']}.")
    if profile.get("achievements"):
        parts.append(f"Achievements: {profile['achievements']}.")
    return " ".join(parts) or "Scholarship for a Pakistani student"


_FIELD_VEC_CACHE: dict[tuple[str, str], list[float]] = {}  # (model, text) -> vector; field labels repeat a lot


class FieldSimilarity:
    """Semantic similarity between two short field names, normalised to 0..1 (vectors cached process-wide)."""

    def __init__(self):
        self.embedder = get_embedder()

    def _vec(self, text: str) -> list[float]:
        key = (self.embedder.name, text.strip().lower())
        if key not in _FIELD_VEC_CACHE:
            if len(_FIELD_VEC_CACHE) > 5000:
                _FIELD_VEC_CACHE.clear()
            _FIELD_VEC_CACHE[key] = self.embedder.embed_documents([text])[0]
        return _FIELD_VEC_CACHE[key]

    def __call__(self, a: str, b: str) -> float:
        if a.strip().lower() == b.strip().lower():
            return 1.0
        return normalise_similarity(cosine(self._vec(a), self._vec(b)), self.embedder)

    def best_field(self, text: str, fields: list[str] | None) -> tuple[float, str | None]:
        """Best match of free text against a scholarship's listed fields (ignores 'All fields')."""
        specific = [f for f in fields or [] if not f.lower().startswith("all fields")]
        if not text or not specific:
            return 0.0, None
        return max((self(text, f), f) for f in specific)


def combined_relevance(doc_sim_norm: float, field_score: float) -> float:
    """Relevance = the stronger of whole-document similarity and best listed-field similarity."""
    return round(max(doc_sim_norm, 0.95 * field_score), 3)


def evaluate_profile(s: Scholarship, profile: dict, field_sim: FieldSimilarity | None = None):
    return evaluate(s.degree_levels or [], s.eligibility_rules, profile, field_sim or FieldSimilarity())


def match_reasons(s: Scholarship, profile: dict, sim_norm: float, result, field_sim: FieldSimilarity) -> list[str]:
    reasons: list[str] = []
    student_field = profile.get("field_of_study")
    listed = s.fields or ["All fields"]
    if student_field:
        if listed == ["All fields"]:
            reasons.append(f"Open to all academic fields, including {student_field}.")
        else:
            score, best = max((field_sim(student_field, f), f) for f in listed)
            if score >= 0.5:
                reasons.append(f"Your field '{student_field}' relates to '{best}' ({score:.0%} semantic match).")
    if sim_norm >= 0.6:
        reasons.append(f"Strong overall fit with your interests and goals ({sim_norm:.0%} relevance).")
    if profile.get("desired_degree") in (s.degree_levels or []):
        reasons.append(f"Funds {LEVEL_LABELS.get(profile['desired_degree'])} study, the level you want.")
    prefs = [c.lower() for c in profile.get("preferred_countries") or []]
    if prefs and s.country.lower() in prefs:
        reasons.append(f"Hosted in {s.country}, one of your preferred countries.")
    if s.funding_type == "fully_funded":
        reasons.append("Fully funded.")
    info = deadline_info(s.deadline, s.application_status)
    if s.application_status == "Open":
        days = info["days_remaining"]
        reasons.append(f"Applications open now{f' — {days} days left' if days is not None else ''}.")
    elif s.application_status == "Upcoming":
        reasons.append("Next application window is coming up.")
    for item in result.items:
        if item.result == "not_met":
            reasons.append(f"Not met: {item.criterion} — requires {item.required}.")
    return reasons


def recommend(db: Session, profile: dict, limit: int = 12, include_not_eligible: bool = False,
              today: date | None = None) -> tuple[list[dict], str, int]:
    embedder = get_embedder()
    qvec = embedder.embed_query(profile_query_text(profile))
    sims = similarities(db, qvec)
    rows = db.scalars(select(Scholarship).where(
        Scholarship.is_active.is_(True), Scholarship.program_status != "Expired")).all()
    field_sim = FieldSimilarity()
    prefs = {c.lower() for c in profile.get("preferred_countries") or []}

    ranked = []
    for s in rows:
        result = evaluate_profile(s, profile, field_sim)
        if result.overall == "Not Eligible" and not include_not_eligible:
            continue
        field_score, _ = field_sim.best_field(profile.get("field_of_study") or "", s.fields)
        sim_norm = combined_relevance(normalise_similarity(sims.get(s.id, 0.0), embedder), field_score)
        score = (45 * sim_norm + ELIGIBILITY_WEIGHT[result.overall]
                 + STATUS_WEIGHT.get(s.application_status, 0)
                 + (8 if prefs and s.country.lower() in prefs else 0)
                 + (4 if s.funding_type == "fully_funded" else 0)
                 + (3 if s.program_status == "Active" else 0))
        ranked.append({
            "scholarship": s, "result": result, "relevance": round(sim_norm, 3), "rank_score": round(score, 2),
            "reasons": match_reasons(s, profile, sim_norm, result, field_sim),
        })
    ranked.sort(key=lambda r: (-r["rank_score"], r["scholarship"].name))
    return ranked[:limit], embedder.name, len(rows)

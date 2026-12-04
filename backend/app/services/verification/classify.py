"""News-language check.

Payment, urgency, and messenger cues are counted directly. When the sentence
embedding model is available, the text is also compared with short official-style
and scam-style prototypes. Full XLM-RoBERTa weights are used only when that model
is already installed; this server otherwise stays on the local sentence embedder
so a check still returns without a multi-gigabyte download.
"""

import re

_SCAM_PATTERNS = (
    r"jazz\s?cash",
    r"easy\s?paisa",
    r"whats\s?app",
    r"واٹس",
    r"fee",
    r"registration fee",
    r"processing fee",
    r"send\s+rs",
    r"send\s+pkr",
    r"advance\s+payment",
    r"limited seats",
    r"only today",
    r"urgent",
    r"cnic photo",
    r"otp",
    r"giveaway",
    r"100\s?%",
    r"guaranteed",
    r"selected candidates",
    r"congratulations you have been selected",
    r"account details",
    r"screenshot",
    r"mublagh",
    r"فوری",
    r"رجسٹر",
    r"مفت",
)

_OFFICIAL_PROTOTYPE = (
    "Official notice published by a Pakistani government department, HEC, or a recognized "
    "university. The announcement names the department, gives dates, and links to a gov.pk or edu.pk page. "
    "It does not ask for a fee on JazzCash or a CNIC photo on WhatsApp."
)
_SCAM_PROTOTYPE = (
    "Urgent message telling people they have been selected for a government scheme, scholarship, "
    "or laptop. It asks them to send money on JazzCash or EasyPaisa, share a CNIC photo on WhatsApp, "
    "and says seats are limited today."
)


def scam_cue_score(text: str) -> float:
    if not text.strip():
        return 0.0
    hits = sum(1 for pattern in _SCAM_PATTERNS if re.search(pattern, text, flags=re.IGNORECASE))
    return max(0.0, min(1.0, hits / 3.0))


def _prototype_gap(text: str) -> float | None:
    """Positive when the text is closer to scam prototypes than to official ones."""
    try:
        from app.services.scholarships.embeddings import cosine, get_embedder

        embedder = get_embedder()
        vectors = embedder.embed_documents([text, _OFFICIAL_PROTOTYPE, _SCAM_PROTOTYPE])
        scam_sim = cosine(vectors[0], vectors[2])
        official_sim = cosine(vectors[0], vectors[1])
        return scam_sim - official_sim
    except Exception:
        return None


def try_xlm_roberta(text: str) -> dict | None:
    """Optional path. Returns None unless transformers and a local XLM-RoBERTa checkpoint exist."""
    try:
        from app.core.config import get_settings

        model_name = getattr(get_settings(), "verification_xlm_model", "") or ""
        if not model_name:
            return None
        from transformers import pipeline

        classifier = pipeline("text-classification", model=model_name, truncation=True)
        prediction = classifier(text[:1500])[0]
        return {
            "label": str(prediction.get("label", "")),
            "score": float(prediction.get("score", 0.0)),
            "method": "xlm-roberta",
        }
    except Exception:
        return None


def classify_news(text: str) -> dict:
    cues = scam_cue_score(text)
    gap = _prototype_gap(text) if text.strip() else None
    xlm = try_xlm_roberta(text) if text.strip() else None

    score = cues
    if gap is not None:
        # Map a similarity gap of about -0.15..0.15 onto 0..1 and blend with the cue score.
        proto = max(0.0, min(1.0, (gap + 0.12) / 0.24))
        score = (0.65 * cues) + (0.35 * proto)
    if xlm and xlm["score"] >= 0.55:
        label_text = xlm["label"].lower()
        if "fake" in label_text or "scam" in label_text or label_text in {"label_1", "negative"}:
            score = max(score, xlm["score"])
        elif "real" in label_text or "official" in label_text or label_text in {"label_0", "positive"}:
            score = min(score, 1.0 - xlm["score"])

    if not text.strip():
        label = "unclear"
    elif score >= 0.55:
        label = "scam"
    elif score <= 0.2:
        label = "official"
    else:
        label = "unclear"

    method = "language cues and sentence embeddings"
    if xlm:
        method = "xlm-roberta with language cues"
    elif gap is None:
        method = "language cues"

    return {
        "label": label,
        "scam_score": round(score, 4),
        "method": method,
    }

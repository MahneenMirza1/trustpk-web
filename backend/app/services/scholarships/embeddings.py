"""Text embeddings for semantic scholarship matching.

Primary: fastembed running BAAI/bge-small-en-v1.5 locally (ONNX, CPU, 384 dims). No external API is
called, so student profiles never leave the server.
Fallback: a deterministic hashing embedder (with field-taxonomy expansion) used when the model cannot
be loaded (e.g. offline tests). The active method is reported in API responses.
"""

import hashlib
import logging
import math
import re
from functools import lru_cache

from app.core.config import get_settings
from app.data.field_taxonomy import expand_fields
from app.models.scholarship import EMBEDDING_DIM

logger = logging.getLogger(__name__)


class HashingEmbedder:
    """Signed feature-hashing of unigrams+bigrams. Fast, deterministic, no model download."""

    name = "hashing-v1"
    # Cosine similarity range treated as "weak" -> "strong" match when normalising scores.
    sim_floor, sim_ceiling = 0.05, 0.45

    def _vector(self, text: str) -> list[float]:
        tokens = re.findall(r"[a-z0-9]+", expand_fields(text).lower())
        features = tokens + [f"{a}_{b}" for a, b in zip(tokens, tokens[1:])]
        vec = [0.0] * EMBEDDING_DIM
        for feat in features:
            digest = hashlib.md5(feat.encode()).digest()
            idx = int.from_bytes(digest[:4], "little") % EMBEDDING_DIM
            vec[idx] += 1.0 if digest[4] & 1 else -1.0
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._vector(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._vector(text)


class FastEmbedEmbedder:
    name = "BAAI/bge-small-en-v1.5"
    sim_floor, sim_ceiling = 0.45, 0.80

    def __init__(self, cache_dir: str | None):
        from fastembed import TextEmbedding  # imported lazily: optional dependency

        self._model = TextEmbedding(model_name=self.name, cache_dir=cache_dir)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [v.tolist() for v in self._model.embed([expand_fields(t) for t in texts])]

    def embed_query(self, text: str) -> list[float]:
        return next(iter(self._model.query_embed(expand_fields(text)))).tolist()


@lru_cache
def get_embedder():
    settings = get_settings()
    if settings.embedding_backend == "fastembed":
        try:
            embedder = FastEmbedEmbedder(settings.embedding_cache_dir or None)
            logger.info("Semantic matching: using %s", embedder.name)
            return embedder
        except Exception as exc:  # model missing/offline -> degrade gracefully
            logger.warning("fastembed unavailable (%s); falling back to hashing embedder.", exc)
    return HashingEmbedder()


def cosine(a, b) -> float:
    a, b = list(a), list(b)
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)) or 1.0
    nb = math.sqrt(sum(y * y for y in b)) or 1.0
    return dot / (na * nb)


def normalise_similarity(sim: float, embedder=None) -> float:
    """Map raw cosine similarity to 0..1 using the embedder's calibrated range."""
    e = embedder or get_embedder()
    return max(0.0, min(1.0, (sim - e.sim_floor) / (e.sim_ceiling - e.sim_floor)))

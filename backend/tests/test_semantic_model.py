"""Matching accuracy with the real embedding model (BAAI/bge-small-en-v1.5).

Skipped when fastembed/the model is unavailable (e.g. on a dev machine without the Docker image).
Run inside the backend container:  docker compose exec backend python -m pytest tests/test_semantic_model.py
"""

import pytest

fastembed = pytest.importorskip("fastembed")

from app.core.config import get_settings  # noqa: E402
from app.services.scholarships.embeddings import FastEmbedEmbedder, cosine  # noqa: E402

LIFE_SCIENCES = "Health, Biotechnology & Life Sciences"


@pytest.fixture(scope="module")
def model():
    try:
        return FastEmbedEmbedder(get_settings().embedding_cache_dir or None)
    except Exception as exc:  # model files not present
        pytest.skip(f"embedding model unavailable: {exc}")


def _sim(model, a, b):
    va, vb = model.embed_documents([a, b])
    return cosine(va, vb)


@pytest.mark.parametrize("student_field", ["Molecular Biology", "Zoology", "Genetics", "Biotechnology", "Life Sciences"])
def test_related_life_science_fields_rank_above_unrelated(model, student_field):
    related = _sim(model, student_field, LIFE_SCIENCES)
    for unrelated in ("Social Sciences, Business & Governance", "Engineering & Advanced Manufacturing", "Law"):
        assert related > _sim(model, student_field, unrelated), (student_field, unrelated)


def test_query_retrieval_prefers_relevant_scholarship(model):
    query = model.embed_query("Student of Zoology interested in genetics research, seeking a PhD")
    docs = model.embed_documents([
        "Scholarship for PhD study in Health, Biotechnology & Life Sciences at top universities.",
        "Scholarship for MBA and business management study.",
        "Scholarship for law graduates to study an LLM abroad.",
    ])
    scores = [cosine(query, d) for d in docs]
    assert scores[0] == max(scores)

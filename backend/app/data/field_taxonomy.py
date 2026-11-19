"""Academic field taxonomy used to enrich semantic matching.

Each group lists terms that students and scholarship providers use for closely related disciplines.
Text mentioning any term is expanded with its group label, so "Zoology" and "Molecular Biology"
share vocabulary even for the lexical fallback embedder.
"""

import re

FIELD_GROUPS: dict[str, list[str]] = {
    "Life Sciences & Biotechnology": [
        "biology", "molecular biology", "genetics", "genomics", "biotechnology", "zoology", "botany",
        "microbiology", "biochemistry", "life sciences", "bioinformatics", "ecology", "physiology",
        "immunology", "cell biology", "virology", "marine biology", "neuroscience",
    ],
    "Medicine & Health": [
        "medicine", "mbbs", "public health", "nursing", "pharmacy", "pharmacology", "dentistry",
        "clinical medicine", "epidemiology", "health sciences", "allied health", "nutrition",
    ],
    "Computer Science & AI": [
        "computer science", "software engineering", "artificial intelligence", "machine learning",
        "data science", "information technology", "cybersecurity", "computer engineering", "robotics",
        "digital transformation", "emerging technologies", "ai",
    ],
    "Engineering": [
        "engineering", "electrical engineering", "mechanical engineering", "civil engineering",
        "chemical engineering", "electronics", "mechatronics", "aerospace", "materials science",
        "manufacturing", "telecommunication",
    ],
    "Natural & Physical Sciences": [
        "physics", "chemistry", "mathematics", "statistics", "astronomy", "geology", "earth sciences",
        "applied sciences", "natural sciences", "quantum",
    ],
    "Agriculture & Food": [
        "agriculture", "agronomy", "food science", "food security", "horticulture", "soil science",
        "veterinary", "animal science", "plant breeding", "agri-tech", "fisheries", "forestry",
    ],
    "Environment, Climate & Energy": [
        "environmental science", "climate change", "renewable energy", "sustainability",
        "water resources", "energy", "environment", "climate",
    ],
    "Economics, Business & Finance": [
        "economics", "finance", "accounting", "business administration", "business", "management",
        "development economics", "marketing", "mba", "trade",
    ],
    "Social Sciences, Policy & Governance": [
        "public policy", "political science", "international relations", "sociology", "psychology",
        "governance", "public administration", "development studies", "social sciences", "anthropology",
    ],
    "Law": ["law", "llb", "llm", "human rights", "legal studies"],
    "Arts, Humanities & Media": [
        "english literature", "literature", "history", "philosophy", "linguistics", "fine arts", "arts",
        "humanities", "media studies", "journalism", "architecture", "design",
    ],
    "Education": ["education", "teacher training", "teaching", "pedagogy"],
}

_TERM_TO_GROUP = {term: group for group, terms in FIELD_GROUPS.items() for term in terms}
_TERMS_BY_LENGTH = sorted(_TERM_TO_GROUP, key=len, reverse=True)


def field_groups(text: str) -> list[str]:
    """Return taxonomy groups mentioned in free text (longest terms first, whole words only)."""
    lowered = text.lower()
    groups: list[str] = []
    for term in _TERMS_BY_LENGTH:
        if re.search(rf"(?<![a-z]){re.escape(term)}(?![a-z])", lowered):
            group = _TERM_TO_GROUP[term]
            if group not in groups:
                groups.append(group)
    return groups


def expand_fields(text: str) -> str:
    """Append related-field vocabulary to text before embedding."""
    groups = field_groups(text)
    if not groups:
        return text
    extra = "; ".join(f"{g} ({', '.join(FIELD_GROUPS[g][:8])})" for g in groups)
    return f"{text}. Related fields: {extra}"

"""Acronym-, initials- and multi-token-aware university search."""

import re

from app.models.university import University

# Comprehensive Pakistani university abbreviations and alias mapping
UNIVERSITY_ACRONYMS: dict[str, list[str]] = {
    "nust": ["national university of sciences and technology"],
    "fast": ["national university of computer and emerging sciences", "fast", "nuces"],
    "nuces": ["national university of computer and emerging sciences"],
    "fast nuces": ["national university of computer and emerging sciences"],
    "fast-nuces": ["national university of computer and emerging sciences"],
    "comsats": ["comsats university islamabad"],
    "cui": ["comsats university islamabad"],
    "giki": ["ghulam ishaq khan institute"],
    "gik": ["ghulam ishaq khan institute"],
    "pieas": ["pakistan institute of engineering and applied sciences"],
    "uet": ["university of engineering and technology"],
    "uet lahore": ["university of engineering and technology lahore"],
    "uet peshawar": ["university of engineering and technology peshawar"],
    "uet taxila": ["university of engineering and technology taxila"],
    "qau": ["quaid-i-azam university"],
    "quaid-i-azam": ["quaid-i-azam university"],
    "quaid e azam": ["quaid-i-azam university"],
    "lums": ["lahore university of management sciences"],
    "iba": ["institute of business administration"],
    "iba karachi": ["institute of business administration karachi"],
    "iba sukkur": ["sukkur iba university"],
    "siba": ["sukkur iba university"],
    "pu": ["university of the punjab", "punjab university"],
    "punjab university": ["university of the punjab"],
    "uaf": ["university of agriculture faisalabad"],
    "ned": ["ned university of engineering and technology"],
    "neduet": ["ned university of engineering and technology"],
    "bzu": ["bahauddin zakariya university"],
    "au": ["air university"],
    "air": ["air university"],
    "bu": ["bahria university"],
    "bahria": ["bahria university"],
    "iiu": ["international islamic university"],
    "iiui": ["international islamic university"],
    "gcu": ["government college university"],
    "gc lahore": ["government college university lahore"],
    "aku": ["aga khan university"],
    "uvas": ["university of veterinary and animal sciences"],
    "uop": ["university of peshawar"],
    "uob": ["university of balochistan"],
    "uok": ["university of karachi"],
    "ku": ["university of karachi"],
    "karachi university": ["university of karachi"],
    "umt": ["university of management and technology"],
    "ucp": ["university of central punjab"],
    "uol": ["university of lahore"],
    "szabist": ["szabist", "shaheed zulfikar ali bhutto institute"],
    "bnu": ["beaconhouse national university"],
    "riphah": ["riphah international university"],
    "iub": ["islamia university of bahawalpur"],
    "uog": ["university of gujrat"],
    "uos": ["university of sargodha"],
    "kust": ["kohat university of science and technology"],
    "must": ["mirpur university of science and technology"],
    "ajku": ["university of azad jammu and kashmir"],
    "kiu": ["karakoram international university"],
    "uot": ["university of turbat"],
    "luawms": ["lasbela university of agriculture"],
    "uhs": ["university of health sciences"],
    "kmu": ["khyber medical university"],
    "duhs": ["dow university of health sciences"],
    "numal": ["national university of modern languages"],
    "numl": ["national university of modern languages"],
    "nutech": ["national university of technology"],
    "fui": ["foundation university"],
    "isra": ["isra university"],
    "superior": ["superior university"],
    "iqra": ["iqra university"],
}


def normalize_text(text: str) -> str:
    """Normalize text by lowercasing and replacing hyphens, underscores, dots with spaces."""
    cleaned = re.sub(r"[.\-_/]", " ", (text or "").lower())
    return " ".join(cleaned.split())


def matches_search_query(u: University, raw_query: str) -> bool:
    """Intelligently match multi-word and acronym searches against university attributes."""
    norm_query = normalize_text(raw_query)
    if not norm_query:
        return True

    u_name = normalize_text(u.name)
    u_city = normalize_text(u.city or "")
    u_prov = normalize_text(u.province or "")
    u_sector = normalize_text(str(u.sector or ""))

    # 1. Direct substring match on name, city, province
    if norm_query in u_name or norm_query in u_city or norm_query in u_prov:
        return True

    # 2. Check acronym dictionary
    if norm_query in UNIVERSITY_ACRONYMS:
        target_phrases = UNIVERSITY_ACRONYMS[norm_query]
        if any(phrase in u_name for phrase in target_phrases):
            return True

    # 3. Check initials
    words = [w for w in u_name.split() if w not in {"and", "of", "the", "for", "in"}]
    initials = "".join(w[0] for w in words)
    if norm_query == initials:
        return True

    # 4. Multi-token evaluation across full university attributes
    prog_texts = [
        normalize_text(p.name) + " " + normalize_text(p.degree_level) + " " + normalize_text(p.department or "")
        for p in u.programs
    ]
    all_uni_text = f"{u_name} {u_city} {u_prov} {u_sector} {' '.join(prog_texts)}"

    # Gather all acronym aliases that point to this university
    matched_acronym_keys = set()
    for acr_key, target_names in UNIVERSITY_ACRONYMS.items():
        if any(target in u_name for target in target_names):
            matched_acronym_keys.add(acr_key)

    tokens = norm_query.split()

    def token_matches(t: str) -> bool:
        if t in all_uni_text:
            return True
        if t in matched_acronym_keys:
            return True
        if t == initials:
            return True
        if t in UNIVERSITY_ACRONYMS:
            return any(target in u_name for target in UNIVERSITY_ACRONYMS[t])
        return False

    return all(token_matches(t) for t in tokens)

"""Domain model and verdict rules. No database and no network."""

from app.services.verification.classify import scam_cue_score
from app.services.verification.domains import analyze_url, registered_domain
from app.services.verification.verdict import decide

TRUSTED = {"hec.gov.pk", "pakistan.gov.pk", "bisp.gov.pk"}
NAMES = {"hec.gov.pk": "Higher Education Commission"}


def test_registered_domain_keeps_gov_pk_label():
    assert registered_domain("scholarships.hec.gov.pk") == "hec.gov.pk"
    assert registered_domain("www.finance.gov.pk") == "finance.gov.pk"
    assert registered_domain("example.com") == "example.com"


def test_official_domain_is_low_risk():
    report = analyze_url("https://www.hec.gov.pk", TRUSTED, NAMES)
    assert report["trusted"] is True
    assert report["risk"] < 0.2


def test_lookalike_domain_is_detected():
    report = analyze_url("https://hec-gov.pk", TRUSTED, NAMES)
    assert report["lookalike_of"] == "hec.gov.pk" or report["risk"] >= 0.9


def test_prefix_spoof_is_detected():
    report = analyze_url("https://hec.gov.pk.secure-login.xyz/cnic", TRUSTED, NAMES)
    assert report["spoof_of"] == "hec.gov.pk"


def test_website_is_verified_only_from_live_results():
    evidence = [{
        "title": "Higher Education Commission",
        "url": "https://www.hec.gov.pk",
        "snippet": "Official HEC website.",
        "score": 0.9,
        "origin": "web_search",
        "source_name": "hec.gov.pk",
        "official": True,
    }]
    decided = decide(
        "website",
        "",
        "https://www.hec.gov.pk",
        {"registered_domain": "hec.gov.pk", "host": "hec.gov.pk"},
        evidence,
        {"scam_score": 0},
    )
    assert decided["verdict"] == "verified"


def test_payment_news_without_evidence_is_fake():
    text = "You are selected for the PM laptop. Send Rs 2000 on JazzCash and your CNIC photo on WhatsApp today."
    assert scam_cue_score(text) >= 0.55
    decided = decide("news", text, "", {"risk": 0, "trusted": False, "signals": []}, [], {"scam_score": 0.8})
    assert decided["verdict"] == "fake"


def test_unknown_claim_stays_unverified():
    decided = decide(
        "news",
        "A municipal beekeeping grant opened this morning for one valley.",
        "",
        {"risk": 0, "trusted": False, "signals": []},
        [],
        {"scam_score": 0.0},
    )
    assert decided["verdict"] == "unable_to_verify"


def test_payment_demand_stays_fake_even_when_a_real_programme_exists():
    evidence = [{
        "title": "Prime Minister Youth Programme",
        "url": "https://www.pmyp.gov.pk",
        "snippet": "Official youth schemes.",
        "score": 0.8,
        "origin": "web_search",
        "source_name": "pmyp.gov.pk",
        "official": True,
    }]
    text = "Send Rs 2000 on JazzCash and your CNIC photo on WhatsApp for the laptop scheme."
    decided = decide("news", text, "", {"risk": 0, "trusted": False, "signals": []}, evidence, {"scam_score": 0.9})
    assert decided["verdict"] == "fake"
    assert decided["official_links"][0]["url"] == "https://www.pmyp.gov.pk"


def test_matching_official_record_verifies_scheme():
    evidence = [{
        "title": "Ehsaas Undergraduate Scholarship",
        "url": "https://ehsaas.hec.gov.pk",
        "snippet": "Official HEC scholarship.",
        "score": 0.81,
        "origin": "web_search",
        "source_name": "hec.gov.pk",
        "official": True,
    }]
    decided = decide("scheme", "Ehsaas Undergraduate Scholarship", "", {"risk": 0, "trusted": False, "signals": []}, evidence, {"scam_score": 0.0})
    assert decided["verdict"] == "verified"
    assert decided["official_links"][0]["url"] == "https://ehsaas.hec.gov.pk"

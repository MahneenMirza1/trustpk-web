import pytest

from app.services.schemes.monitor import analyze_page
from app.services.schemes.url_validation import classify_url, find_suspicious_content


@pytest.mark.parametrize("url", [
    "https://www.bisp.gov.pk/",
    "https://pspa.punjab.gov.pk/humqadam-program",
    "https://benazirharicard.gos.pk/",
    "https://beef.org.pk/",
    "https://pep.pspa.gop.pk/",
])
def test_official_urls_accepted(url):
    assert classify_url(url)[0]


@pytest.mark.parametrize("url", [
    "http://www.bisp.gov.pk/",  # not https
    "https://bisp8171.com/",  # aggregator
    "https://bisp.gov.pk.evil.com/",  # look-alike domain
    "https://sehatsahulat.com.pk/",  # not on the allowlist
    "not a url",
])
def test_unofficial_urls_rejected(url):
    assert not classify_url(url)[0]


def test_hijacked_page_detected():
    assert find_suspicious_content("Daftar sekarang! Situs slot gacor dengan deposit minimal")
    assert not find_suspicious_content("Benazir Kafaalat quarterly stipend")


def test_page_change_detection():
    first = analyze_page("Registration is now live", None)
    assert not first.changed and "registration is now live" in first.status_keywords
    assert not analyze_page("Registration is now live", first.content_hash).changed
    assert analyze_page("Applications closed", first.content_hash).changed


@pytest.mark.parametrize("text,url,expected", [
    ("Benazir Hunarmand", "https://hunarmand.bisp.gov.pk/register", True),
    ("Benazir Nashonuma Registration Process", "https://www.bisp.gov.pk/files/Nashonuma.pdf", False),
    ("Procurement of Books for BISP Programme", "https://www.bisp.gov.pk/Detail/abc", False),
    ("Benazir Kafaalat Testimonials", "https://www.bisp.gov.pk/Detail/xyz", False),
    ("Benazir Income Support Programme", "https://www.bisp.gov.pk/", False),
    ("Contact us", "https://www.bisp.gov.pk/contact", False),
    ("Chairperson Benazir Income Support Programme met", "https://www.bisp.gov.pk/NewsDetail/abc", False),
])
def test_discovery_link_filter(text, url, expected):
    from app.services.schemes.monitor import is_candidate_link

    assert is_candidate_link(text, url, ["benazir", "programme", "program"]) is expected

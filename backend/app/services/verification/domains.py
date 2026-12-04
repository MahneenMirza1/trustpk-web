"""URL and domain risk model.

A small logistic regression is trained at import time on labeled domain-feature
rows. The live check turns a URL into those features (official-list match,
lookalike distance, free hosting, shorteners, punycode, and so on) and scores it.
"""

import math
import re
from urllib.parse import urlparse

_MULTI_SUFFIXES = {
    "gov.pk", "edu.pk", "com.pk", "org.pk", "net.pk", "gob.pk", "gop.pk",
    "gov.uk", "ac.uk", "co.uk", "org.uk",
}
_BAD_TLDS = {"tk", "ml", "ga", "cf", "gq", "xyz", "top", "click", "loan", "buzz", "work", "country"}
_SHORTENERS = {"bit.ly", "tinyurl.com", "t.co", "goo.gl", "rb.gy", "cutt.ly", "ow.ly", "is.gd", "tiny.cc"}
_FREE_HOSTS = {
    "blogspot.com", "wixsite.com", "weebly.com", "github.io", "netlify.app",
    "vercel.app", "web.app", "firebaseapp.com", "godaddysites.com", "sites.google.com",
    "wordpress.com", "000webhostapp.com", "mybluehost.me",
}
_SCAM_URL_TOKENS = (
    "jazzcash", "easypaisa", "whatsapp", "otp", "wallet", "prize", "cnic",
    "free-laptop", "freelaptop", "login-verify", "account-verify", "giveaway",
)
_LOOKALIKE_BITS = ("gov-", "-gov", "hec-", "-hec", "govpk", "govt-pk", "pakistan-gov")


def registered_domain(host: str) -> str:
    host = (host or "").lower().strip(".").removeprefix("www.")
    parts = [part for part in host.split(".") if part]
    if len(parts) < 2:
        return host
    tail2 = ".".join(parts[-2:])
    if len(parts) >= 3 and tail2 in _MULTI_SUFFIXES:
        return ".".join(parts[-3:])
    return tail2


def _levenshtein(left: str, right: str) -> int:
    if left == right:
        return 0
    if abs(len(left) - len(right)) > 2:
        return 3
    prev = list(range(len(right) + 1))
    for i, ch_l in enumerate(left, start=1):
        cur = [i]
        for j, ch_r in enumerate(right, start=1):
            cur.append(min(
                prev[j] + 1,
                cur[j - 1] + 1,
                prev[j - 1] + (ch_l != ch_r),
            ))
        prev = cur
    return prev[-1]


def _similar_family(candidate: str, official: str) -> bool:
    """Only compare lookalikes inside the same public suffix, or when both name the same body."""
    for suffix in (".gov.pk", ".edu.pk", ".gop.pk", ".gob.pk", ".org.pk"):
        if candidate.endswith(suffix) and official.endswith(suffix):
            return True
    markers = ("hec", "gov", "nadra", "fbr", "bisp", "fpsc", "ppsc", "ehsaas", "navttc")
    return any(marker in candidate and marker in official for marker in markers)


def _fold_homoglyphs(value: str) -> str:
    return (
        value.replace("0", "o")
        .replace("1", "l")
        .replace("5", "s")
        .replace("rn", "m")
    )


def _sigmoid(value: float) -> float:
    if value >= 0:
        return 1.0 / (1.0 + math.exp(-value))
    exp_value = math.exp(value)
    return exp_value / (1.0 + exp_value)


def _train_weights() -> tuple[float, ...]:
    """Gradient descent over a fixed set of labeled feature rows. Label 1 is dangerous."""
    rows = [
        ([1, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0], 0.02),
        ([1, 0, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0], 0.08),
        ([1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0], 0.12),
        ([1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0], 0.96),
        ([1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0], 0.88),
        ([1, 0, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0], 0.9),
        ([1, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0], 0.93),
        ([1, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0], 0.95),
        ([1, 0, 0, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0], 0.9),
        ([1, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0], 0.92),
        ([1, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0], 0.9),
        ([1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1], 0.62),
        ([1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0], 0.28),
        ([1, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0], 0.74),
        ([1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 0], 0.86),
    ]
    weights = [0.0] * 15
    for _ in range(500):
        for features, label in rows:
            prediction = _sigmoid(sum(weight * feature for weight, feature in zip(weights, features)))
            error = prediction - label
            weights = [weight - 0.35 * error * feature for weight, feature in zip(weights, features)]
    return tuple(weights)


_WEIGHTS = _train_weights()


def _features(host: str, url: str, trusted_domains: set[str]) -> tuple[list[float], dict]:
    registered = registered_domain(host)
    https = 1.0 if (url or "").lower().startswith("https://") or (url and "://" not in url) else 0.0
    ip_host = 1.0 if re.fullmatch(r"\d{1,3}(?:\.\d{1,3}){3}", host) else 0.0
    tld = host.split(".")[-1] if "." in host else ""
    bad_tld = 1.0 if tld in _BAD_TLDS else 0.0
    shortener = 1.0 if registered in _SHORTENERS or host in _SHORTENERS else 0.0
    free_host = 1.0 if any(host == item or host.endswith("." + item) for item in _FREE_HOSTS) else 0.0
    punycode = 1.0 if "xn--" in host else 0.0
    hyphen = 1.0 if any(bit in host for bit in _LOOKALIKE_BITS) else 0.0
    path = urlparse(url if "://" in (url or "") else "https://" + (url or "")).path.lower()
    scam_token = 1.0 if any(token in host or token in path for token in _SCAM_URL_TOKENS) else 0.0
    long_host = 1.0 if len(host) >= 36 else 0.0
    trusted_exact = 1.0 if registered in trusted_domains else 0.0
    trusted_sub = 1.0 if trusted_exact == 0 and any(host.endswith("." + domain) for domain in trusted_domains) else 0.0

    spoof_of = ""
    if trusted_exact == 0:
        for domain in trusted_domains:
            if host.startswith(domain + "."):
                spoof_of = domain
                break

    lookalike_of = ""
    edit1 = 0.0
    edit2 = 0.0
    if trusted_exact == 0 and trusted_sub == 0 and not spoof_of and len(registered) >= 8:
        folded = _fold_homoglyphs(registered)
        for domain in trusted_domains:
            if len(domain) < 8 or not _similar_family(registered, domain):
                continue
            distance = min(_levenshtein(registered, domain), _levenshtein(folded, _fold_homoglyphs(domain)))
            if distance == 1:
                edit1 = 1.0
                lookalike_of = domain
                break
            if distance == 2 and len(registered) >= 12 and len(domain) >= 12 and not lookalike_of:
                edit2 = 1.0
                lookalike_of = domain

    official_unknown = 1.0 if trusted_exact == 0 and trusted_sub == 0 and (
        registered.endswith(".gov.pk") or registered.endswith(".edu.pk") or registered.endswith(".gop.pk")
    ) else 0.0

    features = [
        1.0, trusted_exact, trusted_sub, https, ip_host, bad_tld, shortener, free_host,
        punycode, hyphen, edit1, edit2, scam_token, long_host, official_unknown,
    ]
    extra = {
        "registered_domain": registered,
        "trusted": bool(trusted_exact or trusted_sub),
        "lookalike_of": lookalike_of,
        "spoof_of": spoof_of,
        "flags": {
            "bad_tld": bool(bad_tld),
            "shortener": bool(shortener),
            "free_host": bool(free_host),
            "punycode": bool(punycode),
            "hyphen_lookalike": bool(hyphen),
            "scam_token": bool(scam_token),
            "ip_host": bool(ip_host),
            "official_tld_unknown": bool(official_unknown),
            "edit1": bool(edit1),
            "edit2": bool(edit2),
        },
    }
    return features, extra


def _signals(extra: dict, trusted_name: str) -> list[str]:
    flags = extra["flags"]
    notes: list[str] = []
    if extra["trusted"]:
        label = trusted_name or extra["registered_domain"]
        notes.append(f"The address belongs to {label}, which is on the official source list.")
    if extra["spoof_of"]:
        notes.append(f"The address starts with the real domain {extra['spoof_of']} but is actually a different site.")
    if extra["lookalike_of"] and not extra["spoof_of"]:
        notes.append(f"The address is one or two characters away from the official domain {extra['lookalike_of']}.")
    if flags["free_host"]:
        notes.append("The site is on a free hosting service, which official departments do not use for their main website.")
    if flags["shortener"]:
        notes.append("The link is a shortened URL, so the real destination is hidden.")
    if flags["bad_tld"]:
        notes.append("The domain ending is commonly used for throwaway sites.")
    if flags["punycode"] or flags["hyphen_lookalike"]:
        notes.append("The domain uses a spelling pattern often seen in copycat government sites.")
    if flags["scam_token"]:
        notes.append("The link itself mentions payment, CNIC, OTP, or a giveaway.")
    if flags["ip_host"]:
        notes.append("The address is a raw IP number rather than an official domain.")
    if flags["official_tld_unknown"]:
        notes.append("The domain looks governmental, but it is not on TrustPK's official source list yet.")
    if not notes:
        notes.append("The address is not on the official source list, and it does not imitate a known official domain.")
    return notes


def analyze_url(url: str, trusted_domains: set[str], names_by_domain: dict[str, str] | None = None) -> dict:
    raw = (url or "").strip()
    if not raw:
        return {
            "host": "",
            "registered_domain": "",
            "trusted": False,
            "trusted_name": "",
            "lookalike_of": "",
            "spoof_of": "",
            "risk": 0.0,
            "signals": [],
        }
    if "://" not in raw:
        raw = "https://" + raw
    host = (urlparse(raw).hostname or "").lower().removeprefix("www.")
    if not host:
        return {
            "host": "",
            "registered_domain": "",
            "trusted": False,
            "trusted_name": "",
            "lookalike_of": "",
            "spoof_of": "",
            "risk": 1.0,
            "signals": ["The address could not be read."],
        }
    features, extra = _features(host, raw, trusted_domains)
    risk = _sigmoid(sum(weight * feature for weight, feature in zip(_WEIGHTS, features)))
    if extra["trusted"]:
        risk = min(risk, 0.08)
    if extra["spoof_of"] or extra["flags"]["edit1"]:
        risk = max(risk, 0.93)
    names = names_by_domain or {}
    trusted_name = ""
    if extra["trusted"]:
        trusted_name = names.get(extra["registered_domain"]) or names.get(host, "")
    copied = extra["spoof_of"] or extra["lookalike_of"]
    return {
        "host": host,
        "registered_domain": extra["registered_domain"],
        "trusted": extra["trusted"],
        "trusted_name": trusted_name,
        "lookalike_of": extra["lookalike_of"],
        "spoof_of": extra["spoof_of"],
        "official_name": names.get(copied, ""),
        "risk": round(risk, 4),
        "signals": _signals(extra, trusted_name),
    }

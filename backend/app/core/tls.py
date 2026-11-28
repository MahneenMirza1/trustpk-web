"""TLS settings shared by every outbound fetcher (job scrapers, scheme verifier, scholarship collector).

Certificate verification is always on. Some official sites leave an intermediate CA certificate out of
their TLS handshake. Browsers fetch it automatically; Python does not, so those sites fail with
"unable to get local issuer certificate". `certs/intermediates.pem` supplies the missing intermediates.
Each one chains to a root already in certifi, so it can only complete a valid chain and can never make
an untrusted certificate pass. See certs/README.md.
"""

import ssl
from functools import lru_cache
from pathlib import Path

import certifi

INTERMEDIATES = Path(__file__).with_name("certs") / "intermediates.pem"


@lru_cache
def ssl_context() -> ssl.SSLContext:
    ctx = ssl.create_default_context(cafile=certifi.where())
    ctx.load_verify_locations(cafile=str(INTERMEDIATES))
    return ctx

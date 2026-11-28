"""Cryptographic primitives: Argon2id password hashing, random tokens, and keyed OTP digests."""

import hashlib
import hmac
import logging
import secrets
from functools import lru_cache

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

from app.core.config import get_settings

logger = logging.getLogger(__name__)

# argon2-cffi defaults follow RFC 9106 (Argon2id, 64 MiB memory, 3 iterations, 4 lanes).
_hasher = PasswordHasher()

# A real hash of a random password, used to keep login timing identical for unknown emails.
_DUMMY_HASH = _hasher.hash(secrets.token_urlsafe(16))


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password_hash: str | None, password: str) -> bool:
    """Constant-work check. With no hash (unknown user) a dummy hash is verified so timing matches."""
    try:
        return _hasher.verify(password_hash or _DUMMY_HASH, password) and password_hash is not None
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def needs_rehash(password_hash: str) -> bool:
    return _hasher.check_needs_rehash(password_hash)


def new_token() -> str:
    """256-bit URL-safe random token (session cookies, CSRF tokens)."""
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    """Tokens are high-entropy random values, so a fast SHA-256 is the right hash for lookups."""
    return hashlib.sha256(token.encode()).hexdigest()


def new_otp() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


@lru_cache
def _otp_key() -> bytes:
    key = get_settings().secret_key
    if not key:
        # Development only (production refuses to start without SECRET_KEY): a per-process key, so
        # outstanding codes simply stop working after a restart.
        logger.warning("SECRET_KEY is not set; using a temporary key. Set SECRET_KEY in .env.")
        key = secrets.token_urlsafe(48)
    return key.encode()


def hash_otp(code: str, user_id: int, purpose: str) -> str:
    """HMAC binds the code to its user and purpose, so a stolen database alone cannot reveal codes."""
    return hmac.new(_otp_key(), f"{user_id}:{purpose}:{code}".encode(), hashlib.sha256).hexdigest()


def constant_time_equals(a: str, b: str) -> bool:
    return hmac.compare_digest(a.encode(), b.encode())

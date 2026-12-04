"""Argon2id password hashing and strength checks."""

import re

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError, VerifyMismatchError
from argon2.low_level import Type

_hasher = PasswordHasher(
    time_cost=3,
    memory_cost=65536,
    parallelism=4,
    hash_len=32,
    salt_len=16,
    type=Type.ID,
)

_LOWER = re.compile(r"[a-z]")
_UPPER = re.compile(r"[A-Z]")
_DIGIT = re.compile(r"\d")
_SYMBOL = re.compile(r"[^A-Za-z0-9]")


def password_policy_error(password: str) -> str | None:
    """Return a user-facing error when the password is too weak."""
    if len(password) < 8:
        return "Password must be at least 8 characters."
    if len(password) > 128:
        return "Password must be at most 128 characters."
    if not _LOWER.search(password):
        return "Password must include a lowercase letter."
    if not _UPPER.search(password):
        return "Password must include an uppercase letter."
    if not _DIGIT.search(password):
        return "Password must include a number."
    if not _SYMBOL.search(password):
        return "Password must include a symbol such as ! or @."
    return None


def hash_password(password: str) -> str:
    """Hash a password with Argon2id. The plaintext is never stored."""
    encoded = _hasher.hash(password)
    if not encoded.startswith("$argon2id$"):
        raise RuntimeError("Password hasher is not using Argon2id.")
    return encoded


def verify_password(password: str, password_hash: str) -> bool:
    """Return True when the password matches the stored Argon2id hash."""
    try:
        return _hasher.verify(password_hash, password)
    except (VerifyMismatchError, VerificationError):
        return False

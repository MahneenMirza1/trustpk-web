"""Request/response models for authentication. Validation and sanitisation live here.

Every request model forbids unknown fields, so a client cannot smuggle in e.g. `"role": "admin"`.
"""

import re
import unicodedata
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

EMAIL_MAX = 254
PASSWORD_MIN, PASSWORD_MAX = 8, 128
NAME_MIN, NAME_MAX = 2, 100
_EMAIL_RE = re.compile(r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+$")
_OTP_RE = re.compile(r"^\d{6}$")


def normalise_email(value: str) -> str:
    email = (value or "").strip().lower()
    if len(email) > EMAIL_MAX or not _EMAIL_RE.match(email):
        raise ValueError("Enter a valid email address.")
    return email


def clean_name(value: str) -> str:
    name = unicodedata.normalize("NFKC", value or "")
    name = " ".join(name.split())  # trim and collapse whitespace
    if not NAME_MIN <= len(name) <= NAME_MAX:
        raise ValueError(f"Name must be {NAME_MIN}-{NAME_MAX} characters.")
    if any(unicodedata.category(c).startswith("C") for c in name) or re.search(r"[<>{}\[\]\\/;=`]", name):
        raise ValueError("Name contains characters that are not allowed.")
    return name


def check_password(value: str) -> str:
    if not PASSWORD_MIN <= len(value) <= PASSWORD_MAX:
        raise ValueError(f"Password must be {PASSWORD_MIN}-{PASSWORD_MAX} characters.")
    if not re.search(r"[A-Za-z]", value) or not re.search(r"\d", value):
        raise ValueError("Password must contain at least one letter and one number.")
    if value != value.strip():
        raise ValueError("Password cannot start or end with a space.")
    return value


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_max_length=512)


class EmailOnly(_Strict):
    email: str

    @field_validator("email")
    @classmethod
    def _validate_email(cls, v: str) -> str:
        return normalise_email(v)


class SignupRequest(_Strict):
    full_name: str
    email: str
    password: str

    @field_validator("full_name")
    @classmethod
    def _validate_full_name(cls, v: str) -> str:
        return clean_name(v)
    @field_validator("email")
    @classmethod
    def _validate_email(cls, v: str) -> str:
        return normalise_email(v)
    @field_validator("password")
    @classmethod
    def _validate_password(cls, v: str) -> str:
        return check_password(v)


class LoginRequest(_Strict):
    email: str
    password: str = Field(min_length=1, max_length=PASSWORD_MAX)

    @field_validator("email")
    @classmethod
    def _validate_email(cls, v: str) -> str:
        return normalise_email(v)


class VerifyEmailRequest(_Strict):
    email: str
    code: str

    @field_validator("email")
    @classmethod
    def _validate_email(cls, v: str) -> str:
        return normalise_email(v)

    @field_validator("code")
    @classmethod
    def _code(cls, v: str) -> str:
        v = v.strip()
        if not _OTP_RE.match(v):
            raise ValueError("The code is 6 digits.")
        return v


class ResendCodeRequest(EmailOnly):
    purpose: str = Field(default="verify_email", pattern="^(verify_email|reset_password)$")


class ResetPasswordRequest(VerifyEmailRequest):
    new_password: str

    @field_validator("new_password")
    @classmethod
    def _validate_new_password(cls, v: str) -> str:
        return check_password(v)


class ChangePasswordRequest(_Strict):
    current_password: str = Field(min_length=1, max_length=PASSWORD_MAX)
    new_password: str

    @field_validator("new_password")
    @classmethod
    def _validate_new_password(cls, v: str) -> str:
        return check_password(v)


class UpdateProfileRequest(_Strict):
    full_name: str

    @field_validator("full_name")
    @classmethod
    def _validate_full_name(cls, v: str) -> str:
        return clean_name(v)


class MessageResponse(BaseModel):
    message: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    full_name: str
    role: str
    is_verified: bool
    created_at: datetime
    last_login_at: datetime | None = None


class SessionOut(BaseModel):
    id: int
    created_at: datetime
    last_seen_at: datetime
    expires_at: datetime
    ip_address: str | None
    user_agent: str | None
    current: bool


class AdminUserOut(UserOut):
    is_active: bool
    failed_login_count: int
    locked_until: datetime | None
    active_sessions: int


class AuthEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int | None
    event: str
    success: bool
    email: str | None
    ip_address: str | None
    detail: str | None
    created_at: datetime

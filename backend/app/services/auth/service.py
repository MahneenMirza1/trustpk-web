"""Authentication flows: signup, email verification, login, password recovery and account changes.

Account-enumeration rules applied throughout:
* signup, resend-code and forgot-password always return the same response, and send email in the
  background so timing does not depend on whether the account exists;
* login failures always say "Invalid email or password" (with a dummy hash check for unknown emails),
  and lockout uses the same message as the per-email rate limit that also applies to unknown emails;
* account state (unverified, deactivated) is only revealed after the correct password is given.
"""

from dataclasses import dataclass
from datetime import timedelta

from fastapi import BackgroundTasks, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.user import (
    OTP_RESET_PASSWORD,
    OTP_VERIFY_EMAIL,
    ROLE_USER,
    AuthEvent,
    OtpCode,
    User,
    UserSession,
)
from app.schemas.auth import (
    ChangePasswordRequest,
    LoginRequest,
    ResendCodeRequest,
    ResetPasswordRequest,
    SignupRequest,
    VerifyEmailRequest,
)
from app.services.auth import email as mail
from app.services.auth.rate_limit import TOO_MANY_ATTEMPTS, limiter
from app.services.auth.security import (
    constant_time_equals,
    hash_otp,
    hash_password,
    needs_rehash,
    new_otp,
    verify_password,
)
from app.services.auth.sessions import aware, create_session, revoke_all_sessions, utcnow

INVALID_CREDENTIALS = "Invalid email or password."
INVALID_CODE = "The code is invalid or has expired. Request a new one."
SIGNUP_ACCEPTED = "If this email can be registered, a verification code has been sent to it."
CODE_SENT = "If an account needs a code, it has been sent to that email address."


@dataclass
class ClientInfo:
    ip: str
    user_agent: str | None


class AuthError(HTTPException):
    def __init__(self, status_code: int, message: str, code: str | None = None):
        super().__init__(status_code, {"message": message, "code": code} if code else message)


# ------------------------------------------------------------------ helpers
def record_event(db: Session, event: str, success: bool, client: ClientInfo, user: User | None = None,
                 email: str | None = None, detail: str | None = None) -> None:
    db.add(AuthEvent(user_id=user.id if user else None, event=event, success=success,
                     email=email or (user.email if user else None), ip_address=client.ip[:45],
                     user_agent=(client.user_agent or "")[:255] or None, detail=detail))


def find_user(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email))


def _latest_code(db: Session, user: User, purpose: str) -> OtpCode | None:
    return db.scalar(select(OtpCode).where(OtpCode.user_id == user.id, OtpCode.purpose == purpose)
                     .order_by(OtpCode.created_at.desc(), OtpCode.id.desc()).limit(1))


def issue_otp(db: Session, user: User, purpose: str) -> str | None:
    """Create a fresh code (invalidating earlier ones). Returns None while the resend cooldown runs."""
    s = get_settings()
    now = utcnow()
    last = _latest_code(db, user, purpose)
    if last and now - aware(last.created_at) < timedelta(seconds=s.otp_resend_cooldown_seconds):
        return None
    for old in db.scalars(select(OtpCode).where(OtpCode.user_id == user.id, OtpCode.purpose == purpose,
                                                 OtpCode.consumed_at.is_(None))):
        old.consumed_at = now  # single active code per purpose
    code = new_otp()
    db.add(OtpCode(user_id=user.id, purpose=purpose, code_hash=hash_otp(code, user.id, purpose),
                   created_at=now, expires_at=now + timedelta(minutes=s.otp_ttl_minutes)))
    db.flush()
    return code


def check_otp(db: Session, user: User, purpose: str, code: str) -> bool:
    """Single-use, expiring, attempt-limited verification of the user's latest code."""
    otp = _latest_code(db, user, purpose)
    now = utcnow()
    if (otp is None or otp.consumed_at is not None or aware(otp.expires_at) <= now
            or otp.attempts >= get_settings().otp_max_attempts):
        return False
    if constant_time_equals(otp.code_hash, hash_otp(code, user.id, purpose)):
        otp.consumed_at = now
        return True
    otp.attempts += 1
    if otp.attempts >= get_settings().otp_max_attempts:
        otp.consumed_at = now  # burnt: a new code must be requested
    return False


def _send_code(bg: BackgroundTasks, user: User, code: str, purpose: str) -> None:
    subject, body = mail.otp_email(user.full_name, code, purpose, get_settings().otp_ttl_minutes)
    bg.add_task(mail.send_email, user.email, subject, body)


def _set_password(user: User, password: str) -> None:
    user.password_hash = hash_password(password)
    user.password_changed_at = utcnow()
    user.failed_login_count, user.locked_until = 0, None


# ------------------------------------------------------------------ flows
def signup(db: Session, data: SignupRequest, client: ClientInfo, bg: BackgroundTasks) -> str:
    limiter.hit("signup:ip", client.ip)
    password_hash = hash_password(data.password)  # always hashed, so timing does not reveal existing emails
    user = find_user(db, data.email)
    if user and user.is_verified:
        try:  # tell the real owner; quietly ignore if they are already being emailed a lot
            limiter.hit("otp_send:email", data.email)
            subject, body = mail.account_exists_email(user.full_name)
            bg.add_task(mail.send_email, user.email, subject, body)
        except HTTPException:
            pass
        record_event(db, "signup", False, client, user, detail="email already registered")
        db.commit()
        return SIGNUP_ACCEPTED

    if user is None:
        user = User(email=data.email, full_name=data.full_name, password_hash=password_hash, role=ROLE_USER)
        db.add(user)
        try:
            db.flush()
        except IntegrityError:  # concurrent signup with the same email
            db.rollback()
            return SIGNUP_ACCEPTED
    else:  # unverified account: the latest signup's details win until the email is verified
        user.full_name, user.password_hash = data.full_name, password_hash

    code = issue_otp(db, user, OTP_VERIFY_EMAIL)
    if code:
        _send_code(bg, user, code, OTP_VERIFY_EMAIL)
    record_event(db, "signup", True, client, user)
    db.commit()
    return SIGNUP_ACCEPTED


def verify_email(db: Session, data: VerifyEmailRequest, client: ClientInfo) -> None:
    limiter.hit("otp_verify:ip", client.ip)
    limiter.hit("otp_verify:email", data.email)
    user = find_user(db, data.email)
    ok = bool(user and not user.is_verified and check_otp(db, user, OTP_VERIFY_EMAIL, data.code))
    if ok:
        user.is_verified, user.email_verified_at = True, utcnow()
    record_event(db, "verify_email", ok, client, user, email=data.email)
    db.commit()
    if not ok:
        raise AuthError(status.HTTP_400_BAD_REQUEST, INVALID_CODE)


def resend_code(db: Session, data: ResendCodeRequest, client: ClientInfo, bg: BackgroundTasks) -> str:
    limiter.hit("otp_send:ip", client.ip)
    limiter.hit("otp_send:email", data.email)
    user = find_user(db, data.email)
    eligible = user is not None and user.is_active and (
        (data.purpose == OTP_VERIFY_EMAIL and not user.is_verified)
        or (data.purpose == OTP_RESET_PASSWORD and user.is_verified))
    if eligible:
        code = issue_otp(db, user, data.purpose)
        if code:
            _send_code(bg, user, code, data.purpose)
        record_event(db, f"send_code:{data.purpose}", bool(code), client, user,
                     detail=None if code else "resend cooldown")
        db.commit()
    return CODE_SENT


def login(db: Session, data: LoginRequest, client: ClientInfo, role: str) -> tuple[User, str, str]:
    """Authenticate for one portal (`role` = user or admin). Returns (user, session token, csrf token)."""
    s = get_settings()
    limiter.hit("login:ip", client.ip)
    limiter.check("login:email", data.email)
    user = find_user(db, data.email)
    now = utcnow()

    if user and user.locked_until and aware(user.locked_until) > now:
        record_event(db, f"login:{role}", False, client, user, detail="account locked")
        db.commit()
        raise AuthError(status.HTTP_429_TOO_MANY_REQUESTS, TOO_MANY_ATTEMPTS)

    if not verify_password(user.password_hash if user else None, data.password):
        limiter.hit("login:email", data.email)
        if user:
            user.failed_login_count += 1
            if user.failed_login_count >= s.login_max_failures:
                user.locked_until = now + timedelta(minutes=s.login_lockout_minutes)
                user.failed_login_count = 0
        record_event(db, f"login:{role}", False, client, user, email=data.email, detail="bad credentials")
        db.commit()
        raise AuthError(status.HTTP_401_UNAUTHORIZED, INVALID_CREDENTIALS)

    # Password is correct from here on.
    if user.role != role:  # wrong portal: do not reveal that the account exists with another role
        record_event(db, f"login:{role}", False, client, user, detail=f"role is {user.role}")
        db.commit()
        raise AuthError(status.HTTP_401_UNAUTHORIZED, INVALID_CREDENTIALS)
    if not user.is_active:
        record_event(db, f"login:{role}", False, client, user, detail="account deactivated")
        db.commit()
        raise AuthError(status.HTTP_403_FORBIDDEN, "This account has been deactivated.", "account_inactive")
    if not user.is_verified:
        record_event(db, f"login:{role}", False, client, user, detail="email not verified")
        db.commit()
        raise AuthError(status.HTTP_403_FORBIDDEN, "Verify your email address before logging in.",
                        "email_not_verified")

    if needs_rehash(user.password_hash):
        user.password_hash = hash_password(data.password)
    user.failed_login_count, user.locked_until, user.last_login_at = 0, None, now
    limiter.clear("login:email", data.email)  # failures before a successful login no longer count
    token, csrf, _ = create_session(db, user, client.ip, client.user_agent)
    record_event(db, f"login:{role}", True, client, user)
    db.commit()
    return user, token, csrf


def forgot_password(db: Session, email: str, client: ClientInfo, bg: BackgroundTasks) -> str:
    return resend_code(db, ResendCodeRequest(email=email, purpose=OTP_RESET_PASSWORD), client, bg)


def reset_password(db: Session, data: ResetPasswordRequest, client: ClientInfo, bg: BackgroundTasks) -> None:
    limiter.hit("password_reset:ip", client.ip)
    limiter.hit("otp_verify:email", data.email)
    user = find_user(db, data.email)
    ok = bool(user and user.is_verified and user.is_active and check_otp(db, user, OTP_RESET_PASSWORD, data.code))
    if ok:
        _set_password(user, data.new_password)
        revoke_all_sessions(db, user.id)
        subject, body = mail.password_changed_email(user.full_name)
        bg.add_task(mail.send_email, user.email, subject, body)
    record_event(db, "reset_password", ok, client, user, email=data.email)
    db.commit()
    if not ok:
        raise AuthError(status.HTTP_400_BAD_REQUEST, INVALID_CODE)


def change_password(db: Session, user: User, session: UserSession, data: ChangePasswordRequest,
                    client: ClientInfo, bg: BackgroundTasks) -> None:
    limiter.hit("password_change:user", str(user.id))
    if not verify_password(user.password_hash, data.current_password):
        record_event(db, "change_password", False, client, user, detail="wrong current password")
        db.commit()
        raise AuthError(status.HTTP_400_BAD_REQUEST, "Your current password is incorrect.")
    _set_password(user, data.new_password)
    revoke_all_sessions(db, user.id, except_session_id=session.id)
    subject, body = mail.password_changed_email(user.full_name)
    bg.add_task(mail.send_email, user.email, subject, body)
    record_event(db, "change_password", True, client, user)
    db.commit()

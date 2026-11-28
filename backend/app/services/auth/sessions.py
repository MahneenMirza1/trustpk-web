"""Server-side login sessions delivered as an HttpOnly cookie, plus a per-session CSRF token.

* Session cookie: random 256-bit token, HttpOnly (unreadable by JavaScript), SameSite, Secure in
  production. Only its SHA-256 hash is stored, so a database leak does not leak live sessions.
* CSRF cookie: a second random token, readable by the frontend, which must echo it in the
  X-CSRF-Token header on state-changing requests. It is checked against the hash stored on the session.
* Sessions end after SESSION_IDLE_MINUTES of inactivity or SESSION_LIFETIME_HOURS in total, and can be
  revoked individually or all at once (logout everywhere, password change/reset, deactivation).
"""

from datetime import datetime, timedelta, timezone

from fastapi import Response
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.user import User, UserSession
from app.services.auth.security import hash_token, new_token

SESSION_COOKIE = "trustpk_session"
CSRF_COOKIE = "trustpk_csrf"
CSRF_HEADER = "X-CSRF-Token"
_TOUCH_INTERVAL = timedelta(minutes=5)  # limit last_seen_at writes


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def aware(dt: datetime | None) -> datetime | None:
    """SQLite returns naive datetimes; treat them as UTC."""
    return dt.replace(tzinfo=timezone.utc) if dt is not None and dt.tzinfo is None else dt


def create_session(db: Session, user: User, ip: str | None, user_agent: str | None) -> tuple[str, str, UserSession]:
    settings = get_settings()
    token, csrf = new_token(), new_token()
    now = utcnow()
    session = UserSession(
        user_id=user.id, token_hash=hash_token(token), csrf_hash=hash_token(csrf),
        ip_address=(ip or "")[:45] or None, user_agent=(user_agent or "")[:255] or None,
        last_seen_at=now, expires_at=now + timedelta(hours=settings.session_lifetime_hours),
    )
    db.add(session)
    db.flush()
    return token, csrf, session


def resolve_session(db: Session, token: str | None) -> UserSession | None:
    """Return the live session for a cookie token, or None if missing/expired/idle/revoked/inactive."""
    if not token or len(token) > 128:
        return None
    session = db.scalar(select(UserSession).where(UserSession.token_hash == hash_token(token)))
    if session is None or session.revoked_at is not None:
        return None
    now = utcnow()
    idle_limit = timedelta(minutes=get_settings().session_idle_minutes)
    if aware(session.expires_at) <= now or now - aware(session.last_seen_at) > idle_limit:
        session.revoked_at = now
        db.commit()
        return None
    if not session.user.is_active or not session.user.is_verified:
        return None
    if now - aware(session.last_seen_at) > _TOUCH_INTERVAL:
        session.last_seen_at = now
        db.commit()
    return session


def revoke_session(db: Session, session: UserSession) -> None:
    session.revoked_at = session.revoked_at or utcnow()


def revoke_all_sessions(db: Session, user_id: int, except_session_id: int | None = None) -> int:
    stmt = update(UserSession).where(UserSession.user_id == user_id, UserSession.revoked_at.is_(None))
    if except_session_id is not None:
        stmt = stmt.where(UserSession.id != except_session_id)
    return db.execute(stmt.values(revoked_at=utcnow())).rowcount or 0


def set_session_cookies(response: Response, token: str, csrf: str) -> None:
    s = get_settings()
    max_age = s.session_lifetime_hours * 3600
    common = dict(max_age=max_age, path="/", secure=s.secure_cookies, samesite=s.cookie_samesite)
    response.set_cookie(SESSION_COOKIE, token, httponly=True, **common)
    response.set_cookie(CSRF_COOKIE, csrf, httponly=False, **common)  # read by the frontend


def clear_session_cookies(response: Response) -> None:
    s = get_settings()
    for name, http_only in ((SESSION_COOKIE, True), (CSRF_COOKIE, False)):
        response.delete_cookie(name, path="/", secure=s.secure_cookies, httponly=http_only, samesite=s.cookie_samesite)

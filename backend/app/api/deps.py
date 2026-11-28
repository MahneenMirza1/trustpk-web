"""Shared FastAPI dependencies: authentication, role checks and CSRF protection.

The backend is the security boundary. Every protected endpoint depends on one of:
  require_user   any logged-in, verified, active account
  require_admin  an admin session, or the X-Admin-Token header for scripts/automation
State-changing requests (POST/PUT/PATCH/DELETE) made with a session cookie must also send the
session's CSRF token in the X-CSRF-Token header.
"""

import secrets
from dataclasses import dataclass

from fastapi import Depends, Header, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.database import get_db
from app.models.user import ROLE_ADMIN, User, UserSession
from app.services.auth.rate_limit import client_ip
from app.services.auth.security import constant_time_equals, hash_token
from app.services.auth.service import ClientInfo
from app.services.auth.sessions import CSRF_HEADER, SESSION_COOKIE, resolve_session

SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


@dataclass
class Principal:
    user: User
    session: UserSession


def client_info(request: Request) -> ClientInfo:
    return ClientInfo(ip=client_ip(request), user_agent=request.headers.get("user-agent"))


def _check_csrf(request: Request, session: UserSession) -> None:
    if request.method in SAFE_METHODS:
        return
    sent = request.headers.get(CSRF_HEADER, "")
    if not sent or not constant_time_equals(hash_token(sent), session.csrf_hash):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Missing or invalid CSRF token. Refresh the page and try again.")


def optional_principal(request: Request, db: Session = Depends(get_db)) -> Principal | None:
    """The logged-in account, or None. Applies the CSRF check whenever a session is used."""
    session = resolve_session(db, request.cookies.get(SESSION_COOKIE))
    if session is None:
        return None
    _check_csrf(request, session)
    return Principal(session.user, session)


def require_user(principal: Principal | None = Depends(optional_principal)) -> Principal:
    if principal is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Please log in to continue.")
    return principal


def is_admin_token(token: str | None) -> bool:
    """True when `token` matches ADMIN_API_TOKEN (always False when the token is not configured)."""
    expected = get_settings().admin_api_token
    return bool(expected and token and secrets.compare_digest(token, expected))


def require_admin(
    principal: Principal | None = Depends(optional_principal),
    x_admin_token: str | None = Header(None),
) -> str:
    """Admin-only guard. A logged-in non-admin gets 403; anyone else 401."""
    if principal is not None and principal.user.role == ROLE_ADMIN:
        return f"admin:{principal.user.id}"
    if is_admin_token(x_admin_token):  # header-only, so it is not exposed to CSRF
        return "admin:token"
    if principal is not None:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Administrator access required.")
    raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Administrator login required.")


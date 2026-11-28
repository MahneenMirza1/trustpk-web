"""Admin-only user management (/api/admin/users) and authentication history.

Deliberately limited: admins can view accounts and activate/deactivate ordinary users. Roles cannot be
changed over the API at all, so no request can escalate privileges; administrators are created only
with the controlled CLI (python -m app.services.auth.create_admin).
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.api.deps import client_info, require_admin
from app.db.database import get_db
from app.models.user import ROLE_ADMIN, AuthEvent, User, UserSession
from app.schemas.auth import AdminUserOut, AuthEventOut
from app.services.auth.service import ClientInfo, record_event
from app.services.auth.sessions import revoke_all_sessions, utcnow

router = APIRouter(prefix="/api/admin/users", tags=["Admin: Users"])


def _out(db: Session, user: User) -> AdminUserOut:
    active = db.scalar(select(func.count()).select_from(UserSession).where(
        UserSession.user_id == user.id, UserSession.revoked_at.is_(None), UserSession.expires_at > utcnow())) or 0
    return AdminUserOut(id=user.id, email=user.email, full_name=user.full_name, role=user.role,
                        is_verified=user.is_verified, created_at=user.created_at, last_login_at=user.last_login_at,
                        is_active=user.is_active, failed_login_count=user.failed_login_count,
                        locked_until=user.locked_until, active_sessions=active)


@router.get("", response_model=list[AdminUserOut])
def list_users(q: str | None = Query(None, max_length=100), role: str | None = Query(None, pattern="^(user|admin)$"),
               limit: int = Query(200, ge=1, le=500), db: Session = Depends(get_db), _=Depends(require_admin)):
    stmt = select(User).order_by(User.created_at.desc()).limit(limit)
    if q and q.strip():
        like = f"%{q.strip().lower()}%"
        stmt = stmt.where(or_(User.email.like(like), func.lower(User.full_name).like(like)))
    if role:
        stmt = stmt.where(User.role == role)
    return [_out(db, u) for u in db.scalars(stmt).all()]


@router.get("/auth-events", response_model=list[AuthEventOut])
def auth_events(user_id: int | None = None, limit: int = Query(100, ge=1, le=500),
                db: Session = Depends(get_db), _=Depends(require_admin)):
    stmt = select(AuthEvent).order_by(AuthEvent.id.desc()).limit(limit)
    if user_id is not None:
        stmt = stmt.where(AuthEvent.user_id == user_id)
    return db.scalars(stmt).all()


def _set_active(db: Session, user_id: int, active: bool, actor: str, client: ClientInfo) -> AdminUserOut:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found.")
    if user.role == ROLE_ADMIN:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Administrator accounts are managed with the admin CLI.")
    user.is_active = active
    if not active:
        revoke_all_sessions(db, user.id)
    record_event(db, "admin_activate" if active else "admin_deactivate", True, client, user, detail=actor)
    db.commit()
    return _out(db, user)


@router.post("/{user_id}/deactivate", response_model=AdminUserOut)
def deactivate(user_id: int, db: Session = Depends(get_db), actor: str = Depends(require_admin),
               client: ClientInfo = Depends(client_info)):
    """Block an account and sign it out everywhere."""
    return _set_active(db, user_id, False, actor, client)


@router.post("/{user_id}/activate", response_model=AdminUserOut)
def activate(user_id: int, db: Session = Depends(get_db), actor: str = Depends(require_admin),
             client: ClientInfo = Depends(client_info)):
    return _set_active(db, user_id, True, actor, client)

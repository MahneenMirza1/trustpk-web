"""Authentication endpoints (/api/auth). Business rules live in app/services/auth/service.py."""

from fastapi import APIRouter, BackgroundTasks, Depends, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import Principal, client_info, require_user
from app.db.database import get_db
from app.models.user import ROLE_ADMIN, ROLE_USER, UserSession
from app.schemas.auth import (
    ChangePasswordRequest,
    EmailOnly,
    LoginRequest,
    MessageResponse,
    ResendCodeRequest,
    ResetPasswordRequest,
    SessionOut,
    SignupRequest,
    UpdateProfileRequest,
    UserOut,
    VerifyEmailRequest,
)
from app.services.auth import service
from app.services.auth.service import ClientInfo, record_event
from app.services.auth.sessions import (
    aware,
    clear_session_cookies,
    revoke_all_sessions,
    revoke_session,
    set_session_cookies,
    utcnow,
)

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


def _no_store(response: Response) -> None:
    response.headers["Cache-Control"] = "no-store"


# ------------------------------------------------------------------ public
@router.post("/signup", response_model=MessageResponse, status_code=status.HTTP_202_ACCEPTED)
def signup(body: SignupRequest, bg: BackgroundTasks, db: Session = Depends(get_db),
           client: ClientInfo = Depends(client_info)):
    """Register a User account (never an admin). Sends a 6-digit verification code by email."""
    return MessageResponse(message=service.signup(db, body, client, bg))


@router.post("/verify-email", response_model=MessageResponse)
def verify_email(body: VerifyEmailRequest, db: Session = Depends(get_db), client: ClientInfo = Depends(client_info)):
    service.verify_email(db, body, client)
    return MessageResponse(message="Your email is verified. You can now log in.")


@router.post("/resend-code", response_model=MessageResponse, status_code=status.HTTP_202_ACCEPTED)
def resend_code(body: ResendCodeRequest, bg: BackgroundTasks, db: Session = Depends(get_db),
                client: ClientInfo = Depends(client_info)):
    return MessageResponse(message=service.resend_code(db, body, client, bg))


def _login(body: LoginRequest, role: str, response: Response, db: Session, client: ClientInfo) -> UserOut:
    user, token, csrf = service.login(db, body, client, role)
    set_session_cookies(response, token, csrf)
    _no_store(response)
    return UserOut.model_validate(user)


@router.post("/login", response_model=UserOut)
def login(body: LoginRequest, response: Response, db: Session = Depends(get_db),
          client: ClientInfo = Depends(client_info)):
    """User portal login. Administrator accounts must use /api/auth/admin/login."""
    return _login(body, ROLE_USER, response, db, client)


@router.post("/admin/login", response_model=UserOut)
def admin_login(body: LoginRequest, response: Response, db: Session = Depends(get_db),
                client: ClientInfo = Depends(client_info)):
    """Administrator portal login. User accounts are rejected with the same generic error."""
    return _login(body, ROLE_ADMIN, response, db, client)


@router.post("/forgot-password", response_model=MessageResponse, status_code=status.HTTP_202_ACCEPTED)
def forgot_password(body: EmailOnly, bg: BackgroundTasks, db: Session = Depends(get_db),
                    client: ClientInfo = Depends(client_info)):
    return MessageResponse(message=service.forgot_password(db, body.email, client, bg))


@router.post("/reset-password", response_model=MessageResponse)
def reset_password(body: ResetPasswordRequest, bg: BackgroundTasks, db: Session = Depends(get_db),
                   client: ClientInfo = Depends(client_info)):
    service.reset_password(db, body, client, bg)
    return MessageResponse(message="Your password has been reset. Log in with your new password.")


# ------------------------------------------------------------------ authenticated
@router.get("/me", response_model=UserOut)
def me(response: Response, principal: Principal = Depends(require_user)):
    _no_store(response)
    return UserOut.model_validate(principal.user)


@router.patch("/me", response_model=UserOut)
def update_me(body: UpdateProfileRequest, principal: Principal = Depends(require_user), db: Session = Depends(get_db)):
    principal.user.full_name = body.full_name
    db.commit()
    return UserOut.model_validate(principal.user)


@router.post("/change-password", response_model=MessageResponse)
def change_password(body: ChangePasswordRequest, bg: BackgroundTasks, principal: Principal = Depends(require_user),
                    db: Session = Depends(get_db), client: ClientInfo = Depends(client_info)):
    service.change_password(db, principal.user, principal.session, body, client, bg)
    return MessageResponse(message="Password changed. Other devices have been signed out.")


@router.get("/sessions", response_model=list[SessionOut])
def list_sessions(principal: Principal = Depends(require_user), db: Session = Depends(get_db)):
    now = utcnow()
    rows = db.scalars(select(UserSession).where(UserSession.user_id == principal.user.id,
                                                UserSession.revoked_at.is_(None))
                      .order_by(UserSession.last_seen_at.desc())).all()
    return [SessionOut(id=s.id, created_at=s.created_at, last_seen_at=s.last_seen_at, expires_at=s.expires_at,
                       ip_address=s.ip_address, user_agent=s.user_agent, current=s.id == principal.session.id)
            for s in rows if aware(s.expires_at) > now]


@router.post("/logout", response_model=MessageResponse)
def logout(response: Response, principal: Principal = Depends(require_user), db: Session = Depends(get_db),
           client: ClientInfo = Depends(client_info)):
    revoke_session(db, principal.session)
    record_event(db, "logout", True, client, principal.user)
    db.commit()
    clear_session_cookies(response)
    return MessageResponse(message="You have been logged out.")


@router.post("/logout-all", response_model=MessageResponse)
def logout_all(response: Response, principal: Principal = Depends(require_user), db: Session = Depends(get_db),
               client: ClientInfo = Depends(client_info)):
    count = revoke_all_sessions(db, principal.user.id)
    record_event(db, "logout_all", True, client, principal.user, detail=f"{count} sessions")
    db.commit()
    clear_session_cookies(response)
    return MessageResponse(message="You have been logged out on all devices.")

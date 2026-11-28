"""Authentication & authorisation: signup, OTP, login, sessions, CSRF, password recovery, RBAC,
rate limiting, account-enumeration resistance and the admin CLI."""

import re
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import Settings
from app.db.database import Base, get_db
from app.main import app
from app.models import government_scheme
from app.models.user import AuthEvent, OtpCode, User, UserSession
from app.services.auth import create_admin as create_admin_module
from app.services.auth.email import outbox
from app.services.auth.rate_limit import limiter
from app.services.auth.sessions import CSRF_COOKIE, SESSION_COOKIE, utcnow

PASSWORD = "Str0ngPassword"
TABLES = [User.__table__, UserSession.__table__, OtpCode.__table__, AuthEvent.__table__,
          *(t.__table__ for t in (government_scheme.GovernmentScheme, government_scheme.SchemeChangeLog,
                                  government_scheme.SchemeReviewItem, government_scheme.SchemeSyncLog))]


@pytest.fixture()
def env(monkeypatch):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(bind=engine, tables=TABLES)
    Session = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    db = Session()
    app.dependency_overrides[get_db] = lambda: db
    monkeypatch.setattr(create_admin_module, "engine", engine)
    monkeypatch.setattr(create_admin_module, "SessionLocal", Session)
    limiter.reset()
    outbox.clear()
    yield db
    app.dependency_overrides.clear()
    db.close()


def new_client() -> TestClient:
    return TestClient(app)


def last_code(email: str) -> str:
    msg = next(m for m in reversed(outbox) if m.to == email)
    return re.search(r"\b(\d{6})\b", msg.body).group(1)


def csrf(client: TestClient) -> dict:
    return {"X-CSRF-Token": client.cookies.get(CSRF_COOKIE)}


def signup(client, email="ali@example.com", name="Ali Khan", password=PASSWORD):
    return client.post("/api/auth/signup", json={"full_name": name, "email": email, "password": password})


def register_verified(client, email="ali@example.com"):
    assert signup(client, email).status_code == 202
    assert client.post("/api/auth/verify-email", json={"email": email, "code": last_code(email)}).status_code == 200


def login(client, email="ali@example.com", password=PASSWORD, portal="login"):
    return client.post(f"/api/auth/{portal}", json={"email": email, "password": password})


def make_admin(email="admin@example.com"):
    create_admin_module.create_or_update_admin(email, "Site Admin", PASSWORD)


# ----------------------------------------------------------------- signup & storage
def test_signup_creates_unverified_user_with_hashed_secrets(env):
    c = new_client()
    r = signup(c, email="  Ali@Example.COM ")
    assert r.status_code == 202
    user = env.scalar(select(User))
    assert (user.email, user.role, user.is_verified) == ("ali@example.com", "user", False)
    assert user.password_hash.startswith("$argon2id$") and PASSWORD not in user.password_hash
    code = last_code("ali@example.com")
    otp = env.scalar(select(OtpCode))
    assert code not in otp.code_hash and len(otp.code_hash) == 64  # stored as HMAC digest only


def test_signup_cannot_request_admin_role(env):
    c = new_client()
    r = c.post("/api/auth/signup", json={"full_name": "Eve", "email": "eve@example.com", "password": PASSWORD,
                                         "role": "admin"})
    assert r.status_code == 422
    assert env.scalar(select(User)) is None


@pytest.mark.parametrize("payload", [
    {"full_name": "<script>x</script>", "email": "a@example.com", "password": PASSWORD},
    {"full_name": "Ali Khan", "email": "not-an-email", "password": PASSWORD},
    {"full_name": "Ali Khan", "email": "a@example.com", "password": "short1"},
    {"full_name": "Ali Khan", "email": "a@example.com", "password": "nodigitshere"},
])
def test_signup_validates_input(env, payload):
    assert new_client().post("/api/auth/signup", json=payload).status_code == 422


def test_duplicate_signup_is_prevented_without_revealing_it(env):
    c = new_client()
    register_verified(c)
    outbox.clear()
    r = signup(c, email="ALI@example.com", name="Someone Else", password="An0therPassword")
    assert r.status_code == 202 and r.json() == signup(new_client(), "fresh@example.com").json()
    assert env.query(User).filter(User.email == "ali@example.com").count() == 1
    owner_mail = [m for m in outbox if m.to == "ali@example.com"]
    assert len(owner_mail) == 1 and "already have one" in owner_mail[0].body  # notice, not a code
    assert login(c).status_code == 200  # original password untouched


# ----------------------------------------------------------------- OTP rules
def test_login_requires_verified_email(env):
    c = new_client()
    signup(c)
    r = login(c)
    assert r.status_code == 403 and r.json()["detail"]["code"] == "email_not_verified"
    assert c.cookies.get(SESSION_COOKIE) is None


def test_otp_is_single_use(env):
    c = new_client()
    signup(c)
    code = last_code("ali@example.com")
    assert c.post("/api/auth/verify-email", json={"email": "ali@example.com", "code": code}).status_code == 200
    assert c.post("/api/auth/verify-email", json={"email": "ali@example.com", "code": code}).status_code == 400


def test_otp_attempt_limit_burns_the_code(env):
    c = new_client()
    signup(c)
    code = last_code("ali@example.com")
    wrong = "000000" if code != "000000" else "111111"
    for _ in range(5):
        assert c.post("/api/auth/verify-email", json={"email": "ali@example.com", "code": wrong}).status_code == 400
    assert c.post("/api/auth/verify-email", json={"email": "ali@example.com", "code": code}).status_code == 400


def test_otp_expires(env):
    c = new_client()
    signup(c)
    code = last_code("ali@example.com")
    otp = env.scalar(select(OtpCode))
    otp.expires_at = utcnow() - timedelta(seconds=1)
    env.commit()
    assert c.post("/api/auth/verify-email", json={"email": "ali@example.com", "code": code}).status_code == 400


def test_resend_cooldown_and_old_code_invalidated(env):
    c = new_client()
    signup(c)
    first = last_code("ali@example.com")
    c.post("/api/auth/resend-code", json={"email": "ali@example.com"})
    assert len(outbox) == 1  # still cooling down: nothing new sent
    otp = env.scalar(select(OtpCode))
    otp.created_at = utcnow() - timedelta(minutes=2)
    env.commit()
    c.post("/api/auth/resend-code", json={"email": "ali@example.com"})
    assert len(outbox) == 2
    second = last_code("ali@example.com")
    if first != second:
        assert c.post("/api/auth/verify-email", json={"email": "ali@example.com", "code": first}).status_code == 400
    assert c.post("/api/auth/verify-email", json={"email": "ali@example.com", "code": second}).status_code == 200


# ----------------------------------------------------------------- login, sessions, CSRF
def test_login_sets_secure_cookie_and_me_works(env):
    c = new_client()
    register_verified(c)
    r = login(c)
    assert r.status_code == 200 and r.json()["email"] == "ali@example.com" and "password_hash" not in r.json()
    cookies = r.headers.get_list("set-cookie")
    session_cookie = next(h for h in cookies if h.startswith(SESSION_COOKIE))
    csrf_cookie = next(h for h in cookies if h.startswith(CSRF_COOKIE))
    assert "HttpOnly" in session_cookie and "SameSite=lax" in session_cookie
    assert "HttpOnly" not in csrf_cookie
    assert c.get("/api/auth/me").json()["role"] == "user"
    assert env.scalar(select(UserSession)).token_hash != c.cookies.get(SESSION_COOKIE)  # only the hash is stored


def test_protected_endpoints_require_login(env):
    c = new_client()
    assert c.get("/api/auth/me").status_code == 401
    assert c.post("/api/auth/logout").status_code == 401


def test_state_changing_requests_require_csrf_token(env):
    c = new_client()
    register_verified(c)
    login(c)
    assert c.patch("/api/auth/me", json={"full_name": "New Name"}).status_code == 403
    assert c.patch("/api/auth/me", json={"full_name": "New Name"},
                   headers={"X-CSRF-Token": "forged"}).status_code == 403
    assert c.patch("/api/auth/me", json={"full_name": "New Name"}, headers=csrf(c)).json()["full_name"] == "New Name"


def test_logout_revokes_the_session_server_side(env):
    c = new_client()
    register_verified(c)
    login(c)
    stolen = c.cookies.get(SESSION_COOKIE)
    assert c.post("/api/auth/logout", headers=csrf(c)).status_code == 200
    attacker = new_client()
    attacker.cookies.set(SESSION_COOKIE, stolen)
    assert attacker.get("/api/auth/me").status_code == 401  # replaying the old cookie fails


@pytest.mark.parametrize("field", ["last_seen_at", "expires_at"])
def test_sessions_expire_when_idle_or_too_old(env, field):
    c = new_client()
    register_verified(c)
    login(c)
    session = env.scalar(select(UserSession))
    setattr(session, field, utcnow() - timedelta(days=2) if field == "last_seen_at" else utcnow() - timedelta(seconds=1))
    env.commit()
    assert c.get("/api/auth/me").status_code == 401


def test_logout_all_signs_out_every_device(env):
    a, b = new_client(), new_client()
    register_verified(a)
    login(a)
    login(b)
    assert len(a.get("/api/auth/sessions").json()) == 2
    a.post("/api/auth/logout-all", headers=csrf(a))
    assert b.get("/api/auth/me").status_code == 401


# ----------------------------------------------------------------- brute force & enumeration
def test_wrong_password_and_unknown_email_get_identical_errors(env):
    c = new_client()
    register_verified(c)
    wrong = login(c, password="Wr0ngPassword")
    unknown = login(c, email="nobody@example.com")
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json() == {"detail": "Invalid email or password."}


def test_account_locks_after_repeated_failures(env):
    c = new_client()
    register_verified(c)
    for _ in range(5):
        assert login(c, password="Wr0ngPassword").status_code == 401
    assert login(c).status_code == 429  # even the right password is refused while locked
    assert env.scalar(select(User)).locked_until is not None


def test_lockout_looks_the_same_for_unknown_emails(env):
    c = new_client()
    for _ in range(5):
        login(c, email="ghost@example.com", password="Wr0ngPassword")
    r = login(c, email="ghost@example.com", password="Wr0ngPassword")
    assert r.status_code == 429


def test_password_recovery_responses_do_not_reveal_accounts(env):
    c = new_client()
    register_verified(c)
    known = c.post("/api/auth/forgot-password", json={"email": "ali@example.com"})
    unknown = c.post("/api/auth/forgot-password", json={"email": "nobody@example.com"})
    assert known.status_code == unknown.status_code == 202 and known.json() == unknown.json()


def test_signup_is_rate_limited_per_ip(env):
    c = new_client()
    codes = [signup(c, email=f"user{i}@example.com").status_code for i in range(6)]
    assert codes == [202] * 5 + [429]


def test_injection_style_input_is_handled_safely(env):
    c = new_client()
    register_verified(c)
    r = login(c, email="ali@example.com' OR '1'='1", password="x' OR '1'='1")
    assert r.status_code in (401, 422)
    assert login(c, email="x'--@example.com", password="anything1").status_code == 401  # parameterised query


# ----------------------------------------------------------------- password reset & change
def test_reset_password_flow(env):
    a, b = new_client(), new_client()
    register_verified(a)
    login(b)  # another device stays logged in until the reset
    outbox.clear()
    a.post("/api/auth/forgot-password", json={"email": "ali@example.com"})
    code = last_code("ali@example.com")
    body = {"email": "ali@example.com", "code": code, "new_password": "N3wPassword!"}
    assert a.post("/api/auth/reset-password", json=body).status_code == 200
    assert a.post("/api/auth/reset-password", json=body).status_code == 400  # single use
    assert b.get("/api/auth/me").status_code == 401  # all sessions revoked
    assert login(a).status_code == 401
    assert login(a, password="N3wPassword!").status_code == 200


def test_reset_with_wrong_code_fails(env):
    c = new_client()
    register_verified(c)
    c.post("/api/auth/forgot-password", json={"email": "ali@example.com"})
    r = c.post("/api/auth/reset-password", json={"email": "ali@example.com", "code": "999999" if last_code("ali@example.com") != "999999" else "888888",
                                                 "new_password": "N3wPassword!"})
    assert r.status_code == 400


def test_change_password_keeps_current_session_only(env):
    a, b = new_client(), new_client()
    register_verified(a)
    login(a)
    login(b)
    bad = a.post("/api/auth/change-password", json={"current_password": "Wr0ng1234", "new_password": "N3wPassword!"},
                 headers=csrf(a))
    assert bad.status_code == 400
    ok = a.post("/api/auth/change-password", json={"current_password": PASSWORD, "new_password": "N3wPassword!"},
                headers=csrf(a))
    assert ok.status_code == 200
    assert a.get("/api/auth/me").status_code == 200 and b.get("/api/auth/me").status_code == 401


# ----------------------------------------------------------------- RBAC
def test_user_cannot_reach_admin_endpoints(env):
    c = new_client()
    register_verified(c)
    login(c)
    assert c.get("/api/admin/users").status_code == 403
    assert c.get("/api/admin/schemes/stats").status_code == 403
    assert new_client().get("/api/admin/users").status_code == 401  # anonymous


def test_portals_are_separate(env):
    make_admin()
    c = new_client()
    register_verified(c)
    assert login(c, portal="admin/login").status_code == 401  # user on admin portal
    assert login(c, email="admin@example.com").status_code == 401  # admin on user portal
    assert login(c, email="admin@example.com", portal="admin/login").json()["role"] == "admin"


def test_admin_session_access_and_csrf(env):
    make_admin()
    c = new_client()
    login(c, email="admin@example.com", portal="admin/login")
    assert c.get("/api/admin/users").status_code == 200
    assert c.get("/api/admin/schemes/stats").status_code == 200
    user = new_client()
    register_verified(user, "victim@example.com")
    uid = env.scalar(select(User).where(User.email == "victim@example.com")).id
    assert c.post(f"/api/admin/users/{uid}/deactivate").status_code == 403  # no CSRF token
    assert c.post(f"/api/admin/users/{uid}/deactivate", headers=csrf(c)).json()["is_active"] is False


def test_deactivation_signs_user_out_and_blocks_login(env):
    make_admin()
    admin, user = new_client(), new_client()
    login(admin, email="admin@example.com", portal="admin/login")
    register_verified(user)
    login(user)
    uid = env.scalar(select(User).where(User.email == "ali@example.com")).id
    admin.post(f"/api/admin/users/{uid}/deactivate", headers=csrf(admin))
    assert user.get("/api/auth/me").status_code == 401
    r = login(user)
    assert r.status_code == 403 and r.json()["detail"]["code"] == "account_inactive"


def test_admins_cannot_be_modified_over_the_api(env):
    make_admin()
    c = new_client()
    login(c, email="admin@example.com", portal="admin/login")
    admin_id = env.scalar(select(User).where(User.email == "admin@example.com")).id
    assert c.post(f"/api/admin/users/{admin_id}/deactivate", headers=csrf(c)).status_code == 403


def test_auth_history_is_recorded(env):
    c = new_client()
    register_verified(c)
    login(c, password="Wr0ngPassword")
    login(c)
    events = {(e.event, e.success) for e in env.scalars(select(AuthEvent))}
    assert {("signup", True), ("verify_email", True), ("login:user", False), ("login:user", True)} <= events


# ----------------------------------------------------------------- admin CLI & config
def test_create_admin_cli_rules(env):
    make_admin()
    admin = env.scalar(select(User).where(User.email == "admin@example.com"))
    assert (admin.role, admin.is_verified) == ("admin", True)
    register_verified(new_client(), "bob@example.com")
    with pytest.raises(SystemExit):
        create_admin_module.create_or_update_admin("bob@example.com", "Bob", PASSWORD)  # no silent promotion
    create_admin_module.create_or_update_admin("bob@example.com", "Bob", PASSWORD, promote=True)
    env.expire_all()
    assert env.scalar(select(User).where(User.email == "bob@example.com")).role == "admin"
    with pytest.raises(ValueError):
        create_admin_module.create_or_update_admin("weak@example.com", "Weak", "short")


def test_role_column_rejects_unknown_roles(env):
    from sqlalchemy.exc import IntegrityError
    env.add(User(email="x@example.com", full_name="X", password_hash="h", role="superuser"))
    with pytest.raises(IntegrityError):
        env.commit()
    env.rollback()


def test_production_refuses_unsafe_settings():
    with pytest.raises(RuntimeError):
        Settings(environment="production", secret_key="", email_backend="console").validate_auth_settings()
    Settings(environment="production", secret_key="x" * 40, email_backend="smtp", smtp_host="smtp.example.com",
             smtp_from="noreply@example.com").validate_auth_settings()


@pytest.mark.parametrize("value,env_name,expected", [("", "development", False), ("", "production", True),
                                                     ("true", "development", True)])
def test_cookie_secure_blank_means_automatic(monkeypatch, value, env_name, expected):
    monkeypatch.setenv("COOKIE_SECURE", value)
    monkeypatch.setenv("ENVIRONMENT", env_name)
    assert Settings().secure_cookies is expected


def test_successful_login_resets_failure_count(env):
    """Failures before a successful login must not count towards the next lockout."""
    c = new_client()
    register_verified(c)
    for _ in range(4):
        login(c, password="Wr0ngPassword")
    assert login(c).status_code == 200
    assert [login(c, password="Wr0ngPassword").status_code for _ in range(5)] == [401] * 5
    assert login(c).status_code == 429  # locked only after 5 consecutive failures


def test_incomplete_smtp_settings_are_reported():
    broken = Settings(email_backend="smtp", smtp_host="smtp.gmail.com", smtp_from="a@b.co", smtp_username="a@b.co")
    assert "SMTP_PASSWORD" in broken.smtp_problems()[0]
    assert Settings(email_backend="console").smtp_problems() == []

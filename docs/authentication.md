# Authentication & Authorisation

TrustPK uses server-side sessions in HttpOnly cookies, email OTP verification, and two roles: **User** and
**Admin**. The backend enforces every rule. The frontend's route guards only improve the experience.

## Workflows

### Sign up and verify

```text
/signup ── POST /api/auth/signup ──► account created (role=user, unverified) ──► 6-digit code emailed
   │                                   (same 202 response whether or not the email already exists)
   ▼
/verify-email ── POST /api/auth/verify-email ──► is_verified = true ──► /login
                 "Resend code" ── POST /api/auth/resend-code  (60 s cooldown)
```

* Public signup always creates `role = user`. The request schema rejects unknown fields, so a
  `"role": "admin"` field returns 422.
* Duplicate emails are prevented by a unique index on the normalised (lower-case) email. Signing up again
  with a registered address sends the owner a notice instead of a code, and returns the same response.
* Login is refused (`403 email_not_verified`) until the email is verified. The login page then sends the
  user to the verify page and requests a fresh code.

### Log in and log out

```text
/login        ── POST /api/auth/login        ──► users only
/admin/login  ── POST /api/auth/admin/login  ──► admins only
        ▼
Set-Cookie: trustpk_session (HttpOnly) + trustpk_csrf (readable)  ──► /dashboard or /admin
        ▼
POST /api/auth/logout (one device) · POST /api/auth/logout-all (every device)
```

Each portal accepts only its own role. Using the wrong portal returns the generic "Invalid email or
password", so the response does not reveal that the account exists with another role.

### Forgot / reset password

```text
/forgot-password ── POST /api/auth/forgot-password ──► reset code emailed (same 202 for unknown emails)
/reset-password  ── POST /api/auth/reset-password  ──► new password set, ALL sessions revoked,
                                                       "password changed" notice emailed ──► /login
```

### Signed-in account

`/dashboard` (users) and `/profile` (both roles): edit name, change password (other sessions are
signed out), see active sessions, log out everywhere. `/admin` (admins): Schemes, Scholarships and
**Users** (list accounts, activate/deactivate users, recent authentication activity).

### Creating administrators

Administrators can **only** be created on the server:

```bash
docker compose exec backend python -m app.services.auth.create_admin --email admin@example.com --name "Site Admin"
# prompts twice for the password (hidden). Non-interactive: -e ADMIN_INITIAL_PASSWORD=...
```

Re-running the command for an existing admin resets that admin's password and signs out their sessions.
An existing *user* account is promoted only with `--promote`. The API cannot change roles at all, and
admins cannot deactivate other admins through it.

## API endpoints

| Method | Path | Auth | Purpose |
| --- | --- | --- | --- |
| POST | `/api/auth/signup` | public | Register a user, email a code (202, generic) |
| POST | `/api/auth/verify-email` | public | Verify email with the 6-digit code |
| POST | `/api/auth/resend-code` | public | Resend a `verify_email` or `reset_password` code (202, generic) |
| POST | `/api/auth/login` | public | User login, sets session cookies |
| POST | `/api/auth/admin/login` | public | Admin login, sets session cookies |
| POST | `/api/auth/forgot-password` | public | Email a reset code (202, generic) |
| POST | `/api/auth/reset-password` | public | Reset password with the code |
| GET | `/api/auth/me` | session | Current account |
| PATCH | `/api/auth/me` | session + CSRF | Update full name |
| POST | `/api/auth/change-password` | session + CSRF | Change password (other sessions revoked) |
| GET | `/api/auth/sessions` | session | Active sessions |
| POST | `/api/auth/logout` | session + CSRF | End this session |
| POST | `/api/auth/logout-all` | session + CSRF | End every session |
| GET | `/api/admin/users` | admin | List accounts (`q`, `role`, `limit`) |
| GET | `/api/admin/users/auth-events` | admin | Authentication history |
| POST | `/api/admin/users/{id}/deactivate` · `/activate` | admin + CSRF | Block / unblock a user (deactivation signs them out) |
| * | `/api/admin/schemes/*`, `/api/admin/scholarships/*` | admin | Existing admin APIs, now accept the admin session |

"Admin" means an admin session cookie, or the `X-Admin-Token` header (only if `ADMIN_API_TOKEN` is set;
intended for scripts). A logged-in user gets 403 on admin endpoints, and an anonymous caller gets 401.

## Database schema

Tables are created on startup by SQLAlchemy (`backend/app/models/user.py`).

**users**
| Column | Notes |
| --- | --- |
| `id` | PK |
| `email` | `varchar(254)`, **unique index**, `CHECK (email = lower(email))` |
| `full_name` | `varchar(100)`, validated and sanitised |
| `password_hash` | Argon2id hash (never the password) |
| `role` | `CHECK (role IN ('user','admin'))`, indexed, default `user` |
| `is_verified`, `email_verified_at` | email verification state |
| `is_active` | admins can deactivate users |
| `failed_login_count` (`CHECK >= 0`), `locked_until` | brute-force lockout, persisted |
| `last_login_at`, `password_changed_at`, `created_at`, `updated_at` | timestamps (timezone-aware) |

**user_sessions** – `user_id` FK→users (`ON DELETE CASCADE`, indexed), `token_hash` (SHA-256, **unique**),
`csrf_hash`, `ip_address`, `user_agent`, `created_at`, `last_seen_at`, `expires_at` (indexed), `revoked_at`.

**otp_codes** – `user_id` FK→users (`CASCADE`), `purpose` (`CHECK IN ('verify_email','reset_password')`),
`code_hash` (HMAC-SHA256), `attempts` (`CHECK >= 0`), `created_at`, `expires_at`, `consumed_at`;
index `(user_id, purpose, created_at)`.

**auth_events** – `user_id` FK→users (`ON DELETE SET NULL`), `event`, `success`, `email`, `ip_address`,
`user_agent`, `detail`, `created_at`; index `(user_id, created_at)`. Records signups, verifications,
logins (success and failure, with reason), code sends, resets, password changes, logouts and admin actions.

## Security measures

| Threat | Control |
| --- | --- |
| Password theft from DB | Argon2id (RFC 9106: 64 MiB, 3 iterations, 4 lanes), automatic rehash on login when parameters change |
| OTP theft from DB | Codes stored as HMAC-SHA256(SECRET_KEY, user, purpose, code); 6 digits from `secrets` |
| OTP guessing | 10-minute expiry, 5 attempts then the code is burnt, single use, a new code invalidates the old one, 60 s resend cooldown, per-IP and per-email rate limits |
| Brute-force login | Account lockout after 5 consecutive failures (15 min, stored in DB) + per-IP (30/15 min) and per-email (5 failures/15 min) limits |
| Account enumeration | Identical responses for signup, resend and forgot-password; generic login error; dummy Argon2 check for unknown emails; emails sent in the background so timing does not differ; lockout and rate limit share the same message |
| Session hijacking | 256-bit random token in an **HttpOnly** cookie (`SameSite=Lax`, `Secure` in production); only its SHA-256 hash is stored; 2 h idle timeout, 24 h absolute lifetime; revoked on logout, logout-all, password change/reset and deactivation |
| CSRF | Per-session CSRF token, sent in the `X-CSRF-Token` header and checked against the session's hash for every state-changing request; SameSite cookies; JSON-only API; CORS limited to `FRONTEND_URL` |
| Privilege escalation | Role fixed to `user` at signup (unknown fields rejected); no API changes roles; admins created only by CLI; separate login endpoints; `require_admin` on every admin route; DB check constraint on `role` |
| SQL injection | SQLAlchemy parameterised queries only; strict input validation |
| XSS | React escaping (no `dangerouslySetInnerHTML`); names restricted to safe characters; session cookie not readable by JavaScript |
| Clickjacking / sniffing | `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy`, `Permissions-Policy`; HSTS in production |
| Open redirects | `?next=` only accepts same-site relative paths |
| Misconfiguration | In production the backend refuses to start without a 32+ char `SECRET_KEY`, SMTP email and secure cookies |

**Limitations to know:**
* Rate limits are kept in process memory (fine for the single backend process here). With several
  workers or servers, move them to a shared store such as Redis. Account lockout is already in the database.
* Behind a reverse proxy, run uvicorn with `--proxy-headers` so the real client IP is used.
* If the frontend and API are deployed on different sites (different registrable domains), set
  `COOKIE_SAMESITE=none` and serve both over HTTPS.

## Environment variables

| Variable | Default | Purpose |
| --- | --- | --- |
| `SECRET_KEY` | *(none)* | **Required in production** (32+ random chars). Keys the OTP hashes. `python -c "import secrets; print(secrets.token_urlsafe(48))"` |
| `SESSION_LIFETIME_HOURS` | 24 | Absolute session lifetime |
| `SESSION_IDLE_MINUTES` | 120 | Inactivity timeout |
| `COOKIE_SECURE` | auto | Blank means on in production only. Set `true` whenever served over HTTPS |
| `COOKIE_SAMESITE` | lax | `lax` / `strict` / `none` |
| `OTP_TTL_MINUTES` | 10 | Code lifetime |
| `OTP_MAX_ATTEMPTS` | 5 | Wrong guesses before a code is burnt |
| `OTP_RESEND_COOLDOWN_SECONDS` | 60 | Minimum time between codes |
| `LOGIN_MAX_FAILURES` | 5 | Consecutive failures before lockout |
| `LOGIN_LOCKOUT_MINUTES` | 15 | Lockout duration |
| `EMAIL_BACKEND` | console | `console` (codes printed in the backend log; development only), `smtp`, `memory` (tests) |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_SECURITY` | –, 587, starttls | SMTP server; `SMTP_SECURITY` = `starttls` / `ssl` / `none` |
| `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM` | – | SMTP credentials and sender address |
| `ADMIN_API_TOKEN` | *(empty)* | Optional `X-Admin-Token` for scripts calling admin APIs |

**Gmail example:** `EMAIL_BACKEND=smtp`, `SMTP_HOST=smtp.gmail.com`, `SMTP_PORT=587`,
`SMTP_SECURITY=starttls`, `SMTP_USERNAME`/`SMTP_FROM` = your address, `SMTP_PASSWORD` = a
16-character Google *app password* (needs 2-step verification on the account).

**Reading codes during development:** with `EMAIL_BACKEND=console`, run `docker compose logs -f backend`
and look for `[DEV EMAIL]`.

## Tests

`backend/tests/test_auth.py` (41 tests) covers signup and storage of hashed secrets, role-injection
rejection, input validation, duplicate prevention, OTP single use, expiry, attempt limit and resend
cooldown, cookie flags, CSRF enforcement, logout replay, idle and absolute expiry, logout-all, generic
errors, lockout, enumeration resistance, rate limiting, injection-style input, reset and change password,
RBAC (user→admin 403, anonymous 401, separate portals), deactivation, auth history, the admin CLI, the DB
role constraint, and production config checks.

```bash
cd backend && .venv/Scripts/python -m pytest tests/test_auth.py
```

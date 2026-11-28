"""Controlled creation of administrator accounts. Admins can never be created through the public API.

Run on the server (inside the backend container):

    docker compose exec backend python -m app.services.auth.create_admin --email admin@example.com --name "Site Admin"

The password is read from a hidden prompt (asked twice). For non-interactive setups, set
ADMIN_INITIAL_PASSWORD in the environment instead. Re-running for an existing admin resets that
admin's password and signs out their sessions. An existing *user* account is only promoted with
the explicit --promote flag.
"""

import argparse
import getpass
import os
import sys

from pydantic import ValidationError
from sqlalchemy import select

from app.db.database import Base, SessionLocal, engine
from app.models.user import ROLE_ADMIN, User
from app.schemas.auth import check_password, clean_name, normalise_email
from app.services.auth.security import hash_password
from app.services.auth.sessions import revoke_all_sessions, utcnow


def _read_password() -> str:
    env = os.environ.get("ADMIN_INITIAL_PASSWORD")
    if env:
        return env
    first = getpass.getpass("Admin password: ")
    if first != getpass.getpass("Repeat password: "):
        raise SystemExit("Passwords do not match.")
    return first


def create_or_update_admin(email: str, name: str, password: str, promote: bool = False) -> str:
    """Create (or reset) an admin account. Returns a human-readable summary."""
    email, name, password = normalise_email(email), clean_name(name), check_password(password)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        user = db.scalar(select(User).where(User.email == email))
        now = utcnow()
        if user is None:
            db.add(User(email=email, full_name=name, password_hash=hash_password(password), role=ROLE_ADMIN,
                        is_verified=True, email_verified_at=now, password_changed_at=now))
            result = f"Created administrator {email}."
        elif user.role != ROLE_ADMIN and not promote:
            raise SystemExit(f"{email} is an existing user account. Re-run with --promote to make it an admin.")
        else:
            was_admin = user.role == ROLE_ADMIN
            user.role, user.full_name, user.password_hash = ROLE_ADMIN, name, hash_password(password)
            user.is_verified, user.is_active = True, True
            user.email_verified_at = user.email_verified_at or now
            user.password_changed_at, user.failed_login_count, user.locked_until = now, 0, None
            revoke_all_sessions(db, user.id)
            result = f"{'Reset password for' if was_admin else 'Promoted'} administrator {email}; sessions signed out."
        db.commit()
        return result
    finally:
        db.close()


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Create or reset a TrustPK administrator account.")
    parser.add_argument("--email", required=True)
    parser.add_argument("--name", default="TrustPK Administrator")
    parser.add_argument("--promote", action="store_true", help="allow promoting an existing user account")
    args = parser.parse_args(argv)
    try:
        print(create_or_update_admin(args.email, args.name, _read_password(), args.promote))
    except (ValueError, ValidationError) as exc:
        sys.exit(f"Error: {exc}")


if __name__ == "__main__":
    main()

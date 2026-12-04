"""One-time signup confirmation codes, emailed to the address the person signed up with."""

import hashlib
import hmac
import secrets
import smtplib
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage

from app.core.config import get_settings

CODE_TTL = timedelta(minutes=15)
RESEND_WAIT = timedelta(seconds=60)


def generate_code() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def hash_code(code: str) -> str:
    secret = get_settings().jwt_secret.encode()
    return hmac.new(secret, code.encode(), hashlib.sha256).hexdigest()


def codes_match(code: str, code_hash: str | None) -> bool:
    if not code_hash:
        return False
    return hmac.compare_digest(hash_code(code), code_hash)


def expiry_from_now() -> datetime:
    return datetime.now(timezone.utc) + CODE_TTL


def resend_is_too_soon(expires_at: datetime | None) -> bool:
    if expires_at is None:
        return False
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    sent_at = expires_at - CODE_TTL
    return datetime.now(timezone.utc) < sent_at + RESEND_WAIT


class EmailDeliveryError(Exception):
    """The confirmation email could not be handed to the mail server."""


def send_confirmation_code(to_email: str, code: str) -> None:
    """Send the code to the signup address. One site mailbox sends every user's email."""
    settings = get_settings()
    if not all([settings.smtp_host, settings.smtp_username, settings.smtp_password, settings.smtp_from]):
        raise EmailDeliveryError(
            "The website mailbox is not set yet, so the confirmation code cannot be emailed."
        )

    message = EmailMessage()
    message["Subject"] = "Your TrustPK confirmation code"
    message["From"] = settings.smtp_from
    message["To"] = to_email
    message.set_content(
        f"Your TrustPK confirmation code is {code}.\n\n"
        "Enter this code on the TrustPK page to finish creating your account. "
        "It expires in 15 minutes.\n\n"
        "If you did not sign up, you can ignore this email.\n"
    )

    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=20) as smtp:
            smtp.ehlo()
            if settings.smtp_use_tls:
                smtp.starttls()
                smtp.ehlo()
            smtp.login(settings.smtp_username, settings.smtp_password)
            smtp.send_message(message)
    except (OSError, smtplib.SMTPException) as exc:
        raise EmailDeliveryError("The confirmation email could not be sent. Try again in a moment.") from exc

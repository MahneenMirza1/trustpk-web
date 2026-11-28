"""Outbound email for OTP codes and security notices (standard-library smtplib, no extra dependency).

Backends (EMAIL_BACKEND):
  smtp     real delivery; required in production
  console  development only: the message is written to the backend log
  memory   tests: messages are kept in `outbox`
"""

import logging
import smtplib
import ssl
from dataclasses import dataclass
from email.message import EmailMessage

from app.core.config import get_settings
from app.core.tls import ssl_context

logger = logging.getLogger(__name__)


@dataclass
class SentEmail:
    to: str
    subject: str
    body: str


outbox: list[SentEmail] = []  # memory backend only


def send_email(to: str, subject: str, body: str) -> None:
    """Deliver one plain-text email. Errors are logged, never raised to the caller (it runs in the
    background so responses look the same whether or not an account exists)."""
    settings = get_settings()
    backend = settings.email_backend
    try:
        if backend == "memory":
            outbox.append(SentEmail(to, subject, body))
        elif backend == "console":
            if settings.is_production:
                raise RuntimeError("console email backend is not allowed in production")
            logger.warning("[DEV EMAIL] To: %s | Subject: %s\n%s", to, subject, body)
        elif backend == "smtp":
            _send_smtp(to, subject, body)
        else:
            raise RuntimeError(f"Unknown EMAIL_BACKEND: {backend!r}")
    except Exception:
        logger.exception("Failed to send email '%s'", subject)


def _send_smtp(to: str, subject: str, body: str) -> None:
    s = get_settings()
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = s.smtp_from, to, subject
    msg.set_content(body)
    context: ssl.SSLContext = ssl_context()
    if s.smtp_security == "ssl":
        server: smtplib.SMTP = smtplib.SMTP_SSL(s.smtp_host, s.smtp_port, timeout=20, context=context)
    else:
        server = smtplib.SMTP(s.smtp_host, s.smtp_port, timeout=20)
    with server:
        if s.smtp_security == "starttls":
            server.starttls(context=context)
        if s.smtp_username:
            server.login(s.smtp_username, s.smtp_password)
        server.send_message(msg)


# ------------------------------------------------------------------ message templates
def otp_email(name: str, code: str, purpose: str, minutes: int) -> tuple[str, str]:
    if purpose == "reset_password":
        subject = "Your TrustPK password reset code"
        intro = "We received a request to reset your TrustPK password."
        ignore = "If you did not ask to reset your password, you can ignore this email. Your password stays the same."
    else:
        subject = "Verify your TrustPK account"
        intro = "Welcome to TrustPK. Use this code to verify your email address."
        ignore = "If you did not create a TrustPK account, you can ignore this email."
    body = (f"Hello {name},\n\n{intro}\n\n    {code}\n\n"
            f"The code expires in {minutes} minutes and can be used once. Never share it with anyone; "
            f"TrustPK staff will never ask for it.\n\n{ignore}\n\nTrustPK")
    return subject, body


def account_exists_email(name: str) -> tuple[str, str]:
    return ("TrustPK sign-up attempt",
            f"Hello {name},\n\nSomeone tried to create a TrustPK account with this email address, but you "
            "already have one. If it was you, log in or use 'Forgot password'. If not, no action is needed.\n\nTrustPK")


def password_changed_email(name: str) -> tuple[str, str]:
    return ("Your TrustPK password was changed",
            f"Hello {name},\n\nThe password for your TrustPK account was just changed and all other sessions "
            "were signed out. If you did not do this, reset your password immediately.\n\nTrustPK")


def main() -> None:
    """Send one test email synchronously and show the real error, if any.

        docker compose exec backend python -m app.services.auth.email --to you@example.com
    """
    import argparse

    parser = argparse.ArgumentParser(description="Send a TrustPK test email to check SMTP settings.")
    parser.add_argument("--to", required=True)
    to = parser.parse_args().to
    s = get_settings()
    print(f"EMAIL_BACKEND={s.email_backend}  SMTP_HOST={s.smtp_host or '-'}:{s.smtp_port}  "
          f"SMTP_SECURITY={s.smtp_security}  SMTP_USERNAME={s.smtp_username or '-'}  "
          f"SMTP_PASSWORD={'set' if s.smtp_password else 'MISSING'}  SMTP_FROM={s.smtp_from or '-'}")
    if s.email_backend != "smtp":
        raise SystemExit("EMAIL_BACKEND is not 'smtp', so no real email is sent. Set EMAIL_BACKEND=smtp in .env.")
    try:
        _send_smtp(to, "TrustPK test email", "Your TrustPK email settings work. You can delete this message.")
    except smtplib.SMTPAuthenticationError:
        raise SystemExit("Login refused by the mail server. For Gmail, SMTP_PASSWORD must be a 16-character "
                         "App Password (not your normal password), and SMTP_USERNAME your full Gmail address.")
    except Exception as exc:  # show the real cause
        raise SystemExit(f"Sending failed: {type(exc).__name__}: {exc}")
    print(f"Sent. Check the inbox (and Spam folder) of {to}.")


if __name__ == "__main__":
    main()

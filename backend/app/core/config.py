"""Environment-based application settings."""

import logging
from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    database_url: str = "postgresql://postgres:changeme@db:5432/trustpk"
    backend_port: int = 8000
    frontend_url: str = "http://localhost:3000"
    environment: str = "development"
    app_name: str = "TrustPK API"
    job_update_interval_hours: int = 12
    enable_job_scheduler: bool = True

    # Government Schemes module
    enable_scheme_scheduler: bool = True
    scheme_update_interval_days: int = 7
    # Shared secret for /api/admin/* endpoints. Admin API is disabled when empty.
    admin_api_token: str = ""

    # Scholarships module
    enable_scholarship_scheduler: bool = True
    scholarship_update_interval_days: int = 7
    embedding_backend: str = "fastembed"  # fastembed | hashing
    embedding_cache_dir: str = "/app/.fastembed_cache"

    # Authentication
    # Keys the OTP hashes. Required (32+ chars) in production; generate with:
    #   python -c "import secrets; print(secrets.token_urlsafe(48))"
    secret_key: str = ""
    session_lifetime_hours: int = 24      # absolute lifetime of a login session
    session_idle_minutes: int = 120       # session ends after this much inactivity
    cookie_secure: bool | None = None     # None -> Secure cookies only in production
    cookie_samesite: str = "lax"          # lax | strict | none (none requires HTTPS)
    otp_ttl_minutes: int = 10
    otp_max_attempts: int = 5
    otp_resend_cooldown_seconds: int = 60
    login_max_failures: int = 5           # consecutive failures before the account is locked
    login_lockout_minutes: int = 15

    # Email delivery for OTP codes: console (development only) | smtp | memory (tests)
    email_backend: str = "console"
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from: str = ""
    smtp_security: str = "starttls"       # starttls | ssl | none

    @field_validator("cookie_secure", mode="before")
    @classmethod
    def _blank_is_auto(cls, value):
        return None if isinstance(value, str) and not value.strip() else value

    @property
    def cors_origins(self) -> list[str]:
        """Allowed CORS origins derived from FRONTEND_URL."""
        origins = [origin.strip() for origin in self.frontend_url.split(",") if origin.strip()]
        return origins or ["http://localhost:3000"]

    @property
    def is_production(self) -> bool:
        return self.environment.strip().lower() == "production"

    @property
    def secure_cookies(self) -> bool:
        return self.is_production if self.cookie_secure is None else self.cookie_secure

    def smtp_problems(self) -> list[str]:
        if self.email_backend != "smtp":
            return []
        missing = [name for name, value in (("SMTP_HOST", self.smtp_host), ("SMTP_FROM", self.smtp_from),
                                            ("SMTP_USERNAME", self.smtp_username), ("SMTP_PASSWORD", self.smtp_password))
                   if not value]
        return [f"EMAIL_BACKEND=smtp but {', '.join(missing)} not set; emails cannot be sent"] if missing else []

    def validate_auth_settings(self) -> None:
        """Refuse to start in production with unsafe authentication settings; warn about broken email."""
        for problem in self.smtp_problems():
            logging.getLogger(__name__).error(problem)
        if not self.is_production:
            return
        problems = []
        if len(self.secret_key) < 32:
            problems.append("SECRET_KEY must be set to a random value of at least 32 characters")
        if self.email_backend != "smtp" or not (self.smtp_host and self.smtp_from):
            problems.append("EMAIL_BACKEND=smtp with SMTP_HOST and SMTP_FROM is required")
        if not self.secure_cookies:
            problems.append("COOKIE_SECURE must not be false in production")
        if problems:
            raise RuntimeError("Unsafe production configuration: " + "; ".join(problems))


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()

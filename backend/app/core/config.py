"""Environment-based application settings."""

from functools import lru_cache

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
    jwt_secret: str = "trustpk-dev-jwt-secret-change-me"
    jwt_expire_minutes: int = 60 * 24
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from: str = ""
    smtp_use_tls: bool = True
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

    # Hybrid verification (news, websites, schemes)
    enable_verification_scheduler: bool = True
    verification_update_interval_hours: int = 12
    # Optional local checkpoint. Leave empty to use the built-in language and embedding check.
    verification_xlm_model: str = ""

    @property
    def cors_origins(self) -> list[str]:
        """Allowed CORS origins derived from FRONTEND_URL."""
        origins = [origin.strip() for origin in self.frontend_url.split(",") if origin.strip()]
        return origins or ["http://localhost:3000"]


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()

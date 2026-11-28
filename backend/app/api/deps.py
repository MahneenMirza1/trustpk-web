"""Shared FastAPI dependencies for the API routers."""

import secrets

from fastapi import Header, HTTPException, status

from app.core.config import get_settings


def is_admin_token(token: str | None) -> bool:
    """True when `token` matches the configured ADMIN_API_TOKEN (always False when admin is disabled)."""
    expected = get_settings().admin_api_token
    return bool(expected and token and secrets.compare_digest(token, expected))


def require_admin(x_admin_token: str | None = Header(None)) -> str:
    """Guard for /api/admin/* endpoints. The admin API is disabled when ADMIN_API_TOKEN is empty."""
    if not get_settings().admin_api_token:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Admin API disabled. Set ADMIN_API_TOKEN on the backend.")
    if not is_admin_token(x_admin_token):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid admin token.")
    return "admin"

"""Security utilities — authentication, headers, rate limiting, audit logging."""

from __future__ import annotations

import hmac
import logging
import time
from typing import Optional

from fastapi import Depends, HTTPException, Request, Security
from fastapi.security import APIKeyHeader
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

from shared.config import get_settings

logger = logging.getLogger(__name__)
audit_logger = logging.getLogger("audit")

# ── API Key Authentication ─────────────────────────────────────────────────

_api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


async def require_api_key(
    api_key: Optional[str] = Security(_api_key_header),
) -> str:
    """Validate the X-API-Key header against the configured secret.

    If API_SECRET_KEY is not set (empty string), authentication is disabled
    to allow easy local development and demo usage.
    """
    settings = get_settings()

    # If no key is configured, auth is disabled (dev/demo mode)
    if not settings.api_secret_key:
        return "anonymous"

    if not api_key:
        raise HTTPException(
            status_code=401,
            detail="Missing API key. Provide X-API-Key header.",
        )

    if not hmac.compare_digest(api_key, settings.api_secret_key):
        raise HTTPException(status_code=403, detail="Invalid API key.")

    return api_key


# ── Security Headers Middleware ────────────────────────────────────────────

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Add standard security headers to every response."""

    async def dispatch(self, request: Request, call_next):
        response: Response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        response.headers["Cache-Control"] = "no-store"
        # HSTS only makes sense behind TLS; downstream reverse proxy should add it
        return response


# ── Audit Logging ──────────────────────────────────────────────────────────

def audit_log(
    action: str,
    *,
    request: Request,
    detail: str = "",
    api_key: str = "anonymous",
) -> None:
    """Emit a structured audit log entry."""
    client_ip = request.client.host if request.client else "unknown"
    audit_logger.info(
        "AUDIT action=%s ip=%s method=%s path=%s key=%s detail=%s",
        action,
        client_ip,
        request.method,
        request.url.path,
        api_key[:8] + "..." if len(api_key) > 8 else api_key,
        detail,
    )

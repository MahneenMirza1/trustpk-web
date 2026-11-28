"""In-memory sliding-window rate limiter.

The backend runs as a single process, so process memory is shared by every request. With several
workers or servers, replace this with a shared store such as Redis; the call sites stay the same.
Account lockout (users.failed_login_count / locked_until) is stored in the database and is unaffected.
"""

import threading
import time
from collections import deque
from dataclasses import dataclass

from fastapi import HTTPException, Request, status

TOO_MANY_ATTEMPTS = "Too many attempts. Please wait and try again."


@dataclass(frozen=True)
class Limit:
    max_requests: int
    window_seconds: int


# Per-scope limits. "ip" keys protect against one client spraying many accounts; "email" keys
# protect one account against many clients.
LIMITS: dict[str, Limit] = {
    "login:ip": Limit(30, 15 * 60),
    "login:email": Limit(5, 15 * 60),      # matches the account lockout threshold
    "signup:ip": Limit(5, 60 * 60),
    "otp_verify:ip": Limit(20, 15 * 60),
    "otp_verify:email": Limit(10, 15 * 60),
    "otp_send:ip": Limit(10, 60 * 60),
    "otp_send:email": Limit(5, 60 * 60),
    "password_reset:ip": Limit(10, 60 * 60),
    "password_change:user": Limit(10, 60 * 60),
}


class RateLimiter:
    def __init__(self):
        self._hits: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def hit(self, scope: str, key: str) -> None:
        """Record one request; raise 429 (with Retry-After) once the scope's limit is exceeded."""
        self._apply(scope, key, record=True)

    def check(self, scope: str, key: str) -> None:
        """Raise 429 if the limit is already reached, without recording (pair with hit() on failure)."""
        self._apply(scope, key, record=False)

    def _apply(self, scope: str, key: str, record: bool) -> None:
        limit = LIMITS[scope]
        now = time.monotonic()
        bucket_key = f"{scope}|{key}"
        with self._lock:
            hits = self._hits.setdefault(bucket_key, deque())
            while hits and hits[0] <= now - limit.window_seconds:
                hits.popleft()
            if len(hits) >= limit.max_requests:
                retry = int(hits[0] + limit.window_seconds - now) + 1
                raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, TOO_MANY_ATTEMPTS,
                                    headers={"Retry-After": str(retry)})
            if not record:
                return
            hits.append(now)
            if len(self._hits) > 50_000:  # bound memory: drop buckets with no recent hits
                cutoff = now - max(lim.window_seconds for lim in LIMITS.values())
                for k in [k for k, v in self._hits.items() if not v or v[-1] < cutoff]:
                    del self._hits[k]

    def clear(self, scope: str, key: str) -> None:
        """Forget a key's history (e.g. failed logins after a successful one)."""
        with self._lock:
            self._hits.pop(f"{scope}|{key}", None)

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


limiter = RateLimiter()


def client_ip(request: Request) -> str:
    """Direct peer address. Behind a reverse proxy, configure uvicorn --proxy-headers instead of
    trusting X-Forwarded-For here, which any client can forge."""
    return request.client.host if request.client else "unknown"

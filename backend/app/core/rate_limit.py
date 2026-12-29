# app/core/rate_limit.py

"""
Fixed-window rate limits kept in Redis, so every API process shares them.

Each rule counts hits per identifier (client IP, user id or email) in a
window of `window_seconds`; past `limit` the request gets 429 with a
Retry-After header until the window ends.

The client IP is request.client.host. Behind a proxy or load balancer, run
uvicorn with --proxy-headers --forwarded-allow-ips=<proxy IPs> so it is the
real client and not the proxy; X-Forwarded-For is never read here, since a
client can set it to anything.

If Redis cannot be reached the request is let through and a warning is
logged: an outage of the limiter should not take login down with it.
"""

import hashlib
import logging
import math
import os
from dataclasses import dataclass
from functools import lru_cache
from typing import Annotated, Any

from fastapi import Depends, HTTPException, Request, status
from redis import Redis
from redis.exceptions import RedisError

from app.core.auth import get_current_user
from app.schemas.user import CurrentUser

logger = logging.getLogger(__name__)

KEY_PREFIX = "ratelimit"

# INCR and EXPIRE in one step: a key can never be left without a TTL, which
# would block its identifier for good. Returns [hits, seconds left].
_HIT_SCRIPT = """
local hits = redis.call('INCR', KEYS[1])
if redis.call('TTL', KEYS[1]) < 0 then
    redis.call('EXPIRE', KEYS[1], ARGV[1])
end
return {hits, redis.call('TTL', KEYS[1])}
"""


@lru_cache(maxsize=1)
def get_redis() -> Redis:
    return Redis.from_url(
        os.getenv("REDIS_URL", "redis://localhost:6379"),
        socket_connect_timeout=0.5,
        socket_timeout=0.5,
    )


def _too_many_requests(retry_after: int) -> HTTPException:
    minutes = math.ceil(retry_after / 60)
    wait = f"{minutes} minuto{'s' if minutes != 1 else ''}" if retry_after > 60 else f"{retry_after} segundos"
    return HTTPException(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        detail=f"Demasiadas solicitudes. Vuelve a intentarlo en {wait}.",
        headers={"Retry-After": str(retry_after)},
    )


@dataclass(frozen=True)
class RateLimit:
    scope: str
    limit: int
    window_seconds: int

    def _key(self, identifier: str) -> str:
        # Hashed so emails and IPs are not stored in Redis in the clear
        digest = hashlib.sha256(identifier.encode()).hexdigest()[:32]
        return f"{KEY_PREFIX}:{self.scope}:{digest}"

    def hit(self, identifier: str) -> None:
        """Count one request for `identifier`; raise 429 once over the limit."""
        try:
            hits, ttl = get_redis().eval(
                _HIT_SCRIPT, 1, self._key(identifier), self.window_seconds
            )
        except RedisError:
            logger.warning("Rate limit %s skipped: Redis unavailable", self.scope, exc_info=True)
            return
        if int(hits) > self.limit:
            raise _too_many_requests(max(int(ttl), 1))


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


class _ByIP:
    def __init__(self, rule: RateLimit):
        self.rate_limit = rule

    def __call__(self, request: Request) -> None:
        self.rate_limit.hit(client_ip(request))


class _ByUser:
    def __init__(self, rule: RateLimit):
        self.rate_limit = rule

    def __call__(self, current_user: Annotated[CurrentUser, Depends(get_current_user)]) -> None:
        self.rate_limit.hit(str(current_user.id))


def limit_by_ip(rule: RateLimit) -> Any:
    """Dependency counting the request against the client's IP."""
    return Depends(_ByIP(rule))


def limit_by_user(rule: RateLimit) -> Any:
    """Dependency counting the request against the signed-in user."""
    return Depends(_ByUser(rule))


# ---------------------------------------------------------------------------
# Rules
# ---------------------------------------------------------------------------

# Every account gets free tokens, so sign-ups from one IP are kept few
REGISTER_PER_IP = RateLimit("auth:register:ip", limit=5, window_seconds=60 * 60)
# Password guessing: across accounts from one IP, and against one account
# from many IPs. The per-email rule also lets anyone hold an account's login
# off for at most its window, a trade-off accepted for the protection.
LOGIN_PER_IP = RateLimit("auth:login:ip", limit=20, window_seconds=5 * 60)
LOGIN_PER_EMAIL = RateLimit("auth:login:email", limit=10, window_seconds=15 * 60)
# Account deletion checks the password too
DELETE_ACCOUNT_PER_USER = RateLimit("users:delete:user", limit=5, window_seconds=15 * 60)
# Each generation calls a paid AI provider
CREATE_PORTRAIT_PER_USER = RateLimit("portraits:create:user", limit=10, window_seconds=10 * 60)
UPLOAD_PRESIGN_PER_USER = RateLimit("uploads:presign:user", limit=30, window_seconds=10 * 60)
# The frontend polls a running job every second; this leaves room for a few tabs
GET_JOB_PER_USER = RateLimit("jobs:get:user", limit=300, window_seconds=60)

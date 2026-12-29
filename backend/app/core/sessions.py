# app/core/sessions.py

"""
Server-side sessions kept in Redis.

The browser holds only a random session id in an HttpOnly cookie; what it
stands for lives in Redis:

    session:<hash of id>      hash  user_id, email, created_at
    user_sessions:<user_id>   set   hashes of that user's sessions

A session lasts IDLE_TTL after its last use, and never more than MAX_AGE
after login. Every authenticated request moves the idle deadline forward,
so someone using the app (or waiting on a generation, which polls every
second) is never signed out mid-way.

Redis stores only a hash of each id, so its data alone cannot be used to
sign in. Deleting the key ends the session at once: logout, account
deletion, or signing a user out everywhere.

Unlike the rate limits, sessions fail closed: if Redis cannot be reached,
requests that need a sign-in get 503 rather than being let through.
"""

import hashlib
import logging
import secrets
import time
from dataclasses import dataclass

from fastapi import HTTPException, status
from redis import Redis
from redis.exceptions import RedisError

from app.core.valkey import get_redis

logger = logging.getLogger(__name__)

IDLE_TTL = 7 * 24 * 60 * 60
MAX_AGE = 30 * 24 * 60 * 60

_SESSION_PREFIX = "session:"
_USER_INDEX_PREFIX = "user_sessions:"


@dataclass(frozen=True)
class SessionData:
    user_id: int
    email: str
    created_at: int


def _now() -> int:
    return int(time.time())


def _digest(session_id: str) -> str:
    return hashlib.sha256(session_id.encode()).hexdigest()


def _session_key(digest: str) -> str:
    return _SESSION_PREFIX + digest


def _user_index_key(user_id: int) -> str:
    return f"{_USER_INDEX_PREFIX}{user_id}"


def _members(redis: Redis, key: str) -> list[str]:
    # The client decodes responses, so members are str
    return [str(m) for m in redis.smembers(key)]


def _unavailable() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="Servicio no disponible. Inténtalo de nuevo en unos minutos.",
    )


def create_session(user_id: int, email: str) -> str:
    """Start a session for the user and return its id, for the cookie."""
    session_id = secrets.token_urlsafe(32)
    digest = _digest(session_id)
    index_key = _user_index_key(user_id)
    redis = get_redis()
    try:
        # Drop the index's entries for sessions that have since expired
        stale = [d for d in _members(redis, index_key) if not redis.exists(_session_key(d))]
        pipe = redis.pipeline()
        pipe.hset(
            _session_key(digest),
            mapping={"user_id": user_id, "email": email, "created_at": _now()},
        )
        pipe.expire(_session_key(digest), IDLE_TTL)
        if stale:
            pipe.srem(index_key, *stale)
        pipe.sadd(index_key, digest)
        # No session of this user outlives MAX_AGE, so neither does the index
        pipe.expire(index_key, MAX_AGE)
        pipe.execute()
    except RedisError:
        logger.exception("Could not create a session for user_id=%s", user_id)
        raise _unavailable()
    return session_id


def get_session(session_id: str) -> SessionData | None:
    """The session behind this id, renewed for IDLE_TTL; None if it has ended."""
    key = _session_key(_digest(session_id))
    redis = get_redis()
    try:
        data = redis.hgetall(key)
        if not data:
            return None
        session = SessionData(
            user_id=int(data["user_id"]),
            email=str(data["email"]),
            created_at=int(data["created_at"]),
        )
        left_until_max_age = session.created_at + MAX_AGE - _now()
        if left_until_max_age <= 0:
            redis.delete(key)
            return None
        redis.expire(key, min(IDLE_TTL, left_until_max_age))
    except RedisError:
        logger.exception("Could not read a session")
        raise _unavailable()
    return session


def delete_session(session_id: str) -> None:
    """End one session (logout). Does nothing if it has already ended."""
    digest = _digest(session_id)
    redis = get_redis()
    user_id = redis.hget(_session_key(digest), "user_id")
    pipe = redis.pipeline()
    pipe.delete(_session_key(digest))
    if user_id is not None:
        pipe.srem(_user_index_key(int(user_id)), digest)
    pipe.execute()


def delete_user_sessions(user_id: int) -> None:
    """End every session of the user, on every device."""
    index_key = _user_index_key(user_id)
    redis = get_redis()
    digests = _members(redis, index_key)
    redis.delete(index_key, *(_session_key(d) for d in digests))

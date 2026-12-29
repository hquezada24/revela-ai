# app/core/valkey.py

import os
from functools import lru_cache

from redis import Redis


@lru_cache(maxsize=1)
def get_redis() -> Redis:
    """The API's Redis client (sessions and rate limits), made on first use."""
    return Redis.from_url(
        os.getenv("REDIS_URL", "redis://localhost:6379"),
        decode_responses=True,
        socket_connect_timeout=0.5,
        socket_timeout=0.5,
    )

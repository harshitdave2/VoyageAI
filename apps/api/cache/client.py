"""
Redis connection pool and client factory.

A single ConnectionPool is created at module import time and shared
across all requests. Each request gets a lightweight Redis client that
borrows a connection from the pool for the duration of its operation.

This avoids the overhead of creating a new connection per request while
keeping the per-request client pattern that FastAPI dependencies expect.
"""

import redis.asyncio as aioredis

from config import settings

# ---------------------------------------------------------------------------
# Module-level connection pool
# ---------------------------------------------------------------------------
# The pool is created once at startup. decode_responses=True means all
# Redis responses are returned as Python strings rather than bytes.
_redis_pool: aioredis.ConnectionPool = aioredis.ConnectionPool.from_url(
    settings.redis_url,
    decode_responses=True,
    max_connections=50,
)


def get_redis_client() -> aioredis.Redis:
    """
    Return a Redis client backed by the shared connection pool.

    Call this inside a FastAPI dependency (get_redis in dependencies.py)
    so the client is closed after each request, returning the connection
    to the pool.
    """
    return aioredis.Redis(connection_pool=_redis_pool)


async def close_redis_pool() -> None:
    """
    Drain and close the connection pool.

    Called during application shutdown (lifespan in main.py).
    After this, no further Redis operations are possible.
    """
    await _redis_pool.aclose()

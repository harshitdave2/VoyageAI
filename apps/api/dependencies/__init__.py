"""Dependencies package — re-exports for clean imports."""

# get_db and get_redis are defined in the flat dependencies.py file at the
# api root. Because Python resolves the package (this directory) before the
# flat file, we import those two functions directly from their source modules
# to avoid a circular import.

from db.session import AsyncSessionLocal
from sqlalchemy.ext.asyncio import AsyncSession
from collections.abc import AsyncGenerator


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Yield a SQLAlchemy async session — re-exported from this package."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def get_redis():
    """Yield a Redis client — re-exported from this package."""
    from cache.client import get_redis_client
    client = get_redis_client()
    try:
        yield client
    finally:
        await client.aclose()


from dependencies.auth import get_current_user, get_optional_user, require_role  # noqa: E402

__all__ = [
    "get_db",
    "get_redis",
    "get_current_user",
    "get_optional_user",
    "require_role",
]

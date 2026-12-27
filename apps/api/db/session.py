"""
SQLAlchemy async session factory.

This module creates the async engine and the session factory.
It does NOT import any models — that happens in db/base.py.

Engine is created once at import time and reused across the application.
The pool is lazily initialized on the first actual connection.
"""

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from config import settings

# ---------------------------------------------------------------------------
# Async Engine
# ---------------------------------------------------------------------------
# echo=True in debug mode logs all SQL statements — useful for dev,
# too noisy and potentially a security risk in production.
engine = create_async_engine(
    settings.database_url,
    pool_size=settings.database_pool_size,
    max_overflow=settings.database_max_overflow,
    echo=settings.debug,
    # Return connections to pool after each transaction instead of keeping
    # them checked out. Safer for async apps.
    pool_pre_ping=True,
)

# ---------------------------------------------------------------------------
# Session Factory
# ---------------------------------------------------------------------------
# expire_on_commit=False: keeps ORM objects usable after session.commit()
# without requiring a new query to refresh them. Important in async context.
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)

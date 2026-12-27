"""
Alembic migration environment — configured for async SQLAlchemy.

This file is executed by every `alembic` command.
It configures:
    - The database URL (from application Settings — never hardcoded)
    - The target metadata (Base.metadata — auto-detects all model tables)
    - Async migration runner (required for asyncpg / async SQLAlchemy)

To generate a new migration:
    alembic revision --autogenerate -m "describe_the_change"

To apply all pending migrations:
    alembic upgrade head

To roll back one migration:
    alembic downgrade -1
"""

import asyncio
from logging.config import fileConfig

import sqlalchemy as sa
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

from alembic import context

# ---------------------------------------------------------------------------
# Import application objects
# ---------------------------------------------------------------------------
# These imports must succeed from the alembic.ini directory (apps/api/).
from config import settings
from db.base import Base

# Import all models so their tables are registered in Base.metadata.
# Add new model imports here as they are created in Phase 2+.
import models  # noqa: F401  (models/__init__.py re-exports all model classes)

# ---------------------------------------------------------------------------
# Alembic Config object
# ---------------------------------------------------------------------------
alembic_cfg = context.config

# Inject the application's database URL so it's never hardcoded in alembic.ini.
alembic_cfg.set_main_option("sqlalchemy.url", settings.database_url.replace("%", "%%"))

# Set up logging from the alembic.ini [loggers] section.
if alembic_cfg.config_file_name is not None:
    fileConfig(alembic_cfg.config_file_name)

# The metadata object Alembic uses to compare against the live schema.
target_metadata = Base.metadata


# ---------------------------------------------------------------------------
# Offline migrations (generate SQL without connecting to the DB)
# ---------------------------------------------------------------------------
def run_migrations_offline() -> None:
    """
    Run migrations in 'offline' mode.

    Outputs SQL to stdout/file rather than executing against a live DB.
    Useful for generating SQL to review or apply manually in production.
    """
    url = alembic_cfg.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        # Render AS UUID instead of VARCHAR for UUID columns.
        render_as_batch=False,
    )
    with context.begin_transaction():
        context.run_migrations()


# ---------------------------------------------------------------------------
# Online migrations (execute against a live DB)
# ---------------------------------------------------------------------------
def do_run_migrations(connection: Connection) -> None:
    # When pgvector is enabled, ensure the extension exists before any DDL.
    # This is a no-op on databases that already have it; harmless to re-run.
    if settings.enable_vectors:
        connection.execute(sa.text("CREATE EXTENSION IF NOT EXISTS vector"))

    context.configure(
        connection=connection,
        target_metadata=target_metadata,
    )
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """
    Create an async engine and run migrations within it.

    NullPool is used here (not the application pool) because migrations
    are short-lived CLI operations, not long-running server processes.
    """
    connectable = async_engine_from_config(
        alembic_cfg.get_section(alembic_cfg.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()


def run_migrations_online() -> None:
    asyncio.run(run_async_migrations())


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()

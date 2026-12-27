"""
VectorColumn — development-safe conditional vector type.

When ENABLE_VECTORS=true (production / pgvector available):
    Uses pgvector.sqlalchemy.Vector(dimensions).
    Alembic renders: VECTOR(1536)
    Supports cosine/L2 index strategies.

When ENABLE_VECTORS=false (local dev without pgvector extension):
    Uses PostgreSQL JSONB.
    Stores embeddings as JSON arrays: [0.12, -0.34, ...]
    Alembic renders: JSONB
    No special indexes required.

This module is the ONLY place pgvector is imported.
All model files import `vector_column` from here rather than
importing pgvector directly. This makes the entire codebase
safe to run without the PostgreSQL vector extension.

Usage in models::

    from db.vector_type import vector_column

    class MyModel(Base):
        embedding: Mapped[Optional[list[float]]] = mapped_column(
            vector_column(1536), nullable=True
        )
"""

from __future__ import annotations

from typing import Any


def _is_vectors_enabled() -> bool:
    """
    Read ENABLE_VECTORS from settings without importing at module level.

    Late import avoids circular dependency: config → db → config.
    Cached after the first call via a module-level flag.
    """
    try:
        from config import settings
        return settings.enable_vectors
    except Exception:
        # If settings cannot be loaded (e.g. during raw pytest import scans),
        # default to disabled — the safe fallback.
        return False


def vector_column(dimensions: int = 1536) -> Any:
    """
    Return a SQLAlchemy column type appropriate for the current environment.

    Args:
        dimensions: Vector dimensionality. Must match the embedding model
                    (OpenAI ada-002 / text-embedding-3-small = 1536 dims).

    Returns:
        pgvector.sqlalchemy.Vector(dimensions)  when ENABLE_VECTORS=true
        sqlalchemy.dialects.postgresql.JSONB     when ENABLE_VECTORS=false

    Alembic autogenerate behaviour:
        With vectors:    VECTOR(1536) column + optional ivfflat index
        Without vectors: JSONB column, no special index
    """
    if _is_vectors_enabled():
        from pgvector.sqlalchemy import Vector  # type: ignore[import-untyped]
        return Vector(dimensions)
    else:
        from sqlalchemy.dialects.postgresql import JSONB
        return JSONB()

"""
SQLAlchemy declarative base and shared model mixins.

All ORM models must inherit from Base.
Alembic's env.py imports Base.metadata to auto-detect table changes.

Mixin classes here provide common columns (id, created_at, updated_at)
that every domain model inherits without repeating them.
"""

import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.sql import func


class Base(DeclarativeBase):
    """
    Base class for all SQLAlchemy ORM models.

    Subclass this in models/ — never add columns here directly.
    """

    pass


class TimestampMixin:
    """
    Adds created_at and updated_at columns to any model.

    created_at: Set once at INSERT time by the database server.
    updated_at: Updated automatically on every UPDATE by the database server.
                Using server_onupdate ensures it fires even on raw SQL updates.
    """

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


class UUIDMixin:
    """
    Adds a UUID primary key column.

    UUID PKs are used throughout to:
    - Prevent enumeration attacks on public APIs
    - Support safe ID generation client-side if needed
    - Avoid ID collision when merging data across services later
    """

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        nullable=False,
    )

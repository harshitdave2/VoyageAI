"""
SQLAlchemy ORM Models — AI Travel Planning Platform
====================================================

Design choices:
  - SQLAlchemy 2.0 mapped_column style throughout (type-annotated)
  - All models inherit UUIDMixin + TimestampMixin from db/base.py
  - SoftDeleteMixin added here for tables that need deleted_at
  - Async-compatible (no lazy-loaded relationships by default)
  - pgvector Vector columns declared where embeddings live
  - JSONB columns use sqlalchemy.dialects.postgresql.JSONB
  - ARRAY columns use sqlalchemy.dialects.postgresql.ARRAY
  - Enums match the PostgreSQL CREATE TYPE definitions in database_schema.md

Import order:
  Each model class is preceded by its table's ER role comment.
  The __all__ at the bottom is the canonical public surface.

Usage:
  from models import User, UserProfile, Trip, ...
"""

from __future__ import annotations

import enum
import uuid
from datetime import date, datetime, time
from decimal import Decimal
from typing import Optional

from db.vector_type import vector_column  # pgvector or JSONB fallback based on ENABLE_VECTORS
from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    SmallInteger,
    String,
    Text,
    Time,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import ARRAY, INET, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from db.base import Base, TimestampMixin, UUIDMixin


# ---------------------------------------------------------------------------
# Soft-Delete Mixin
# ---------------------------------------------------------------------------

class SoftDeleteMixin:
    """
    Adds a deleted_at nullable timestamp column.

    Row is "deleted" when deleted_at IS NOT NULL.
    All queries that should exclude deleted rows must filter:
        WHERE deleted_at IS NULL
    Partial indexes in PostgreSQL enforce this efficiently.
    """

    deleted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        default=None,
    )


# ---------------------------------------------------------------------------
# Python Enumerations (mirror PostgreSQL CREATE TYPE statements)
# ---------------------------------------------------------------------------

class UserRole(str, enum.Enum):
    USER = "user"
    PREMIUM = "premium"
    ADMIN = "admin"


class TripStatus(str, enum.Enum):
    PENDING = "pending"
    GENERATING = "generating"
    COMPLETED = "completed"
    FAILED = "failed"
    ARCHIVED = "archived"


class AccommodationStyle(str, enum.Enum):
    BUDGET = "budget"
    MID_RANGE = "mid-range"
    LUXURY = "luxury"


class TravelPace(str, enum.Enum):
    RELAXED = "relaxed"
    MODERATE = "moderate"
    PACKED = "packed"


class PriceBucket(str, enum.Enum):
    FREE = "free"
    BUDGET = "budget"
    MID_RANGE = "mid-range"
    LUXURY = "luxury"


class TransportMode(str, enum.Enum):
    TRAIN = "train"
    FLIGHT = "flight"
    BUS = "bus"
    FERRY = "ferry"
    TAXI = "taxi"
    AUTO = "auto"
    WALK = "walk"
    DRIVE = "drive"


class ItineraryItemType(str, enum.Enum):
    HOTEL_CHECKIN = "hotel_checkin"
    HOTEL_CHECKOUT = "hotel_checkout"
    RESTAURANT_MEAL = "restaurant_meal"
    ATTRACTION_VISIT = "attraction_visit"
    TRANSPORT_LEG = "transport_leg"
    FREE_TIME = "free_time"
    CUSTOM = "custom"


class AttractionCategory(str, enum.Enum):
    HERITAGE = "heritage"
    NATURE = "nature"
    ADVENTURE = "adventure"
    PHOTOGRAPHY = "photography"
    RELIGIOUS = "religious"
    MUSEUM = "museum"
    SHOPPING = "shopping"
    NIGHTLIFE = "nightlife"
    BEACH = "beach"
    HILL_STATION = "hill_station"
    WATERFALL = "waterfall"
    OTHER = "other"


class RecommendationServiceType(str, enum.Enum):
    HOTEL = "hotel"
    RESTAURANT = "restaurant"
    ATTRACTION = "attraction"
    TRANSPORT = "transport"


class TransportAvailability(str, enum.Enum):
    AVAILABLE = "available"
    LIMITED = "limited"
    WAITLIST = "waitlist"
    UNKNOWN = "unknown"


# ---------------------------------------------------------------------------
# CORE IDENTITY DOMAIN
# ---------------------------------------------------------------------------


class User(UUIDMixin, SoftDeleteMixin, Base):
    """
    Primary identity table.

    Supports both password-based auth and OAuth (Google, GitHub).
    hashed_password is NULL for OAuth-only users.
    Soft-deleted rows remain in DB for GDPR audit purposes.
    """

    __tablename__ = "users"

    # ---- Credentials --------------------------------------------------------
    email: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        unique=True,
        comment="Lowercase email; uniqueness enforced by partial index on active rows",
    )
    hashed_password: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
        comment="bcrypt hash; NULL for OAuth-only users",
    )
    full_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    avatar_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # ---- Authorization ------------------------------------------------------
    role: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=UserRole.USER.value,
        server_default="user",
    )

    # ---- Account state ------------------------------------------------------
    is_verified: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    last_login_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # ---- OAuth --------------------------------------------------------------
    oauth_provider: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True, comment="'google' | 'github' | None"
    )
    oauth_provider_id: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True, comment="Provider's user sub/ID"
    )

    # ---- Timestamps ---------------------------------------------------------
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    # ---- Relationships ------------------------------------------------------
    profile: Mapped[Optional["UserProfile"]] = relationship(
        "UserProfile", back_populates="user", uselist=False, lazy="noload"
    )
    trips: Mapped[list["Trip"]] = relationship(
        "Trip", back_populates="user", lazy="noload"
    )
    saved_trips: Mapped[list["SavedTrip"]] = relationship(
        "SavedTrip", back_populates="user", lazy="noload"
    )
    travel_history: Mapped[list["TravelHistory"]] = relationship(
        "TravelHistory", back_populates="user", lazy="noload"
    )
    refresh_tokens: Mapped[list["RefreshToken"]] = relationship(
        "RefreshToken", back_populates="user", lazy="noload"
    )

    # ---- Table args (indexes, constraints) ----------------------------------
    __table_args__ = (
        Index(
            "idx_users_email_active",
            "email",
            unique=True,
            postgresql_where="deleted_at IS NULL",
        ),
        Index(
            "idx_users_role",
            "role",
            postgresql_where="deleted_at IS NULL",
        ),
        Index(
            "idx_users_oauth",
            "oauth_provider",
            "oauth_provider_id",
            postgresql_where="oauth_provider IS NOT NULL",
        ),
        Index(
            "idx_users_last_login",
            "last_login_at",
            postgresql_ops={"last_login_at": "DESC NULLS LAST"},
            postgresql_where="deleted_at IS NULL",
        ),
        CheckConstraint("role IN ('user', 'premium', 'admin')", name="chk_users_role"),
    )

    def __repr__(self) -> str:
        return f"<User id={self.id} email={self.email!r} role={self.role!r}>"


# ---------------------------------------------------------------------------


class UserProfile(UUIDMixin, TimestampMixin, Base):
    """
    Extended travel preferences. 1:1 with users.

    Created lazily when the user completes the wizard for the first time.
    preference_embedding is a 1536-dim vector (OpenAI ada-002 dimensions)
    for future cosine-similarity personalization.
    """

    __tablename__ = "user_profiles"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )

    # ---- Dietary ------------------------------------------------------------
    dietary_restrictions: Mapped[list[str]] = mapped_column(
        ARRAY(String),
        nullable=False,
        default=list,
        server_default="{}",
        comment="['vegetarian', 'gluten-free', 'halal', 'vegan']",
    )

    # ---- Accommodation ------------------------------------------------------
    accommodation_style: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True
    )
    preferred_hotel_rating: Mapped[Optional[int]] = mapped_column(
        SmallInteger, nullable=True
    )

    # ---- Travel style -------------------------------------------------------
    pace: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    interests: Mapped[list[str]] = mapped_column(
        ARRAY(String),
        nullable=False,
        default=list,
        server_default="{}",
        comment="['photography', 'heritage', 'food', 'adventure', 'nature']",
    )
    mobility_requirements: Mapped[list[str]] = mapped_column(
        ARRAY(String),
        nullable=False,
        default=list,
        server_default="{}",
    )

    # ---- Transport ----------------------------------------------------------
    preferred_transport: Mapped[list[str]] = mapped_column(
        ARRAY(String),
        nullable=False,
        default=list,
        server_default="{}",
    )
    seat_class_preference: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True
    )

    # ---- Budget defaults ----------------------------------------------------
    default_budget_currency: Mapped[str] = mapped_column(
        String(3), nullable=False, default="INR", server_default="INR"
    )
    default_daily_budget: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(12, 2), nullable=True
    )

    # ---- Home city ----------------------------------------------------------
    home_city: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    home_city_code: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)

    # ---- Embedding (pgvector) -----------------------------------------------
    preference_embedding: Mapped[Optional[list[float]]] = mapped_column(
        vector_column(1536),
        nullable=True,
        comment="OpenAI ada-002 embedding for semantic preference matching",
    )

    # ---- Relationships ------------------------------------------------------
    user: Mapped["User"] = relationship(
        "User", back_populates="profile", lazy="noload"
    )

    __table_args__ = (
        Index("idx_user_profiles_user_id", "user_id"),
        CheckConstraint(
            "preferred_hotel_rating BETWEEN 1 AND 5",
            name="chk_user_profiles_hotel_rating",
        ),
        CheckConstraint(
            "default_daily_budget > 0",
            name="chk_user_profiles_daily_budget",
        ),
    )

    def __repr__(self) -> str:
        return f"<UserProfile id={self.id} user_id={self.user_id}>"


# ---------------------------------------------------------------------------
# TRIP DOMAIN
# ---------------------------------------------------------------------------


class Trip(UUIDMixin, SoftDeleteMixin, Base):
    """
    Central planning entity. One trip = one planning request.

    Preferences are snapshotted from user_profiles at creation time —
    the user's profile may change, but the trip record reflects intent at
    that moment.

    Status lifecycle: pending → generating → completed | failed → archived
    """

    __tablename__ = "trips"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )

    # ---- Route --------------------------------------------------------------
    origin_city: Mapped[str] = mapped_column(String(255), nullable=False)
    origin_city_code: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)
    destination_city: Mapped[str] = mapped_column(String(255), nullable=False)
    destination_city_code: Mapped[Optional[str]] = mapped_column(
        String(10), nullable=True
    )

    # ---- Dates --------------------------------------------------------------
    departure_date: Mapped[date] = mapped_column(Date, nullable=False)
    return_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    num_days: Mapped[int] = mapped_column(SmallInteger, nullable=False)

    # ---- Budget -------------------------------------------------------------
    total_budget: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    currency: Mapped[str] = mapped_column(
        String(3), nullable=False, default="INR", server_default="INR"
    )

    # ---- Snapshot preferences -----------------------------------------------
    transport_modes: Mapped[list[str]] = mapped_column(
        ARRAY(String), nullable=False, default=list, server_default="{}"
    )
    dietary_prefs: Mapped[list[str]] = mapped_column(
        ARRAY(String), nullable=False, default=list, server_default="{}"
    )
    interests: Mapped[list[str]] = mapped_column(
        ARRAY(String), nullable=False, default=list, server_default="{}"
    )
    num_travelers: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, default=1, server_default="1"
    )

    # ---- Status lifecycle ---------------------------------------------------
    status: Mapped[str] = mapped_column(
        String(50), nullable=False, default=TripStatus.PENDING.value, server_default="pending"
    )
    generation_started_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    generation_completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    failure_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # ---- Raw input / replay -------------------------------------------------
    companion: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    raw_request: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)

    # ---- Sharing ------------------------------------------------------------
    share_token: Mapped[Optional[str]] = mapped_column(
        String(64), nullable=True, unique=True
    )
    is_public: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )

    # ---- Timestamps ---------------------------------------------------------
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    # ---- Relationships ------------------------------------------------------
    user: Mapped["User"] = relationship("User", back_populates="trips", lazy="noload")
    preferences: Mapped[Optional["TripPreferences"]] = relationship(
        "TripPreferences", back_populates="trip", uselist=False, lazy="noload"
    )
    itinerary: Mapped[Optional["Itinerary"]] = relationship(
        "Itinerary", back_populates="trip", uselist=False, lazy="noload"
    )
    transport_options: Mapped[list["TransportOption"]] = relationship(
        "TransportOption", back_populates="trip", lazy="noload"
    )
    budget_allocation: Mapped[Optional["BudgetAllocation"]] = relationship(
        "BudgetAllocation", back_populates="trip", uselist=False, lazy="noload"
    )
    saved_by: Mapped[list["SavedTrip"]] = relationship(
        "SavedTrip", back_populates="trip", lazy="noload"
    )

    __table_args__ = (
        Index(
            "idx_trips_user_id", "user_id", postgresql_where="deleted_at IS NULL"
        ),
        Index(
            "idx_trips_status", "status", postgresql_where="deleted_at IS NULL"
        ),
        Index(
            "idx_trips_created_at",
            "created_at",
            postgresql_ops={"created_at": "DESC"},
            postgresql_where="deleted_at IS NULL",
        ),
        Index(
            "idx_trips_share_token",
            "share_token",
            postgresql_where="share_token IS NOT NULL",
        ),
        Index(
            "idx_trips_user_status",
            "user_id",
            "status",
            postgresql_where="deleted_at IS NULL",
        ),
        CheckConstraint("num_days >= 1", name="chk_trips_num_days"),
        CheckConstraint("total_budget > 0", name="chk_trips_budget"),
        CheckConstraint("num_travelers >= 1", name="chk_trips_travelers"),
        CheckConstraint(
            "status IN ('pending', 'generating', 'completed', 'failed', 'archived')",
            name="chk_trips_status",
        ),
    )

    def __repr__(self) -> str:
        return (
            f"<Trip id={self.id} "
            f"{self.origin_city!r}→{self.destination_city!r} "
            f"status={self.status!r}>"
        )


# ---------------------------------------------------------------------------


class TripPreferences(UUIDMixin, TimestampMixin, Base):
    """
    Detailed per-trip preferences. 1:1 with trips.

    Separates preference complexity from the core trip record.
    Budget weight columns must sum to 100 (enforced by CHECK constraint).
    """

    __tablename__ = "trip_preferences"

    trip_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("trips.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )

    # ---- Accommodation ------------------------------------------------------
    accommodation_style: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True
    )
    min_hotel_rating: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, default=3, server_default="3"
    )
    require_hotel_wifi: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    require_hotel_ac: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    require_hotel_breakfast: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )

    # ---- Dining -------------------------------------------------------------
    dietary_restrictions: Mapped[list[str]] = mapped_column(
        ARRAY(String), nullable=False, default=list, server_default="{}"
    )
    cuisine_preferences: Mapped[list[str]] = mapped_column(
        ARRAY(String), nullable=False, default=list, server_default="{}"
    )
    avoid_cuisines: Mapped[list[str]] = mapped_column(
        ARRAY(String), nullable=False, default=list, server_default="{}"
    )
    prefer_vegetarian_restaurants: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )

    # ---- Activities ---------------------------------------------------------
    preferred_pace: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    avoid_crowded_places: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    include_photography_spots: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    mobility_requirements: Mapped[list[str]] = mapped_column(
        ARRAY(String), nullable=False, default=list, server_default="{}"
    )

    # ---- Transport ----------------------------------------------------------
    preferred_seat_class: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True
    )
    avoid_overnight_travel: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    max_single_journey_hours: Mapped[Optional[int]] = mapped_column(
        SmallInteger, nullable=True
    )

    # ---- Budget distribution weights (must sum to 100) ----------------------
    budget_weight_transport: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, default=30, server_default="30"
    )
    budget_weight_hotel: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, default=35, server_default="35"
    )
    budget_weight_food: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, default=20, server_default="20"
    )
    budget_weight_activities: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, default=10, server_default="10"
    )
    budget_weight_misc: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, default=5, server_default="5"
    )

    # ---- Extra --------------------------------------------------------------
    special_requests: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # ---- Relationships ------------------------------------------------------
    trip: Mapped["Trip"] = relationship(
        "Trip", back_populates="preferences", lazy="noload"
    )

    __table_args__ = (
        Index("idx_trip_preferences_trip_id", "trip_id"),
        Index(
            "idx_trip_preferences_dietary",
            "dietary_restrictions",
            postgresql_using="gin",
        ),
        CheckConstraint(
            """
            budget_weight_transport + budget_weight_hotel +
            budget_weight_food + budget_weight_activities +
            budget_weight_misc = 100
            """,
            name="chk_budget_weights_sum",
        ),
    )

    def __repr__(self) -> str:
        return f"<TripPreferences id={self.id} trip_id={self.trip_id}>"


# ---------------------------------------------------------------------------


class Itinerary(UUIDMixin, TimestampMixin, Base):
    """
    AI-generated itinerary output. 1:1 with trips.

    day_plans stores the full structured LLM output as JSONB.
    Cost summary columns are structured for fast dashboard queries
    without parsing JSONB.

    Versioning: version=1 is the first generated plan.
    Replanning creates version=2 with parent_version=1.
    """

    __tablename__ = "itineraries"

    trip_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("trips.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )

    # ---- AI output ----------------------------------------------------------
    day_plans: Mapped[dict] = mapped_column(
        JSONB, nullable=False, default=list, server_default="[]"
    )
    ai_explanation: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    ai_tips: Mapped[list[str]] = mapped_column(
        ARRAY(String), nullable=False, default=list, server_default="{}"
    )

    # ---- Generation metadata ------------------------------------------------
    generation_meta: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default="{}",
        comment='{"model": "gpt-4o-mini", "prompt_tokens": 2400, "latency_ms": 12500}',
    )

    # ---- Budget summary (structured for fast queries) -----------------------
    total_cost_estimate: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(12, 2), nullable=True
    )
    transport_cost: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(12, 2), nullable=True
    )
    accommodation_cost: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(12, 2), nullable=True
    )
    food_cost: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(12, 2), nullable=True
    )
    activities_cost: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(12, 2), nullable=True
    )
    misc_cost: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(12, 2), nullable=True
    )

    # ---- Versioning ---------------------------------------------------------
    version: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, default=1, server_default="1"
    )
    parent_version: Mapped[Optional[int]] = mapped_column(SmallInteger, nullable=True)
    replan_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # ---- Export -------------------------------------------------------------
    pdf_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    pdf_generated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # ---- Relationships ------------------------------------------------------
    trip: Mapped["Trip"] = relationship(
        "Trip", back_populates="itinerary", lazy="noload"
    )
    items: Mapped[list["ItineraryItem"]] = relationship(
        "ItineraryItem", back_populates="itinerary", lazy="noload"
    )
    budget_allocation: Mapped[Optional["BudgetAllocation"]] = relationship(
        "BudgetAllocation", back_populates="itinerary", uselist=False, lazy="noload"
    )

    __table_args__ = (
        Index("idx_itineraries_trip_id", "trip_id"),
        Index(
            "idx_itineraries_day_plans",
            "day_plans",
            postgresql_using="gin",
        ),
        Index("idx_itineraries_version", "trip_id", "version"),
        CheckConstraint("version >= 1", name="chk_itineraries_version"),
    )

    def __repr__(self) -> str:
        return f"<Itinerary id={self.id} trip_id={self.trip_id} v={self.version}>"


# ---------------------------------------------------------------------------


class ItineraryItem(UUIDMixin, Base):
    """
    Structured extraction of individual activities from day_plans JSONB.

    Enables type-safe, queryable per-day line items without parsing JSON
    in application code.

    ref_type + ref_id form a polymorphic reference to hotels, restaurants,
    or attractions. Enforced at application layer (not DB FK) to support
    the unified content catalogue pattern.

    trip_id is denormalized here (also on itinerary → trip) to avoid
    a double JOIN on the hot trip-level query path.
    """

    __tablename__ = "itinerary_items"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        nullable=False,
    )

    itinerary_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("itineraries.id", ondelete="CASCADE"),
        nullable=False,
    )
    trip_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("trips.id", ondelete="CASCADE"),
        nullable=False,
        comment="Denormalized to avoid join through itineraries on trip queries",
    )

    # ---- Day position -------------------------------------------------------
    day_number: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, comment="1-indexed day within the trip"
    )
    item_order: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, comment="Display order within the day"
    )
    item_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)

    # ---- Type ---------------------------------------------------------------
    item_type: Mapped[str] = mapped_column(
        String(50), nullable=False, comment="itinerary_item_type enum value"
    )

    # ---- Polymorphic content reference --------------------------------------
    ref_type: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
        comment="'hotel' | 'restaurant' | 'attraction' | None",
    )
    ref_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
        comment="FK to hotels.id, restaurants.id, or attractions.id (app-level)",
    )

    # ---- Display snapshot (decoupled from catalogue) ------------------------
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    location_name: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    address: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    city: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    # ---- Timing -------------------------------------------------------------
    start_time: Mapped[Optional[time]] = mapped_column(Time, nullable=True)
    end_time: Mapped[Optional[time]] = mapped_column(Time, nullable=True)
    duration_minutes: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # ---- Cost ---------------------------------------------------------------
    estimated_cost: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(10, 2), nullable=True
    )
    currency: Mapped[str] = mapped_column(
        String(3), nullable=False, default="INR", server_default="INR"
    )

    # ---- AI narrative -------------------------------------------------------
    ai_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # ---- Item-specific metadata ---------------------------------------------
    attributes: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default="{}",
        comment="Type-specific extras: room_type, meal_type, photography_score, etc.",
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    # ---- Relationships ------------------------------------------------------
    itinerary: Mapped["Itinerary"] = relationship(
        "Itinerary", back_populates="items", lazy="noload"
    )

    __table_args__ = (
        Index("idx_itinerary_items_itinerary_id", "itinerary_id"),
        Index("idx_itinerary_items_trip_id", "trip_id"),
        Index("idx_itinerary_items_day", "itinerary_id", "day_number", "item_order"),
        Index(
            "idx_itinerary_items_ref",
            "ref_type",
            "ref_id",
            postgresql_where="ref_id IS NOT NULL",
        ),
        Index("idx_itinerary_items_type", "item_type"),
        Index(
            "idx_itinerary_items_attributes",
            "attributes",
            postgresql_using="gin",
        ),
        CheckConstraint("day_number >= 1", name="chk_itinerary_items_day"),
        CheckConstraint("item_order >= 1", name="chk_itinerary_items_order"),
        CheckConstraint("duration_minutes > 0", name="chk_itinerary_items_duration"),
    )

    def __repr__(self) -> str:
        return (
            f"<ItineraryItem id={self.id} day={self.day_number} "
            f"type={self.item_type!r} title={self.title!r}>"
        )


# ---------------------------------------------------------------------------
# CONTENT CATALOGUE DOMAIN
# ---------------------------------------------------------------------------


class Hotel(UUIDMixin, TimestampMixin, Base):
    """
    Hotel catalogue entry.

    Queryable amenity booleans (has_wifi, has_ac, etc.) for fast filtering
    without parsing JSONB. Flexible attributes JSONB holds less-queried fields
    like check_in_time, cancellation_policy.

    description_embedding enables future semantic hotel search.
    """

    __tablename__ = "hotels"

    # ---- Identity -----------------------------------------------------------
    name: Mapped[str] = mapped_column(String(500), nullable=False)
    chain_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    # ---- Location -----------------------------------------------------------
    city: Mapped[str] = mapped_column(String(255), nullable=False)
    city_code: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)
    state: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    country: Mapped[str] = mapped_column(
        String(2), nullable=False, default="IN", server_default="IN"
    )
    latitude: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 7), nullable=True)
    longitude: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 7), nullable=True)
    address: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    pin_code: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)

    # ---- Classification -----------------------------------------------------
    star_rating: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, default=3, server_default="3"
    )
    price_bucket: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    price_per_night_min: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(10, 2), nullable=True
    )
    price_per_night_max: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(10, 2), nullable=True
    )
    currency: Mapped[str] = mapped_column(
        String(3), nullable=False, default="INR", server_default="INR"
    )

    # ---- Quality signals ----------------------------------------------------
    rating: Mapped[Optional[Decimal]] = mapped_column(Numeric(3, 1), nullable=True)
    review_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )

    # ---- Amenities (queryable booleans) -------------------------------------
    has_wifi: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    has_ac: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    has_pool: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    has_gym: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    has_restaurant: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    has_parking: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    is_pet_friendly: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    serves_vegetarian: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )

    # ---- Tags and media -----------------------------------------------------
    tags: Mapped[list[str]] = mapped_column(
        ARRAY(String), nullable=False, default=list, server_default="{}"
    )
    images: Mapped[list[str]] = mapped_column(
        ARRAY(String), nullable=False, default=list, server_default="{}"
    )
    thumbnail_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # ---- Contact ------------------------------------------------------------
    website_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    phone: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    booking_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # ---- Flexible attributes ------------------------------------------------
    attributes: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default="{}",
        comment='{"check_in_time": "14:00", "cancellation_policy": "free_48h"}',
    )

    # ---- Embedding ----------------------------------------------------------
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    description_embedding: Mapped[Optional[list[float]]] = mapped_column(
        vector_column(1536), nullable=True
    )

    # ---- Data provenance ----------------------------------------------------
    source: Mapped[str] = mapped_column(
        String(100), nullable=False, default="manual", server_default="manual"
    )
    external_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    last_verified_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )

    __table_args__ = (
        Index("idx_hotels_city", "city", "star_rating", postgresql_where="is_active"),
        Index(
            "idx_hotels_price_bucket",
            "city",
            "price_bucket",
            postgresql_where="is_active",
        ),
        Index(
            "idx_hotels_rating",
            "city",
            "rating",
            postgresql_ops={"rating": "DESC"},
            postgresql_where="is_active",
        ),
        Index("idx_hotels_tags", "tags", postgresql_using="gin"),
        Index(
            "idx_hotels_price_range",
            "city",
            "price_per_night_min",
            "price_per_night_max",
            postgresql_where="is_active",
        ),
        CheckConstraint(
            "star_rating BETWEEN 1 AND 5", name="chk_hotels_star_rating"
        ),
        CheckConstraint(
            "rating BETWEEN 0.0 AND 5.0", name="chk_hotels_rating"
        ),
    )

    def __repr__(self) -> str:
        return f"<Hotel id={self.id} name={self.name!r} city={self.city!r}>"


# ---------------------------------------------------------------------------


class Restaurant(UUIDMixin, TimestampMixin, Base):
    """
    Restaurant catalogue entry.

    Dietary filter columns (is_vegetarian, is_halal, etc.) are first-class
    booleans for fast WHERE filtering — the core use case for the Indian travel
    market where vegetarian filtering is a hard requirement.

    cuisines is a TEXT[] for GIN-indexed array containment queries:
        WHERE cuisines @> ARRAY['South Indian']
    """

    __tablename__ = "restaurants"

    # ---- Identity -----------------------------------------------------------
    name: Mapped[str] = mapped_column(String(500), nullable=False)

    # ---- Location -----------------------------------------------------------
    city: Mapped[str] = mapped_column(String(255), nullable=False)
    city_code: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)
    state: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    country: Mapped[str] = mapped_column(
        String(2), nullable=False, default="IN", server_default="IN"
    )
    latitude: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 7), nullable=True)
    longitude: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 7), nullable=True)
    address: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    pin_code: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)

    # ---- Classification -----------------------------------------------------
    price_bucket: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    avg_cost_for_two: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(10, 2), nullable=True
    )
    currency: Mapped[str] = mapped_column(
        String(3), nullable=False, default="INR", server_default="INR"
    )

    # ---- Cuisine and diet ---------------------------------------------------
    cuisines: Mapped[list[str]] = mapped_column(
        ARRAY(String),
        nullable=False,
        default=list,
        server_default="{}",
        comment="GIN-indexed; query with @> operator",
    )
    is_vegetarian: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    is_vegan_friendly: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    is_jain_friendly: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    is_halal: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    is_gluten_free: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )

    # ---- Quality signals ----------------------------------------------------
    rating: Mapped[Optional[Decimal]] = mapped_column(Numeric(3, 1), nullable=True)
    review_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    zomato_rating: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(3, 1), nullable=True
    )

    # ---- Meal service -------------------------------------------------------
    serves_breakfast: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    serves_lunch: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    serves_dinner: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )

    # ---- Operations ---------------------------------------------------------
    opening_hours: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    is_open_sundays: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)

    # ---- Tags and media -----------------------------------------------------
    tags: Mapped[list[str]] = mapped_column(
        ARRAY(String), nullable=False, default=list, server_default="{}"
    )
    images: Mapped[list[str]] = mapped_column(
        ARRAY(String), nullable=False, default=list, server_default="{}"
    )
    thumbnail_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # ---- Contact ------------------------------------------------------------
    website_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    phone: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    zomato_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # ---- Flexible attributes ------------------------------------------------
    attributes: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default="{}",
        comment='{"famous_dish": "Butter Chicken", "outdoor_seating": true}',
    )

    # ---- Embedding ----------------------------------------------------------
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    description_embedding: Mapped[Optional[list[float]]] = mapped_column(
        vector_column(1536), nullable=True
    )

    # ---- Data provenance ----------------------------------------------------
    source: Mapped[str] = mapped_column(
        String(100), nullable=False, default="manual", server_default="manual"
    )
    external_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    last_verified_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )

    __table_args__ = (
        Index("idx_restaurants_city", "city", postgresql_where="is_active"),
        Index(
            "idx_restaurants_city_veg",
            "city",
            "is_vegetarian",
            postgresql_where="is_active",
        ),
        Index("idx_restaurants_cuisines", "cuisines", postgresql_using="gin"),
        Index("idx_restaurants_tags", "tags", postgresql_using="gin"),
        Index(
            "idx_restaurants_price",
            "city",
            "price_bucket",
            "avg_cost_for_two",
            postgresql_where="is_active",
        ),
        Index(
            "idx_restaurants_rating",
            "city",
            "rating",
            postgresql_ops={"rating": "DESC"},
            postgresql_where="is_active",
        ),
        CheckConstraint(
            "rating BETWEEN 0.0 AND 5.0", name="chk_restaurants_rating"
        ),
    )

    def __repr__(self) -> str:
        return f"<Restaurant id={self.id} name={self.name!r} city={self.city!r}>"


# ---------------------------------------------------------------------------


class Attraction(UUIDMixin, TimestampMixin, Base):
    """
    Points of interest — monuments, parks, museums, viewpoints.

    photography_score (1-10) is a first-class column because 'photography'
    is an explicit interest tag in user profiles and is queried frequently
    for sorting and filtering.

    category uses a Python enum to drive type-safe application logic.
    """

    __tablename__ = "attractions"

    # ---- Identity -----------------------------------------------------------
    name: Mapped[str] = mapped_column(String(500), nullable=False)

    # ---- Location -----------------------------------------------------------
    city: Mapped[str] = mapped_column(String(255), nullable=False)
    city_code: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)
    state: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    country: Mapped[str] = mapped_column(
        String(2), nullable=False, default="IN", server_default="IN"
    )
    latitude: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 7), nullable=True)
    longitude: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 7), nullable=True)
    address: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # ---- Classification -----------------------------------------------------
    category: Mapped[str] = mapped_column(
        String(50), nullable=False, default=AttractionCategory.OTHER.value
    )
    price_bucket: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    entry_fee: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), nullable=False, default=Decimal("0"), server_default="0"
    )
    entry_fee_currency: Mapped[str] = mapped_column(
        String(3), nullable=False, default="INR", server_default="INR"
    )

    # ---- Quality / scoring --------------------------------------------------
    rating: Mapped[Optional[Decimal]] = mapped_column(Numeric(3, 1), nullable=True)
    review_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    photography_score: Mapped[Optional[int]] = mapped_column(
        SmallInteger,
        nullable=True,
        comment="1-10; 10=unmissable golden hour shot",
    )

    # ---- Operations ---------------------------------------------------------
    opening_hours: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    opening_hours_json: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    best_time_of_day: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    best_season: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    avg_duration_hours: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(4, 1), nullable=True
    )

    # ---- Accessibility ------------------------------------------------------
    is_wheelchair_accessible: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    requires_booking: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    booking_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # ---- Tags and media -----------------------------------------------------
    tags: Mapped[list[str]] = mapped_column(
        ARRAY(String), nullable=False, default=list, server_default="{}"
    )
    images: Mapped[list[str]] = mapped_column(
        ARRAY(String), nullable=False, default=list, server_default="{}"
    )
    thumbnail_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # ---- Contact / info -----------------------------------------------------
    website_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    phone: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    # ---- Flexible attributes ------------------------------------------------
    attributes: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default="{}",
        comment='{"photography_allowed": true, "guide_required": false}',
    )

    # ---- Embedding ----------------------------------------------------------
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    description_embedding: Mapped[Optional[list[float]]] = mapped_column(
        vector_column(1536), nullable=True
    )

    # ---- Data provenance ----------------------------------------------------
    source: Mapped[str] = mapped_column(
        String(100), nullable=False, default="manual", server_default="manual"
    )
    external_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    last_verified_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )

    __table_args__ = (
        Index(
            "idx_attractions_city",
            "city",
            "category",
            postgresql_where="is_active",
        ),
        Index(
            "idx_attractions_photography",
            "city",
            "photography_score",
            postgresql_ops={"photography_score": "DESC"},
            postgresql_where="is_active AND photography_score IS NOT NULL",
        ),
        Index(
            "idx_attractions_rating",
            "city",
            "rating",
            postgresql_ops={"rating": "DESC"},
            postgresql_where="is_active",
        ),
        Index("idx_attractions_tags", "tags", postgresql_using="gin"),
        Index("idx_attractions_category", "category", postgresql_where="is_active"),
        CheckConstraint(
            "photography_score BETWEEN 1 AND 10",
            name="chk_attractions_photography_score",
        ),
        CheckConstraint(
            "rating BETWEEN 0.0 AND 5.0", name="chk_attractions_rating"
        ),
    )

    def __repr__(self) -> str:
        return f"<Attraction id={self.id} name={self.name!r} city={self.city!r}>"


# ---------------------------------------------------------------------------


class TransportOption(UUIDMixin, Base):
    """
    Available transport options for a trip.

    Multiple options are stored per trip (e.g., 3AC vs 2AC vs Sleeper).
    is_selected=True marks the option used in the itinerary.

    raw_data preserves the provider API response for debugging and
    future IRCTC/RedBus adapter development.
    """

    __tablename__ = "transport_options"

    trip_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("trips.id", ondelete="CASCADE"),
        nullable=False,
    )

    # ---- Route --------------------------------------------------------------
    leg_order: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, default=1, server_default="1"
    )
    mode: Mapped[str] = mapped_column(
        String(50), nullable=False, comment="transport_mode enum value"
    )
    origin: Mapped[str] = mapped_column(String(255), nullable=False)
    origin_code: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    destination: Mapped[str] = mapped_column(String(255), nullable=False)
    destination_code: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)

    # ---- Provider details ---------------------------------------------------
    provider_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    provider_code: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    operator: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    # ---- Schedule -----------------------------------------------------------
    departure_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    arrival_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    duration_minutes: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    is_overnight: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )

    # ---- Pricing ------------------------------------------------------------
    seat_class: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    cost_per_person: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(10, 2), nullable=True
    )
    total_cost: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(10, 2), nullable=True
    )
    currency: Mapped[str] = mapped_column(
        String(3), nullable=False, default="INR", server_default="INR"
    )

    # ---- Availability -------------------------------------------------------
    availability: Mapped[str] = mapped_column(
        String(20), nullable=False, default="unknown", server_default="unknown"
    )

    # ---- Booking ------------------------------------------------------------
    booking_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    booking_deadline: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # ---- Selection ----------------------------------------------------------
    is_selected: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )

    # ---- Raw provider data --------------------------------------------------
    raw_data: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)

    # ---- Source tracking ----------------------------------------------------
    source: Mapped[str] = mapped_column(
        String(100), nullable=False, default="seed_data", server_default="seed_data"
    )
    fetched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    # ---- Relationships ------------------------------------------------------
    trip: Mapped["Trip"] = relationship(
        "Trip", back_populates="transport_options", lazy="noload"
    )

    __table_args__ = (
        Index("idx_transport_options_trip_id", "trip_id"),
        Index("idx_transport_options_mode", "mode"),
        Index(
            "idx_transport_options_selected",
            "trip_id",
            "is_selected",
            postgresql_where="is_selected",
        ),
        Index("idx_transport_options_route", "origin", "destination", "mode"),
        CheckConstraint("duration_minutes > 0", name="chk_transport_duration"),
    )

    def __repr__(self) -> str:
        return (
            f"<TransportOption id={self.id} "
            f"{self.origin!r}→{self.destination!r} "
            f"mode={self.mode!r} selected={self.is_selected}>"
        )


# ---------------------------------------------------------------------------


class SavedTrip(UUIDMixin, Base):
    """
    User bookmarks / favourites. M:N junction between users and trips.

    Unique constraint on (user_id, trip_id) enforces one bookmark per trip
    per user. is_pinned puts high-priority saved trips at the top of the
    dashboard without a separate sort query.
    """

    __tablename__ = "saved_trips"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    trip_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("trips.id", ondelete="CASCADE"),
        nullable=False,
    )

    label: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_pinned: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    # ---- Relationships ------------------------------------------------------
    user: Mapped["User"] = relationship(
        "User", back_populates="saved_trips", lazy="noload"
    )
    trip: Mapped["Trip"] = relationship(
        "Trip", back_populates="saved_by", lazy="noload"
    )

    __table_args__ = (
        UniqueConstraint("user_id", "trip_id", name="uq_saved_trips_user_trip"),
        Index("idx_saved_trips_user_id", "user_id"),
        Index("idx_saved_trips_trip_id", "trip_id"),
        Index(
            "idx_saved_trips_pinned",
            "user_id",
            "is_pinned",
            postgresql_where="is_pinned",
        ),
    )

    def __repr__(self) -> str:
        return (
            f"<SavedTrip id={self.id} user_id={self.user_id} "
            f"trip_id={self.trip_id} pinned={self.is_pinned}>"
        )


# ---------------------------------------------------------------------------
# ANALYTICS & HISTORY DOMAIN
# ---------------------------------------------------------------------------


class TravelHistory(UUIDMixin, Base):
    """
    Immutable record of completed trips.

    Written once when a trip transitions to 'completed'.
    Key destination/date fields are snapshotted directly here so historical
    analytics survive even if the trip record is later soft-deleted.

    user_rating and user_review support a post-trip feedback flow (future).
    """

    __tablename__ = "travel_history"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    trip_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("trips.id", ondelete="SET NULL"),
        nullable=True,
        comment="SET NULL so history survives trip soft-delete",
    )

    # ---- Destination snapshot -----------------------------------------------
    origin_city: Mapped[str] = mapped_column(String(255), nullable=False)
    destination_city: Mapped[str] = mapped_column(String(255), nullable=False)
    destination_city_code: Mapped[Optional[str]] = mapped_column(
        String(10), nullable=True
    )
    departure_date: Mapped[date] = mapped_column(Date, nullable=False)
    return_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    num_days: Mapped[int] = mapped_column(SmallInteger, nullable=False)

    # ---- Financials ---------------------------------------------------------
    total_budget: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(12, 2), nullable=True
    )
    total_spent: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(12, 2), nullable=True
    )
    currency: Mapped[str] = mapped_column(
        String(3), nullable=False, default="INR", server_default="INR"
    )

    # ---- Trip context -------------------------------------------------------
    num_travelers: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, default=1, server_default="1"
    )
    transport_mode: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True, comment="Primary mode used"
    )

    # ---- User feedback (post-trip) ------------------------------------------
    user_rating: Mapped[Optional[int]] = mapped_column(SmallInteger, nullable=True)
    user_review: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    would_recommend: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)

    # ---- AI tracking --------------------------------------------------------
    itinerary_version: Mapped[Optional[int]] = mapped_column(
        SmallInteger, nullable=True
    )
    llm_model_used: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    # ---- Relationships ------------------------------------------------------
    user: Mapped["User"] = relationship(
        "User", back_populates="travel_history", lazy="noload"
    )

    __table_args__ = (
        Index("idx_travel_history_user_id", "user_id"),
        Index("idx_travel_history_destination", "destination_city"),
        Index(
            "idx_travel_history_user_destination", "user_id", "destination_city"
        ),
        Index(
            "idx_travel_history_departure_date",
            "user_id",
            "departure_date",
            postgresql_ops={"departure_date": "DESC"},
        ),
        CheckConstraint(
            "user_rating BETWEEN 1 AND 5", name="chk_travel_history_rating"
        ),
    )

    def __repr__(self) -> str:
        return (
            f"<TravelHistory id={self.id} user_id={self.user_id} "
            f"destination={self.destination_city!r}>"
        )


# ---------------------------------------------------------------------------


class RecommendationLog(UUIDMixin, Base):
    """
    Audit log of every recommendation decision.

    Append-only table — never updated after insert.

    Feeds into:
    - Model monitoring: track fallback rate, result count trends
    - A/B testing: compare recommendation strategies
    - Future ranking ML: response_snapshot + implicit user feedback

    trip_id and user_id are nullable (SET NULL on cascade) to preserve
    log integrity after trip/user deletion.
    """

    __tablename__ = "recommendation_logs"

    trip_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("trips.id", ondelete="SET NULL"),
        nullable=True,
    )
    user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    # ---- What was recommended -----------------------------------------------
    service_type: Mapped[str] = mapped_column(
        String(50), nullable=False, comment="recommendation_service_type enum value"
    )
    city: Mapped[str] = mapped_column(String(255), nullable=False)

    # ---- Request context ----------------------------------------------------
    request_context: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default="{}",
        comment='{"budget_bucket": "mid-range", "dietary": ["vegetarian"]}',
    )

    # ---- Results ------------------------------------------------------------
    result_count: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, default=0, server_default="0"
    )
    fallback_used: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    fallback_source: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    response_snapshot: Mapped[list] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default="[]",
        comment='[{"id": "uuid", "name": "...", "score": 0.92}, ...]',
    )

    # ---- Performance --------------------------------------------------------
    duration_ms: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    cache_hit: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    __table_args__ = (
        Index(
            "idx_recommendation_logs_trip_id",
            "trip_id",
            postgresql_where="trip_id IS NOT NULL",
        ),
        Index(
            "idx_recommendation_logs_user_id",
            "user_id",
            postgresql_where="user_id IS NOT NULL",
        ),
        Index(
            "idx_recommendation_logs_service_city", "service_type", "city"
        ),
        Index(
            "idx_recommendation_logs_created_at",
            "created_at",
            postgresql_ops={"created_at": "DESC"},
        ),
        Index(
            "idx_recommendation_logs_fallback",
            "fallback_used",
            "service_type",
            postgresql_where="fallback_used",
        ),
    )

    def __repr__(self) -> str:
        return (
            f"<RecommendationLog id={self.id} "
            f"service_type={self.service_type!r} city={self.city!r}>"
        )


# ---------------------------------------------------------------------------
# SUPPORTING TABLES
# ---------------------------------------------------------------------------


class RefreshToken(UUIDMixin, Base):
    """
    Refresh token store for JWT rotation.

    token_hash stores a SHA-256 hash of the actual token — the plaintext
    token is never stored. Revoked tokens are flagged rather than deleted
    for security audit purposes.
    """

    __tablename__ = "refresh_tokens"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    token_hash: Mapped[str] = mapped_column(
        String(255), nullable=False, unique=True
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    is_revoked: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    user_agent: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    ip_address: Mapped[Optional[str]] = mapped_column(
        INET, nullable=True, comment="Client IP for security audit"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    # ---- Relationships ------------------------------------------------------
    user: Mapped["User"] = relationship(
        "User", back_populates="refresh_tokens", lazy="noload"
    )

    __table_args__ = (
        Index("idx_refresh_tokens_user_id", "user_id"),
        Index(
            "idx_refresh_tokens_hash",
            "token_hash",
            postgresql_where="NOT is_revoked",
        ),
        Index(
            "idx_refresh_tokens_expires",
            "expires_at",
            postgresql_where="NOT is_revoked",
        ),
    )

    def __repr__(self) -> str:
        return (
            f"<RefreshToken id={self.id} user_id={self.user_id} "
            f"revoked={self.is_revoked}>"
        )


class BudgetAllocation(UUIDMixin, TimestampMixin, Base):
    """
    Planned budget breakdown for a trip. Produced by the Budget Planner service.

    is_feasible=False means the trip cannot be done within the given budget.
    feasibility_message explains why.

    daily_breakdown is a JSONB array for per-day analytics without
    full itinerary parsing.
    """

    __tablename__ = "budget_allocations"

    trip_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("trips.id", ondelete="CASCADE"),
        nullable=False,
    )
    itinerary_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("itineraries.id", ondelete="SET NULL"),
        nullable=True,
    )

    total_budget: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    allocated_transport: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(12, 2), nullable=True
    )
    allocated_hotel: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(12, 2), nullable=True
    )
    allocated_food: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(12, 2), nullable=True
    )
    allocated_activities: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(12, 2), nullable=True
    )
    allocated_misc: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(12, 2), nullable=True
    )
    buffer_amount: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(12, 2), nullable=True
    )
    actual_total: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(12, 2), nullable=True
    )

    price_bucket: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    is_feasible: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    feasibility_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    ai_justification: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    daily_breakdown: Mapped[list] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default="[]",
        comment='[{"day": 1, "transport": 1200, "hotel": 1500, "food": 600}]',
    )

    # ---- Relationships ------------------------------------------------------
    trip: Mapped["Trip"] = relationship(
        "Trip", back_populates="budget_allocation", lazy="noload"
    )
    itinerary: Mapped[Optional["Itinerary"]] = relationship(
        "Itinerary", back_populates="budget_allocation", lazy="noload"
    )

    __table_args__ = (
        Index("idx_budget_allocations_trip_id", "trip_id"),
    )

    def __repr__(self) -> str:
        return (
            f"<BudgetAllocation id={self.id} trip_id={self.trip_id} "
            f"feasible={self.is_feasible}>"
        )


class ContentCatalogue(UUIDMixin, TimestampMixin, Base):
    """
    Unified polymorphic catalogue table.

    Mirrors the specific hotel/restaurant/attraction data for:
    - Full-text search across all content types
    - Semantic similarity search (pgvector)
    - Single-query city content fetches

    ref_id points to the type-specific table record.
    A UNIQUE(content_type, ref_id) constraint prevents duplicate catalogue entries.
    This table is kept in sync with its source tables via application-layer
    upsert logic in the Recommendation Service.
    """

    __tablename__ = "content_catalogue"

    content_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        comment="'hotel' | 'restaurant' | 'attraction'",
    )
    ref_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
        comment="FK to hotels.id, restaurants.id, or attractions.id",
    )

    # ---- Shared denormalized fields -----------------------------------------
    name: Mapped[str] = mapped_column(String(500), nullable=False)
    city: Mapped[str] = mapped_column(String(255), nullable=False)
    city_code: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)
    country: Mapped[str] = mapped_column(
        String(2), nullable=False, default="IN", server_default="IN"
    )
    latitude: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 7), nullable=True)
    longitude: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 7), nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    rating: Mapped[Optional[Decimal]] = mapped_column(Numeric(3, 1), nullable=True)
    price_bucket: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    tags: Mapped[list[str]] = mapped_column(
        ARRAY(String), nullable=False, default=list, server_default="{}"
    )
    thumbnail_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # ---- Embedding for semantic search --------------------------------------
    description_embedding: Mapped[Optional[list[float]]] = mapped_column(
        vector_column(1536), nullable=True
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )

    __table_args__ = (
        UniqueConstraint("content_type", "ref_id", name="uq_catalogue_ref"),
        Index(
            "idx_catalogue_city_type",
            "city",
            "content_type",
            postgresql_where="is_active",
        ),
        Index("idx_catalogue_tags", "tags", postgresql_using="gin"),
        CheckConstraint(
            "content_type IN ('hotel', 'restaurant', 'attraction')",
            name="chk_catalogue_content_type",
        ),
    )

    def __repr__(self) -> str:
        return (
            f"<ContentCatalogue id={self.id} "
            f"type={self.content_type!r} name={self.name!r}>"
        )


# ---------------------------------------------------------------------------
# Package exports
# ---------------------------------------------------------------------------

__all__ = [
    # Core identity
    "User",
    "UserProfile",
    # Trip domain
    "Trip",
    "TripPreferences",
    "Itinerary",
    "ItineraryItem",
    "TransportOption",
    "BudgetAllocation",
    # Content catalogue
    "Hotel",
    "Restaurant",
    "Attraction",
    "ContentCatalogue",
    # Social / saved
    "SavedTrip",
    # Analytics & history
    "TravelHistory",
    "RecommendationLog",
    # Auth
    "RefreshToken",
    # Enums
    "UserRole",
    "TripStatus",
    "AccommodationStyle",
    "TravelPace",
    "PriceBucket",
    "TransportMode",
    "ItineraryItemType",
    "AttractionCategory",
    "RecommendationServiceType",
    "TransportAvailability",
]

# AI Travel Planning Platform — Complete PostgreSQL Schema

> **Principal DB Architect Reference Document**
> Normalization: 3NF throughout, with deliberate JSONB denormalization for LLM outputs and flexible payloads.
> Engine: PostgreSQL 16+ with `pgvector` extension.
> ORM: SQLAlchemy 2.0 (async, mapped_column style).

---

## Table of Contents

1. [Design Principles](#design-principles)
2. [ER Diagram Description](#er-diagram-description)
3. [Normalization Strategy](#normalization-strategy)
4. [Schema Definitions](#schema-definitions)
   - [users](#table-users)
   - [user_profiles](#table-user_profiles)
   - [trips](#table-trips)
   - [trip_preferences](#table-trip_preferences)
   - [itineraries](#table-itineraries)
   - [itinerary_items](#table-itinerary_items)
   - [hotels](#table-hotels)
   - [restaurants](#table-restaurants)
   - [attractions](#table-attractions)
   - [transport_options](#table-transport_options)
   - [saved_trips](#table-saved_trips)
   - [travel_history](#table-travel_history)
   - [recommendation_logs](#table-recommendation_logs)
   - [Supporting tables](#supporting-tables)
5. [Scalability Considerations](#scalability-considerations)
6. [Migration Strategy](#migration-strategy)
7. [Extension Requirements](#extension-requirements)

---

## Design Principles

| # | Principle | Rationale |
|---|-----------|-----------|
| 1 | **UUID v4 primary keys** | Prevents enumeration attacks; safe for microservice extraction; client-side ID generation possible |
| 2 | **`created_at` / `updated_at` on every table** | Database-managed timestamps via `DEFAULT now()` + trigger; immune to application clock skew |
| 3 | **Soft deletes** (`deleted_at TIMESTAMP NULL`) | GDPR compliance; audit trail; accidental deletion recovery |
| 4 | **JSONB for flexible payloads** | LLM outputs and provider API responses stored alongside structured columns; schema-evolution without migrations |
| 5 | **pgvector for embeddings** | Semantic search baked in from day one; `ivfflat` index added when data volume warrants |
| 6 | **Partial indexes** | Indexes filtered by `WHERE deleted_at IS NULL` or `WHERE is_active` avoid indexing dead rows |
| 7 | **Specific tables for Hotels/Restaurants/Attractions** | Clear separation of domain entities; each has type-specific queryable columns + a shared `content_catalogue` unified view for polymorphic queries |

---

## ER Diagram Description

```
┌──────────────────────────────────────────────────────────────────────────────────┐
│                          CORE IDENTITY DOMAIN                                    │
│                                                                                  │
│   ┌────────────┐  1:1   ┌──────────────────┐                                    │
│   │   users    │◄──────►│  user_profiles   │                                    │
│   └─────┬──────┘        └──────────────────┘                                    │
│         │                                                                        │
└─────────│────────────────────────────────────────────────────────────────────────┘
          │ 1:N
┌─────────▼────────────────────────────────────────────────────────────────────────┐
│                            TRIP DOMAIN                                           │
│                                                                                  │
│   ┌────────────┐  1:1   ┌──────────────────┐                                    │
│   │   trips    │◄──────►│trip_preferences  │                                    │
│   └─────┬──────┘        └──────────────────┘                                    │
│         │                                                                        │
│         │ 1:1    ┌──────────────────┐  1:N   ┌──────────────────┐               │
│         └───────►│  itineraries     │◄──────►│ itinerary_items  │               │
│         │        └──────────────────┘        └──────────────────┘               │
│         │                                                                        │
│         │ 1:N    ┌──────────────────┐                                            │
│         └───────►│transport_options │                                            │
│         │        └──────────────────┘                                            │
│         │                                                                        │
│         │ M:N    ┌──────────────────┐                                            │
│         └───────►│  saved_trips     │◄──── users                                │
│                  └──────────────────┘                                            │
└──────────────────────────────────────────────────────────────────────────────────┘
          │ (via itinerary_items.ref_id → content type)
┌─────────▼────────────────────────────────────────────────────────────────────────┐
│                         CONTENT CATALOGUE DOMAIN                                 │
│                                                                                  │
│   ┌────────────┐   ┌──────────────────┐   ┌──────────────────┐                  │
│   │   hotels   │   │  restaurants     │   │   attractions    │                  │
│   └────────────┘   └──────────────────┘   └──────────────────┘                  │
│         │                  │                       │                             │
│         └──────────────────┴───────────────────────┘                            │
│                            │ all feed into                                       │
│                   ┌────────▼─────────┐                                          │
│                   │content_catalogue │  (unified polymorphic view/table)         │
│                   └──────────────────┘                                          │
└──────────────────────────────────────────────────────────────────────────────────┘
          │
┌─────────▼────────────────────────────────────────────────────────────────────────┐
│                        ANALYTICS & HISTORY DOMAIN                                │
│                                                                                  │
│   ┌──────────────────┐   ┌──────────────────────┐                               │
│   │  travel_history  │   │  recommendation_logs │                               │
│   └──────────────────┘   └──────────────────────┘                               │
└──────────────────────────────────────────────────────────────────────────────────┘

Relationships Summary:
  users          →  user_profiles       (1:1, CASCADE DELETE)
  users          →  trips               (1:N, CASCADE DELETE)
  users          →  saved_trips         (1:N, CASCADE DELETE)
  users          →  travel_history      (1:N, CASCADE DELETE)
  trips          →  trip_preferences    (1:1, CASCADE DELETE)
  trips          →  itineraries         (1:1, CASCADE DELETE)
  trips          →  transport_options   (1:N, CASCADE DELETE)
  trips          →  saved_trips         (N:M via saved_trips junction)
  itineraries    →  itinerary_items     (1:N, CASCADE DELETE)
  itinerary_items → hotels / restaurants / attractions  (polymorphic FK via ref_id + item_type)
  trips          →  recommendation_logs (1:N, SET NULL on delete)
```

---

## Normalization Strategy

### Normal Forms Applied

**1NF** — All tables have atomic column values. Arrays (`TEXT[]`) are used only for tag-like data where ordering and individual-element querying are not required. Where individual elements need querying (e.g., restaurant cuisines for filtering), they live in `JSONB` with GIN indexes.

**2NF** — No partial dependencies. Every non-key attribute depends on the entire primary key. Composite keys are avoided in favor of UUID surrogates.

**3NF** — No transitive dependencies. For example:
- `trips` holds a preferences snapshot (denormalized from `user_profiles` at creation time). This is **intentional** — a trip is a point-in-time record. The user's profile may change, but the trip should reflect what was true when it was created.
- `itinerary_items` references `trip_id` directly (not via `itinerary_id → trip_id`) for efficient querying by trip without joining `itineraries`.

### Deliberate Denormalizations

| Table | Denormalized Data | Reason |
|-------|-------------------|--------|
| `trips` | `transport_modes`, `dietary_prefs`, `interests` copied from `user_profiles` | Snapshot at creation time; profile may change |
| `itineraries` | Cost summary columns | Fast dashboard queries without parsing JSONB |
| `itinerary_items` | `trip_id` (duplicated from `itinerary.trip_id`) | Avoid double join on hot query path |
| `travel_history` | `destination_city`, `num_days`, `total_spent` | Analytics without full trip join |

### JSONB Usage Policy

| Column | Reason for JSONB |
|--------|-----------------|
| `itineraries.day_plans` | LLM output; semi-structured; evolves without migration |
| `itineraries.generation_meta` | Model name, token counts, latency — analytics-only |
| `trips.raw_request` | Original user input for fine-tuning replay |
| `hotels/restaurants/attractions.attributes` | Type-specific sparse fields; GIN-indexed for filtering |
| `recommendation_logs.request_context` | Arbitrary recommendation parameters |
| `recommendation_logs.response_snapshot` | Full recommendation payload for debugging |
| `transport_options.raw_data` | Provider API raw response for debugging |

---

## Schema Definitions

### Shared Setup

```sql
-- Required extensions
CREATE EXTENSION IF NOT EXISTS "pgcrypto";      -- gen_random_uuid()
CREATE EXTENSION IF NOT EXISTS "vector";         -- pgvector embeddings
CREATE EXTENSION IF NOT EXISTS "pg_trgm";        -- Fuzzy text search

-- Shared trigger function: auto-update updated_at
CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;
```

---

### Table: `users`

Primary identity table. Supports both password-based and OAuth users.

```sql
CREATE TABLE users (
    -- Identity
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email               VARCHAR(255) NOT NULL UNIQUE,
    hashed_password     VARCHAR(255),               -- NULL for OAuth users
    full_name           VARCHAR(255),
    avatar_url          TEXT,

    -- Authorization
    role                VARCHAR(50) NOT NULL DEFAULT 'user'
                            CHECK (role IN ('user', 'premium', 'admin')),

    -- Account state
    is_verified         BOOLEAN NOT NULL DEFAULT FALSE,
    is_active           BOOLEAN NOT NULL DEFAULT TRUE,
    last_login_at       TIMESTAMP WITH TIME ZONE,

    -- OAuth fields
    oauth_provider      VARCHAR(50),                -- 'google' | 'github' | NULL
    oauth_provider_id   VARCHAR(255),               -- Provider's user ID

    -- Audit
    created_at          TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(),
    updated_at          TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(),
    deleted_at          TIMESTAMP WITH TIME ZONE    -- Soft delete
);

-- Indexes
CREATE UNIQUE INDEX idx_users_email_active
    ON users(email)
    WHERE deleted_at IS NULL;

CREATE INDEX idx_users_role
    ON users(role)
    WHERE deleted_at IS NULL;

CREATE INDEX idx_users_oauth
    ON users(oauth_provider, oauth_provider_id)
    WHERE oauth_provider IS NOT NULL;

CREATE INDEX idx_users_last_login
    ON users(last_login_at DESC NULLS LAST)
    WHERE deleted_at IS NULL;

-- Trigger
CREATE TRIGGER trg_users_updated_at
    BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();
```

**Fields:**

| Column | Type | Constraints | Notes |
|--------|------|-------------|-------|
| `id` | UUID | PK, NOT NULL, DEFAULT gen_random_uuid() | — |
| `email` | VARCHAR(255) | NOT NULL, UNIQUE | Case-insensitive match enforced at app layer |
| `hashed_password` | VARCHAR(255) | NULL | bcrypt hash; NULL for OAuth |
| `full_name` | VARCHAR(255) | NULL | Display name |
| `avatar_url` | TEXT | NULL | S3 or provider URL |
| `role` | VARCHAR(50) | NOT NULL, CHECK | `user` \| `premium` \| `admin` |
| `is_verified` | BOOLEAN | NOT NULL, DEFAULT FALSE | Email verification |
| `is_active` | BOOLEAN | NOT NULL, DEFAULT TRUE | Account ban flag |
| `last_login_at` | TIMESTAMPTZ | NULL | Updated on each successful auth |
| `oauth_provider` | VARCHAR(50) | NULL | `google`, `github`, etc. |
| `oauth_provider_id` | VARCHAR(255) | NULL | Provider's user sub/ID |
| `created_at` | TIMESTAMPTZ | NOT NULL, DEFAULT now() | — |
| `updated_at` | TIMESTAMPTZ | NOT NULL, DEFAULT now() | Auto via trigger |
| `deleted_at` | TIMESTAMPTZ | NULL | Soft delete |

---

### Table: `user_profiles`

Extended travel preferences. 1:1 with `users`. Populated lazily on first wizard completion.

```sql
CREATE TABLE user_profiles (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id                 UUID NOT NULL UNIQUE
                                REFERENCES users(id) ON DELETE CASCADE,

    -- Dietary preferences
    dietary_restrictions    TEXT[] NOT NULL DEFAULT '{}',
    -- e.g., ['vegetarian', 'gluten-free', 'halal', 'vegan']

    -- Accommodation preferences
    accommodation_style     VARCHAR(50)
                                CHECK (accommodation_style IN ('budget', 'mid-range', 'luxury')),
    preferred_hotel_rating  SMALLINT
                                CHECK (preferred_hotel_rating BETWEEN 1 AND 5),

    -- Travel style
    pace                    VARCHAR(50)
                                CHECK (pace IN ('relaxed', 'moderate', 'packed')),
    interests               TEXT[] NOT NULL DEFAULT '{}',
    -- e.g., ['photography', 'heritage', 'food', 'adventure', 'nature']

    mobility_requirements   TEXT[] NOT NULL DEFAULT '{}',
    -- e.g., ['wheelchair_accessible', 'elevator_required', 'no_stairs']

    -- Transport preferences
    preferred_transport     TEXT[] NOT NULL DEFAULT '{}',
    -- e.g., ['train', 'flight', 'bus']
    seat_class_preference   VARCHAR(50),
    -- e.g., 'sleeper' | '3AC' | '2AC' | '1AC' | 'economy' | 'business'

    -- Budget defaults
    default_budget_currency CHAR(3) NOT NULL DEFAULT 'INR',
    default_daily_budget    NUMERIC(12, 2)
                                CHECK (default_daily_budget > 0),

    -- Home city for recurring trip planning
    home_city               VARCHAR(255),
    home_city_code          VARCHAR(10),

    -- Personalization embedding (pgvector — future)
    preference_embedding    vector(1536),

    -- Timestamps
    created_at              TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(),
    updated_at              TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now()
);

-- Indexes
CREATE INDEX idx_user_profiles_user_id
    ON user_profiles(user_id);

-- Future: Semantic similarity across user profiles
-- CREATE INDEX idx_user_profiles_embedding
--     ON user_profiles USING ivfflat (preference_embedding vector_cosine_ops)
--     WITH (lists = 100);

CREATE TRIGGER trg_user_profiles_updated_at
    BEFORE UPDATE ON user_profiles
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();
```

---

### Table: `trips`

The central planning entity. One trip = one planning request. Holds the user's intent.

```sql
CREATE TABLE trips (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id                 UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,

    -- Route
    origin_city             VARCHAR(255) NOT NULL,
    origin_city_code        VARCHAR(10),
    destination_city        VARCHAR(255) NOT NULL,
    destination_city_code   VARCHAR(10),

    -- Dates
    departure_date          DATE NOT NULL,
    return_date             DATE,
    num_days                SMALLINT NOT NULL CHECK (num_days >= 1),

    -- Budget
    total_budget            NUMERIC(12, 2) NOT NULL CHECK (total_budget > 0),
    currency                CHAR(3) NOT NULL DEFAULT 'INR',

    -- Snapshot preferences (denormalized from user_profiles at creation time)
    transport_modes         TEXT[] NOT NULL DEFAULT '{}',
    dietary_prefs           TEXT[] NOT NULL DEFAULT '{}',
    interests               TEXT[] NOT NULL DEFAULT '{}',
    num_travelers           SMALLINT NOT NULL DEFAULT 1
                                CHECK (num_travelers >= 1),

    -- Status lifecycle
    status                  VARCHAR(50) NOT NULL DEFAULT 'pending'
                                CHECK (status IN (
                                    'pending', 'generating', 'completed',
                                    'failed', 'archived'
                                )),

    -- Generation tracking
    generation_started_at   TIMESTAMP WITH TIME ZONE,
    generation_completed_at TIMESTAMP WITH TIME ZONE,
    failure_reason          TEXT,

    -- Raw user input (for fine-tuning / replay)
    raw_request             JSONB,

    -- Sharing
    share_token             VARCHAR(64) UNIQUE,
    is_public               BOOLEAN NOT NULL DEFAULT FALSE,

    -- Audit
    created_at              TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(),
    updated_at              TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(),
    deleted_at              TIMESTAMP WITH TIME ZONE
);

-- Indexes
CREATE INDEX idx_trips_user_id
    ON trips(user_id)
    WHERE deleted_at IS NULL;

CREATE INDEX idx_trips_status
    ON trips(status)
    WHERE deleted_at IS NULL;

CREATE INDEX idx_trips_created_at
    ON trips(created_at DESC)
    WHERE deleted_at IS NULL;

CREATE INDEX idx_trips_share_token
    ON trips(share_token)
    WHERE share_token IS NOT NULL;

CREATE INDEX idx_trips_departure_date
    ON trips(departure_date)
    WHERE deleted_at IS NULL;

CREATE INDEX idx_trips_user_status
    ON trips(user_id, status)
    WHERE deleted_at IS NULL;

-- GIN index on JSONB raw_request for LLM replay queries
CREATE INDEX idx_trips_raw_request
    ON trips USING GIN (raw_request)
    WHERE raw_request IS NOT NULL;

CREATE TRIGGER trg_trips_updated_at
    BEFORE UPDATE ON trips
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();
```

---

### Table: `trip_preferences`

Detailed per-trip preferences. 1:1 with `trips`. Separates preference complexity from the core trip record.

```sql
CREATE TABLE trip_preferences (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    trip_id                 UUID NOT NULL UNIQUE
                                REFERENCES trips(id) ON DELETE CASCADE,

    -- Accommodation
    accommodation_style     VARCHAR(50)
                                CHECK (accommodation_style IN ('budget', 'mid-range', 'luxury')),
    min_hotel_rating        SMALLINT DEFAULT 3
                                CHECK (min_hotel_rating BETWEEN 1 AND 5),
    require_hotel_wifi      BOOLEAN NOT NULL DEFAULT FALSE,
    require_hotel_ac        BOOLEAN NOT NULL DEFAULT FALSE,
    require_hotel_breakfast BOOLEAN NOT NULL DEFAULT FALSE,

    -- Dining
    dietary_restrictions    TEXT[] NOT NULL DEFAULT '{}',
    cuisine_preferences     TEXT[] NOT NULL DEFAULT '{}',
    -- e.g., ['South Indian', 'Punjabi', 'Chinese']
    avoid_cuisines          TEXT[] NOT NULL DEFAULT '{}',
    prefer_vegetarian_restaurants BOOLEAN NOT NULL DEFAULT FALSE,

    -- Activity preferences
    preferred_pace          VARCHAR(50)
                                CHECK (preferred_pace IN ('relaxed', 'moderate', 'packed')),
    avoid_crowded_places    BOOLEAN NOT NULL DEFAULT FALSE,
    include_photography_spots BOOLEAN NOT NULL DEFAULT FALSE,
    mobility_requirements   TEXT[] NOT NULL DEFAULT '{}',

    -- Transport
    preferred_seat_class    VARCHAR(50),
    avoid_overnight_travel  BOOLEAN NOT NULL DEFAULT FALSE,
    max_single_journey_hours SMALLINT,

    -- Budget distribution hints (optional user overrides, 0-100, must sum to 100)
    budget_weight_transport  SMALLINT DEFAULT 30,
    budget_weight_hotel      SMALLINT DEFAULT 35,
    budget_weight_food       SMALLINT DEFAULT 20,
    budget_weight_activities SMALLINT DEFAULT 10,
    budget_weight_misc       SMALLINT DEFAULT 5,

    -- Extra notes
    special_requests        TEXT,

    created_at              TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(),
    updated_at              TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now()
);

-- Constraints
ALTER TABLE trip_preferences
    ADD CONSTRAINT chk_budget_weights_sum
    CHECK (
        budget_weight_transport + budget_weight_hotel +
        budget_weight_food + budget_weight_activities +
        budget_weight_misc = 100
    );

-- Indexes
CREATE INDEX idx_trip_preferences_trip_id
    ON trip_preferences(trip_id);

CREATE INDEX idx_trip_preferences_dietary
    ON trip_preferences USING GIN (dietary_restrictions);

CREATE TRIGGER trg_trip_preferences_updated_at
    BEFORE UPDATE ON trip_preferences
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();
```

---

### Table: `itineraries`

AI-generated output. 1:1 with `trips`. Stores the complete day-by-day plan.

```sql
CREATE TABLE itineraries (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    trip_id                 UUID NOT NULL UNIQUE
                                REFERENCES trips(id) ON DELETE CASCADE,

    -- Full structured day plan (validated by Pydantic before insert)
    day_plans               JSONB NOT NULL DEFAULT '[]',
    -- Array of DayPlan objects — see schema in database_design.md

    -- AI narrative
    ai_explanation          TEXT,
    ai_tips                 TEXT[],                 -- Quick bullet tips

    -- Generation metadata
    generation_meta         JSONB NOT NULL DEFAULT '{}',
    -- { "model": "gpt-4o-mini", "prompt_tokens": 2400, "completion_tokens": 1800,
    --   "latency_ms": 12500, "schema_version": "1.0" }

    -- Budget summary (structured columns for fast dashboard queries)
    total_cost_estimate     NUMERIC(12, 2),
    transport_cost          NUMERIC(12, 2),
    accommodation_cost      NUMERIC(12, 2),
    food_cost               NUMERIC(12, 2),
    activities_cost         NUMERIC(12, 2),
    misc_cost               NUMERIC(12, 2),

    -- Versioning (supports replanning)
    version                 SMALLINT NOT NULL DEFAULT 1
                                CHECK (version >= 1),
    parent_version          SMALLINT,
    replan_reason           TEXT,

    -- Export
    pdf_url                 TEXT,
    pdf_generated_at        TIMESTAMP WITH TIME ZONE,

    created_at              TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(),
    updated_at              TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now()
);

-- Indexes
CREATE INDEX idx_itineraries_trip_id
    ON itineraries(trip_id);

CREATE INDEX idx_itineraries_day_plans
    ON itineraries USING GIN (day_plans);

CREATE INDEX idx_itineraries_version
    ON itineraries(trip_id, version);

CREATE TRIGGER trg_itineraries_updated_at
    BEFORE UPDATE ON itineraries
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();
```

---

### Table: `itinerary_items`

Structured extraction of individual activities from `day_plans` JSONB.
Enables queryable per-day, per-type line items without parsing JSON.

```sql
CREATE TYPE itinerary_item_type AS ENUM (
    'hotel_checkin', 'hotel_checkout',
    'restaurant_meal',
    'attraction_visit',
    'transport_leg',
    'free_time',
    'custom'
);

CREATE TABLE itinerary_items (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    itinerary_id        UUID NOT NULL
                            REFERENCES itineraries(id) ON DELETE CASCADE,
    trip_id             UUID NOT NULL
                            REFERENCES trips(id) ON DELETE CASCADE,
    -- trip_id denormalized here to avoid itinerary join on trip-level queries

    -- Day position
    day_number          SMALLINT NOT NULL CHECK (day_number >= 1),
    item_order          SMALLINT NOT NULL CHECK (item_order >= 1),
    item_date           DATE,

    -- Item type
    item_type           itinerary_item_type NOT NULL,

    -- Polymorphic reference to content catalogue
    ref_type            VARCHAR(50),
    -- 'hotel' | 'restaurant' | 'attraction' | NULL
    ref_id              UUID,
    -- FK to hotels.id, restaurants.id, or attractions.id (enforced at app layer)

    -- Display data (snapshot — decoupled from catalogue updates)
    title               VARCHAR(500) NOT NULL,
    description         TEXT,
    location_name       VARCHAR(500),
    address             TEXT,
    city                VARCHAR(255),

    -- Timing
    start_time          TIME,
    end_time            TIME,
    duration_minutes    INTEGER CHECK (duration_minutes > 0),

    -- Cost
    estimated_cost      NUMERIC(10, 2),
    currency            CHAR(3) DEFAULT 'INR',

    -- AI notes for this item
    ai_notes            TEXT,

    -- Item-specific metadata
    attributes          JSONB NOT NULL DEFAULT '{}',
    -- Hotel: { "room_type": "deluxe", "check_in": "14:00", "check_out": "11:00" }
    -- Restaurant: { "meal_type": "dinner", "cuisine": "South Indian", "is_vegetarian": true }
    -- Attraction: { "photography_score": 9, "best_time": "evening", "entry_fee": 50 }
    -- Transport: { "mode": "train", "provider": "Rajdhani 12951", "seat_class": "3AC" }

    created_at          TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now()
);

-- Indexes
CREATE INDEX idx_itinerary_items_itinerary_id
    ON itinerary_items(itinerary_id);

CREATE INDEX idx_itinerary_items_trip_id
    ON itinerary_items(trip_id);

CREATE INDEX idx_itinerary_items_day
    ON itinerary_items(itinerary_id, day_number, item_order);

CREATE INDEX idx_itinerary_items_ref
    ON itinerary_items(ref_type, ref_id)
    WHERE ref_id IS NOT NULL;

CREATE INDEX idx_itinerary_items_type
    ON itinerary_items(item_type);

CREATE INDEX idx_itinerary_items_attributes
    ON itinerary_items USING GIN (attributes);
```

---

### Table: `hotels`

Dedicated hotel catalogue. Queryable star rating, per-night cost, amenities.

```sql
CREATE TABLE hotels (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    -- Identity
    name                VARCHAR(500) NOT NULL,
    chain_name          VARCHAR(255),

    -- Location
    city                VARCHAR(255) NOT NULL,
    city_code           VARCHAR(10),
    state               VARCHAR(255),
    country             CHAR(2) NOT NULL DEFAULT 'IN',
    latitude            NUMERIC(10, 7),
    longitude           NUMERIC(10, 7),
    address             TEXT,
    pin_code            VARCHAR(20),

    -- Classification
    star_rating         SMALLINT NOT NULL DEFAULT 3
                            CHECK (star_rating BETWEEN 1 AND 5),
    price_bucket        VARCHAR(20)
                            CHECK (price_bucket IN ('budget', 'mid-range', 'luxury')),
    price_per_night_min NUMERIC(10, 2),
    price_per_night_max NUMERIC(10, 2),
    currency            CHAR(3) NOT NULL DEFAULT 'INR',

    -- Quality signals
    rating              NUMERIC(3, 1) CHECK (rating BETWEEN 0.0 AND 5.0),
    review_count        INTEGER NOT NULL DEFAULT 0,

    -- Amenities (queryable booleans for fast filtering)
    has_wifi            BOOLEAN NOT NULL DEFAULT FALSE,
    has_ac              BOOLEAN NOT NULL DEFAULT FALSE,
    has_pool            BOOLEAN NOT NULL DEFAULT FALSE,
    has_gym             BOOLEAN NOT NULL DEFAULT FALSE,
    has_restaurant      BOOLEAN NOT NULL DEFAULT FALSE,
    has_parking         BOOLEAN NOT NULL DEFAULT FALSE,
    is_pet_friendly     BOOLEAN NOT NULL DEFAULT FALSE,
    serves_vegetarian   BOOLEAN NOT NULL DEFAULT FALSE,

    -- Tags and media
    tags                TEXT[] NOT NULL DEFAULT '{}',
    images              TEXT[] NOT NULL DEFAULT '{}',
    thumbnail_url       TEXT,

    -- Contact
    website_url         TEXT,
    phone               VARCHAR(50),
    booking_url         TEXT,

    -- Type-specific flexible attributes
    attributes          JSONB NOT NULL DEFAULT '{}',
    -- { "check_in_time": "14:00", "check_out_time": "11:00",
    --   "cancellation_policy": "free_48h", "breakfast_included": false }

    -- Embedding (future semantic search)
    description         TEXT,
    description_embedding vector(1536),

    -- Data provenance
    source              VARCHAR(100) NOT NULL DEFAULT 'manual',
    external_id         VARCHAR(255),
    last_verified_at    TIMESTAMP WITH TIME ZONE,

    is_active           BOOLEAN NOT NULL DEFAULT TRUE,
    created_at          TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(),
    updated_at          TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now()
);

-- Indexes
CREATE INDEX idx_hotels_city
    ON hotels(city, star_rating)
    WHERE is_active;

CREATE INDEX idx_hotels_price_bucket
    ON hotels(city, price_bucket)
    WHERE is_active;

CREATE INDEX idx_hotels_rating
    ON hotels(city, rating DESC)
    WHERE is_active;

CREATE INDEX idx_hotels_tags
    ON hotels USING GIN (tags);

CREATE INDEX idx_hotels_price_range
    ON hotels(city, price_per_night_min, price_per_night_max)
    WHERE is_active;

CREATE INDEX idx_hotels_fts
    ON hotels USING GIN (
        to_tsvector('english', name || ' ' || COALESCE(description, ''))
    );

-- Future: geospatial
-- CREATE INDEX idx_hotels_geo ON hotels USING GIST(point(longitude, latitude));
-- Future: semantic search
-- CREATE INDEX idx_hotels_embedding ON hotels USING ivfflat (description_embedding vector_cosine_ops);

CREATE TRIGGER trg_hotels_updated_at
    BEFORE UPDATE ON hotels
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();
```

---

### Table: `restaurants`

Dedicated restaurant catalogue with cuisine and dietary filtering.

```sql
CREATE TABLE restaurants (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    -- Identity
    name                VARCHAR(500) NOT NULL,

    -- Location
    city                VARCHAR(255) NOT NULL,
    city_code           VARCHAR(10),
    state               VARCHAR(255),
    country             CHAR(2) NOT NULL DEFAULT 'IN',
    latitude            NUMERIC(10, 7),
    longitude           NUMERIC(10, 7),
    address             TEXT,
    pin_code            VARCHAR(20),

    -- Classification
    price_bucket        VARCHAR(20)
                            CHECK (price_bucket IN ('budget', 'mid-range', 'luxury')),
    avg_cost_for_two    NUMERIC(10, 2),
    currency            CHAR(3) NOT NULL DEFAULT 'INR',

    -- Cuisine and diet
    cuisines            TEXT[] NOT NULL DEFAULT '{}',
    -- e.g., ['South Indian', 'Punjabi', 'Chinese']
    is_vegetarian       BOOLEAN NOT NULL DEFAULT FALSE,
    is_vegan_friendly   BOOLEAN NOT NULL DEFAULT FALSE,
    is_jain_friendly    BOOLEAN NOT NULL DEFAULT FALSE,
    is_halal            BOOLEAN NOT NULL DEFAULT FALSE,
    is_gluten_free      BOOLEAN NOT NULL DEFAULT FALSE,

    -- Quality signals
    rating              NUMERIC(3, 1) CHECK (rating BETWEEN 0.0 AND 5.0),
    review_count        INTEGER NOT NULL DEFAULT 0,
    zomato_rating       NUMERIC(3, 1),

    -- Meal service
    serves_breakfast    BOOLEAN NOT NULL DEFAULT FALSE,
    serves_lunch        BOOLEAN NOT NULL DEFAULT TRUE,
    serves_dinner       BOOLEAN NOT NULL DEFAULT TRUE,

    -- Operations
    opening_hours       JSONB,
    -- { "monday": "09:00-22:00", "sunday": "10:00-21:00", ... }
    is_open_sundays     BOOLEAN,

    -- Tags and media
    tags                TEXT[] NOT NULL DEFAULT '{}',
    images              TEXT[] NOT NULL DEFAULT '{}',
    thumbnail_url       TEXT,

    -- Contact
    website_url         TEXT,
    phone               VARCHAR(50),
    zomato_url          TEXT,

    -- Flexible attributes
    attributes          JSONB NOT NULL DEFAULT '{}',
    -- { "famous_dish": "Butter Chicken", "outdoor_seating": true, "accepts_card": true }

    -- Embedding
    description         TEXT,
    description_embedding vector(1536),

    -- Data provenance
    source              VARCHAR(100) NOT NULL DEFAULT 'manual',
    external_id         VARCHAR(255),
    last_verified_at    TIMESTAMP WITH TIME ZONE,

    is_active           BOOLEAN NOT NULL DEFAULT TRUE,
    created_at          TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(),
    updated_at          TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now()
);

-- Indexes
CREATE INDEX idx_restaurants_city
    ON restaurants(city)
    WHERE is_active;

CREATE INDEX idx_restaurants_city_veg
    ON restaurants(city, is_vegetarian)
    WHERE is_active;

CREATE INDEX idx_restaurants_cuisines
    ON restaurants USING GIN (cuisines);

CREATE INDEX idx_restaurants_tags
    ON restaurants USING GIN (tags);

CREATE INDEX idx_restaurants_price
    ON restaurants(city, price_bucket, avg_cost_for_two)
    WHERE is_active;

CREATE INDEX idx_restaurants_rating
    ON restaurants(city, rating DESC)
    WHERE is_active;

CREATE INDEX idx_restaurants_fts
    ON restaurants USING GIN (
        to_tsvector('english', name || ' ' || COALESCE(description, ''))
    );

CREATE TRIGGER trg_restaurants_updated_at
    BEFORE UPDATE ON restaurants
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();
```

---

### Table: `attractions`

Points of interest — monuments, parks, museums, viewpoints.

```sql
CREATE TYPE attraction_category AS ENUM (
    'heritage', 'nature', 'adventure', 'photography',
    'religious', 'museum', 'shopping', 'nightlife',
    'beach', 'hill_station', 'waterfall', 'other'
);

CREATE TABLE attractions (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    -- Identity
    name                VARCHAR(500) NOT NULL,

    -- Location
    city                VARCHAR(255) NOT NULL,
    city_code           VARCHAR(10),
    state               VARCHAR(255),
    country             CHAR(2) NOT NULL DEFAULT 'IN',
    latitude            NUMERIC(10, 7),
    longitude           NUMERIC(10, 7),
    address             TEXT,

    -- Classification
    category            attraction_category NOT NULL DEFAULT 'other',
    price_bucket        VARCHAR(20)
                            CHECK (price_bucket IN ('free', 'budget', 'mid-range', 'luxury')),
    entry_fee           NUMERIC(10, 2) DEFAULT 0,
    entry_fee_currency  CHAR(3) DEFAULT 'INR',

    -- Quality / scoring
    rating              NUMERIC(3, 1) CHECK (rating BETWEEN 0.0 AND 5.0),
    review_count        INTEGER NOT NULL DEFAULT 0,
    photography_score   SMALLINT CHECK (photography_score BETWEEN 1 AND 10),
    -- Score for photography enthusiasts; 10 = unmissable golden hour shot

    -- Operations
    opening_hours       VARCHAR(255),
    -- e.g., "09:00 - 18:00 (Closed Fridays)"
    opening_hours_json  JSONB,
    best_time_of_day    VARCHAR(50),
    -- 'morning' | 'afternoon' | 'evening' | 'night' | 'any'
    best_season         VARCHAR(50),
    avg_duration_hours  NUMERIC(4, 1),

    -- Accessibility
    is_wheelchair_accessible BOOLEAN NOT NULL DEFAULT FALSE,
    requires_booking    BOOLEAN NOT NULL DEFAULT FALSE,
    booking_url         TEXT,

    -- Tags and media
    tags                TEXT[] NOT NULL DEFAULT '{}',
    images              TEXT[] NOT NULL DEFAULT '{}',
    thumbnail_url       TEXT,

    -- Contact / info
    website_url         TEXT,
    phone               VARCHAR(50),

    -- Flexible attributes
    attributes          JSONB NOT NULL DEFAULT '{}',
    -- { "photography_allowed": true, "guide_required": false,
    --   "nearby_eateries": true, "parking_available": true }

    -- Embedding
    description         TEXT,
    description_embedding vector(1536),

    -- Data provenance
    source              VARCHAR(100) NOT NULL DEFAULT 'manual',
    external_id         VARCHAR(255),
    last_verified_at    TIMESTAMP WITH TIME ZONE,

    is_active           BOOLEAN NOT NULL DEFAULT TRUE,
    created_at          TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(),
    updated_at          TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now()
);

-- Indexes
CREATE INDEX idx_attractions_city
    ON attractions(city, category)
    WHERE is_active;

CREATE INDEX idx_attractions_photography
    ON attractions(city, photography_score DESC)
    WHERE is_active AND photography_score IS NOT NULL;

CREATE INDEX idx_attractions_rating
    ON attractions(city, rating DESC)
    WHERE is_active;

CREATE INDEX idx_attractions_tags
    ON attractions USING GIN (tags);

CREATE INDEX idx_attractions_category
    ON attractions(category)
    WHERE is_active;

CREATE INDEX idx_attractions_fts
    ON attractions USING GIN (
        to_tsvector('english', name || ' ' || COALESCE(description, ''))
    );

-- Future: geospatial proximity search
-- CREATE INDEX idx_attractions_geo ON attractions USING GIST(point(longitude, latitude));

CREATE TRIGGER trg_attractions_updated_at
    BEFORE UPDATE ON attractions
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();
```

---

### Table: `transport_options`

Available transport choices for a trip. Sourced from static seed data or live provider APIs.

```sql
CREATE TYPE transport_mode AS ENUM (
    'train', 'flight', 'bus', 'ferry', 'taxi', 'auto', 'walk', 'drive'
);

CREATE TABLE transport_options (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    trip_id             UUID NOT NULL
                            REFERENCES trips(id) ON DELETE CASCADE,

    -- Route
    leg_order           SMALLINT NOT NULL DEFAULT 1,
    mode                transport_mode NOT NULL,
    origin              VARCHAR(255) NOT NULL,
    origin_code         VARCHAR(20),     -- Station code / IATA
    destination         VARCHAR(255) NOT NULL,
    destination_code    VARCHAR(20),

    -- Provider details
    provider_name       VARCHAR(255),
    -- e.g., "Rajdhani Express", "IndiGo 6E-201"
    provider_code       VARCHAR(100),
    -- Train number, flight number, bus route ID
    operator            VARCHAR(255),
    -- e.g., "Indian Railways", "IndiGo"

    -- Schedule
    departure_at        TIMESTAMP WITH TIME ZONE,
    arrival_at          TIMESTAMP WITH TIME ZONE,
    duration_minutes    INTEGER CHECK (duration_minutes > 0),
    is_overnight        BOOLEAN NOT NULL DEFAULT FALSE,

    -- Pricing
    seat_class          VARCHAR(50),
    -- '3AC', 'Sleeper', '2AC', '1AC', 'economy', 'business'
    cost_per_person     NUMERIC(10, 2),
    total_cost          NUMERIC(10, 2),
    currency            CHAR(3) NOT NULL DEFAULT 'INR',

    -- Availability
    availability        VARCHAR(20) DEFAULT 'unknown',
    -- 'available' | 'limited' | 'waitlist' | 'unknown'

    -- Booking
    booking_url         TEXT,
    booking_deadline    TIMESTAMP WITH TIME ZONE,

    -- Selection
    is_selected         BOOLEAN NOT NULL DEFAULT FALSE,
    -- The option actually used in the itinerary

    -- Raw provider response
    raw_data            JSONB,

    -- Source
    source              VARCHAR(100) NOT NULL DEFAULT 'seed_data',
    fetched_at          TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(),

    created_at          TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now()
);

-- Indexes
CREATE INDEX idx_transport_options_trip_id
    ON transport_options(trip_id);

CREATE INDEX idx_transport_options_mode
    ON transport_options(mode);

CREATE INDEX idx_transport_options_selected
    ON transport_options(trip_id, is_selected)
    WHERE is_selected;

CREATE INDEX idx_transport_options_route
    ON transport_options(origin, destination, mode);
```

---

### Table: `saved_trips`

User bookmarks / favourites. M:N between `users` and `trips`.

```sql
CREATE TABLE saved_trips (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    trip_id     UUID NOT NULL REFERENCES trips(id) ON DELETE CASCADE,

    -- Metadata
    label       VARCHAR(255),
    -- User-assigned label: "Dream Goa Trip", "Backup Plan"
    notes       TEXT,
    is_pinned   BOOLEAN NOT NULL DEFAULT FALSE,

    created_at  TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(),

    CONSTRAINT uq_saved_trips_user_trip UNIQUE (user_id, trip_id)
);

-- Indexes
CREATE INDEX idx_saved_trips_user_id
    ON saved_trips(user_id);

CREATE INDEX idx_saved_trips_trip_id
    ON saved_trips(trip_id);

CREATE INDEX idx_saved_trips_pinned
    ON saved_trips(user_id, is_pinned)
    WHERE is_pinned;
```

---

### Table: `travel_history`

Immutable record of completed trips. Written once when a trip moves to `completed`.
Used for personalization signal and user-facing travel stats.

```sql
CREATE TABLE travel_history (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id             UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    trip_id             UUID REFERENCES trips(id) ON DELETE SET NULL,
    -- SET NULL so history is preserved if trip is soft-deleted

    -- Destination snapshot (persisted for analytics even if trip deleted)
    origin_city         VARCHAR(255) NOT NULL,
    destination_city    VARCHAR(255) NOT NULL,
    destination_city_code VARCHAR(10),
    departure_date      DATE NOT NULL,
    return_date         DATE,
    num_days            SMALLINT NOT NULL,

    -- Financials
    total_budget        NUMERIC(12, 2),
    total_spent         NUMERIC(12, 2),
    currency            CHAR(3) NOT NULL DEFAULT 'INR',

    -- Trip context snapshot
    num_travelers       SMALLINT NOT NULL DEFAULT 1,
    transport_mode      VARCHAR(50),
    -- Primary mode used

    -- User feedback (post-trip)
    user_rating         SMALLINT CHECK (user_rating BETWEEN 1 AND 5),
    user_review         TEXT,
    would_recommend     BOOLEAN,

    -- AI performance tracking
    itinerary_version   SMALLINT,
    llm_model_used      VARCHAR(100),

    created_at          TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now()
);

-- Indexes
CREATE INDEX idx_travel_history_user_id
    ON travel_history(user_id);

CREATE INDEX idx_travel_history_destination
    ON travel_history(destination_city);

CREATE INDEX idx_travel_history_user_destination
    ON travel_history(user_id, destination_city);

CREATE INDEX idx_travel_history_departure_date
    ON travel_history(user_id, departure_date DESC);
```

---

### Table: `recommendation_logs`

Audit log of every recommendation decision made by the Recommendation Service.
Feeds into model monitoring, A/B testing, and future ranking improvement.

```sql
CREATE TYPE recommendation_service_type AS ENUM (
    'hotel', 'restaurant', 'attraction', 'transport'
);

CREATE TABLE recommendation_logs (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    trip_id             UUID REFERENCES trips(id) ON DELETE SET NULL,
    user_id             UUID REFERENCES users(id) ON DELETE SET NULL,

    -- What was recommended
    service_type        recommendation_service_type NOT NULL,
    city                VARCHAR(255) NOT NULL,

    -- Request context (snapshot of filters applied)
    request_context     JSONB NOT NULL DEFAULT '{}',
    -- { "budget_bucket": "mid-range", "dietary": ["vegetarian"],
    --   "interests": ["photography"], "num_days": 5 }

    -- Results
    result_count        SMALLINT NOT NULL DEFAULT 0,
    fallback_used       BOOLEAN NOT NULL DEFAULT FALSE,
    fallback_source     VARCHAR(100),
    -- 'google_places' | 'tripadvisor' | 'manual_override'

    -- Response snapshot (top N results)
    response_snapshot   JSONB NOT NULL DEFAULT '[]',
    -- [{ "id": "uuid", "name": "...", "score": 0.92 }, ...]

    -- Performance
    duration_ms         INTEGER,
    cache_hit           BOOLEAN NOT NULL DEFAULT FALSE,

    -- Timestamps
    created_at          TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now()
);

-- Indexes
CREATE INDEX idx_recommendation_logs_trip_id
    ON recommendation_logs(trip_id)
    WHERE trip_id IS NOT NULL;

CREATE INDEX idx_recommendation_logs_user_id
    ON recommendation_logs(user_id)
    WHERE user_id IS NOT NULL;

CREATE INDEX idx_recommendation_logs_service_city
    ON recommendation_logs(service_type, city);

CREATE INDEX idx_recommendation_logs_created_at
    ON recommendation_logs(created_at DESC);

CREATE INDEX idx_recommendation_logs_fallback
    ON recommendation_logs(fallback_used, service_type)
    WHERE fallback_used;
```

---

### Supporting Tables

#### `refresh_tokens`

```sql
CREATE TABLE refresh_tokens (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token_hash  VARCHAR(255) NOT NULL UNIQUE,
    expires_at  TIMESTAMP WITH TIME ZONE NOT NULL,
    is_revoked  BOOLEAN NOT NULL DEFAULT FALSE,
    user_agent  TEXT,
    ip_address  INET,
    created_at  TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now()
);

CREATE INDEX idx_refresh_tokens_user_id
    ON refresh_tokens(user_id);

CREATE INDEX idx_refresh_tokens_hash
    ON refresh_tokens(token_hash)
    WHERE NOT is_revoked;

CREATE INDEX idx_refresh_tokens_expires
    ON refresh_tokens(expires_at)
    WHERE NOT is_revoked;
```

#### `budget_allocations`

```sql
CREATE TABLE budget_allocations (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    trip_id                 UUID NOT NULL REFERENCES trips(id) ON DELETE CASCADE,
    itinerary_id            UUID REFERENCES itineraries(id) ON DELETE SET NULL,

    total_budget            NUMERIC(12, 2) NOT NULL,
    allocated_transport     NUMERIC(12, 2),
    allocated_hotel         NUMERIC(12, 2),
    allocated_food          NUMERIC(12, 2),
    allocated_activities    NUMERIC(12, 2),
    allocated_misc          NUMERIC(12, 2),
    buffer_amount           NUMERIC(12, 2),
    actual_total            NUMERIC(12, 2),

    price_bucket            VARCHAR(20),
    is_feasible             BOOLEAN NOT NULL DEFAULT TRUE,
    feasibility_message     TEXT,
    ai_justification        TEXT,

    daily_breakdown         JSONB NOT NULL DEFAULT '[]',
    -- [{ "day": 1, "transport": 1200, "hotel": 1500, "food": 600, "activities": 200 }]

    created_at              TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(),
    updated_at              TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now()
);

CREATE INDEX idx_budget_allocations_trip_id
    ON budget_allocations(trip_id);

CREATE TRIGGER trg_budget_allocations_updated_at
    BEFORE UPDATE ON budget_allocations
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();
```

#### `content_catalogue` (Unified View / Table)

Polymorphic unified table for hotels, restaurants, and attractions. Used by search and discovery service.

```sql
CREATE TABLE content_catalogue (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    content_type    VARCHAR(50) NOT NULL
                        CHECK (content_type IN ('hotel', 'restaurant', 'attraction')),
    ref_id          UUID NOT NULL,
    -- Points to hotels.id, restaurants.id, or attractions.id

    -- Shared fields (denormalized for search performance)
    name            VARCHAR(500) NOT NULL,
    city            VARCHAR(255) NOT NULL,
    city_code       VARCHAR(10),
    country         CHAR(2) NOT NULL DEFAULT 'IN',
    latitude        NUMERIC(10, 7),
    longitude       NUMERIC(10, 7),
    description     TEXT,
    rating          NUMERIC(3, 1),
    price_bucket    VARCHAR(20),
    tags            TEXT[],
    thumbnail_url   TEXT,

    -- Embedding for semantic search
    description_embedding vector(1536),

    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(),
    updated_at      TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(),

    CONSTRAINT uq_catalogue_ref UNIQUE (content_type, ref_id)
);

CREATE INDEX idx_catalogue_city_type
    ON content_catalogue(city, content_type)
    WHERE is_active;

CREATE INDEX idx_catalogue_tags
    ON content_catalogue USING GIN (tags);

CREATE INDEX idx_catalogue_fts
    ON content_catalogue USING GIN (
        to_tsvector('english', name || ' ' || COALESCE(description, ''))
    );

-- Future: semantic search
-- CREATE INDEX idx_catalogue_embedding
--     ON content_catalogue USING ivfflat (description_embedding vector_cosine_ops)
--     WITH (lists = 100);
```

---

## Scalability Considerations

### Connection Pooling

- **MVP**: `pool_size=5, max_overflow=10` per FastAPI worker (configured in `session.py`)
- **Growth**: PgBouncer in transaction-mode pooling between FastAPI and PostgreSQL; target 5,000+ concurrent users with a 32-connection PostgreSQL limit
- **Scale**: Multiple read replicas via `DATABASE_READ_REPLICA_URL`; route SELECT queries for `content_catalogue`, `hotels`, `restaurants`, `attractions` to replica

### Table Partitioning Plan

| Table | Strategy | Trigger |
|-------|----------|---------|
| `trips` | RANGE on `created_at` by quarter | > 5M rows |
| `recommendation_logs` | RANGE on `created_at` by month | > 10M rows |
| `itinerary_items` | RANGE on `created_at` or LIST on `item_type` | > 20M rows |
| `travel_history` | RANGE on `departure_date` by year | > 2M rows |

```sql
-- Example: future trips partitioning
-- ALTER TABLE trips RENAME TO trips_legacy;
-- CREATE TABLE trips (LIKE trips_legacy INCLUDING ALL) PARTITION BY RANGE (created_at);
-- CREATE TABLE trips_2024 PARTITION OF trips FOR VALUES FROM ('2024-01-01') TO ('2025-01-01');
```

### Index Strategy at Scale

- **Partial indexes** on soft-delete columns (`WHERE deleted_at IS NULL`) keep index size bounded
- **GIN indexes** on `TEXT[]` and `JSONB` columns enable efficient tag/attribute filtering
- **BRIN indexes** on append-only tables (`recommendation_logs`, `travel_history`) at high volume — much smaller than B-tree for monotonically increasing data

```sql
-- Add at scale for recommendation_logs
-- CREATE INDEX idx_rec_logs_created_brin
--     ON recommendation_logs USING BRIN (created_at);
```

### Vector Search Scaling

```sql
-- Phase 2: Add ivfflat indexes when > 10k rows per embedding column
CREATE INDEX idx_hotels_embedding
    ON hotels USING ivfflat (description_embedding vector_cosine_ops)
    WITH (lists = 100);

CREATE INDEX idx_restaurants_embedding
    ON restaurants USING ivfflat (description_embedding vector_cosine_ops)
    WITH (lists = 100);

CREATE INDEX idx_attractions_embedding
    ON attractions USING ivfflat (description_embedding vector_cosine_ops)
    WITH (lists = 100);

CREATE INDEX idx_user_profiles_embedding
    ON user_profiles USING ivfflat (preference_embedding vector_cosine_ops)
    WITH (lists = 50);
```

### Read / Write Split Queries

| Query Type | Target |
|-----------|--------|
| User auth, trip writes | Primary |
| Content catalogue reads | Read Replica |
| Itinerary reads (dashboard) | Read Replica |
| Recommendation queries | Read Replica |
| Admin analytics | Dedicated analytics replica |

---

## Migration Strategy

### Tooling

- **Alembic** with async SQLAlchemy support (`alembic.ini` already configured)
- **Naming convention**: `{YYYYMMDD_HHMM}_{verb}_{entity}.py`
  - Example: `20240315_1430_create_users_table.py`
- **All migrations are idempotent**: use `IF NOT EXISTS`, `IF EXISTS` guards
- **Data migrations** are separate files from schema migrations

### Workflow

```
1. Developer: alembic revision --autogenerate -m "add_photography_score_to_attractions"
2. Review generated migration file — always review before committing
3. CI: alembic upgrade head (against test database)
4. Merge to main → Deploy → alembic upgrade head (production)
```

### Zero-Downtime Patterns

| Operation | Pattern |
|-----------|---------|
| Add column (nullable) | Direct — safe, no lock |
| Add column (NOT NULL) | Add as NULL → backfill → add NOT NULL constraint |
| Add index | `CREATE INDEX CONCURRENTLY` — no table lock |
| Drop column | Expand-contract: deprecate in code → remove column in next cycle |
| Rename column | Add new column → dual-write → migrate reads → drop old |
| Change column type | Add new column → migrate → atomic swap → drop old |

```sql
-- Always use CONCURRENTLY for index creation in production
CREATE INDEX CONCURRENTLY idx_new_index ON table_name (column);
```

### Seed Data

A `seed.py` script populates initial data:

```
Cities seeded: Delhi, Mumbai, Bangalore, Goa, Jaipur, Chennai, Hyderabad, Kolkata
Per city:
  - 10+ hotels (2 budget, 5 mid-range, 3 luxury)
  - 15+ restaurants (vegetarian-heavy for Indian market)
  - 20+ attractions (spread across categories)
  - 5+ transport options (train + bus for each major corridor)
```

---

## Extension Requirements

```sql
-- Run once during database initialization
CREATE EXTENSION IF NOT EXISTS "pgcrypto";   -- gen_random_uuid()
CREATE EXTENSION IF NOT EXISTS "vector";      -- pgvector (install separately)
CREATE EXTENSION IF NOT EXISTS "pg_trgm";     -- Trigram fuzzy search

-- Verify
SELECT * FROM pg_extension WHERE extname IN ('pgcrypto', 'vector', 'pg_trgm');
```

**Docker setup**: The `docker-compose.yml` should use `pgvector/pgvector:pg16` image which ships with the `vector` extension pre-installed.

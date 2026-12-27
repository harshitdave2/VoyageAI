# AI Travel Planning Platform — Database Design

## Design Principles

1. **UUID primary keys** — all public-facing IDs use UUID v4 to prevent enumeration attacks
2. **`created_at` / `updated_at` on every table** — managed by database triggers
3. **Soft deletes** — `deleted_at TIMESTAMP NULL` instead of hard DELETE for audit trails
4. **JSONB for flexible payloads** — LLM outputs and raw provider responses stored as JSONB alongside structured columns; allows schema evolution without migrations
5. **pgvector for embeddings** — semantic search capability baked in from day one, even if unused in MVP

---

## Entity Relationship Overview

```
users ──────────────┐
  │                 │
  │ 1:1             │ 1:N
  ▼                 ▼
user_profiles     trips ──────────────────────┐
                    │                         │
                    │ 1:1                     │ 1:N
                    ▼                         ▼
                itineraries           trip_transport_legs
                    │
                    │ 1:N
          ┌─────────┼────────────┐
          ▼         ▼            ▼
   itinerary_    hotel_       restaurant_
   attractions  recommendations recommendations
                    │
                    │ M:N (via junction)
                    ▼
              content_catalogue
               (hotels, restaurants, attractions)
```

---

## Schema Definition

### Table: `users`

```sql
CREATE TABLE users (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email           VARCHAR(255) NOT NULL UNIQUE,
    hashed_password VARCHAR(255),                    -- NULL for OAuth users
    full_name       VARCHAR(255),
    role            VARCHAR(50) NOT NULL DEFAULT 'user',  -- user | premium | admin
    is_verified     BOOLEAN NOT NULL DEFAULT FALSE,
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    last_login_at   TIMESTAMP WITH TIME ZONE,
    created_at      TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(),
    updated_at      TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(),
    deleted_at      TIMESTAMP WITH TIME ZONE
);

CREATE INDEX idx_users_email ON users(email) WHERE deleted_at IS NULL;
CREATE INDEX idx_users_role  ON users(role)  WHERE deleted_at IS NULL;
```

---

### Table: `user_profiles`

Stores long-term travel preferences. 1:1 with `users`.

```sql
CREATE TABLE user_profiles (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id                 UUID NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,

    -- Dietary preferences
    dietary_restrictions    TEXT[],            -- ['vegetarian', 'gluten-free', 'halal']

    -- Accommodation preferences
    accommodation_style     VARCHAR(50),       -- 'budget' | 'mid-range' | 'luxury'
    preferred_hotel_rating  SMALLINT,          -- 1-5 stars

    -- Travel style
    pace                    VARCHAR(50),       -- 'relaxed' | 'moderate' | 'packed'
    interests               TEXT[],            -- ['photography', 'heritage', 'food', 'adventure']
    mobility_requirements   TEXT[],            -- ['wheelchair', 'elevator_required']

    -- Transport preferences
    preferred_transport     TEXT[],            -- ['train', 'flight', 'bus']
    seat_class_preference   VARCHAR(50),       -- 'sleeper' | '3AC' | '2AC' | '1AC' | 'economy'

    -- Budget defaults
    default_budget_currency CHAR(3) NOT NULL DEFAULT 'INR',
    default_daily_budget    NUMERIC(12, 2),

    -- Personalization embedding (future)
    preference_embedding    vector(1536),      -- pgvector: OpenAI ada-002 dimensions

    created_at              TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(),
    updated_at              TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now()
);

CREATE INDEX idx_user_profiles_user_id ON user_profiles(user_id);
-- Future: CREATE INDEX ON user_profiles USING ivfflat (preference_embedding vector_cosine_ops);
```

---

### Table: `trips`

The central planning entity. One trip = one planning request.

```sql
CREATE TABLE trips (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id             UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,

    -- Route
    origin_city         VARCHAR(255) NOT NULL,
    origin_city_code    VARCHAR(10),             -- IATA or internal code
    destination_city    VARCHAR(255) NOT NULL,
    destination_city_code VARCHAR(10),

    -- Dates
    departure_date      DATE NOT NULL,
    return_date         DATE,
    num_days            SMALLINT NOT NULL,

    -- Budget
    total_budget        NUMERIC(12, 2) NOT NULL,
    currency            CHAR(3) NOT NULL DEFAULT 'INR',

    -- Preferences snapshot (denormalized from profile at creation time)
    transport_modes     TEXT[] NOT NULL,         -- modes allowed for this trip
    dietary_prefs       TEXT[],
    interests           TEXT[],
    num_travelers       SMALLINT NOT NULL DEFAULT 1,

    -- Status lifecycle
    status              VARCHAR(50) NOT NULL DEFAULT 'pending',
    -- 'pending' | 'generating' | 'completed' | 'failed' | 'archived'

    -- Raw user input (for future model fine-tuning / replay)
    raw_request         JSONB,

    -- Sharing
    share_token         VARCHAR(64) UNIQUE,
    is_public           BOOLEAN NOT NULL DEFAULT FALSE,

    created_at          TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(),
    updated_at          TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(),
    deleted_at          TIMESTAMP WITH TIME ZONE
);

CREATE INDEX idx_trips_user_id    ON trips(user_id) WHERE deleted_at IS NULL;
CREATE INDEX idx_trips_status     ON trips(status)  WHERE deleted_at IS NULL;
CREATE INDEX idx_trips_created_at ON trips(created_at DESC);
CREATE INDEX idx_trips_share_token ON trips(share_token) WHERE share_token IS NOT NULL;
-- Future: partition by created_at for large scale
```

---

### Table: `itineraries`

The AI-generated output. 1:1 with `trips`.

```sql
CREATE TABLE itineraries (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    trip_id         UUID NOT NULL UNIQUE REFERENCES trips(id) ON DELETE CASCADE,

    -- Structured output
    day_plans       JSONB NOT NULL,         -- Array of DayPlan objects (see schema below)
    ai_explanation  TEXT,                   -- Free-text narrative from the AI
    generation_meta JSONB,                  -- model used, token counts, latency, version

    -- Budget summary (structured for fast querying)
    total_cost_estimate NUMERIC(12, 2),
    transport_cost      NUMERIC(12, 2),
    accommodation_cost  NUMERIC(12, 2),
    food_cost           NUMERIC(12, 2),
    activities_cost     NUMERIC(12, 2),

    -- Versioning (for replanning)
    version         SMALLINT NOT NULL DEFAULT 1,
    parent_version  SMALLINT,

    -- Export
    pdf_url         TEXT,

    created_at      TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(),
    updated_at      TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now()
);

CREATE INDEX idx_itineraries_trip_id ON itineraries(trip_id);
```

**`day_plans` JSONB structure** (informational — validated by Pydantic before insert):
```json
[
  {
    "day": 1,
    "date": "2024-03-15",
    "title": "Arrival in Mumbai",
    "theme": "arrival_and_settle",
    "transport": { "mode": "train", "name": "Rajdhani Express", "departure": "06:00", "arrival": "22:30", "cost": 1200 },
    "hotel": { "catalogue_id": "uuid", "name": "Hotel XYZ", "cost_per_night": 1500 },
    "meals": [
      { "type": "dinner", "restaurant_catalogue_id": "uuid", "name": "Shree Thaker Bhojanalay", "cost": 300, "notes": "Pure vegetarian thali" }
    ],
    "attractions": [
      { "catalogue_id": "uuid", "name": "Marine Drive", "duration_hours": 1.5, "best_time": "evening", "photography_score": 9 }
    ],
    "ai_notes": "Day 1 is primarily transit. Evening arrival leaves time for a short walk."
  }
]
```

---

### Table: `trip_transport_legs`

Structured transport segments. Extracted from `day_plans` for queryability.

```sql
CREATE TABLE trip_transport_legs (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    trip_id         UUID NOT NULL REFERENCES trips(id) ON DELETE CASCADE,
    itinerary_id    UUID NOT NULL REFERENCES itineraries(id) ON DELETE CASCADE,

    leg_order       SMALLINT NOT NULL,
    mode            VARCHAR(50) NOT NULL,       -- 'train' | 'flight' | 'bus' | 'auto' | 'walk'
    origin          VARCHAR(255) NOT NULL,
    destination     VARCHAR(255) NOT NULL,

    provider_name   VARCHAR(255),               -- "Rajdhani Express 12951"
    provider_code   VARCHAR(100),               -- Train number, flight number
    seat_class      VARCHAR(50),                -- '3AC', 'economy', etc.

    departure_at    TIMESTAMP WITH TIME ZONE,
    arrival_at      TIMESTAMP WITH TIME ZONE,
    duration_minutes INTEGER,

    cost            NUMERIC(10, 2),
    currency        CHAR(3) DEFAULT 'INR',
    booking_url     TEXT,

    raw_data        JSONB,                      -- Provider API raw response

    created_at      TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now()
);

CREATE INDEX idx_transport_legs_trip_id ON trip_transport_legs(trip_id);
CREATE INDEX idx_transport_legs_mode    ON trip_transport_legs(mode);
```

---

### Table: `content_catalogue`

A unified catalogue for hotels, restaurants, and attractions. Uses a **discriminator** column for polymorphism.

```sql
CREATE TABLE content_catalogue (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    content_type    VARCHAR(50) NOT NULL,   -- 'hotel' | 'restaurant' | 'attraction'

    -- Location
    name            VARCHAR(500) NOT NULL,
    city            VARCHAR(255) NOT NULL,
    city_code       VARCHAR(10),
    state           VARCHAR(255),
    country         CHAR(2) NOT NULL DEFAULT 'IN',
    latitude        NUMERIC(10, 7),
    longitude       NUMERIC(10, 7),
    address         TEXT,

    -- Common attributes
    description     TEXT,
    rating          NUMERIC(3, 1),          -- 0.0 to 5.0
    review_count    INTEGER DEFAULT 0,
    price_bucket    VARCHAR(20),            -- 'budget' | 'mid-range' | 'luxury'
    tags            TEXT[],                 -- ['vegetarian', 'rooftop', 'photography']
    images          TEXT[],                 -- URLs to object storage
    website_url     TEXT,
    phone           VARCHAR(50),

    -- Type-specific attributes (JSONB avoids N sparse columns)
    attributes      JSONB NOT NULL DEFAULT '{}',
    -- For hotels:      { "star_rating": 3, "has_wifi": true, "price_per_night": 1500 }
    -- For restaurants: { "cuisines": ["South Indian", "Punjabi"], "is_vegetarian": true, "avg_cost_for_two": 600 }
    -- For attractions: { "entry_fee": 50, "opening_hours": "09:00-18:00", "photography_allowed": true, "photography_score": 8 }

    -- Embedding for semantic search
    description_embedding vector(1536),

    -- Data provenance
    source          VARCHAR(100),           -- 'manual' | 'google_places' | 'tripadvisor'
    external_id     VARCHAR(255),           -- Source system ID
    last_verified_at TIMESTAMP WITH TIME ZONE,

    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(),
    updated_at      TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now()
);

-- Core lookup indexes
CREATE INDEX idx_catalogue_city         ON content_catalogue(city, content_type) WHERE is_active;
CREATE INDEX idx_catalogue_type         ON content_catalogue(content_type) WHERE is_active;
CREATE INDEX idx_catalogue_tags         ON content_catalogue USING GIN(tags);
CREATE INDEX idx_catalogue_price_bucket ON content_catalogue(price_bucket, content_type);

-- Full-text search
CREATE INDEX idx_catalogue_fts ON content_catalogue
    USING GIN(to_tsvector('english', name || ' ' || COALESCE(description, '')));

-- Geospatial (future)
-- CREATE INDEX idx_catalogue_geo ON content_catalogue USING GIST(point(longitude, latitude));

-- Semantic search (future)
-- CREATE INDEX ON content_catalogue USING ivfflat (description_embedding vector_cosine_ops) WITH (lists = 100);
```

---

### Table: `budget_allocations`

The planned budget breakdown for a trip. 1:1 with `itineraries`.

```sql
CREATE TABLE budget_allocations (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    trip_id             UUID NOT NULL REFERENCES trips(id) ON DELETE CASCADE,
    itinerary_id        UUID REFERENCES itineraries(id) ON DELETE SET NULL,

    total_budget        NUMERIC(12, 2) NOT NULL,
    allocated_transport NUMERIC(12, 2),
    allocated_hotel     NUMERIC(12, 2),
    allocated_food      NUMERIC(12, 2),
    allocated_activities NUMERIC(12, 2),
    allocated_misc      NUMERIC(12, 2),
    buffer_amount       NUMERIC(12, 2),

    -- Actual vs estimated (for post-trip tracking, future)
    actual_total        NUMERIC(12, 2),

    -- Per-day breakdown
    daily_breakdown     JSONB,
    -- [{ "day": 1, "transport": 1200, "hotel": 1500, "food": 600, "activities": 200 }]

    ai_justification    TEXT,

    created_at          TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(),
    updated_at          TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now()
);

CREATE INDEX idx_budget_allocations_trip_id ON budget_allocations(trip_id);
```

---

### Table: `events` (Future-ready, empty in MVP)

Local events at destinations — concerts, festivals, conferences.

```sql
CREATE TABLE events (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    title           VARCHAR(500) NOT NULL,
    city            VARCHAR(255) NOT NULL,
    venue           VARCHAR(500),
    latitude        NUMERIC(10, 7),
    longitude       NUMERIC(10, 7),
    event_type      VARCHAR(100),           -- 'music' | 'festival' | 'cultural' | 'sports'
    tags            TEXT[],
    starts_at       TIMESTAMP WITH TIME ZONE NOT NULL,
    ends_at         TIMESTAMP WITH TIME ZONE,
    price_from      NUMERIC(10, 2),
    ticket_url      TEXT,
    source          VARCHAR(100),
    external_id     VARCHAR(255),
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now()
);

CREATE INDEX idx_events_city_date ON events(city, starts_at) WHERE is_active;
CREATE INDEX idx_events_type      ON events(event_type, starts_at) WHERE is_active;
```

---

### Table: `refresh_tokens`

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

CREATE INDEX idx_refresh_tokens_user_id ON refresh_tokens(user_id);
CREATE INDEX idx_refresh_tokens_hash    ON refresh_tokens(token_hash) WHERE NOT is_revoked;
```

---

## Redis Data Model

| Key Pattern | Type | Content | TTL |
|---|---|---|---|
| `session:{user_id}` | Hash | user role, email | 15 min |
| `rate_limit:{user_id}:{minute}` | String (counter) | request count | 60 s |
| `cache:itinerary:v1:{trip_hash}` | String (JSON) | ItineraryResponse | 1 hr |
| `cache:transport:v1:{route_hash}` | String (JSON) | TransportOption[] | 6 hr |
| `cache:catalogue:v1:{city}:{type}` | String (JSON) | ContentCatalogue[] | 12 hr |
| `cache:llm:v1:{prompt_hash}` | String (JSON) | LLM response | 24 hr |
| `stream:itinerary:{trip_id}` | Stream | SSE event log | 2 hr |
| `lock:generate:{trip_id}` | String | Mutex for generation | 5 min |

---

## Migration Strategy

- **Tool**: Alembic with async SQLAlchemy support
- **Naming**: `{timestamp}_{short_description}.py` e.g. `20240315_add_events_table.py`
- **Workflow**: All schema changes go through migrations — no manual `ALTER TABLE` in production
- **Zero-downtime**: Additive changes only in MVP (add columns/tables). Destructive changes go through expand-contract pattern
- **Seed data**: A `seed.py` script populates `content_catalogue` with initial cities (Delhi, Mumbai, Bangalore, Goa, Jaipur) with 20+ hotels, restaurants, and attractions each

---

## Summary of Design Decisions

| Decision | Rationale |
|---|---|
| UUID PKs | Security + microservice compatibility (no auto-increment collision) |
| JSONB for `day_plans` | LLM output is semi-structured; JSONB allows evolution without migration |
| Unified `content_catalogue` | Hotels/restaurants/attractions share 80% of their schema; polymorphism avoids join complexity |
| `preference_embedding` in `user_profiles` | Embedding column is future-ready; `ivfflat` index added when data volume warrants it |
| Soft deletes | Required for user data regulation (GDPR right to erasure = set `deleted_at`, then batch purge) |
| `attributes` JSONB per content type | Avoids sparse columns in a wide table; type-specific queries use `attributes->>'key'` |

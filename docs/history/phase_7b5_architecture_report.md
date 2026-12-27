# Phase 7B.5 — Discovery Integration: Architecture Report

> **Status**: Step 1 (Architecture Analysis) + Step 2 (Data Flow Design) — awaiting approval before any code changes.

---

## STEP 1 — ARCHITECTURE ANALYSIS

### 1. Current `PlanningContext` Structure

**File**: [`context.py`](file:///d:/files/Travel%20Planner/apps/api/services/ai/context.py)

`PlanningContext` is a **frozen dataclass** (immutable after construction). Its fields are:

| Field | Type | Default | Required |
|---|---|---|---|
| `trip_id` | `Optional[str]` | — | ✓ |
| `origin_city` | `str` | — | ✓ |
| `destination_city` | `str` | — | ✓ |
| `departure_date` | `date` | — | ✓ |
| `num_days` | `int` | — | ✓ |
| `num_travelers` | `int` | — | ✓ |
| `constraint_set` | `Any` | — | ✓ |
| `context_version` | `str` | `"1.0"` | optional |
| `budget_allocation` | `Any` | `None` | optional |
| `transport_recommendation` | `Any` | `None` | optional |
| `metadata` | `dict` | `{}` | optional |

`to_template_context()` currently exposes these Jinja2 keys:

```
trip_id, origin_city, destination_city, departure_date, num_days,
num_travelers, context_version, destination_summary, budget_summary,
transport_summary,
dietary_restrictions, interests, pace, allowed_modes, preferred_modes,
direct_only, requires_wheelchair_access, max_walking_minutes,
mobility_notes, accommodation_style, is_valid_constraints,
violation_count,
total_budget, strategy_name, budget_per_day, is_feasible_budget,
selected_mode, transport_feasible, has_fallback
```

**No attraction or hotel data is currently in `PlanningContext` or `to_template_context()`.**

---

### 2. Current Planning Pipeline Flow

```
TripRequest (HTTP)
      │
      ▼
PlanningContext   ← constraint_set (Phase 5C)
                  ← budget_allocation (Phase 5B)
                  ← transport_recommendation (Phase 5A)
      │
      ▼
TripAnalysisService.analyse(context)
   • build_planning_context() → calls context.to_template_context()
   • render trip_analysis_v1.j2
   • LLM call → TripAnalysisResponse
   → TripAnalysis (frozen Pydantic)
      │
      ▼
DayStrategyService.plan(analysis, context)
   • build_strategy_context() → calls context.to_template_context()
     + overlays analysis strategy decisions
   • render day_strategy_v1.j2
   • LLM call → DayStrategyResponse
   → TripDayPlan (frozen Pydantic)
      │
      ▼
ItineraryGenerationService.generate(analysis, day_plan, context)
   • build_itinerary_context() → calls context.to_template_context()
     + overlays analysis strategy + day_plan summaries
   • render itinerary_gen_v1.j2
   • LLM call → ItineraryLLMResponse
   → GeneratedItinerary (frozen Pydantic)
```

---

### 3. Existing Context Variables Exposed to Prompts

#### `trip_analysis_v1.j2` — Required Context Keys (from registry v1.1.0)

```
origin_city, destination_city, num_days, num_travelers, departure_date,
budget_summary, transport_summary, dietary_restrictions, pace, interests,
accommodation_style, requires_wheelchair_access, direct_only,
violation_count, is_valid_constraints
```
Also uses: `total_budget`, `strategy_name`, `selected_mode`, `transport_feasible`

#### `day_strategy_v1.j2` — Required Context Keys (from registry v1.1.0)

```
origin_city, destination_city, num_days, num_travelers, departure_date,
pace, interests, dietary_restrictions, accommodation_style,
trip_style, activity_density, activity_density_reason, pacing,
pacing_reason, priority_categories, hotel_zone_strategy,
transport_strategy, food_strategy, analysis_confidence,
activities_total, activities_daily_avg,
requires_wheelchair_access, direct_only
```

#### `itinerary_gen_v1.j2` — Required Context Keys (from registry v1.1.0)

```
destination_city, origin_city, num_days, num_travelers, departure_date,
trip_style, pacing, priority_categories, hotel_zone_strategy,
transport_strategy, food_strategy,
dietary_restrictions, interests, requires_wheelchair_access,
day_plans   ← list of {day_number, theme, intensity, focus_categories, budget_label}
```

---

### 4. Current Prompt Templates

| Template | Phase | LLM Output |
|---|---|---|
| `trip_analysis_v1.j2` | 6B | Strategic blueprint (7 decisions) |
| `day_strategy_v1.j2` | 6C | Per-day themes/intensities/weights |
| `itinerary_gen_v1.j2` | 6D | Full day-by-day activity timeline |

All three templates are **knowledge-only**: the LLM invents attraction names and hotel names from its training data. No real catalogue data is injected.

---

### 5. Where Attraction Data Should Enter

**Primary injection point**: `PlanningContext.to_template_context()`

Downstream consumers (`TripAnalysisService`, `DayStrategyService`, `ItineraryGenerationService`) all call `context.to_template_context()` as their first step. Adding attraction data here propagates it automatically to all three agents.

**Template injection points**:
- `trip_analysis_v1.j2` → inject `top_attractions`, `must_see_attractions` (influences `priority_categories` decision)
- `day_strategy_v1.j2` → inject `top_attractions` (influences `focus_categories` per day)
- `itinerary_gen_v1.j2` → inject `top_attractions` (gives LLM specific, real attraction names to schedule)

**Key type**: `DiscoveryResult` from `services.attractions.domain`
- `ranked_attractions: tuple[ScoredAttraction, ...]`
- `must_see_attractions` → property returning `is_must_see=True` subset

---

### 6. Where Hotel Data Should Enter

**Primary injection point**: `PlanningContext.to_template_context()`

Same propagation path as attractions.

**Template injection points**:
- `trip_analysis_v1.j2` → inject `recommended_hotels` (influences `hotel_zone_strategy` decision)
- `day_strategy_v1.j2` → inject `recommended_hotels`, `selected_hotel_zone` (anchors zone-aware day planning)
- `itinerary_gen_v1.j2` → inject `selected_hotel`, `selected_hotel_zone` (LLM uses real hotel name/zone)

**Key type**: `HotelDiscoveryResult` from `services.hotels.domain`
- `ranked_hotels: tuple[RankedHotel, ...]`
- `top_hotel` → property returning rank-1 hotel
- `recommended_hotels` → property returning `is_recommended=True` subset

---

### 7. Potential Circular Dependency Risks

| Risk | Assessment |
|---|---|
| `services.attractions` ← `services.ai` | **None** — attraction domain has no AI imports |
| `services.hotels` ← `services.ai` | **None** — hotel domain has no AI imports |
| `services.ai.context` ← `services.attractions` | **Potential** — must use `TYPE_CHECKING` guard or `Any` typing |
| `services.ai.context` ← `services.hotels` | **Potential** — same mitigation |
| Template key collision | **None found** — no existing key named `top_attractions`, `must_see_attractions`, `recommended_hotels`, `selected_hotel_zone` |

**Mitigation**: `PlanningContext` already uses `Any` typing for `budget_allocation` and `transport_recommendation` (comment: "typed loosely to avoid circular import"). The same pattern applies: type both new fields as `Any = None`.

---

### 8. Files Requiring Modification

| File | Change |
|---|---|
| [`context.py`](file:///d:/files/Travel%20Planner/apps/api/services/ai/context.py) | Add 2 optional fields + extend `to_template_context()` |
| [`registry.py`](file:///d:/files/Travel%20Planner/apps/api/services/ai/prompts/registry.py) | Add new optional keys to v1.1.0 definitions (non-breaking) |
| [`trip_analysis_v1.j2`](file:///d:/files/Travel%20Planner/apps/api/services/ai/prompts/templates/trip_analysis_v1.j2) | Add optional `{% if top_attractions %}` sections |
| [`day_strategy_v1.j2`](file:///d:/files/Travel%20Planner/apps/api/services/ai/prompts/templates/day_strategy_v1.j2) | Add optional `{% if top_attractions %}` and `{% if selected_hotel_zone %}` |
| [`itinerary_gen_v1.j2`](file:///d:/files/Travel%20Planner/apps/api/services/ai/prompts/templates/itinerary_gen_v1.j2) | Add optional `{% if selected_hotel %}` sections |
| **New**: `test_context_discovery_integration.py` | Step 3 tests |
| **New**: `test_discovery_integration.py` | Step 8 integration tests |

**No changes to**:
- `TripAnalysisService.analyse()` signature
- `DayStrategyService.plan()` signature
- `ItineraryGenerationService.generate()` signature
- Any existing schema (`TripAnalysisResponse`, `DayStrategyResponse`, `ItineraryLLMResponse`)
- Any existing test

---

## STEP 2 — DATA FLOW DESIGN

### Proposed Object Graph

```
TripRequest (HTTP)
      │
      ├─────────────────────────┐
      ▼                         ▼
AttractionDiscoveryService   HotelDiscoveryService
  .discover(city, ...)          .discover(city, ...)
      │                         │
      ▼                         ▼
DiscoveryResult            HotelDiscoveryResult
(field name in ctx:          (field name in ctx:
 attraction_discovery_result) hotel_discovery_result)
      │                         │
      └──────────┬──────────────┘
                 ▼
         PlanningContext
         ├── trip_id
         ├── origin_city
         ├── destination_city
         ├── departure_date
         ├── num_days / num_travelers
         ├── constraint_set
         ├── budget_allocation
         ├── transport_recommendation
         ├── attraction_discovery_result: DiscoveryResult | None  ← NEW
         └── hotel_discovery_result: HotelDiscoveryResult | None  ← NEW
                 │
                 ▼ .to_template_context()
         Template Dict
         ├── ... (all existing 30 keys — UNCHANGED)
         ├── top_attractions: list[dict] | []       ← NEW
         ├── must_see_attractions: list[dict] | []  ← NEW
         ├── recommended_hotels: list[dict] | []    ← NEW
         └── selected_hotel_zone: str | ""          ← NEW
                 │
          ┌──────┴──────────┐
          ▼                 ▼
  TripAnalysisService   DayStrategyService
  (reads top_attractions,  (reads top_attractions,
   must_see_attractions,    recommended_hotels,
   recommended_hotels)      selected_hotel_zone)
          │                 │
          └──────┬──────────┘
                 ▼
       ItineraryGenerationService
       (reads top_attractions,
        selected_hotel, selected_hotel_zone)
```

---

### Field Specifications

#### New fields on `PlanningContext`

```python
attraction_discovery_result: Any = None   # DiscoveryResult | None
hotel_discovery_result: Any = None        # HotelDiscoveryResult | None
```

- **Optional**: both default to `None`
- **Backward compatible**: all existing constructors still work unchanged
- **Frozen**: preserved — new fields follow same `Any` typed pattern
- **Serialization**: not serialized to template dict directly — extracted into flat keys by `to_template_context()`

#### New keys added by `to_template_context()`

```python
# Attractions
"top_attractions": [
    {
        "name": str,            # attraction.name
        "category": str,        # attraction.category.value
        "is_must_see": bool,
        "rating": float | None,
        "best_time_of_day": str | None,
        "description": str,
        "rank": int
    },
    ...
]  # Empty list [] when no discovery result

"must_see_attractions": [
    {
        "name": str,
        "category": str,
        "description": str
    },
    ...
]  # Subset of top_attractions where is_must_see=True. Empty [] when absent.

# Hotels
"recommended_hotels": [
    {
        "name": str,          # hotel.name
        "style": str,         # hotel.style.value
        "zone": str,          # hotel.zone
        "rating": float | None,
        "price_per_night": float,
        "rank": int,
        "is_recommended": bool
    },
    ...
]  # Empty list [] when no discovery result

"selected_hotel_zone": str   # top_hotel.hotel.zone if available, else ""
```

#### Ownership Rules

| Object | Owner | Lifecycle |
|---|---|---|
| `DiscoveryResult` | Caller (orchestrator/API) | Created before `PlanningContext` |
| `HotelDiscoveryResult` | Caller (orchestrator/API) | Created before `PlanningContext` |
| `PlanningContext` | Caller (orchestrator/API) | Immutable, passed to all 3 agents |
| Template dict keys | `PlanningContext.to_template_context()` | Regenerated per call |

#### Lifecycle

```
1. Orchestrator calls AttractionDiscoveryService.discover() → DiscoveryResult
2. Orchestrator calls HotelDiscoveryService.discover()      → HotelDiscoveryResult
3. Orchestrator builds PlanningContext(
       ...,
       attraction_discovery_result=discovery_result,   # may be None
       hotel_discovery_result=hotel_result,            # may be None
   )
4. PlanningContext is passed unchanged to:
       TripAnalysisService.analyse(context)
       DayStrategyService.plan(analysis, context)
       ItineraryGenerationService.generate(analysis, day_plan, context)
5. Each service calls context.to_template_context() which flattens
   all discovery data into the Jinja2 template dict.
```

---

### Template Injection Summary

#### `trip_analysis_v1.j2` — new optional section

```jinja2
{% if top_attractions %}
KNOWN ATTRACTIONS (from local catalogue — use these to calibrate priority_categories)
======================================================================================
{% for a in top_attractions %}
  {{ loop.index }}. {{ a.name }} [{{ a.category }}]{% if a.is_must_see %} ★ must-see{% endif %}{% if a.rating %} — {{ a.rating }}/5{% endif %}
{% endfor %}
{% endif %}

{% if must_see_attractions %}
MUST-SEE HIGHLIGHTS: {% for a in must_see_attractions %}{{ a.name }}{% if not loop.last %}, {% endif %}{% endfor %}
{% endif %}

{% if recommended_hotels %}
KNOWN HOTELS (use to calibrate hotel_zone_strategy)
====================================================
{% for h in recommended_hotels %}
  {{ loop.index }}. {{ h.name }} [{{ h.style }}, {{ h.zone }}]
{% endfor %}
{% endif %}
```

#### `day_strategy_v1.j2` — new optional section

```jinja2
{% if top_attractions %}
AVAILABLE ATTRACTIONS (use for focus_categories guidance)
=========================================================
{% for a in top_attractions[:8] %}
  {{ a.rank }}. {{ a.name }} [{{ a.category }}]
{% endfor %}
{% endif %}

{% if selected_hotel_zone %}
HOTEL BASE: {{ selected_hotel_zone }} — plan days around this zone when practical.
{% endif %}
```

#### `itinerary_gen_v1.j2` — new optional section

```jinja2
{% if top_attractions %}
AVAILABLE ATTRACTIONS (prefer these real attractions over invented ones)
=========================================================================
{% for a in top_attractions %}
  {{ a.rank }}. {{ a.name }} [{{ a.category }}]{% if a.best_time_of_day %} — best {{ a.best_time_of_day }}{% endif %}
     {{ a.description }}
{% endfor %}
{% endif %}

{% if selected_hotel_zone %}
HOTEL ZONE: {{ selected_hotel_zone }}
{% endif %}
```

---

## Open Questions for Review

> [!IMPORTANT]
> **Before Step 3 begins, please confirm the following design decisions:**

1. **Top-N cap on attractions in template**: Should `top_attractions` include all ranked attractions, or cap at N (e.g. 10)? Recommendation: cap at **10** for `trip_analysis` and `day_strategy`, **15** for `itinerary_gen`.

2. **`required_context_keys` handling**: The new keys (`top_attractions`, `must_see_attractions`, `recommended_hotels`, `selected_hotel_zone`) are **always present** in the template dict (as empty lists / empty string when no discovery). This means they do NOT need to be added to `required_context_keys` — the templates check them with `{% if %}`. Confirm this approach.

3. **Hotel zone extraction**: `selected_hotel_zone` is extracted from `hotel_discovery_result.top_hotel.hotel.zone`. If `hotel_discovery_result` is None, it defaults to `""`. Confirm.

4. **Serialization of frozenset**: `HotelCandidate.amenities` is a `frozenset`. It will NOT be included in the template dict to avoid serialization issues. Only `name`, `style`, `zone`, `rating`, `price_per_night`, `rank`, `is_recommended` are exposed. Confirm.

5. **`context_version` bump**: Should adding the two new optional fields bump `context_version` from `"1.0"` to `"1.1"`? Recommendation: **Yes, if explicitly set by caller** — the default remains `"1.0"` so existing callers are unaffected.

---

## Files Changed in Steps 3–10

| Step | File(s) | Change |
|---|---|---|
| 3 | `context.py` | +2 optional fields, extend `to_template_context()` |
| 4 | `context.py` | Extend `_extract_attraction_context()`, `_extract_hotel_context()` |
| 5 | `trip_analysis_v1.j2` | Optional attraction + hotel sections |
| 6 | `day_strategy_v1.j2` | Optional attraction + hotel zone sections |
| 7 | `itinerary_gen_v1.j2` | Optional attraction + hotel sections |
| 8 | `test_context_discovery_integration.py` (NEW) | Steps 3+4 tests |
| 8 | `test_pipeline_discovery_integration.py` (NEW) | Step 8 integration tests |
| 9 | — | Run full pytest suite |
| 10 | — | Jaipur live walkthrough |

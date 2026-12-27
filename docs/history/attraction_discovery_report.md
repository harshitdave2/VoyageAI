# Attraction Discovery — Live Output, Architecture & Dependency Graph

---

## Part 1 — Live Output

```python
AttractionDiscoveryService().discover(
    city="Jaipur",
    interests=["history", "culture"],
)
```

### Discovery metadata

| Field | Value |
|---|---|
| City | Jaipur |
| Interests | `["history", "culture"]` |
| Trip style | `None` (not set) |
| Total candidates | 12 |
| Filtered count | 12 (no filters applied) |
| Fallback triggered | No |
| Weights | `category_match=0.35, rating=0.25, review_count=0.20, popularity=0.20` |

---

### Top 10 Ranked Attractions

| # | Score | Category | Must-See | Name | Rating | Reviews | Pop | Fee |
|---|---|---|---|---|---|---|---|---|
| 1 | **1.0000** | heritage | ✅ | Amber Fort | 4.6 | 48,500 | 0.95 | ₹200 |
| 2 | **1.0000** | heritage | ✅ | City Palace | 4.5 | 38,200 | 0.92 | ₹190 |
| 3 | **1.0000** | heritage | ✅ | Hawa Mahal | 4.5 | 52,100 | 0.97 | ₹50 |
| 4 | 0.9390 | food | — | Chokhi Dhani | 4.4 | 34,200 | 0.88 | ₹700 |
| 5 | 0.9186 | heritage | — | Nahargarh Fort | 4.4 | 21,700 | 0.82 | ₹50 |
| 6 | 0.9030 | heritage | — | Jantar Mantar | 4.3 | 18,900 | 0.78 | ₹70 |
| 7 | 0.8817 | heritage | — | Jaigarh Fort | 4.3 | 14,200 | 0.70 | ₹70 |
| 8 | 0.8685 | museum | — | Albert Hall Museum | 4.3 | 11,900 | 0.65 | ₹150 |
| 9 | 0.7254 | shopping | — | Johri Bazaar | 4.1 | 12,500 | 0.68 | Free |
| 10 | 0.6045 | photography | — | Jal Mahal | 4.2 | 28,400 | 0.85 | Free |

---

### Per-dimension Score Breakdown

> Format: `category_match + rating + review_count + popularity + must_see_bonus = total`

````carousel
**#1 Amber Fort** `score = 1.0000`

| Dimension | Contribution | Raw |
|---|---|---|
| `category_match` | **0.3500** | `1.00` — "heritage" → HERITAGE category: direct hit |
| `rating` | **0.2300** | `0.92` — 4.6 / 5.0 |
| `review_count` | **0.1994** | `0.997` — log(48501) / log(50001) |
| `popularity` | **0.1900** | `0.95` |
| `must_see_bonus` | **+0.0500** | is_must_see = True |
| **Total** | **1.0000** | clamped to 1.0 |

> Reason: Strong match for heritage interest; highly rated (4.6/5); must-see attraction; best visited in the morning.

<!-- slide -->

**#2 City Palace** `score = 1.0000`

| Dimension | Contribution | Raw |
|---|---|---|
| `category_match` | **0.3500** | `1.00` — heritage: direct hit |
| `rating` | **0.2250** | `0.90` — 4.5 / 5.0 |
| `review_count` | **0.1950** | `0.975` — log(38201) / log(50001) |
| `popularity` | **0.1840** | `0.92` |
| `must_see_bonus` | **+0.0500** | is_must_see = True |
| **Total** | **1.0040** → **1.0000** | clamped |

> Reason: Strong match for heritage interest; highly rated (4.5/5); must-see attraction; best visited in the morning.

<!-- slide -->

**#3 Hawa Mahal** `score = 1.0000`

| Dimension | Contribution | Raw |
|---|---|---|
| `category_match` | **0.3500** | `1.00` — heritage: direct hit |
| `rating` | **0.2250** | `0.90` — 4.5 / 5.0 |
| `review_count` | **0.2000** | `1.00` — 52,100 reviews ≈ soft_max |
| `popularity` | **0.1940** | `0.97` |
| `must_see_bonus` | **+0.0500** | is_must_see = True |
| **Total** | **1.0190** → **1.0000** | clamped |

> Reason: Strong match for heritage interest; highly rated (4.5/5); must-see attraction; budget-friendly (₹50); best visited in the morning.

<!-- slide -->

**#4 Chokhi Dhani** `score = 0.9390`

| Dimension | Contribution |
|---|---|
| `category_match` | **0.3500** — "culture" → FOOD category: direct hit via `_INTEREST_TO_CATEGORIES["culture"]` |
| `rating` | **0.2200** — 4.4 / 5.0 |
| `review_count` | **0.1930** — 34,200 reviews |
| `popularity` | **0.1760** — 0.88 |
| `must_see_bonus` | **0.0000** |
| **Total** | **0.9390** |

> Reason: Strong match for food interest; highly rated (4.4/5); best visited in the evening.

> [!NOTE]
> "culture" maps to `[HERITAGE, MUSEUM, FOOD]` in `_INTEREST_TO_CATEGORIES`. Chokhi Dhani is category=FOOD → full 1.0 category hit.

<!-- slide -->

**#8 Albert Hall Museum** `score = 0.8685`

| Dimension | Contribution |
|---|---|
| `category_match` | **0.3500** — "history" → MUSEUM: direct hit |
| `rating` | **0.2150** — 4.3 / 5.0 |
| `review_count` | **0.1735** — 11,900 reviews |
| `popularity` | **0.1300** — 0.65 |
| `must_see_bonus` | **0.0000** |
| **Total** | **0.8685** |

> Reason: Strong match for museum interest; highly rated (4.3/5); best visited in the morning.

<!-- slide -->

**#9 Johri Bazaar** `score = 0.7254`

| Dimension | Contribution |
|---|---|
| `category_match` | **0.2100** — SHOPPING partially overlaps "culture" via tag match (score = 0.6 partial) |
| `rating` | **0.2050** — 4.1 / 5.0 |
| `review_count` | **0.1744** — 12,500 reviews |
| `popularity` | **0.1360** — 0.68 |
| `must_see_bonus` | **0.0000** |
| **Total** | **0.7254** |

> Reason: Partial match for your interests; well rated (4.1/5); free entry; best visited in the afternoon.

<!-- slide -->

**#10 Jal Mahal** `score = 0.6045`

| Dimension | Contribution |
|---|---|
| `category_match` | **0.0350** — PHOTOGRAPHY: only 0.1 raw × 0.35 weight. No tag/interest overlap with "history"/"culture" |
| `rating` | **0.2100** — 4.2 / 5.0 |
| `review_count` | **0.1895** — 28,400 reviews |
| `popularity` | **0.1700** — 0.85 |
| `must_see_bonus` | **0.0000** |
| **Total** | **0.6045** |

> Reason: Well rated (4.2/5); free entry; best visited in the evening.

> [!NOTE]
> Jal Mahal ranks #10 despite high reviews (28,400) and popularity (0.85) because its PHOTOGRAPHY category has zero interest alignment with "history"/"culture" — demonstrating that category_match (weight 0.35) is the dominant discriminator.
````

---

## Part 2 — Integration Architecture (no code)

### Goal

Wire `AttractionDiscoveryService` into the `PlanningContext → DayStrategy → ItineraryGeneration` pipeline so downstream agents receive pre-ranked attraction lists rather than discovering them on the fly.

---

### Where AttractionDiscoveryService fits

```
TripRequest
    │
    ├─► BudgetAllocator          ──► BudgetAllocation
    ├─► TransportService         ──► TransportRecommendation
    ├─► ConstraintEngine         ──► ConstraintSet
    ├─► AttractionDiscoveryService ──► DiscoveryResult   ← NEW
    │
    └─► PlanningContext (assembles all of the above)
                │
                ▼
          TripAnalysisService
                │
                ▼
          DayStrategyService   (reads discovery_result.ranked_attractions)
                │
                ▼
          ItineraryGenService  (slots ranked attractions into time slots)
```

---

### Changes to `PlanningContext`

**New optional field** (mirrors existing `budget_allocation` / `transport_recommendation` pattern):

```
discovery_result: DiscoveryResult | None = None
```

This field would be populated by the orchestrator **before** passing context to `DayStrategyService`. All existing fields remain unchanged — no breaking change.

**`to_template_context()` extension** — adds a new `_extract_discovery_context()` private helper (matching the pattern of `_extract_budget_context`) that emits:

| Template key | Source |
|---|---|
| `top_attractions` | `discovery_result.ranked_attractions[:8]` — names, categories, scores |
| `must_see_attractions` | `discovery_result.must_see_attractions` — names only |
| `discovery_available` | `True` if `discovery_result` is not None |
| `attraction_categories` | Distinct categories present in results |

---

### Changes to `DayStrategyService`

`DayStrategyService.build_strategy_context()` already merges `PlanningContext` via `context.to_template_context()`. **No service logic changes needed** — the new template keys flow automatically.

The Jinja2 prompt template (`day_strategy_v1.j2`) would gain an optional block:

```
{% if discovery_available %}
Top attractions in {{ destination_city }}:
{% for a in top_attractions %}
  - {{ a.name }} [{{ a.category }}] score={{ a.score }}
    {% if a.is_must_see %}MUST-SEE{% endif %}
{% endfor %}
{% endif %}
```

The LLM can then calibrate `focus_categories` and `intensity` to the available pool — e.g., if must-see attractions are all `heritage`, it can assign `DayTheme.EXPLORATION` with `focus_categories=["heritage"]` on Day 2.

---

### Changes to `ItineraryGenService`

`ItineraryGenService` currently builds itineraries from `TripDayPlan.days` (the output of `DayStrategyService`). With discovery integrated:

1. **Input enrichment**: `PlanningContext.discovery_result` is passed through to `ItineraryGenService` alongside `TripDayPlan`.
2. **Per-day selection**: For each `DayStrategy`, filter `discovery_result.ranked_attractions` by `DayStrategy.focus_categories` to get the candidate pool for that day.
3. **Slot assignment**: Assign top-N candidates to time slots based on `DayStrategy.intensity` (LIGHT=2, MODERATE=3-4, FULL=5-6 attractions).
4. **Must-see guarantee**: Must-see attractions are always included before lower-ranked ones.

**No new public methods** are needed — this is an internal enrichment of the existing itinerary building logic.

---

### Orchestration sequence (Phase 7 pipeline)

```
1. Fetch constraints, budget, transport  → existing Phase 5 services
2. AttractionDiscoveryService.discover() → DiscoveryResult           ← NEW
3. Build PlanningContext(discovery_result=result)                     ← extended
4. TripAnalysisService.analyse()         → TripAnalysis
5. DayStrategyService.plan()             → TripDayPlan
6. ItineraryGenService.generate()        → Itinerary  (uses discovery_result)
```

> [!IMPORTANT]
> Step 2 is **non-blocking** — if the city is unknown, `DiscoveryResult.is_empty=True` and the pipeline degrades gracefully (LLM generates without attraction hints). No new error paths are introduced.

---

## Part 3 — Dependency Graph

```mermaid
graph TD
    subgraph Inputs
        TR["TripRequest\n(user input)"]
    end

    subgraph Phase5["Phase 5 — Planning Primitives"]
        CS["ConstraintEngine\n→ ConstraintSet"]
        BA["BudgetAllocator\n→ BudgetAllocation"]
        TS["TransportService\n→ TransportRecommendation"]
    end

    subgraph Phase7A["Phase 7A — Attraction Discovery"]
        AR["AttractionRepository\n(InMemory / future API)"]
        AD["AttractionDiscoveryService\n→ DiscoveryResult"]
        AR --> AD
    end

    subgraph Phase6A["Phase 6A — Planning Context"]
        PC["PlanningContext\n(immutable bundle)"]
    end

    subgraph Phase6B["Phase 6B — Trip Analysis"]
        TA["TripAnalysisService\n→ TripAnalysis"]
    end

    subgraph Phase6C["Phase 6C — Day Strategy"]
        DS["DayStrategyService\n→ TripDayPlan"]
    end

    subgraph Phase7B["Phase 7B — Itinerary Generation"]
        IG["ItineraryGenService\n→ Itinerary"]
    end

    subgraph LLM["LLM Provider"]
        LLMp["LLMProvider\n(OpenAI / Mock)"]
    end

    TR --> CS
    TR --> BA
    TR --> TS
    TR --> AD

    CS --> PC
    BA --> PC
    TS --> PC
    AD --> PC

    PC --> TA
    LLMp --> TA

    TA --> DS
    PC --> DS
    LLMp --> DS

    DS --> IG
    PC --> IG
    LLMp --> IG

    style AD fill:#4a90e2,color:#fff,stroke:#2c5f8a
    style AR fill:#7bb3f0,color:#fff,stroke:#2c5f8a
    style PC fill:#f5a623,color:#fff,stroke:#c47d0e
    style TA fill:#7ed321,color:#fff,stroke:#5a9a18
    style DS fill:#7ed321,color:#fff,stroke:#5a9a18
    style IG fill:#9b59b6,color:#fff,stroke:#6c3483
    style LLMp fill:#e74c3c,color:#fff,stroke:#a93226
```

---

### Data flow summary

| Edge | Payload | Direction |
|---|---|---|
| `TripRequest → AttractionDiscoveryService` | `city, interests, trip_style, pace` | sync call |
| `AttractionRepository → AttractionDiscoveryService` | `list[AttractionCandidate]` | in-process |
| `AttractionDiscoveryService → PlanningContext` | `DiscoveryResult` (frozen) | constructor arg |
| `PlanningContext → TripAnalysisService` | full context bundle | passed by ref |
| `PlanningContext → DayStrategyService` | full context bundle | passed by ref |
| `DayStrategyService → ItineraryGenService` | `TripDayPlan` (frozen tuple) | passed by ref |
| `PlanningContext → ItineraryGenService` | `discovery_result` (via context) | passed by ref |
| `LLMProvider → {TripAnalysis, DayStrategy, ItineraryGen}` | raw JSON text | async await |

> [!TIP]
> `PlanningContext` is the **single coupling point** between Phase 5/7A and the AI agents. Adding `discovery_result` to it requires touching exactly one class and one template — all three AI services stay unchanged at the method signature level.

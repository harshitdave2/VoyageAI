"""
ItineraryGenerationService — Phase 6D.

The Itinerary Generation Agent: converts TripAnalysis + TripDayPlan +
PlanningContext into a structured GeneratedItinerary by calling the LLM
with the itinerary_gen_v1 prompt.

The agent makes ONE LLM call for the entire trip. The LLM selects and
describes activities by name/category; Python resolves all costs from
BudgetAllocation and TripDayPlan.

Budget design
-------------
Cost attribution follows the Phase 6D decision:
  * Day-total costs only — no per-activity cost in Phase 6D.
  * GeneratedDay.daily_cost_activities ← DayStrategy.budget_target_amount
    (already computed deterministically in Phase 6C)
  * GeneratedDay.daily_cost_hotel ← BudgetAllocation.amount(HOTEL) / num_days
    (equal split across all days, including arrival and departure)
  * GeneratedDay.daily_cost_food  ← BudgetAllocation.amount(FOOD)  / num_days
    (equal split)
  * Trip-level transport + misc come from BudgetAllocation directly.
  * No arithmetic is delegated to the LLM.

Responsibilities
----------------
1. build_itinerary_context()  — merge TripAnalysis + TripDayPlan +
                                PlanningContext into a Jinja2 template dict.
2. render_prompt()            — render itinerary_gen_v1.j2.
3. _call_with_retry()         — call LLM; retry on LLMValidationError.
4. _validate_day_count()      — service-level check after schema validation.
5. _resolve_costs()           — deterministic DayCosts for each day.
6. _build_generated_itinerary() — assemble GeneratedItinerary domain object.
7. _build_generation_log()    — build ItineraryGenerationLog for audit.

Design decisions
----------------
* Single LLM call for all days — consistent strategy, lower cost.
* Retry on LLMValidationError only — infrastructure errors propagate.
* temperature=0.1 — lower than analysis/day_strategy for schedule consistency.
* max_tokens=6000 — longer: full day-by-day content.
* MockLLMProvider in all tests — zero real API calls.

Usage::

    provider = MockLLMProvider()
    renderer = PromptRenderer()
    registry = create_default_registry()
    service  = ItineraryGenerationService(provider, renderer, registry)

    itinerary, log = await service.generate(analysis, day_plan, context)
"""

from __future__ import annotations

import time
from datetime import timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Optional

import structlog

from schemas.itinerary_gen import ItineraryDayPayload, ItineraryLLMResponse
from services.ai.analysis.domain import TripAnalysis
from services.ai.context import PlanningContext
from services.ai.day_strategy.domain import TripDayPlan
from services.ai.itinerary.domain import (
    ActivityType,
    DayCosts,
    GeneratedActivity,
    GeneratedDay,
    GeneratedItinerary,
    ItineraryGenerationLog,
)
from services.ai.itinerary.exceptions import (
    ItineraryContextError,
    ItineraryGenerationValidationError,
)
from services.ai.prompts.registry import PromptRegistry
from services.ai.prompts.renderer import PromptRenderer
from services.ai.provider.base import (
    GenerationRequest,
    LLMProvider,
    LLMValidationError,
)
from services.ai.validation.validator import StructuredResponseValidator

logger = structlog.get_logger(__name__)

# Prompt name and version used by this service
_PROMPT_NAME    = "itinerary_gen"
_PROMPT_VERSION = "1.1.0"

# Default rounding scale
_DECIMAL_SCALE = Decimal("0.01")

# System prompt
_SYSTEM_PROMPT = (
    "You are an expert AI travel itinerary planner specialising in Indian destinations. "
    "Your job is to create a detailed day-by-day activity schedule for an entire trip. "
    "You must respond with a single, valid JSON object — no prose, no markdown. "
    "The `days` array must contain EXACTLY one entry per travel day. "
    "Do NOT include any cost, price, currency, INR, or ₹ values anywhere in your response. "
    "Do NOT perform arithmetic. Provide narrative descriptions and activity sequences only."
)


class ItineraryGenerationService:
    """
    Itinerary Generation Agent — converts TripAnalysis + TripDayPlan +
    PlanningContext into a GeneratedItinerary.

    Parameters
    ----------
    provider
        LLM provider (MockLLMProvider in tests; OpenAIProvider in prod).
    renderer
        PromptRenderer for Jinja2 template rendering.
    registry
        PromptRegistry containing the itinerary_gen prompt definition.
    max_retries
        Maximum LLM call attempts on validation failure. Default 2.
    temperature
        Sampling temperature. Lower = more deterministic. Default 0.1.
    max_tokens
        Maximum completion tokens. Default 6000 (full itinerary is longer).
    """

    def __init__(
        self,
        provider:     LLMProvider,
        renderer:     PromptRenderer,
        registry:     PromptRegistry,
        *,
        max_retries:  int   = 2,
        temperature:  float = 0.1,
        max_tokens:   int   = 6000,
    ) -> None:
        self._provider    = provider
        self._renderer    = renderer
        self._registry    = registry
        self._max_retries = max_retries
        self._temperature = temperature
        self._max_tokens  = max_tokens
        self._validator   = StructuredResponseValidator()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def generate(
        self,
        analysis:  TripAnalysis,
        day_plan:  TripDayPlan,
        context:   PlanningContext,
    ) -> tuple[GeneratedItinerary, ItineraryGenerationLog]:
        """
        Run the Itinerary Generation Agent for a complete trip.

        Parameters
        ----------
        analysis
            Completed TripAnalysis from Phase 6B (strategic blueprint).
        day_plan
            Completed TripDayPlan from Phase 6C (per-day structure + budget weights).
        context
            Fully-built PlanningContext (budget, transport, constraints).

        Returns
        -------
        tuple[GeneratedItinerary, ItineraryGenerationLog]
            The complete itinerary and its audit log.

        Raises
        ------
        ItineraryContextError
            The analysis, day_plan, or context is missing required fields.
        ItineraryGenerationValidationError
            The LLM failed to produce a valid response after all retries,
            or the response had the wrong number of days.
        LLMTimeoutError / LLMRateLimitError / LLMConfigurationError
            Provider-level errors propagate unchanged.
        """
        log = logger.bind(
            trip_id=context.trip_id,
            destination=context.destination_city,
            num_days=context.num_days,
        )
        log.info("itinerary_generation_started")

        # 1. Build template context
        template_ctx = self.build_itinerary_context(analysis, day_plan, context)

        # 2. Render prompt
        user_prompt = self.render_prompt(template_ctx)

        # 3. Build GenerationRequest
        request = GenerationRequest(
            system_prompt=_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            temperature=self._temperature,
            max_tokens=self._max_tokens,
        )

        # 4. Call LLM with retry
        t0 = time.monotonic()
        response_schema, _raw, attempt_count, llm_response = (
            await self._call_with_retry(request, context.trip_id)
        )
        elapsed_ms = (time.monotonic() - t0) * 1000.0

        # 5. Service-level validation: day count
        self._validate_day_count(response_schema, context)

        # 6. Resolve costs deterministically
        day_costs = self._resolve_costs(day_plan, context)

        # 7. Extract trip-level costs (transport, misc) from BudgetAllocation
        transport_total, misc_total = self._get_trip_level_costs(context)

        # 8. Build domain object
        itinerary = self._build_generated_itinerary(
            response_schema,
            analysis,
            day_plan,
            context,
            day_costs=day_costs,
            transport_total=transport_total,
            misc_total=misc_total,
        )

        # 9. Build audit log
        generation_log = ItineraryGenerationLog.from_itinerary(
            itinerary,
            retry_count=attempt_count - 1,
            llm_model=llm_response.model if llm_response else None,
            latency_ms=elapsed_ms,
            prompt_tokens=(
                llm_response.usage.prompt_tokens if llm_response else None
            ),
            completion_tokens=(
                llm_response.usage.completion_tokens if llm_response else None
            ),
        )

        log.info(
            "itinerary_generation_completed",
            overall_confidence=itinerary.overall_confidence,
            num_days=itinerary.num_days,
            grand_total=str(itinerary.grand_total_cost),
            attempts=attempt_count,
            latency_ms=round(elapsed_ms, 1),
        )

        return itinerary, generation_log

    # ------------------------------------------------------------------
    # Context building
    # ------------------------------------------------------------------

    def build_itinerary_context(
        self,
        analysis: TripAnalysis,
        day_plan: TripDayPlan,
        context:  PlanningContext,
    ) -> dict:
        """
        Build the flat Jinja2 template context by merging:
          - TripAnalysis strategic decisions
          - TripDayPlan per-day strategy summaries (no cost amounts)
          - PlanningContext trip identity and constraints

        Budget label mapping (LLM sees qualitative labels, not amounts):
          DayIntensity.LIGHT    → "light"
          DayIntensity.MODERATE → "moderate"
          DayIntensity.FULL     → "full"

        Raises ItineraryContextError if the registry prompt is not found
        or required context keys are missing.
        """
        # Base planning context (trip identity, budget summary, constraints)
        template_ctx = context.to_template_context()

        # Overlay trip analysis strategy decisions
        strategy = analysis.strategy
        template_ctx.update({
            "trip_style":          strategy.trip_style.value,
            "pacing":              strategy.pacing.value,
            "priority_categories": strategy.priority_categories.value,
            "hotel_zone_strategy": strategy.hotel_zone_strategy.value,
            "transport_strategy":  strategy.transport_strategy.value,
            "food_strategy":       strategy.food_strategy.value,
        })

        # Build per-day strategy list (no cost amounts — only qualitative labels)
        day_plan_ctx = []
        for ds in day_plan.days:
            day_plan_ctx.append({
                "day_number":        ds.day_number,
                "theme":             ds.theme.value,
                "intensity":         ds.intensity.value,
                "focus_categories":  ds.focus_categories,
                "budget_label":      ds.intensity.value,   # light | moderate | full
            })
        template_ctx["day_plans"] = day_plan_ctx

        # Validate prompt definition exists and required keys are present
        try:
            prompt_def = self._registry.get(_PROMPT_NAME, _PROMPT_VERSION)
        except Exception as exc:
            raise ItineraryContextError(
                f"Prompt '{_PROMPT_NAME}' v{_PROMPT_VERSION} not found in registry: {exc}",
                trip_id=context.trip_id,
            ) from exc

        missing = [
            k for k in prompt_def.required_context_keys
            if k not in template_ctx
        ]
        if missing:
            raise ItineraryContextError(
                f"Itinerary context is missing required template keys: {missing}",
                trip_id=context.trip_id,
                missing_fields=missing,
            )

        return template_ctx

    # ------------------------------------------------------------------
    # Prompt rendering
    # ------------------------------------------------------------------

    def render_prompt(self, template_ctx: dict) -> str:
        """
        Render itinerary_gen_v1.j2 with the given context dict.
        Raises TemplateRenderError (from PromptRenderer) on failure.
        """
        prompt_def = self._registry.get(_PROMPT_NAME, _PROMPT_VERSION)
        return self._renderer.render(prompt_def.template_file, template_ctx)

    # ------------------------------------------------------------------
    # LLM call with retry
    # ------------------------------------------------------------------

    async def _call_with_retry(
        self,
        request:  GenerationRequest,
        trip_id:  Optional[str],
    ):
        """
        Call the LLM and validate against ItineraryLLMResponse.
        Retries on LLMValidationError up to max_retries total attempts.
        All other errors propagate immediately.
        """
        last_error: Optional[Exception] = None
        last_raw:   Optional[str]       = None
        llm_response = None

        for attempt in range(1, self._max_retries + 1):
            bound = logger.bind(attempt=attempt, max_retries=self._max_retries)
            try:
                llm_response = await self._provider.generate(request)
                last_raw = llm_response.content

                # Raise if the LLM hit max_tokens (partial JSON)
                if llm_response.finish_reason == "length":
                    raise LLMValidationError(
                        "LLM response was truncated (finish_reason='length'). "
                        "Increase max_tokens or reduce trip length.",
                        raw_content=last_raw,
                        schema_name="ItineraryLLMResponse",
                    )

                validated = self._validator.validate(last_raw, ItineraryLLMResponse)
                bound.debug("itinerary_generation_llm_validated", attempt=attempt)
                return validated, last_raw, attempt, llm_response

            except LLMValidationError as exc:
                last_error = exc
                last_raw = exc.raw_content
                bound.warning(
                    "itinerary_generation_validation_failed",
                    attempt=attempt,
                    error=str(exc),
                )
                if attempt == self._max_retries:
                    break

        raise ItineraryGenerationValidationError(
            f"ItineraryGenerationService: LLM response validation failed after "
            f"{self._max_retries} attempt(s). Last error: {last_error}",
            trip_id=trip_id,
            attempts=self._max_retries,
            raw_response=last_raw,
        )

    # ------------------------------------------------------------------
    # Service-level validation
    # ------------------------------------------------------------------

    def _validate_day_count(
        self,
        response: ItineraryLLMResponse,
        context:  PlanningContext,
    ) -> None:
        """
        Ensure the LLM returned exactly num_days days.

        Raises ItineraryGenerationValidationError if the count is wrong.
        This is a service-level check (not schema-level) because the
        expected count comes from context, not from the response itself.
        """
        actual = len(response.days)
        expected = context.num_days
        if actual != expected:
            raise ItineraryGenerationValidationError(
                f"ItineraryGenerationService: LLM returned {actual} day(s) "
                f"but expected {expected} (num_days={expected}).",
                trip_id=context.trip_id,
                attempts=self._max_retries,
            )

        # Verify the day_number set equals {1, …, num_days}
        day_numbers = {d.day_number for d in response.days}
        expected_set = set(range(1, expected + 1))
        if day_numbers != expected_set:
            raise ItineraryGenerationValidationError(
                f"ItineraryGenerationService: day_numbers {sorted(day_numbers)} "
                f"do not match expected {sorted(expected_set)}.",
                trip_id=context.trip_id,
                attempts=self._max_retries,
            )

    # ------------------------------------------------------------------
    # Deterministic cost resolution
    # ------------------------------------------------------------------

    def _resolve_costs(
        self,
        day_plan: TripDayPlan,
        context:  PlanningContext,
    ) -> dict[int, DayCosts]:
        """
        Build DayCosts for each day in a fully deterministic way.

        Rules (Phase 6D decisions):
          - activities  = DayStrategy.budget_target_amount  (from Phase 6C)
          - hotel       = BudgetAllocation.amount(HOTEL) / num_days
          - food        = BudgetAllocation.amount(FOOD)  / num_days
          - Equal split for hotel and food across ALL days (including
            arrival and departure).

        Returns
        -------
        dict[int, DayCosts]
            Mapping of day_number → DayCosts.
        """
        hotel_total, food_total = self._get_hotel_food_totals(context)
        num_days = Decimal(str(max(context.num_days, 1)))

        hotel_per_day = (hotel_total / num_days).quantize(
            _DECIMAL_SCALE, rounding=ROUND_HALF_UP
        )
        food_per_day = (food_total / num_days).quantize(
            _DECIMAL_SCALE, rounding=ROUND_HALF_UP
        )

        result: dict[int, DayCosts] = {}
        for ds in day_plan.days:
            result[ds.day_number] = DayCosts(
                activities=ds.budget_target_amount,
                hotel=hotel_per_day,
                food=food_per_day,
            )
        return result

    def _get_hotel_food_totals(
        self,
        context: PlanningContext,
    ) -> tuple[Decimal, Decimal]:
        """
        Extract hotel and food totals from BudgetAllocation.
        Returns (Decimal("0"), Decimal("0")) if no allocation is available.
        """
        if context.budget_allocation is None:
            return Decimal("0"), Decimal("0")
        try:
            from services.budget.domain import BudgetCategory  # noqa: PLC0415
            hotel = Decimal(str(
                context.budget_allocation.amount(BudgetCategory.ACCOMMODATION)
            ))
            food = Decimal(str(
                context.budget_allocation.amount(BudgetCategory.FOOD)
            ))
            return hotel, food
        except Exception:
            return Decimal("0"), Decimal("0")

    def _get_trip_level_costs(
        self,
        context: PlanningContext,
    ) -> tuple[Decimal, Decimal]:
        """
        Extract trip-level transport and misc totals from BudgetAllocation.
        Returns (Decimal("0"), Decimal("0")) if no allocation is available.
        """
        if context.budget_allocation is None:
            return Decimal("0"), Decimal("0")
        try:
            from services.budget.domain import BudgetCategory  # noqa: PLC0415
            transport = Decimal(str(
                context.budget_allocation.amount(BudgetCategory.TRANSPORT)
            ))
            misc = Decimal(str(
                context.budget_allocation.amount(BudgetCategory.MISC)
            ))
            return transport, misc
        except Exception:
            return Decimal("0"), Decimal("0")

    # ------------------------------------------------------------------
    # Domain conversion
    # ------------------------------------------------------------------

    def _build_generated_itinerary(
        self,
        response:        ItineraryLLMResponse,
        analysis:        TripAnalysis,
        day_plan:        TripDayPlan,
        context:         PlanningContext,
        *,
        day_costs:       dict[int, DayCosts],
        transport_total: Decimal,
        misc_total:      Decimal,
    ) -> GeneratedItinerary:
        """
        Convert a validated ItineraryLLMResponse → GeneratedItinerary domain object.

        For each day:
          - Injects date from context.departure_date + day_number - 1
          - Injects theme and intensity from TripDayPlan
          - Injects DayCosts (activities, hotel, food)
          - Converts ItineraryActivityPayload → GeneratedActivity
            (with cost=Decimal("0"))
          - Warns (does not raise) for:
              * Missing hotel_checkin on day 1
              * Missing hotel_checkout on last day
              * Departure-day attractions after 14:00

        Computes category totals as sums across all GeneratedDay objects.
        """
        sorted_payloads = sorted(response.days, key=lambda d: d.day_number)

        # Build a day_number → DayStrategy map for O(1) lookup
        strategy_map = {ds.day_number: ds for ds in day_plan.days}

        generated_days: list[GeneratedDay] = []
        for payload in sorted_payloads:
            day_num  = payload.day_number
            ds       = strategy_map.get(day_num)
            costs    = day_costs.get(day_num, DayCosts(Decimal("0"), Decimal("0"), Decimal("0")))

            # Compute calendar date
            day_date = context.departure_date + timedelta(days=day_num - 1)

            # Convert activities
            activities = tuple(
                GeneratedActivity(
                    sequence=act.sequence,
                    time=act.time,
                    activity_type=ActivityType(act.activity_type),
                    title=act.title,
                    description=act.description,
                    duration_minutes=act.duration_minutes,
                    location_name=act.location_name,
                    cost=Decimal("0"),          # Phase 6D decision: day-total only
                    catalogue_ref=act.catalogue_ref,
                )
                for act in sorted(payload.activities, key=lambda a: a.sequence)
            )

            # Soft warnings for structural expectations
            self._warn_day_structure(payload, context.num_days)

            generated_days.append(GeneratedDay(
                day_number=day_num,
                date=day_date,
                title=payload.title,
                theme=ds.theme.value if ds else "exploration",
                intensity=ds.intensity.value if ds else "moderate",
                activities=activities,
                hotel_name=payload.hotel_name,
                hotel_zone=payload.hotel_zone,
                meals_summary=payload.meals_summary,
                daily_cost_activities=costs.activities,
                daily_cost_hotel=costs.hotel,
                daily_cost_food=costs.food,
                ai_notes=payload.ai_notes,
            ))

        # Compute category totals
        total_activities = sum(
            (d.daily_cost_activities for d in generated_days), Decimal("0")
        )
        total_hotel = sum(
            (d.daily_cost_hotel for d in generated_days), Decimal("0")
        )
        total_food = sum(
            (d.daily_cost_food for d in generated_days), Decimal("0")
        )

        return GeneratedItinerary(
            trip_id=context.trip_id,
            destination_city=context.destination_city,
            origin_city=context.origin_city,
            num_days=context.num_days,
            days=tuple(generated_days),
            overall_confidence=response.overall_confidence,
            total_cost_activities=total_activities,
            total_cost_hotel=total_hotel,
            total_cost_food=total_food,
            total_cost_transport=transport_total,
            total_cost_misc=misc_total,
            planning_notes=response.planning_notes,
            context_version=context.context_version,
            metadata={
                "prompt_name":    _PROMPT_NAME,
                "prompt_version": _PROMPT_VERSION,
                "analysis_id":    str(analysis.analysis_id),
                "plan_id":        str(day_plan.plan_id),
            },
        )

    def _warn_day_structure(
        self,
        payload: ItineraryDayPayload,
        num_days: int,
    ) -> None:
        """
        Log soft warnings for expected structural items.
        Never raises — structural warnings do not block generation.
        """
        activity_types = [a.activity_type for a in payload.activities]

        # Day 1: expect hotel_checkin
        if payload.day_number == 1 and "hotel_checkin" not in activity_types:
            logger.warning(
                "itinerary_day1_missing_checkin",
                day_number=1,
                types_present=activity_types,
            )

        # Last day: expect hotel_checkout
        if payload.day_number == num_days and "hotel_checkout" not in activity_types:
            logger.warning(
                "itinerary_last_day_missing_checkout",
                day_number=num_days,
                types_present=activity_types,
            )

        # Departure day: attractions should end by 14:00
        if payload.day_number == num_days:
            for act in payload.activities:
                if act.activity_type == "attraction" and act.time and act.time > "14:00":
                    logger.warning(
                        "itinerary_departure_day_late_attraction",
                        day_number=num_days,
                        activity_title=act.title,
                        time=act.time,
                    )

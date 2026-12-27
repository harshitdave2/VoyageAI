"""
DayStrategyService — Phase 6C.

The Day Strategy Agent: converts TripAnalysis + PlanningContext into a
structured TripDayPlan by calling the LLM with the day_strategy_v1 prompt.

The agent makes ONE LLM call for the entire trip, receiving all days at once
in a `days` array. This produces a consistent cross-day strategy.

Budget design
-------------
The LLM provides budget_weight ∈ [0.0, 2.0] for each day (relative weight;
1.0 = average day). The service computes budget_target_amount deterministically:

    activities_total = BudgetAllocation.amount(ACTIVITIES)
    weight_sum       = Σ(budget_weight across all days)
    day_amount_i     = activities_total × (weight_i / weight_sum)

If no BudgetAllocation is available, budget_target_amount defaults to Decimal("0").
No arithmetic is delegated to the LLM.

Responsibilities
----------------
1. build_strategy_context()  — combine TripAnalysis decisions + PlanningContext
                               fields into a flat Jinja2 template dict.
2. render_prompt()           — render day_strategy_v1.j2 via PromptRenderer.
3. _call_with_retry()        — call the LLM; retry on LLMValidationError.
4. _compute_budget_amounts() — deterministic weight-based INR allocation.
5. _build_trip_day_plan()    — convert DayStrategyResponse → TripDayPlan.
6. _build_strategy_log()     — audit trail for storage.

Design decisions
----------------
* Single LLM call for all days — consistent strategy, lower cost.
* Retry on LLMValidationError only — infrastructure errors propagate.
* MockLLMProvider in all tests — zero real API calls.

Usage::

    provider = MockLLMProvider()
    renderer = PromptRenderer()
    registry = create_default_registry()
    service  = DayStrategyService(provider=provider, renderer=renderer, registry=registry)

    plan, log = await service.plan(analysis, context)
"""

from __future__ import annotations

import time
from decimal import ROUND_HALF_UP, Decimal
from typing import Optional

import structlog

from schemas.day_strategy import DayStrategyPayload, DayStrategyResponse
from services.ai.analysis.domain import TripAnalysis
from services.ai.context import PlanningContext
from services.ai.day_strategy.domain import (
    DayIntensity,
    DayStrategy,
    DayStrategyLog,
    DayTheme,
    TripDayPlan,
)
from services.ai.day_strategy.exceptions import (
    DayStrategyContextError,
    DayStrategyValidationError,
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
_PROMPT_NAME    = "day_strategy"
_PROMPT_VERSION = "1.1.0"

# Default budget_weight used when the LLM provides weight_sum == 0
_DEFAULT_WEIGHT = Decimal("1.0")

# System prompt
_SYSTEM_PROMPT = (
    "You are an expert AI travel strategist specialising in Indian destinations. "
    "Your job is to define the day-by-day structure for an entire trip. "
    "You must respond with a single, valid JSON object — no prose, no markdown. "
    "The `days` array must contain one entry per travel day, ordered by day_number. "
    "For budget_weight, provide a number between 0.0 and 2.0 — do NOT include "
    "any currency amounts or perform arithmetic."
)


class DayStrategyService:
    """
    Day Strategy Agent — converts TripAnalysis + PlanningContext → TripDayPlan.

    Parameters
    ----------
    provider
        LLM provider (MockLLMProvider in tests; OpenAIProvider in prod).
    renderer
        PromptRenderer for Jinja2 template rendering.
    registry
        PromptRegistry containing the day_strategy prompt definition.
    max_retries
        Maximum LLM call attempts on validation failure. Default 2.
    temperature
        Sampling temperature. Lower = more deterministic. Default 0.2.
    max_tokens
        Maximum completion tokens. Default 3000 (multi-day response is longer).
    """

    def __init__(
        self,
        provider: LLMProvider,
        renderer: PromptRenderer,
        registry: PromptRegistry,
        *,
        max_retries: int = 2,
        temperature: float = 0.2,
        max_tokens: int = 3000,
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

    async def plan(
        self,
        analysis: TripAnalysis,
        context: PlanningContext,
    ) -> tuple[TripDayPlan, DayStrategyLog]:
        """
        Run the Day Strategy Agent for a complete trip.

        Parameters
        ----------
        analysis
            Completed TripAnalysis from Phase 6B (strategy decisions).
        context
            Fully-built PlanningContext (budget, transport, constraints).

        Returns
        -------
        tuple[TripDayPlan, DayStrategyLog]
            The multi-day strategic plan and its audit log.

        Raises
        ------
        DayStrategyContextError
            The analysis or context is missing required fields.
        DayStrategyValidationError
            The LLM failed to produce a valid response after all retries.
        LLMTimeoutError / LLMRateLimitError / LLMConfigurationError
            Provider-level errors propagate unchanged.
        """
        log = logger.bind(
            trip_id=context.trip_id,
            destination=context.destination_city,
            num_days=context.num_days,
        )
        log.info("day_strategy_started")

        # 1. Build template context
        template_ctx = self.build_strategy_context(analysis, context)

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

        # 5. Compute budget amounts deterministically from BudgetAllocation
        activities_total = self._get_activities_total(context)
        budget_amounts = self._compute_budget_amounts(
            response_schema.days, activities_total
        )

        # 6. Convert to domain objects
        plan = self._build_trip_day_plan(
            response_schema, analysis, context,
            budget_amounts=budget_amounts,
            activities_total=activities_total,
        )
        strategy_log = DayStrategyLog.from_plan(
            plan,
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
            "day_strategy_completed",
            overall_confidence=plan.overall_confidence,
            num_days=plan.num_days,
            attempts=attempt_count,
            latency_ms=round(elapsed_ms, 1),
            activities_total=str(activities_total),
        )

        return plan, strategy_log

    # ------------------------------------------------------------------
    # Context building
    # ------------------------------------------------------------------

    def build_strategy_context(
        self,
        analysis: TripAnalysis,
        context: PlanningContext,
    ) -> dict:
        """
        Build the flat Jinja2 template context by merging:
          - TripAnalysis strategic decisions
          - PlanningContext trip identity, budget reference figures, constraints

        Budget reference values (activities_total, activities_daily_avg) are
        included as human-readable context only — the LLM uses them to calibrate
        budget_weight values, not to compute amounts.

        Raises DayStrategyContextError if the registry prompt is not found or
        required context keys are missing.
        """
        # Start with base planning context
        template_ctx = context.to_template_context()

        # Overlay trip analysis decisions
        strategy = analysis.strategy
        template_ctx.update({
            "trip_style":              strategy.trip_style.value,
            "activity_density":        strategy.activity_density.value,
            "activity_density_reason": strategy.activity_density.reason,
            "pacing":                  strategy.pacing.value,
            "pacing_reason":           strategy.pacing.reason,
            "priority_categories":     strategy.priority_categories.value,
            "hotel_zone_strategy":     strategy.hotel_zone_strategy.value,
            "transport_strategy":      strategy.transport_strategy.value,
            "food_strategy":           strategy.food_strategy.value,
            "analysis_confidence":     f"{analysis.overall_confidence:.0%}",
            "analysis_notes":          analysis.planning_notes or "",
        })

        # Budget reference figures (read-only context for the LLM prompt)
        activities_total = self._get_activities_total(context)
        if activities_total > Decimal("0") and context.num_days > 0:
            daily_avg = (
                activities_total / Decimal(context.num_days)
            ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        else:
            daily_avg = Decimal("0")

        template_ctx.update({
            "activities_total":    f"{activities_total:.0f}",
            "activities_daily_avg": f"{daily_avg:.0f}",
        })

        # Validate prompt definition exists and required keys are present
        try:
            prompt_def = self._registry.get(_PROMPT_NAME, _PROMPT_VERSION)
        except Exception as exc:
            raise DayStrategyContextError(
                f"Prompt '{_PROMPT_NAME}' v{_PROMPT_VERSION} not found in registry: {exc}",
                trip_id=context.trip_id,
            ) from exc

        missing = [
            k for k in prompt_def.required_context_keys
            if k not in template_ctx
        ]
        if missing:
            raise DayStrategyContextError(
                f"Strategy context is missing required template keys: {missing}",
                trip_id=context.trip_id,
                missing_fields=missing,
            )

        return template_ctx

    # ------------------------------------------------------------------
    # Prompt rendering
    # ------------------------------------------------------------------

    def render_prompt(self, template_ctx: dict) -> str:
        """
        Render day_strategy_v1.j2 with the given context dict.
        Raises TemplateRenderError (from PromptRenderer) on failure.
        """
        prompt_def = self._registry.get(_PROMPT_NAME, _PROMPT_VERSION)
        return self._renderer.render(prompt_def.template_file, template_ctx)

    # ------------------------------------------------------------------
    # LLM call with retry
    # ------------------------------------------------------------------

    async def _call_with_retry(
        self,
        request: GenerationRequest,
        trip_id: Optional[str],
    ):
        """
        Call the LLM and validate against DayStrategyResponse.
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

                validated = self._validator.validate(last_raw, DayStrategyResponse)
                bound.debug("day_strategy_llm_validated", attempt=attempt)
                return validated, last_raw, attempt, llm_response

            except LLMValidationError as exc:
                last_error = exc
                last_raw = exc.raw_content
                bound.warning(
                    "day_strategy_validation_failed",
                    attempt=attempt,
                    error=str(exc),
                )
                if attempt == self._max_retries:
                    break

        raise DayStrategyValidationError(
            f"DayStrategyService: LLM response validation failed after "
            f"{self._max_retries} attempt(s). Last error: {last_error}",
            trip_id=trip_id,
            attempts=self._max_retries,
            raw_response=last_raw,
        )

    # ------------------------------------------------------------------
    # Deterministic budget allocation
    # ------------------------------------------------------------------

    def _get_activities_total(self, context: PlanningContext) -> Decimal:
        """
        Extract total activities budget from BudgetAllocation.
        Returns Decimal("0") if no allocation is available.
        """
        if context.budget_allocation is None:
            return Decimal("0")
        try:
            from services.budget.domain import BudgetCategory  # noqa: PLC0415
            return Decimal(str(
                context.budget_allocation.amount(BudgetCategory.ACTIVITIES)
            ))
        except Exception:
            return Decimal("0")

    def _compute_budget_amounts(
        self,
        payloads: list[DayStrategyPayload],
        activities_total: Decimal,
    ) -> dict[int, Decimal]:
        """
        Deterministically allocate activities_total across all days using
        the LLM-provided budget_weight values.

        Formula:
            weight_sum     = Σ(budget_weight for all days)
            day_amount_i   = activities_total × (weight_i / weight_sum)

        If weight_sum is zero (all weights are 0), equal distribution is used.
        Results are rounded to 2 decimal places (ROUND_HALF_UP).

        Parameters
        ----------
        payloads
            DayStrategyPayload list from the validated LLM response.
        activities_total
            Total activities budget (INR) from BudgetAllocation.

        Returns
        -------
        dict[int, Decimal]
            Mapping of day_number → budget_target_amount (INR).
        """
        if activities_total <= Decimal("0") or not payloads:
            return {p.day_number: Decimal("0") for p in payloads}

        weight_sum = sum(Decimal(str(p.budget_weight)) for p in payloads)

        if weight_sum <= Decimal("0"):
            # Fallback: equal distribution
            per_day = (activities_total / Decimal(len(payloads))).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
            return {p.day_number: per_day for p in payloads}

        result: dict[int, Decimal] = {}
        for p in payloads:
            fraction = Decimal(str(p.budget_weight)) / weight_sum
            amount = (activities_total * fraction).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
            result[p.day_number] = amount

        return result

    # ------------------------------------------------------------------
    # Domain conversion
    # ------------------------------------------------------------------

    def _build_trip_day_plan(
        self,
        response: DayStrategyResponse,
        analysis: TripAnalysis,
        context: PlanningContext,
        *,
        budget_amounts: dict[int, Decimal],
        activities_total: Decimal,
    ) -> TripDayPlan:
        """
        Convert a validated DayStrategyResponse → TripDayPlan domain object.

        Enum coercion and budget_target_amount injection happen here.
        Days are sorted by day_number before wrapping in the tuple.
        """
        sorted_payloads = sorted(response.days, key=lambda d: d.day_number)

        day_strategies = tuple(
            DayStrategy(
                day_number=payload.day_number,
                theme=DayTheme(payload.theme),
                intensity=DayIntensity(payload.intensity),
                focus_categories=payload.focus_categories,
                budget_weight=payload.budget_weight,
                budget_target_amount=budget_amounts.get(
                    payload.day_number, Decimal("0")
                ),
                confidence=payload.confidence,
                reason=payload.reason,
            )
            for payload in sorted_payloads
        )

        return TripDayPlan(
            trip_id=context.trip_id,
            destination_city=context.destination_city,
            num_days=context.num_days,
            days=day_strategies,
            total_activities_budget=activities_total,
            overall_confidence=response.overall_confidence,
            planning_notes=response.planning_notes,
            metadata={
                "prompt_name":    _PROMPT_NAME,
                "prompt_version": _PROMPT_VERSION,
                "analysis_id":    str(analysis.analysis_id),
            },
        )

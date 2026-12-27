"""
TripAnalysisService — Phase 6B.

The Trip Analysis Agent: converts a PlanningContext into a structured
TripAnalysis by calling the LLM with the trip_analysis_v1 prompt.

Responsibilities
----------------
1. build_planning_context()  — extend PlanningContext.to_template_context()
                               with analysis-specific fields.
2. render_prompt()           — render trip_analysis_v1.j2 via PromptRenderer.
3. _call_with_retry()        — call the LLM provider; retry on validation
                               failures (max `max_retries` attempts total).
4. _build_trip_analysis()    — convert TripAnalysisResponse → TripAnalysis
                               domain object.
5. _build_decision_log()     — build PlanningDecisionLog for audit/storage.

Design decisions
----------------
* Provider abstraction mandatory — callers inject an LLMProvider; no SDK types.
* retry on LLMValidationError only (not timeout/rate-limit — those propagate).
* All outputs are validated Pydantic models before returning.
* The service is async (I/O bound: LLM API call).
* MockLLMProvider is used in all tests — no real OpenAI calls.

Usage::

    provider = MockLLMProvider()
    renderer = PromptRenderer()
    registry = create_default_registry()
    service  = TripAnalysisService(provider=provider, renderer=renderer, registry=registry)

    analysis, log = await service.analyse(context)
"""

from __future__ import annotations

import time
from typing import Optional

import structlog

from schemas.analysis import TripAnalysisResponse
from services.ai.analysis.domain import (
    ActivityDensity,
    DecisionLogEntry,
    PacingStyle,
    PlanningDecision,
    PlanningDecisionLog,
    TripAnalysis,
    TripStrategy,
    TripStyle,
)
from services.ai.analysis.exceptions import (
    TripAnalysisContextError,
    TripAnalysisValidationError,
)
from services.ai.context import PlanningContext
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
_PROMPT_NAME    = "trip_analysis"
_PROMPT_VERSION = "1.1.0"

# System prompt sent alongside the user (rendered Jinja2) prompt
_SYSTEM_PROMPT = (
    "You are an expert AI travel strategist specialising in Indian destinations. "
    "Your job is to determine the optimal planning strategy for a trip. "
    "You must respond with a single, valid JSON object — no prose, no markdown. "
    "Every planning decision must include value, confidence, and reason fields."
)


class TripAnalysisService:
    """
    Trip Analysis Agent — converts PlanningContext → TripAnalysis.

    Parameters
    ----------
    provider
        LLM provider to call (MockLLMProvider in tests; OpenAIProvider in prod).
    renderer
        PromptRenderer for Jinja2 template rendering.
    registry
        PromptRegistry containing the trip_analysis prompt definition.
    max_retries
        Maximum number of LLM call attempts on validation failure. Default 2.
    temperature
        LLM sampling temperature. Lower = more deterministic. Default 0.2.
    max_tokens
        Maximum tokens for the LLM completion. Default 2048.
    """

    def __init__(
        self,
        provider: LLMProvider,
        renderer: PromptRenderer,
        registry: PromptRegistry,
        *,
        max_retries: int = 2,
        temperature: float = 0.2,
        max_tokens: int = 2048,
    ) -> None:
        self._provider      = provider
        self._renderer      = renderer
        self._registry      = registry
        self._max_retries   = max_retries
        self._temperature   = temperature
        self._max_tokens    = max_tokens
        self._validator     = StructuredResponseValidator()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def analyse(
        self,
        context: PlanningContext,
    ) -> tuple[TripAnalysis, PlanningDecisionLog]:
        """
        Run the Trip Analysis Agent against the given PlanningContext.

        Parameters
        ----------
        context
            The fully-built, immutable PlanningContext for the trip.

        Returns
        -------
        tuple[TripAnalysis, PlanningDecisionLog]
            The strategic analysis result and its decision audit log.

        Raises
        ------
        TripAnalysisContextError
            The context is missing required fields.
        TripAnalysisValidationError
            The LLM failed to produce a valid response after all retries.
        LLMTimeoutError / LLMRateLimitError / LLMConfigurationError
            Provider-level errors propagate unchanged.
        """
        log = logger.bind(
            trip_id=context.trip_id,
            destination=context.destination_city,
            num_days=context.num_days,
        )
        log.info("trip_analysis_started")

        # 1. Build template context
        template_ctx = self.build_planning_context(context)

        # 2. Render the prompt
        user_prompt = self.render_prompt(template_ctx)

        # 3. Build the GenerationRequest
        request = GenerationRequest(
            system_prompt=_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            temperature=self._temperature,
            max_tokens=self._max_tokens,
        )

        # 4. Call LLM with retry
        t0 = time.monotonic()
        response_schema, raw_response, attempt_count, llm_response = (
            await self._call_with_retry(request, context.trip_id)
        )
        elapsed_ms = (time.monotonic() - t0) * 1000.0

        # 5. Convert to domain objects
        analysis = self._build_trip_analysis(response_schema, context)
        decision_log = PlanningDecisionLog.from_analysis(
            analysis,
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
            "trip_analysis_completed",
            overall_confidence=analysis.overall_confidence,
            trip_style=analysis.strategy.trip_style.value,
            attempts=attempt_count,
            latency_ms=round(elapsed_ms, 1),
        )

        return analysis, decision_log

    # ------------------------------------------------------------------
    # Context building
    # ------------------------------------------------------------------

    def build_planning_context(self, context: PlanningContext) -> dict:
        """
        Extend PlanningContext.to_template_context() with analysis-specific
        fields required by the trip_analysis_v1.j2 template.

        Validates that the registry entry's required_context_keys are present.
        Raises TripAnalysisContextError if any are missing.
        """
        template_ctx = context.to_template_context()

        # Verify the registry entry exists and check required keys
        try:
            prompt_def = self._registry.get(_PROMPT_NAME, _PROMPT_VERSION)
        except Exception as exc:
            raise TripAnalysisContextError(
                f"Prompt '{_PROMPT_NAME}' v{_PROMPT_VERSION} not found in registry: {exc}",
                trip_id=context.trip_id,
            ) from exc

        missing = [
            k for k in prompt_def.required_context_keys
            if k not in template_ctx
        ]
        if missing:
            raise TripAnalysisContextError(
                f"PlanningContext is missing required template keys: {missing}",
                trip_id=context.trip_id,
                missing_fields=missing,
            )

        return template_ctx

    # ------------------------------------------------------------------
    # Prompt rendering
    # ------------------------------------------------------------------

    def render_prompt(self, template_ctx: dict) -> str:
        """
        Render the trip_analysis_v1.j2 template with the given context dict.

        Returns the rendered prompt string ready for the LLM.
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
        Call the LLM provider and validate the response.

        Retries on LLMValidationError up to `self._max_retries` total attempts.
        All other errors propagate immediately.

        Returns
        -------
        tuple[TripAnalysisResponse, str, int, GenerationResponse]
            (validated_response, raw_content, attempt_count, llm_response)
        """
        last_error: Optional[Exception] = None
        last_raw:   Optional[str] = None
        llm_response = None

        for attempt in range(1, self._max_retries + 1):
            log = logger.bind(attempt=attempt, max_retries=self._max_retries)
            try:
                llm_response = await self._provider.generate(request)
                last_raw = llm_response.content

                validated = self._validator.validate(last_raw, TripAnalysisResponse)
                log.debug("trip_analysis_llm_validated", attempt=attempt)
                return validated, last_raw, attempt, llm_response

            except LLMValidationError as exc:
                last_error = exc
                last_raw = exc.raw_content
                log.warning(
                    "trip_analysis_validation_failed",
                    attempt=attempt,
                    error=str(exc),
                )
                if attempt == self._max_retries:
                    break
                # continue to next attempt

        # All retries exhausted
        raise TripAnalysisValidationError(
            f"TripAnalysisService: LLM response validation failed after "
            f"{self._max_retries} attempt(s). Last error: {last_error}",
            trip_id=trip_id,
            attempts=self._max_retries,
            raw_response=last_raw,
        )

    # ------------------------------------------------------------------
    # Domain conversion
    # ------------------------------------------------------------------

    def _build_trip_analysis(
        self,
        response: TripAnalysisResponse,
        context: PlanningContext,
    ) -> TripAnalysis:
        """
        Convert a validated TripAnalysisResponse into a TripAnalysis domain object.

        Enum coercion (value → domain enum) happens here so that the schema
        layer stays string-based (for flexibility) and domain types are strict.
        """
        strategy = TripStrategy(
            trip_style=PlanningDecision(
                value=TripStyle(response.trip_style.value.lower()).value,
                confidence=response.trip_style.confidence,
                reason=response.trip_style.reason,
            ),
            activity_density=PlanningDecision(
                value=ActivityDensity(response.activity_density.value.lower()).value,
                confidence=response.activity_density.confidence,
                reason=response.activity_density.reason,
            ),
            pacing=PlanningDecision(
                value=PacingStyle(response.pacing.value.lower()).value,
                confidence=response.pacing.confidence,
                reason=response.pacing.reason,
            ),
            hotel_zone_strategy=PlanningDecision(
                value=response.hotel_zone_strategy.value,
                confidence=response.hotel_zone_strategy.confidence,
                reason=response.hotel_zone_strategy.reason,
            ),
            transport_strategy=PlanningDecision(
                value=response.transport_strategy.value,
                confidence=response.transport_strategy.confidence,
                reason=response.transport_strategy.reason,
            ),
            food_strategy=PlanningDecision(
                value=response.food_strategy.value,
                confidence=response.food_strategy.confidence,
                reason=response.food_strategy.reason,
            ),
            priority_categories=PlanningDecision(
                value=response.priority_categories.value,
                confidence=response.priority_categories.confidence,
                reason=response.priority_categories.reason,
            ),
        )

        return TripAnalysis(
            trip_id=context.trip_id,
            destination_city=context.destination_city,
            origin_city=context.origin_city,
            strategy=strategy,
            overall_confidence=response.overall_confidence,
            planning_notes=response.planning_notes,
            context_version=context.context_version,
            metadata={
                "prompt_name": _PROMPT_NAME,
                "prompt_version": _PROMPT_VERSION,
            },
        )

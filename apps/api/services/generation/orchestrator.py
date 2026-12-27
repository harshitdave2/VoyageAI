"""
GenerationOrchestrator — Phase 8B (Architecture Change #2).

Coordinator-only service: manages the generation stream lifecycle,
delegates to specialized services, and routes errors.

Allowed responsibilities:
  - Stream lifecycle (yield SSE chunks)
  - Phase coordination (context → analysis → strategy → itinerary)
  - AI execution coordination
  - Persistence coordination
  - Error routing (catch + emit ErrorChunk + mark failed)

NOT allowed:
  - Constructing PlanningContext (→ PlanningContextBuilder)
  - Repository CRUD logic (→ ItineraryRepository)
  - Direct database mapping (→ ItineraryPersistenceService)

SSE chunk flow:
  StatusChunk("Initializing", 1/N)
  → StatusChunk("Allocating budget", 2/N)
  → StatusChunk("Finding transport", 3/N)
  → StatusChunk("Building constraints", 4/N)
  → StatusChunk("Discovering attractions", 5/N)
  → StatusChunk("Discovering hotels", 6/N)
  → StatusChunk("Analyzing trip", 7/N)
  → StatusChunk("Creating day strategies", 8/N)
  → StatusChunk("Generating itinerary", 9/N)
  → DayChunk(day=1..num_days)
  → ExplanationChunk
  → StatusChunk("Saving itinerary", 9+num_days+1/N)
  → DoneChunk

Total steps: 10 + num_days
"""

from __future__ import annotations

import asyncio
from anyio import CancelScope
import time
from collections.abc import AsyncGenerator
from datetime import datetime, timezone
from typing import Any, Optional

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from models import Trip
from schemas.streaming import (
    DayChunk,
    DoneChunk,
    ErrorChunk,
    ExplanationChunk,
    KeepAliveChunk,
    StatusChunk,
    format_sse_event,
    format_sse_keepalive,
)
from services.ai.analysis.service import TripAnalysisService
from services.ai.context import PlanningContext
from services.ai.day_strategy.service import DayStrategyService
from services.ai.itinerary.domain import GeneratedItinerary
from services.ai.itinerary.service import ItineraryGenerationService
from services.ai.prompts.registry import PromptRegistry, create_default_registry
from services.ai.prompts.renderer import PromptRenderer
from services.ai.provider.base import LLMProvider
from services.generation.snapshot import planning_snapshot
from services.generation.context_builder import PlanningContextBuilder
from services.generation.persistence import ItineraryPersistenceService

logger = structlog.get_logger(__name__)

# Prompt versions (for generation metadata)
_ANALYSIS_PROMPT_VERSION = "1.1.0"
_DAY_STRATEGY_PROMPT_VERSION = "1.0.0"
_ITINERARY_PROMPT_VERSION = "1.1.0"
_PIPELINE_VERSION = "8B"

# Base step count (excluding per-day steps)
_BASE_STEPS = 10


class GenerationOrchestrator:
    """
    Coordinates the entire AI itinerary generation pipeline.

    This is a coordinator only — it delegates all domain logic to
    specialized services and yields SSE-formatted events.

    Constructor dependencies:
        provider:    LLMProvider (MockLLMProvider in tests)
        renderer:    PromptRenderer for Jinja2 templates
        registry:    PromptRegistry with registered prompts

    Optional overrides:
        context_builder:    PlanningContextBuilder instance
        persistence_service: ItineraryPersistenceService instance

    Usage::

        orchestrator = GenerationOrchestrator(
            provider=mock_llm,
            renderer=PromptRenderer(),
            registry=create_default_registry(),
        )
        async for chunk in orchestrator.generate(trip, db):
            # chunk is an SSE-formatted string
            pass
    """

    def __init__(
        self,
        provider: LLMProvider,
        renderer: PromptRenderer,
        registry: PromptRegistry,
        *,
        context_builder: Optional[PlanningContextBuilder] = None,
        persistence_service: Optional[ItineraryPersistenceService] = None,
    ) -> None:
        self._provider = provider
        self._renderer = renderer
        self._registry = registry
        self._context_builder = context_builder or PlanningContextBuilder()
        self._persistence = persistence_service or ItineraryPersistenceService()

        # Stores the return value of the most recent _run_with_keepalives call.
        # Reset before each AI phase so there is no state bleed between phases.
        self._last_result: Any = None

        # AI pipeline services
        self._analysis_service = TripAnalysisService(
            provider=provider, renderer=renderer, registry=registry,
        )
        self._day_strategy_service = DayStrategyService(
            provider=provider, renderer=renderer, registry=registry,
        )
        self._itinerary_service = ItineraryGenerationService(
            provider=provider, renderer=renderer, registry=registry,
        )

    async def generate(
        self,
        trip: Trip,
        db: AsyncSession,
    ) -> AsyncGenerator[str, None]:
        """
        Execute the full generation pipeline and yield SSE chunks.

        This is the single entry point for the generation flow.
        The trip must already be in GENERATING status (set by the router).

        Yields SSE-formatted strings via format_sse_event().

        On success:
          - Persists itinerary + items
          - Sets trip status → COMPLETED
          - Commits
          - Yields DoneChunk

        On any Exception:
          - Yields an ErrorChunk
          - Marks the trip as FAILED via persistence service
          - Commits the failure status

        On GeneratorExit (client disconnect — browser tab closed / network drop):
          - Logs disconnect with trip_id and current generation phase
          - Marks the trip as FAILED (so it never stays stuck in GENERATING)
          - Commits the failure status
          - Re-raises GeneratorExit so the async generator framework can finalize
        """
        started_at = datetime.now(tz=timezone.utc)
        t0 = time.monotonic()
        num_days = trip.num_days
        total_steps = _BASE_STEPS + num_days
        current_phase = "init"
        _completed = False  # Set True only on the happy path (DoneChunk emitted)

        log = logger.bind(
            trip_id=str(trip.id),
            destination=trip.destination_city,
        )
        log.info("generation_orchestrator_started")

        try:
            # Phase 1: Context Building
            current_phase = "context"
            yield format_sse_event(StatusChunk(
                message="Initializing", step=1, total_steps=total_steps,
            ))

            # Build fully enriched PlanningContext
            yield format_sse_event(StatusChunk(
                message="Allocating budget", step=2, total_steps=total_steps,
            ))
            yield format_sse_event(StatusChunk(
                message="Finding transport", step=3, total_steps=total_steps,
            ))
            yield format_sse_event(StatusChunk(
                message="Building constraints", step=4, total_steps=total_steps,
            ))
            yield format_sse_event(StatusChunk(
                message="Discovering attractions", step=5, total_steps=total_steps,
            ))
            yield format_sse_event(StatusChunk(
                message="Discovering hotels", step=6, total_steps=total_steps,
            ))

            context = await self._context_builder.build(trip, db)

            # Phase 2: Trip Analysis
            current_phase = "analysis"
            yield format_sse_event(StatusChunk(
                message="Analyzing trip", step=7, total_steps=total_steps,
            ))

            analysis, analysis_log = await self._analysis_service.analyse(context)

            # Phase 3: Day Strategy
            current_phase = "strategy"
            yield format_sse_event(StatusChunk(
                message="Creating day strategies", step=8, total_steps=total_steps,
            ))

            async for _ka in self._run_with_keepalives(
                self._day_strategy_service.plan(analysis, context)
            ):
                yield _ka
            day_plan, strategy_log = self._last_result

            # Phase 4: Itinerary Generation
            current_phase = "itinerary"
            yield format_sse_event(StatusChunk(
                message="Generating itinerary", step=9, total_steps=total_steps,
            ))

            async for _ka in self._run_with_keepalives(
                self._itinerary_service.generate(analysis, day_plan, context)
            ):
                yield _ka
            itinerary, gen_log = self._last_result

            # Phase 5: Emit day chunks
            current_phase = "emitting"
            for day in itinerary.days:
                yield format_sse_event(self._build_day_chunk(day))

            # Phase 6: Explanation
            if itinerary.planning_notes:
                yield format_sse_event(ExplanationChunk(
                    text=itinerary.planning_notes,
                    is_final=True,
                ))

            # Phase 7: Persistence
            current_phase = "persistence"
            persist_step = 9 + num_days + 1
            yield format_sse_event(StatusChunk(
                message="Saving itinerary", step=persist_step, total_steps=total_steps,
            ))

            # Build generation metadata (Architecture Change #4)
            elapsed_ms = int((time.monotonic() - t0) * 1000)
            generation_meta = self._build_generation_meta(
                started_at=started_at,
                elapsed_ms=elapsed_ms,
                gen_log=gen_log,
            )

            generation_meta["planning"] = planning_snapshot(context, trip)
            logs = (analysis_log, strategy_log, gen_log)
            for key in ("prompt_tokens", "completion_tokens"):
                generation_meta[key] = sum(getattr(entry, key, 0) or 0 for entry in logs)
            generation_meta["llm_calls"] = sum(1 + (getattr(entry, "retry_count", 0) or 0) for entry in logs)
            # Persist and capture the ORM record.
            # Option B Architectural Alignment:
            # GeneratedItinerary.itinerary_id is passed as the canonical DB PK (Itinerary.id).
            # Thus, itinerary_orm.id == itinerary.itinerary_id.
            itinerary_orm, _ = await self._persistence.persist(
                trip=trip,
                itinerary=itinerary,
                generation_meta=generation_meta,
                db=db,
            )
            await db.commit()

            # Phase 8: Done — emit DoneChunk with the canonical itinerary ID.
            current_phase = "done"
            _completed = True
            yield format_sse_event(DoneChunk(
                trip_id=str(trip.id),
                itinerary_id=str(itinerary_orm.id),
            ))

            log.info(
                "generation_orchestrator_completed",
                elapsed_ms=elapsed_ms,
                num_days=num_days,
                grand_total=str(itinerary.grand_total_cost),
                itinerary_db_id=str(itinerary_orm.id),
            )

        except (GeneratorExit, asyncio.CancelledError):
            # Client disconnected mid-stream (browser tab closed, network drop).
            # GeneratorExit is a BaseException — NOT caught by `except Exception`.
            # Must mark trip FAILED so it doesn't stay stuck in GENERATING.
            log.warning(
                "generation_client_disconnected",
                trip_id=str(trip.id),
                generation_phase=current_phase,
            )
            if not _completed:
                with CancelScope(shield=True):
                    try:
                        await self._persistence.mark_failed(
                            trip=trip,
                            reason=f"[client_disconnect] Client disconnected during phase: {current_phase}",
                            db=db,
                        )
                        await db.commit()
                        log.info("generation_disconnect_cleanup_done", phase=current_phase)
                    except Exception as cleanup_exc:
                        log.error("generation_disconnect_cleanup_failed", error=str(cleanup_exc))
                        try:
                            await db.rollback()
                        except Exception:
                            pass
            raise  # Re-raise GeneratorExit so the framework can finalize

        except Exception as exc:
            # Error routing: catch all, emit ErrorChunk, mark failed
            error_code = self._classify_error(exc)
            error_message = str(exc)[:500]

            log.error(
                "generation_orchestrator_failed",
                error=error_message,
                error_code=error_code,
                phase=current_phase,
                exc_info=True,
            )

            # Mark trip as failed
            try:
                await self._persistence.mark_failed(
                    trip=trip,
                    reason=f"[{error_code}] {error_message}",
                    db=db,
                )
                await db.commit()
            except Exception as fail_exc:
                log.error(
                    "generation_mark_failed_error",
                    error=str(fail_exc),
                )
                try:
                    await db.rollback()
                except Exception:
                    pass

            yield format_sse_event(ErrorChunk(
                message="Planning failed. Please try again.",
                code=error_code,
            ))

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    async def _run_with_keepalives(self, coro) -> AsyncGenerator[str, None]:  # type: ignore[override]
        """
        Run an awaitable while emitting SSE keepalive events every 25s.

        Usage in the generator body::

            async for keepalive in self._run_with_keepalives(coro):
                yield keepalive
            result = keepalive_task_result  # stored in self._last_result

        Pattern:
          - Creates an asyncio.Task for the coroutine.
          - Loops with asyncio.wait(timeout=25) until the task is done.
          - Yields format_sse_keepalive() on each timeout.
          - When the task completes, stores the result in self._last_result
            so the caller can retrieve it after the async-for loop.

        This is safe to cancel: GeneratorExit propagates correctly because
        the task is awaited, not fire-and-forgotten.
        """
        task: asyncio.Task = asyncio.create_task(coro)
        try:
            while True:
                done, _ = await asyncio.wait({task}, timeout=25.0)
                if done:
                    self._last_result = await task  # re-await to surface exceptions
                    return
                # Task still running — emit keepalive to reset client idle timer
                yield format_sse_keepalive()
        except BaseException:
            task.cancel()
            try:
                await task
            except (asyncio.CancelledError, Exception):
                pass
            raise

    def _build_day_chunk(self, day) -> DayChunk:
        """
        Build a DayChunk from a GeneratedDay.

        Uses a simplified DayPlan that matches the streaming schema.
        """
        from schemas.itinerary import DayActivity, DayPlan  # noqa: PLC0415

        activities = [
            DayActivity(
                sequence=act.sequence,
                time=act.time,
                activity_type=act.activity_type.value,
                title=act.title,
                description=act.description,
                duration_minutes=act.duration_minutes,
                cost=act.cost,
                location=act.location_name,
            )
            for act in day.activities
        ]

        day_plan = DayPlan(
            day=day.day_number,
            date=day.date,
            title=day.title,
            theme=day.theme,
            activities=activities,
            ai_notes=day.ai_notes or "",
            estimated_daily_cost=day.daily_cost_total,
        )

        return DayChunk(day=day.day_number, data=day_plan)

    def _build_generation_meta(
        self,
        *,
        started_at: datetime,
        elapsed_ms: int,
        gen_log: Any,
    ) -> dict[str, Any]:
        """
        Build generation metadata dict (Architecture Change #4).

        Stores timing, model info, prompt versions, and pipeline version.
        """
        completed_at = datetime.now(tz=timezone.utc)
        return {
            "started_at": started_at.isoformat(),
            "completed_at": completed_at.isoformat(),
            "duration_ms": elapsed_ms,
            "model": gen_log.llm_model if gen_log else None,
            "trip_analysis_prompt": _ANALYSIS_PROMPT_VERSION,
            "day_strategy_prompt": _DAY_STRATEGY_PROMPT_VERSION,
            "itinerary_prompt": _ITINERARY_PROMPT_VERSION,
            "pipeline_version": _PIPELINE_VERSION,
            "generation_status": "completed",
            "prompt_tokens": gen_log.prompt_tokens if gen_log else None,
            "completion_tokens": gen_log.completion_tokens if gen_log else None,
            "latency_ms": round(gen_log.latency_ms, 1) if gen_log and gen_log.latency_ms else None,
            "retry_count": gen_log.retry_count if gen_log else 0,
        }

    @staticmethod
    def _classify_error(exc: Exception) -> str:
        """Map exception types to error codes for ErrorChunk."""
        from services.ai.provider.base import (  # noqa: PLC0415
            LLMConfigurationError,
            LLMRateLimitError,
            LLMTimeoutError,
            LLMValidationError,
        )

        error_map = {
            LLMValidationError: "llm_validation_error",
            LLMTimeoutError: "llm_timeout",
            LLMRateLimitError: "llm_rate_limit",
            LLMConfigurationError: "llm_configuration_error",
        }

        for exc_type, code in error_map.items():
            if isinstance(exc, exc_type):
                return code

        # Check for service-specific exceptions
        exc_name = type(exc).__name__
        if "Context" in exc_name:
            return "context_build_error"
        if "Persistence" in exc_name or "SQLAlchemy" in exc_name:
            return "persistence_error"
        if "Analysis" in exc_name:
            return "trip_analysis_error"
        if "DayStrategy" in exc_name:
            return "day_strategy_error"
        if "ItineraryGeneration" in exc_name:
            return "itinerary_generation_error"

        return "generation_error"

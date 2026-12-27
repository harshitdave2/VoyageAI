"""
AI Orchestrator — Phase 6A/6B/6C.

This package provides the infrastructure for AI-powered trip planning:

  services.ai.provider      — LLM provider abstraction (base, openai, mock)
  services.ai.prompts       — Jinja2 template rendering + versioned registry
  services.ai.validation    — Structured LLM output validation
  services.ai.context       — PlanningContext: unified planning input bundle
  services.ai.analysis      — Trip Analysis Agent (Phase 6B)
  services.ai.day_strategy  — Day Strategy Agent (Phase 6C)

This package provides the infrastructure for AI-powered trip planning:

  services.ai.provider      — LLM provider abstraction (base, openai, mock)
  services.ai.prompts       — Jinja2 template rendering + versioned registry
  services.ai.validation    — Structured LLM output validation
  services.ai.context       — PlanningContext: unified planning input bundle
  services.ai.analysis      — Trip Analysis Agent (Phase 6B)

Design principles
-----------------
* No prompt strings in Python — all prompts live as .j2 files.
* Provider abstraction mandatory — callers never touch SDK types directly.
* All outputs are typed Pydantic models, validated before returning.
* OpenAI is disabled by default; MockLLMProvider is used in tests.
"""

from services.ai.context import PlanningContext
from services.ai.provider.base import (
    GenerationRequest,
    GenerationResponse,
    LLMConfigurationError,
    LLMError,
    LLMProvider,
    LLMRateLimitError,
    LLMTimeoutError,
    LLMUsageMetrics,
    LLMValidationError,
    TokenUsage,
)
from services.ai.provider.mock import MockLLMProvider
from services.ai.provider.openai import OpenAIProvider
from services.ai.prompts.registry import (
    DuplicatePromptError,
    PromptDefinition,
    PromptNotFoundError,
    PromptRegistry,
    PromptVersion,
)
from services.ai.prompts.renderer import (
    PromptRenderer,
    TemplateNotFoundError,
    TemplateRenderError,
)
from services.ai.validation.validator import StructuredResponseValidator
from services.ai.analysis import (
    ActivityDensity,
    DecisionLogEntry,
    PacingStyle,
    PlanningDecision,
    PlanningDecisionLog,
    TripAnalysis,
    TripAnalysisContextError,
    TripAnalysisError,
    TripAnalysisService,
    TripAnalysisValidationError,
    TripStrategy,
    TripStyle,
)
from services.ai.day_strategy import (
    DayIntensity,
    DayStrategy,
    DayStrategyContextError,
    DayStrategyError,
    DayStrategyLog,
    DayStrategyLogEntry,
    DayStrategyService,
    DayStrategyValidationError,
    DayTheme,
    TripDayPlan,
)
from services.ai.itinerary import (
    ActivityType,
    DayCosts,
    GeneratedActivity,
    GeneratedDay,
    GeneratedItinerary,
    ItineraryContextError,
    ItineraryGenerationError,
    ItineraryGenerationLog,
    ItineraryGenerationService,
    ItineraryGenerationValidationError,
)

__all__ = [
    # Context
    "PlanningContext",
    # Provider abstractions
    "LLMProvider",
    "GenerationRequest",
    "GenerationResponse",
    "TokenUsage",
    "LLMUsageMetrics",
    # Exceptions
    "LLMError",
    "LLMConfigurationError",
    "LLMTimeoutError",
    "LLMRateLimitError",
    "LLMValidationError",
    # Providers
    "OpenAIProvider",
    "MockLLMProvider",
    # Registry
    "PromptRegistry",
    "PromptDefinition",
    "PromptVersion",
    "PromptNotFoundError",
    "DuplicatePromptError",
    # Rendering
    "PromptRenderer",
    "TemplateRenderError",
    "TemplateNotFoundError",
    # Validation
    "StructuredResponseValidator",
    # Phase 6B — Trip Analysis Agent
    "TripAnalysisService",
    "TripAnalysis",
    "TripStrategy",
    "PlanningDecision",
    "PlanningDecisionLog",
    "DecisionLogEntry",
    "TripStyle",
    "ActivityDensity",
    "PacingStyle",
    "TripAnalysisError",
    "TripAnalysisValidationError",
    "TripAnalysisContextError",
    # Phase 6C — Day Strategy Agent
    "DayStrategyService",
    "TripDayPlan",
    "DayStrategy",
    "DayStrategyLog",
    "DayStrategyLogEntry",
    "DayTheme",
    "DayIntensity",
    "DayStrategyError",
    "DayStrategyValidationError",
    "DayStrategyContextError",
    # Phase 6D — Itinerary Generation Agent
    "ItineraryGenerationService",
    "GeneratedItinerary",
    "GeneratedDay",
    "GeneratedActivity",
    "ItineraryGenerationLog",
    "DayCosts",
    "ActivityType",
    "ItineraryGenerationError",
    "ItineraryGenerationValidationError",
    "ItineraryContextError",
]


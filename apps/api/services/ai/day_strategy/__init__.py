"""
services.ai.day_strategy — Phase 6C Day Strategy Agent.

Exports the public API for the Day Strategy layer:
  DayStrategyService   — agent orchestrator
  TripDayPlan          — immutable multi-day plan result
  DayStrategy          — per-day strategic plan
  DayStrategyLog       — audit log of all day decisions
  DayStrategyLogEntry  — single entry within the log
  DayTheme             — day character enum
  DayIntensity         — day packing level enum
  DayStrategyError             — base exception
  DayStrategyValidationError   — LLM validation failure
  DayStrategyContextError      — bad planning context
"""

from services.ai.day_strategy.domain import (
    DayIntensity,
    DayStrategy,
    DayStrategyLog,
    DayStrategyLogEntry,
    DayTheme,
    TripDayPlan,
)
from services.ai.day_strategy.exceptions import (
    DayStrategyContextError,
    DayStrategyError,
    DayStrategyValidationError,
)
from services.ai.day_strategy.service import DayStrategyService

__all__ = [
    # Service
    "DayStrategyService",
    # Domain models
    "TripDayPlan",
    "DayStrategy",
    "DayStrategyLog",
    "DayStrategyLogEntry",
    # Enums
    "DayTheme",
    "DayIntensity",
    # Exceptions
    "DayStrategyError",
    "DayStrategyValidationError",
    "DayStrategyContextError",
]

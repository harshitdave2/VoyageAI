"""
services.ai.analysis — Phase 6B Trip Analysis Agent.

Exports the public API for the Trip Analysis layer:
  TripAnalysisService   — agent orchestrator
  TripAnalysis          — immutable analysis result
  TripStrategy          — 7-decision strategic blueprint
  PlanningDecision      — atomic value+confidence+reason triple
  PlanningDecisionLog   — audit log of all decisions
  DecisionLogEntry      — single entry within the log
  TripStyle             — trip character enum
  ActivityDensity       — activity count target enum
  PacingStyle           — day rhythm enum
  TripAnalysisError     — base exception
  TripAnalysisValidationError — LLM validation failure
  TripAnalysisContextError    — bad planning context
"""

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
    TripAnalysisError,
    TripAnalysisValidationError,
)
from services.ai.analysis.service import TripAnalysisService

__all__ = [
    # Service
    "TripAnalysisService",
    # Domain models
    "TripAnalysis",
    "TripStrategy",
    "PlanningDecision",
    "PlanningDecisionLog",
    "DecisionLogEntry",
    # Enums
    "TripStyle",
    "ActivityDensity",
    "PacingStyle",
    # Exceptions
    "TripAnalysisError",
    "TripAnalysisValidationError",
    "TripAnalysisContextError",
]

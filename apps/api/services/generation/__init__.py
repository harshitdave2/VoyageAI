"""
services/generation package — Phase 8B + 8C.

The generation pipeline bridge: connects the AI itinerary pipeline
(Phase 6) to the API endpoint and persistence layers.

Exports:
    PlanningContextBuilder  — enriched PlanningContext construction
    GenerationOrchestrator  — stream lifecycle + pipeline coordination
    ItineraryPersistenceService — itinerary + item persistence + trip status
"""

from services.generation.context_builder import PlanningContextBuilder
from services.generation.orchestrator import GenerationOrchestrator
from services.generation.persistence import ItineraryPersistenceService

__all__ = [
    "PlanningContextBuilder",
    "GenerationOrchestrator",
    "ItineraryPersistenceService",
]

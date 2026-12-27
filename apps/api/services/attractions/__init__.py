"""
Attraction Discovery package — Phase 7A.

Public API:
  domain      — Attraction, AttractionCandidate, DiscoveryResult,
                AttractionCategory, TripStyle, TravelPace, ScoredAttraction
  exceptions  — AttractionDiscoveryError, AttractionNotFoundError,
                AttractionFilterError
  repository  — AttractionRepository (ABC), InMemoryAttractionRepository
  service     — AttractionDiscoveryService, WEIGHTS, DEFAULT_TOP_N
"""

from services.attractions.domain import (  # noqa: F401
    Attraction,
    AttractionCandidate,
    AttractionCategory,
    DiscoveryResult,
    ScoredAttraction,
    TravelPace,
    TripStyle,
)
from services.attractions.exceptions import (  # noqa: F401
    AttractionDiscoveryError,
    AttractionFilterError,
    AttractionNotFoundError,
)
from services.attractions.repository import (  # noqa: F401
    AttractionRepository,
    InMemoryAttractionRepository,
)
from services.attractions.service import (  # noqa: F401
    AttractionDiscoveryService,
    DEFAULT_TOP_N,
    WEIGHTS,
)

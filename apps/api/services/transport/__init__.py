"""
Transport domain package — provider-driven route discovery and scoring.

Public API:
  domain   — TransportRoute, TransportLeg, ArrivalWindow, DepartureWindow,
             TransportRecommendation
  scorer   — TransportScorer, BaseTransportScorer, ScoredRoute, WEIGHTS
  service  — TransportService
  providers.base        — TransportProvider (ABC)
  providers.seed_provider — SeedTransportProvider
"""

from services.transport.domain import (  # noqa: F401
    ArrivalWindow,
    DepartureWindow,
    TransportLeg,
    TransportRecommendation,
    TransportRoute,
)
from services.transport.scorer import (  # noqa: F401
    BaseTransportScorer,
    ScoredRoute,
    TransportScorer,
    WEIGHTS,
)
from services.transport.service import TransportService  # noqa: F401

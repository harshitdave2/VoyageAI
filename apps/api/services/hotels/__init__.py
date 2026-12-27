"""
Hotel Recommendation package — Phase 7B.

Public API:
  domain     — HotelCandidate, RankedHotel, HotelDiscoveryResult,
               HotelStyle, HotelAmenity, style_distance
  exceptions — HotelDiscoveryError, HotelFilterError
  repository — HotelRepository (ABC), InMemoryHotelRepository
  scoring    — HotelScorer, WEIGHTS
  service    — HotelDiscoveryService, DEFAULT_TOP_N
"""

from services.hotels.domain import (  # noqa: F401
    HotelAmenity,
    HotelAmenityChecker,
    HotelCandidate,
    HotelDiscoveryResult,
    HotelStyle,
    RankedHotel,
    style_distance,
)
from services.hotels.exceptions import (  # noqa: F401
    HotelDiscoveryError,
    HotelFilterError,
)
from services.hotels.repository import (  # noqa: F401
    HotelRepository,
    InMemoryHotelRepository,
)
from services.hotels.scoring import (  # noqa: F401
    HotelScorer,
    WEIGHTS,
)
from services.hotels.service import (  # noqa: F401
    DEFAULT_TOP_N,
    HotelDiscoveryService,
)

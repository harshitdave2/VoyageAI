"""
API v1 router aggregator.

All v1 route modules are registered here with their prefixes and tags.
The prefix (/api/v1) is applied in main.py so this router remains
clean and portable.
"""

from fastapi import APIRouter

from api.v1.auth import router as auth_router
from api.v1.budget import router as budget_router
from api.v1.constraints import router as constraints_router
from api.v1.health import router as health_router
from api.v1.profile import router as profile_router
from api.v1.recommendations import router as recommendations_router
from api.v1.search import router as search_router
from api.v1.transport import router as transport_router
from api.v1.trips import router as trips_router

v1_router = APIRouter()

# System
v1_router.include_router(health_router)

# Phase 3: User management, auth, trips
v1_router.include_router(auth_router, prefix="/auth")
v1_router.include_router(profile_router, prefix="/profile")
v1_router.include_router(trips_router, prefix="/trips")

# Phase 4: Recommendation engine + search
v1_router.include_router(recommendations_router, prefix="/recommendations")
v1_router.include_router(search_router, prefix="/search")

# Phase 5A: Transport intelligence
v1_router.include_router(transport_router, prefix="/transport")

# Phase 5B: Budget allocation engine
v1_router.include_router(budget_router, prefix="/budget")

# Phase 5C: Constraint planning engine
v1_router.include_router(constraints_router, prefix="/constraints")

# Phase 8B: AI itinerary generation
from api.v1.generate import router as generate_router
v1_router.include_router(generate_router, prefix="/generate")

# Phase 8C: Itinerary detail retrieval
from api.v1.itinerary import router as itinerary_router
v1_router.include_router(itinerary_router, prefix="/itinerary")


from api.v1.companion import router as companion_router
v1_router.include_router(companion_router, prefix="/trips")

"""Owner-only trip notebook. Prices from discovery are indicative catalogue values."""
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from dependencies import get_current_user, get_db
from models import Trip, User
from services.attractions.service import AttractionDiscoveryService
from services.hotels.service import HotelDiscoveryService
from services.transport.service import TransportService

router = APIRouter(tags=["Companion"])
Label = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=250)]
Day = Annotated[int, Field(ge=1, le=366)]
Money = Annotated[int, Field(ge=0, le=10**10, strict=True)]


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Expense(Record):
    label: Label
    category: Literal["Food", "Stay", "Transit", "Tickets", "Other"]
    paise: Annotated[Money, Field(gt=0)]
    payer: int = Field(ge=1)
    day: Day


class Memory(Record):
    day: Day
    text: str = Field(min_length=1, max_length=1200)


class Stop(Record):
    key: Label
    day: Day
    time: str = Field(pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    title: Label
    minutes: int = Field(ge=1, le=1440)
    paise: Money


class Notebook(Record):
    revision: int = Field(default=0, ge=0)
    packed: list[Label] = Field(default_factory=list, max_length=100)
    visited: list[Label] = Field(default_factory=list, max_length=500)
    expenses: list[Expense] = Field(default_factory=list, max_length=500)
    memories: list[Memory] = Field(default_factory=list, max_length=200)
    changes: list[Stop] = Field(default_factory=list, max_length=500)
    hotel: Label | None = None
    route: Label | None = None


async def owned(db, user, trip_id, *, lock=False):
    query = select(Trip).where(Trip.id == trip_id, Trip.user_id == user.id, Trip.deleted_at.is_(None))
    trip = await db.scalar(query.with_for_update() if lock else query)
    if not trip:
        raise HTTPException(404, "Trip not found")
    return trip


@router.get("/{trip_id}/companion")
async def read(trip_id: UUID, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    trip = await owned(db, user, trip_id)
    city = trip.destination_city
    stays = HotelDiscoveryService().discover(city, top_n=6)
    sights = AttractionDiscoveryService().discover(city, interests=trip.interests or [], top_n=12)
    routes = await TransportService().search(trip.origin_city, city, trip.departure_date)
    return {
        "book": Notebook.model_validate(trip.companion or {}),
        "hotels": [dict(name=h.hotel.name, price=h.hotel.average_price_per_night,
                        detail=h.hotel.zone or h.hotel.style.value) for h in stays.ranked_hotels],
        "places": [dict(name=a.attraction.name, price=a.attraction.entry_fee,
                        minutes=max(1, round(60*a.attraction.avg_duration_hours)),
                        detail=a.attraction.category.value) for a in sights.ranked_attractions],
        "routes": [dict(name=r.route.service_name + " · " + r.route.service_number,
                        price=r.route.total_price * trip.num_travelers,
                        detail=f"{r.route.mode} · {r.route.departure_time:%H:%M} · {r.route.total_duration_minutes} min")
                   for r in routes.all_scored[:10]],
    }


@router.put("/{trip_id}/companion", response_model=Notebook)
async def save(trip_id: UUID, book: Notebook, user: User = Depends(get_current_user),
               db: AsyncSession = Depends(get_db)):
    trip = await owned(db, user, trip_id, lock=True)
    if book.revision != (trip.companion or {}).get("revision", 0):
        raise HTTPException(409, "This trip changed elsewhere. Reload before editing.")
    if any(x.day > trip.num_days for x in [*book.expenses, *book.memories, *book.changes]):
        raise HTTPException(422, "Day outside trip")
    if any(x.payer > trip.num_travelers for x in book.expenses):
        raise HTTPException(422, "Unknown traveller")
    if len({s.key for s in book.changes}) != len(book.changes):
        raise HTTPException(422, "Duplicate stop")
    book.revision += 1
    trip.companion = book.model_dump(mode="json")
    await db.commit()
    return book

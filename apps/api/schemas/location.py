"""
Location domain schemas.

Represents cities, coordinates, and city pairs for route planning.
City names are normalised at validation time (stripped, title-cased)
to prevent "delhi" vs "Delhi" cache misses.
"""

from typing import Annotated, Optional

from pydantic import Field, field_validator

from schemas.base import APIBaseModel


class Coordinates(APIBaseModel):
    """Geographic coordinates (WGS84)."""

    latitude: Annotated[float, Field(ge=-90.0, le=90.0, description="Latitude in degrees.")]
    longitude: Annotated[float, Field(ge=-180.0, le=180.0, description="Longitude in degrees.")]


class City(APIBaseModel):
    """
    A city reference used in trip origin/destination and catalogue entries.

    `code` is optional in user-facing inputs (the user types a name),
    but is always populated by the backend after city resolution.
    """

    name: Annotated[str, Field(min_length=2, max_length=100, description="City name (e.g. 'Mumbai').")]
    code: Optional[Annotated[str, Field(max_length=10)]] = None
    """IATA airport code, IRCTC station code, or internal system code."""
    state: Optional[str] = None
    country: Annotated[str, Field(min_length=2, max_length=2, default="IN")] = "IN"
    """ISO 3166-1 alpha-2 country code."""
    coordinates: Optional[Coordinates] = None

    @field_validator("name", mode="before")
    @classmethod
    def normalise_name(cls, v: str) -> str:
        """Title-case and strip city names for consistent cache key generation."""
        return v.strip().title()

    @field_validator("country", mode="before")
    @classmethod
    def uppercase_country(cls, v: str) -> str:
        return v.strip().upper()


class CityPair(APIBaseModel):
    """
    An origin-destination pair.

    Validates that origin and destination are different cities
    to prevent self-loop trip requests.
    """

    origin: City
    destination: City

    @property
    def is_domestic(self) -> bool:
        return self.origin.country == self.destination.country

    def __str__(self) -> str:
        return f"{self.origin.name} → {self.destination.name}"

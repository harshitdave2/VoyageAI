"""
Tests for TravelerPreferences validation.

Covers:
  - Dietary incompatibility detection
  - Transport mode deduplication
  - Empty dietary/interests accepted
  - Vegetarian-only and halal helper properties
"""

import pytest
from pydantic import ValidationError

from schemas.enums import DietaryPreference, TransportMode, TravelerPace
from schemas.preferences import TravelerPreferences


def _prefs(**overrides) -> TravelerPreferences:
    defaults = dict(transport_modes=[TransportMode.TRAIN])
    defaults.update(overrides)
    return TravelerPreferences(**defaults)


class TestDietaryValidation:
    def test_empty_dietary_accepted(self):
        p = _prefs(dietary=[])
        assert p.dietary == []

    def test_single_dietary_accepted(self):
        p = _prefs(dietary=[DietaryPreference.VEGETARIAN])
        assert DietaryPreference.VEGETARIAN in p.dietary

    def test_vegan_and_non_veg_raises(self):
        with pytest.raises(ValidationError, match="Contradictory dietary"):
            _prefs(dietary=[DietaryPreference.VEGAN, DietaryPreference.NON_VEGETARIAN])

    def test_jain_and_non_veg_raises(self):
        with pytest.raises(ValidationError, match="Contradictory dietary"):
            _prefs(dietary=[DietaryPreference.JAIN, DietaryPreference.NON_VEGETARIAN])

    def test_veg_and_non_veg_raises(self):
        with pytest.raises(ValidationError, match="Contradictory dietary"):
            _prefs(dietary=[DietaryPreference.VEGETARIAN, DietaryPreference.NON_VEGETARIAN])

    def test_vegan_and_gluten_free_accepted(self):
        """Non-contradictory combination must be accepted."""
        p = _prefs(dietary=[DietaryPreference.VEGAN, DietaryPreference.GLUTEN_FREE])
        assert len(p.dietary) == 2

    def test_is_vegetarian_only_property(self):
        p = _prefs(dietary=[DietaryPreference.VEGAN])
        assert p.is_vegetarian_only is True

    def test_is_vegetarian_only_false_for_empty(self):
        p = _prefs(dietary=[])
        assert p.is_vegetarian_only is False

    def test_requires_halal_property(self):
        p = _prefs(dietary=[DietaryPreference.HALAL])
        assert p.requires_halal is True


class TestTransportModeValidation:
    def test_empty_transport_modes_raises(self):
        with pytest.raises(ValidationError, match="at least 1"):
            TravelerPreferences(transport_modes=[])

    def test_duplicate_modes_deduplicated(self):
        p = TravelerPreferences(
            transport_modes=[TransportMode.TRAIN, TransportMode.TRAIN, TransportMode.FLIGHT]
        )
        assert len(p.transport_modes) == 2

    def test_multiple_modes_accepted(self):
        p = TravelerPreferences(
            transport_modes=[TransportMode.TRAIN, TransportMode.FLIGHT, TransportMode.BUS]
        )
        assert len(p.transport_modes) == 3


class TestDefaultValues:
    def test_pace_defaults_to_moderate(self):
        p = _prefs()
        assert p.pace == TravelerPace.MODERATE

    def test_interests_defaults_to_empty(self):
        p = _prefs()
        assert p.interests == []

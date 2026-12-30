"""Binärsensoren des SolMate."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import SolMateConfigEntry
from .entity import SolMateEntity

PARALLEL_UPDATES = 0

DATA_VALID = BinarySensorEntityDescription(
    key="data_valid",
    translation_key="data_valid",
    entity_category=EntityCategory.DIAGNOSTIC,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SolMateConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Binärsensoren anlegen."""
    async_add_entities([SolMateDataValid(entry.runtime_data, DATA_VALID)])


class SolMateDataValid(SolMateEntity, BinarySensorEntity):
    """Meldet, ob der SolMate seine Statusdaten als gültig markiert."""

    @property
    def is_on(self) -> bool | None:
        value = self.coordinator.data.status.get("data_is_valid")
        return value if isinstance(value, bool) else None

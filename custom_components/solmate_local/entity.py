"""Gemeinsame Basis der SolMate-Entitäten."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import EntityDescription
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import SolMateCoordinator


class SolMateEntity(CoordinatorEntity[SolMateCoordinator]):
    """Basis-Entität."""

    _attr_has_entity_name = True

    def __init__(
        self, coordinator: SolMateCoordinator, description: EntityDescription
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        serial = coordinator.config_entry.unique_id
        self._attr_unique_id = f"{serial}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, serial)},
            manufacturer="EET",
            model="SolMate",
            name="SolMate",
            serial_number=serial,
        )

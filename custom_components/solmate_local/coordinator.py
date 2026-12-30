"""Zentrale Abfrage der SolMate-Daten."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import timedelta
from time import monotonic
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_SCAN_INTERVAL
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import SolMateClient, SolMateError
from .const import DEFAULT_SCAN_INTERVAL, DOMAIN

_LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class SolMateData:
    """Ein Messpunkt aus /v1/live_values und /v1/status."""

    live: dict[str, Any]
    status: dict[str, Any]
    measured_at: float


type SolMateConfigEntry = ConfigEntry[SolMateCoordinator]


class SolMateCoordinator(DataUpdateCoordinator[SolMateData]):
    """Fragt den SolMate regelmäßig ab."""

    config_entry: SolMateConfigEntry

    def __init__(
        self, hass: HomeAssistant, entry: SolMateConfigEntry, client: SolMateClient
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=timedelta(
                seconds=entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
            ),
        )
        self.client = client

    async def _async_update_data(self) -> SolMateData:
        try:
            serial, live = await self.client.live_values()
            _, status = await self.client.status()
        except SolMateError as err:
            raise UpdateFailed(f"SolMate nicht abrufbar: {err}") from err
        if serial != self.config_entry.unique_id:
            raise UpdateFailed(
                f"Unter dieser Adresse antwortet ein anderer SolMate ({serial})"
            )
        return SolMateData(live, status, monotonic())

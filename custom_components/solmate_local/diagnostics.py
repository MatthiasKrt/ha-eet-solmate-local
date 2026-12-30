"""Diagnosedaten zum Herunterladen, ohne Seriennummer und Adresse."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.core import HomeAssistant

from .api import SolMateError
from .coordinator import SolMateConfigEntry

REDACT = {"host", "solmate_serial_number"}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: SolMateConfigEntry
) -> dict[str, Any]:
    """Rohdaten aller lesenden Endpunkte."""
    coordinator = entry.runtime_data
    result: dict[str, Any] = {
        "config": dict(entry.data),
        "options": dict(entry.options),
        "last_update_success": coordinator.last_update_success,
        "live_values": coordinator.data.live,
        "status": coordinator.data.status,
    }
    for key, fetch in (
        ("charging_wattage", coordinator.client.charging_wattage),
        ("charging_wattage_profile", coordinator.client.charging_profile),
    ):
        try:
            result[key] = await fetch()
        except SolMateError as err:
            result[key] = f"Fehler: {type(err).__name__}"
    return async_redact_data(result, REDACT)

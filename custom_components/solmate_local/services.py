"""Aktionen zum Laden des Akkus aus dem Netz."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, ServiceCall, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import config_validation as cv

from .api import SolMateClient, SolMateError
from .const import DOMAIN

ENTRY = {vol.Required("config_entry_id"): cv.string}
WATTAGE = vol.All(vol.Coerce(int), vol.Range(min=0))
POINT = vol.Schema(
    {
        vol.Required("hour"): vol.All(vol.Coerce(int), vol.Range(min=0, max=23)),
        vol.Required("minute"): vol.All(vol.Coerce(int), vol.Range(min=0, max=59)),
        vol.Optional("wattage"): vol.Any(None, WATTAGE),
    }
)

ACTIONS: dict[
    str, tuple[dict[Any, Any], Callable[[SolMateClient, ServiceCall], Awaitable[None]]]
] = {
    "set_charging_wattage": (
        {vol.Required("wattage"): WATTAGE},
        lambda client, call: client.set_charging_wattage(call.data["wattage"]),
    ),
    "clear_charging_wattage": (
        {},
        lambda client, call: client.clear_charging_wattage(),
    ),
    "set_charging_profile": (
        {vol.Required("profile"): vol.All(cv.ensure_list, vol.Length(min=1), [POINT])},
        lambda client, call: client.set_charging_profile(call.data["profile"]),
    ),
    "clear_charging_profile": (
        {},
        lambda client, call: client.clear_charging_profile(),
    ),
}


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Aktionen registrieren."""

    async def handle(call: ServiceCall) -> None:
        entry = hass.config_entries.async_get_entry(call.data["config_entry_id"])
        if (
            entry is None
            or entry.domain != DOMAIN
            or entry.state is not ConfigEntryState.LOADED
        ):
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="entry_not_loaded"
            )
        coordinator = entry.runtime_data
        try:
            await ACTIONS[call.service][1](coordinator.client, call)
        except SolMateError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="action_failed",
                translation_placeholders={"error": str(err)},
            ) from err
        await coordinator.async_request_refresh()

    for name, (fields, _) in ACTIONS.items():
        hass.services.async_register(
            DOMAIN, name, handle, schema=vol.Schema({**ENTRY, **fields})
        )

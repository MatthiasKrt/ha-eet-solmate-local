"""Tests für Entitäten, Zähler, Aktionen und Diagnose."""

from dataclasses import replace

import pytest
from aiohttp import ClientError
from homeassistant.config_entries import ConfigEntryState
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import entity_registry as er

from custom_components.solmate_local.const import DOMAIN
from custom_components.solmate_local.diagnostics import (
    async_get_config_entry_diagnostics,
)

from .conftest import BASE, HOST, SERIAL, mock_api


def _state(hass, key, platform="sensor"):
    entity_id = er.async_get(hass).async_get_entity_id(
        platform, DOMAIN, f"{SERIAL}_{key}"
    )
    return hass.states.get(entity_id).state


async def test_entities_and_unload(hass, entry):
    assert float(_state(hass, "pv_power")) == 100
    assert float(_state(hass, "battery_soc")) == 50
    assert float(_state(hass, "battery_charge_power")) == 49.5
    assert float(_state(hass, "battery_discharge_power")) == 0
    assert _state(hass, "mode") == "auto"
    assert _state(hass, "data_valid", "binary_sensor") == "on"
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert entry.state is ConfigEntryState.NOT_LOADED


async def test_energy(hass, entry):
    """100 W über 36 s sind 0,001 kWh, lange Lücken zählen nicht."""
    coordinator = entry.runtime_data
    start = coordinator.data
    coordinator.async_set_updated_data(
        replace(start, measured_at=start.measured_at + 36)
    )
    await hass.async_block_till_done()
    assert float(_state(hass, "pv_energy")) == pytest.approx(0.001)
    coordinator.async_set_updated_data(
        replace(start, measured_at=start.measured_at + 3636)
    )
    await hass.async_block_till_done()
    assert float(_state(hass, "pv_energy")) == pytest.approx(0.001)

    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert float(_state(hass, "pv_energy")) == pytest.approx(0.001)


async def test_unavailable_and_recovery(hass, entry, api):
    api.clear_requests()
    api.get(f"{BASE}/live_values", exc=ClientError())
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert _state(hass, "pv_power") == "unavailable"
    mock_api(api, "S2")
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert _state(hass, "pv_power") == "unavailable"
    mock_api(api)
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert float(_state(hass, "pv_power")) == 100


PROFILE = [{"hour": 1, "minute": 0, "wattage": 100}, {"hour": 5, "minute": 0}]


@pytest.mark.parametrize(
    ("action", "data", "method", "path", "body"),
    [
        ("set_charging_wattage", {"wattage": 100}, "post", "charging_wattage", {"wattage": 100}),
        ("clear_charging_wattage", {}, "delete", "charging_wattage", None),
        ("set_charging_profile", {"profile": PROFILE}, "post", "charging_wattage_profile", {"profile": PROFILE}),
        ("clear_charging_profile", {}, "delete", "charging_wattage_profile", None),
    ],
)
async def test_actions(hass, entry, api, action, data, method, path, body):
    getattr(api, method)(f"{BASE}/{path}", json={"success": True})
    await hass.services.async_call(
        DOMAIN, action, {"config_entry_id": entry.entry_id, **data}, blocking=True
    )
    calls = [call for call in api.mock_calls if call[0].lower() == method]
    assert len(calls) == 1
    assert calls[0][2] == body


async def test_action_errors(hass, entry, api):
    api.delete(f"{BASE}/charging_wattage", json={"success": False})
    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(
            DOMAIN,
            "clear_charging_wattage",
            {"config_entry_id": entry.entry_id},
            blocking=True,
        )
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN,
            "clear_charging_wattage",
            {"config_entry_id": "unbekannt"},
            blocking=True,
        )


async def test_diagnostics_redacted(hass, entry, api):
    for path in ("charging_wattage", "charging_wattage_profile"):
        api.get(
            f"{BASE}/{path}",
            json={"success": True, "solmate_serial_number": "GEHEIM", "data": {}},
        )
    result = str(await async_get_config_entry_diagnostics(hass, entry))
    assert HOST not in result
    assert "GEHEIM" not in result

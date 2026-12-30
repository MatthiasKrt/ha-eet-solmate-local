"""Gemeinsame Test-Fixtures mit simulierter SolMate-API."""

from __future__ import annotations

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.solmate_local.const import DOMAIN

SERIAL = "S1"
HOST = "192.0.2.10"
BASE = f"http://{HOST}:5825/v1"
USER_INPUT = {"host": HOST, "port": 5825}
LIVE = {
    "pv_power": 100,
    "inject_power": 50.5,
    "battery_flow": -49.5,
    "battery_state": 0.5,
    "temperature": 21,
    "mppOutI": 1.2,
}
STATUS = {
    "dc_input1_wattage": 60,
    "dc_input2_wattage": 40,
    "ac_charging_wattage": 0,
    "mode": "auto",
    "data_is_valid": True,
}


@pytest.fixture(autouse=True)
def _custom_integrations(enable_custom_integrations):
    """Eigene Integrationen im Test zulassen."""


def mock_api(aioclient_mock, serial: str = SERIAL) -> None:
    """Antworten der lesenden Endpunkte (neu) setzen."""
    aioclient_mock.clear_requests()
    for path, data in (("live_values", LIVE), ("status", STATUS)):
        aioclient_mock.get(
            f"{BASE}/{path}",
            json={"success": True, "solmate_serial_number": serial, "data": data},
        )


@pytest.fixture
def api(aioclient_mock):
    """Erreichbarer SolMate."""
    mock_api(aioclient_mock)
    return aioclient_mock


@pytest.fixture
async def entry(hass, api) -> MockConfigEntry:
    """Eingerichteter SolMate."""
    config_entry = MockConfigEntry(domain=DOMAIN, unique_id=SERIAL, data=USER_INPUT)
    config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    return config_entry

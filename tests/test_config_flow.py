"""Tests der Einrichtung."""

import pytest
from aiohttp import ClientError
from homeassistant.data_entry_flow import FlowResultType

from custom_components.solmate_local.const import DOMAIN

from .conftest import BASE, SERIAL, USER_INPUT, mock_api


async def _start(hass, source="user", **context):
    return await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": source, **context}
    )


async def test_user(hass, api):
    result = await _start(hass)
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], USER_INPUT
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == USER_INPUT
    assert result["result"].unique_id == SERIAL


@pytest.mark.parametrize(
    ("response", "error"),
    [
        ({"exc": ClientError()}, "cannot_connect"),
        ({"status": 500}, "invalid_response"),
        ({"text": "kein JSON"}, "invalid_response"),
        ({"json": {"success": False}}, "invalid_response"),
    ],
)
async def test_error_and_recovery(hass, aioclient_mock, response, error):
    aioclient_mock.get(f"{BASE}/live_values", **response)
    result = await _start(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], USER_INPUT
    )
    assert result["errors"] == {"base": error}

    mock_api(aioclient_mock)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], USER_INPUT
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_invalid_host(hass):
    result = await _start(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"host": "http://x/", "port": 5825}
    )
    assert result["errors"] == {"host": "invalid_host"}


async def test_already_configured(hass, entry):
    result = await _start(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], USER_INPUT
    )
    assert result["reason"] == "already_configured"


@pytest.mark.parametrize(
    ("serial", "reason"),
    [(SERIAL, "reconfigure_successful"), ("S2", "wrong_device")],
)
async def test_reconfigure(hass, entry, api, serial, reason):
    mock_api(api, serial)
    result = await _start(hass, "reconfigure", entry_id=entry.entry_id)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], USER_INPUT
    )
    await hass.async_block_till_done()
    assert result["reason"] == reason


async def test_options(hass, entry):
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"scan_interval": 30}
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.runtime_data.update_interval.total_seconds() == 30

"""Einrichtung über die Oberfläche."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.const import CONF_HOST, CONF_PORT, CONF_SCAN_INTERVAL
from homeassistant.core import callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import SolMateClient, SolMateConnectionError, SolMateResponseError
from .const import (
    DEFAULT_PORT,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    MAX_SCAN_INTERVAL,
    MIN_SCAN_INTERVAL,
)

SCHEMA = vol.Schema(
    {
        vol.Required(CONF_HOST): str,
        vol.Required(CONF_PORT, default=DEFAULT_PORT): cv.port,
    }
)


class SolMateConfigFlow(ConfigFlow, domain=DOMAIN):
    """Fragt Adresse und Port ab."""

    VERSION = 1

    async def _probe(
        self, user_input: dict[str, Any]
    ) -> tuple[str | None, dict[str, str]]:
        """Verbindung testen und Seriennummer lesen."""
        try:
            client = SolMateClient(
                async_get_clientsession(self.hass),
                user_input[CONF_HOST],
                user_input[CONF_PORT],
            )
            serial, _ = await client.live_values()
            await client.status()
        except SolMateConnectionError:
            return None, {"base": "cannot_connect"}
        except SolMateResponseError:
            return None, {"base": "invalid_response"}
        except ValueError:
            return None, {CONF_HOST: "invalid_host"}
        return serial, {}

    async def _handle(
        self, step_id: str, user_input: dict[str, Any] | None
    ) -> ConfigFlowResult:
        reconfigure = step_id == "reconfigure"
        errors: dict[str, str] = {}
        if user_input is not None:
            user_input = {**user_input, CONF_HOST: user_input[CONF_HOST].strip()}
            serial, errors = await self._probe(user_input)
            if serial:
                await self.async_set_unique_id(serial, raise_on_progress=False)
                if reconfigure:
                    self._abort_if_unique_id_mismatch(reason="wrong_device")
                    return self.async_update_reload_and_abort(
                        self._get_reconfigure_entry(), data_updates=user_input
                    )
                self._abort_if_unique_id_configured(updates=user_input)
                return self.async_create_entry(
                    title=f"SolMate {serial}", data=user_input
                )
        suggested = user_input
        if suggested is None and reconfigure:
            suggested = dict(self._get_reconfigure_entry().data)
        return self.async_show_form(
            step_id=step_id,
            data_schema=self.add_suggested_values_to_schema(SCHEMA, suggested),
            errors=errors,
        )

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Neu einrichten."""
        return await self._handle("user", user_input)

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Adresse ändern."""
        return await self._handle("reconfigure", user_input)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> SolMateOptionsFlow:
        """Optionen."""
        return SolMateOptionsFlow()


class SolMateOptionsFlow(OptionsFlowWithReload):
    """Abfrageintervall ändern."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        current = self.config_entry.options.get(
            CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL
        )
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_SCAN_INTERVAL, default=current): vol.All(
                        vol.Coerce(int),
                        vol.Range(min=MIN_SCAN_INTERVAL, max=MAX_SCAN_INTERVAL),
                    )
                }
            ),
        )

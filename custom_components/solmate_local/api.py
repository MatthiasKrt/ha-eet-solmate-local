"""Client für die lokale REST-API des SolMate (Port 5825)."""

from __future__ import annotations

from typing import Any

from aiohttp import ClientError, ClientSession, ClientTimeout
from yarl import URL

TIMEOUT = ClientTimeout(total=10)


class SolMateError(Exception):
    """Allgemeiner Fehler der SolMate-API."""


class SolMateConnectionError(SolMateError):
    """Der SolMate ist nicht erreichbar."""


class SolMateResponseError(SolMateError):
    """Der SolMate hat unerwartet geantwortet."""


class SolMateClient:
    """Zugriff auf die dokumentierten Endpunkte.

    /v1/liberation fehlt absichtlich: Die Wirkung ist nicht dokumentiert.
    """

    def __init__(self, session: ClientSession, host: str, port: int) -> None:
        self._session = session
        self._base = URL.build(scheme="http", host=host, port=port)

    async def _request(self, method: str, path: str, body: Any = None) -> Any:
        try:
            async with self._session.request(
                method, self._base / "v1" / path, json=body, timeout=TIMEOUT
            ) as resp:
                if resp.status >= 400:
                    text = (await resp.text())[:300]
                    raise SolMateResponseError(f"HTTP {resp.status}: {text}")
                return await resp.json(content_type=None)
        except (TimeoutError, ClientError, OSError) as err:
            raise SolMateConnectionError(str(err) or type(err).__name__) from err
        except ValueError as err:
            raise SolMateResponseError(f"Ungültiges JSON: {err}") from err

    async def _get_data(self, path: str) -> tuple[str, dict[str, Any]]:
        """Liefert Seriennummer und Daten einer Standardantwort."""
        result = await self._request("GET", path)
        if (
            not isinstance(result, dict)
            or result.get("success") is not True
            or not isinstance(result.get("data"), dict)
            or not result.get("solmate_serial_number")
        ):
            raise SolMateResponseError(f"Unerwartete Antwort von /v1/{path}")
        return str(result["solmate_serial_number"]), result["data"]

    async def _write(self, method: str, path: str, body: Any = None) -> None:
        result = await self._request(method, path, body)
        if not isinstance(result, dict) or result.get("success") is not True:
            raise SolMateResponseError(f"/v1/{path} wurde nicht bestätigt")

    async def live_values(self) -> tuple[str, dict[str, Any]]:
        return await self._get_data("live_values")

    async def status(self) -> tuple[str, dict[str, Any]]:
        return await self._get_data("status")

    async def charging_wattage(self) -> Any:
        return await self._request("GET", "charging_wattage")

    async def charging_profile(self) -> Any:
        return await self._request("GET", "charging_wattage_profile")

    async def set_charging_wattage(self, wattage: int) -> None:
        await self._write("POST", "charging_wattage", {"wattage": wattage})

    async def clear_charging_wattage(self) -> None:
        await self._write("DELETE", "charging_wattage")

    async def set_charging_profile(self, profile: list[dict[str, Any]]) -> None:
        await self._write("POST", "charging_wattage_profile", {"profile": profile})

    async def clear_charging_profile(self) -> None:
        await self._write("DELETE", "charging_wattage_profile")

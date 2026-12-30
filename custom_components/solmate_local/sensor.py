"""Sensoren des SolMate."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    RestoreSensor,
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    EntityCategory,
    UnitOfElectricCurrent,
    UnitOfEnergy,
    UnitOfPower,
    UnitOfTemperature,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import MIN_ENERGY_GAP
from .coordinator import SolMateConfigEntry, SolMateCoordinator, SolMateData
from .entity import SolMateEntity

PARALLEL_UPDATES = 0


def _number(values: dict[str, Any], key: str) -> float | None:
    value = values.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


def _live(key: str) -> Callable[[SolMateData], float | None]:
    return lambda data: _number(data.live, key)


def _status(key: str) -> Callable[[SolMateData], float | None]:
    return lambda data: _number(data.status, key)


def _soc(data: SolMateData) -> float | None:
    """battery_state ist ein Anteil von 0 bis 1."""
    value = _number(data.live, "battery_state")
    return None if value is None else value * 100


def _charge(data: SolMateData) -> float | None:
    """battery_flow ist beim Laden negativ."""
    value = _number(data.live, "battery_flow")
    return None if value is None else max(-value, 0.0)


def _discharge(data: SolMateData) -> float | None:
    value = _number(data.live, "battery_flow")
    return None if value is None else max(value, 0.0)


@dataclass(frozen=True, kw_only=True)
class SolMateSensorDescription(SensorEntityDescription):
    """Beschreibung mit Zugriff auf den Messwert."""

    value_fn: Callable[[SolMateData], float | str | None]


def _power(
    key: str, value_fn: Callable[[SolMateData], float | None], **kwargs: Any
) -> SolMateSensorDescription:
    return SolMateSensorDescription(
        key=key,
        translation_key=key,
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfPower.WATT,
        suggested_display_precision=1,
        value_fn=value_fn,
        **kwargs,
    )


SENSORS: tuple[SolMateSensorDescription, ...] = (
    _power("pv_power", _live("pv_power")),
    _power("pv_power_1", _status("dc_input1_wattage")),
    _power("pv_power_2", _status("dc_input2_wattage")),
    _power("inject_power", _live("inject_power")),
    _power("battery_flow", _live("battery_flow")),
    _power("battery_charge_power", _charge),
    _power("battery_discharge_power", _discharge),
    _power("ac_charging_power", _status("ac_charging_wattage")),
    SolMateSensorDescription(
        key="battery_soc",
        translation_key="battery_soc",
        device_class=SensorDeviceClass.BATTERY,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=PERCENTAGE,
        suggested_display_precision=0,
        value_fn=_soc,
    ),
    SolMateSensorDescription(
        key="temperature",
        translation_key="temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        suggested_display_precision=1,
        value_fn=_live("temperature"),
    ),
    SolMateSensorDescription(
        key="mode",
        translation_key="mode",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda data: data.status.get("mode"),
    ),
    SolMateSensorDescription(
        key="mpp_current",
        translation_key="mpp_current",
        device_class=SensorDeviceClass.CURRENT,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        suggested_display_precision=2,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=_live("mppOutI"),
    ),
)


def _energy(
    key: str, value_fn: Callable[[SolMateData], float | None]
) -> SolMateSensorDescription:
    return SolMateSensorDescription(
        key=key,
        translation_key=key,
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        suggested_display_precision=2,
        value_fn=value_fn,
    )


ENERGY_SENSORS: tuple[SolMateSensorDescription, ...] = (
    _energy("pv_energy", _live("pv_power")),
    _energy("inject_energy", _live("inject_power")),
    _energy("battery_charge_energy", _charge),
    _energy("battery_discharge_energy", _discharge),
    _energy("ac_charging_energy", _status("ac_charging_wattage")),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SolMateConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Sensoren anlegen."""
    coordinator = entry.runtime_data
    async_add_entities(
        [
            *(SolMateSensor(coordinator, desc) for desc in SENSORS),
            *(SolMateEnergySensor(coordinator, desc) for desc in ENERGY_SENSORS),
        ]
    )


class SolMateSensor(SolMateEntity, SensorEntity):
    """Direkter Messwert."""

    entity_description: SolMateSensorDescription

    @property
    def native_value(self) -> float | str | None:
        return self.entity_description.value_fn(self.coordinator.data)


class SolMateEnergySensor(SolMateEntity, RestoreSensor):
    """Energiezähler, aus der Leistung aufsummiert (Trapezregel)."""

    entity_description: SolMateSensorDescription

    def __init__(
        self, coordinator: SolMateCoordinator, description: SolMateSensorDescription
    ) -> None:
        super().__init__(coordinator, description)
        self._total = 0.0
        self._last: tuple[float, float] | None = None
        interval = coordinator.update_interval
        self._max_gap = max(
            MIN_ENERGY_GAP, 3 * interval.total_seconds() if interval else 0
        )

    async def async_added_to_hass(self) -> None:
        """Letzten Zählerstand wiederherstellen."""
        await super().async_added_to_hass()
        if (last := await self.async_get_last_sensor_data()) is not None:
            try:
                self._total = float(last.native_value)  # type: ignore[arg-type]
            except (TypeError, ValueError):
                self._total = 0.0
        self._add_sample()

    def _add_sample(self) -> None:
        data = self.coordinator.data
        power = self.entity_description.value_fn(data)
        if not isinstance(power, float):
            self._last = None
            return
        power = max(power, 0.0)
        if self._last is not None:
            last_time, last_power = self._last
            seconds = data.measured_at - last_time
            if 0 < seconds <= self._max_gap:
                self._total += (last_power + power) / 2 * seconds / 3_600_000
        self._last = (data.measured_at, power)

    @callback
    def _handle_coordinator_update(self) -> None:
        if self.coordinator.last_update_success:
            self._add_sample()
        super()._handle_coordinator_update()

    @property
    def native_value(self) -> float:
        return round(self._total, 6)

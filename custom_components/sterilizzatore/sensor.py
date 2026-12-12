"""Piattaforma Sensor per UV Lamp Tracker."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfTime
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import SterilizzatoreCoordinator


@dataclass(frozen=True, kw_only=True)
class SterilizzatoreSensorDescription(SensorEntityDescription):
    """Descrizione sensore Sterilizzatore."""

    value_fn: Callable[[SterilizzatoreCoordinator], Any]


SENSORS: tuple[SterilizzatoreSensorDescription, ...] = (
    SterilizzatoreSensorDescription(
        key="operating_hours",
        translation_key="operating_hours",
        icon="mdi:timer-outline",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.HOURS,
        state_class=SensorStateClass.TOTAL_INCREASING,
        suggested_display_precision=2,
        value_fn=lambda c: c.operating_hours,
    ),
    SterilizzatoreSensorDescription(
        key="remaining_hours",
        translation_key="remaining_hours",
        icon="mdi:timer-sand",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.HOURS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        value_fn=lambda c: c.remaining_hours,
    ),
    SterilizzatoreSensorDescription(
        key="days_since_reset",
        translation_key="days_since_reset",
        icon="mdi:calendar-clock",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.DAYS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda c: c.days_since_reset,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Configura i sensori dello sterilizzatore."""
    coordinator: SterilizzatoreCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        SterilizzatoreSensor(coordinator, entry, desc) for desc in SENSORS
    )


class SterilizzatoreSensor(SensorEntity):
    """Sensore di tracciamento ore e manutenzione."""

    entity_description: SterilizzatoreSensorDescription
    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(
        self,
        coordinator: SterilizzatoreCoordinator,
        entry: ConfigEntry,
        description: SterilizzatoreSensorDescription,
    ) -> None:
        self.coordinator = coordinator
        self.entity_description = description
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        self._attr_device_info = coordinator.device_info

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(
            self.coordinator.async_add_listener(self._handle_coordinator_update)
        )

    @callback
    def _handle_coordinator_update(self) -> None:
        self.async_write_ha_state()

    @property
    def native_value(self) -> Any:
        return self.entity_description.value_fn(self.coordinator)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {
            "threshold_hours": self.coordinator.threshold_hours,
            "threshold_days": self.coordinator.threshold_days,
            "last_reset_date": self.coordinator.last_reset_date.isoformat(),
        }

"""Piattaforma Binary Sensor per UV Lamp Tracker."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import SterilizzatoreCoordinator


@dataclass(frozen=True, kw_only=True)
class SterilizzatoreBinarySensorDescription(BinarySensorEntityDescription):
    """Descrizione binary sensor Sterilizzatore."""

    value_fn: Callable[[SterilizzatoreCoordinator], bool]


BINARY_SENSORS: tuple[SterilizzatoreBinarySensorDescription, ...] = (
    SterilizzatoreBinarySensorDescription(
        key="maintenance_due",
        translation_key="maintenance_due",
        icon="mdi:calendar-alert",
        device_class=BinarySensorDeviceClass.PROBLEM,
        value_fn=lambda c: c.maintenance_due,
    ),
    SterilizzatoreBinarySensorDescription(
        key="lamp_alarm",
        translation_key="lamp_alarm",
        icon="mdi:lightbulb-alert",
        device_class=BinarySensorDeviceClass.PROBLEM,
        value_fn=lambda c: c.lamp_alarm,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Configura i sensori binari dello sterilizzatore."""
    coordinator: SterilizzatoreCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        SterilizzatoreBinarySensor(coordinator, entry, desc)
        for desc in BINARY_SENSORS
    )


class SterilizzatoreBinarySensor(BinarySensorEntity):
    """Sensore binario di allarme lampada / manutenzione."""

    entity_description: SterilizzatoreBinarySensorDescription
    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(
        self,
        coordinator: SterilizzatoreCoordinator,
        entry: ConfigEntry,
        description: SterilizzatoreBinarySensorDescription,
    ) -> None:
        self.coordinator = coordinator
        self.entity_description = description
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        self._attr_device_info = coordinator.device_info

    @property
    def suggested_object_id(self) -> str | None:
        """Usa l'entity_id esatto binary_sensor.allarme_lampada_sterilizzatore per l'allarme lampada."""
        if self.entity_description.key == "lamp_alarm":
            return "allarme_lampada_sterilizzatore"
        return super().suggested_object_id

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(
            self.coordinator.async_add_listener(self._handle_coordinator_update)
        )

    @callback
    def _handle_coordinator_update(self) -> None:
        self.async_write_ha_state()

    @property
    def is_on(self) -> bool:
        return self.entity_description.value_fn(self.coordinator)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {
            "operating_hours": self.coordinator.operating_hours,
            "remaining_hours": self.coordinator.remaining_hours,
            "days_since_reset": self.coordinator.days_since_reset,
        }

"""Piattaforma Switch per UV Lamp Tracker (proxy presa sterilizzatore)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchDeviceClass, SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import SterilizzatoreCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Configura lo switch proxy dello sterilizzatore."""
    coordinator: SterilizzatoreCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([SterilizzatoreSwitch(coordinator, entry)])


class SterilizzatoreSwitch(SwitchEntity):
    """Proxy bidirezionale on/off verso la presa sottostante."""

    _attr_has_entity_name = True
    _attr_name = None
    _attr_device_class = SwitchDeviceClass.OUTLET
    _attr_icon = "mdi:water-boiler"
    _attr_should_poll = False

    def __init__(
        self, coordinator: SterilizzatoreCoordinator, entry: ConfigEntry
    ) -> None:
        self.coordinator = coordinator
        self._attr_unique_id = f"{entry.entry_id}_switch"
        self._attr_device_info = coordinator.device_info

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(
            self.coordinator.async_add_listener(self._handle_coordinator_update)
        )

    @callback
    def _handle_coordinator_update(self) -> None:
        self.async_write_ha_state()

    @property
    def available(self) -> bool:
        return self.coordinator.switch_available

    @property
    def is_on(self) -> bool:
        return self.coordinator.is_on

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {
            "source_entity": self.coordinator.switch_entity,
            "operating_hours": self.coordinator.operating_hours,
        }

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.hass.services.async_call(
            "switch",
            "turn_on",
            {"entity_id": self.coordinator.switch_entity},
            blocking=True,
        )

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.hass.services.async_call(
            "switch",
            "turn_off",
            {"entity_id": self.coordinator.switch_entity},
            blocking=True,
        )

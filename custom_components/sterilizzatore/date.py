"""Piattaforma Date per UV Lamp Tracker."""

from __future__ import annotations

from datetime import date

from homeassistant.components.date import DateEntity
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
    """Configura l'entità data ultimo reset manutenzione."""
    coordinator: SterilizzatoreCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([SterilizzatoreLastResetDate(coordinator, entry)])


class SterilizzatoreLastResetDate(DateEntity):
    """Data dell'ultimo reset / sostituzione lampada."""

    _attr_has_entity_name = True
    _attr_translation_key = "last_reset"
    _attr_icon = "mdi:calendar-check"
    _attr_should_poll = False

    def __init__(
        self, coordinator: SterilizzatoreCoordinator, entry: ConfigEntry
    ) -> None:
        self.coordinator = coordinator
        self._attr_unique_id = f"{entry.entry_id}_last_reset"
        self._attr_device_info = coordinator.device_info

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(
            self.coordinator.async_add_listener(self._handle_coordinator_update)
        )

    @callback
    def _handle_coordinator_update(self) -> None:
        self.async_write_ha_state()

    @property
    def native_value(self) -> date:
        return self.coordinator.last_reset_date

    async def async_set_value(self, value: date) -> None:
        await self.coordinator.async_set_last_reset_date(value)

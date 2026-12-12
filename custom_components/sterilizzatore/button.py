"""Piattaforma Button per UV Lamp Tracker."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import SterilizzatoreCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Configura il pulsante di reset manutenzione."""
    coordinator: SterilizzatoreCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([SterilizzatoreResetButton(coordinator, entry)])


class SterilizzatoreResetButton(ButtonEntity):
    """Pulsante per azzerare le ore e salvare la data corrente."""

    _attr_has_entity_name = True
    _attr_translation_key = "reset_maintenance"
    _attr_icon = "mdi:lock-reset"

    def __init__(
        self, coordinator: SterilizzatoreCoordinator, entry: ConfigEntry
    ) -> None:
        self.coordinator = coordinator
        self._attr_unique_id = f"{entry.entry_id}_reset_maintenance"
        self._attr_device_info = coordinator.device_info

    async def async_press(self) -> None:
        """Esegue il reset della manutenzione."""
        await self.coordinator.async_reset_maintenance()

"""Inizializzazione dell'integrazione UV Lamp Tracker (sterilizzatore)."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.loader import async_get_integration

from .const import CONF_LAST_RESET_DATE, DOMAIN, PLATFORMS
from .coordinator import SterilizzatoreCoordinator


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Configura UV Lamp Tracker da una ConfigEntry."""
    hass.data.setdefault(DOMAIN, {})

    integration_version: str | None = None
    try:
        integration = await async_get_integration(hass, DOMAIN)
        if integration.version is not None:
            integration_version = str(integration.version)
    except Exception:
        pass

    coordinator = SterilizzatoreCoordinator(hass, entry, version=integration_version)
    await coordinator.async_setup(initial_last_reset_str=entry.data.get(CONF_LAST_RESET_DATE))

    hass.data[DOMAIN][entry.entry_id] = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    entry.async_on_unload(entry.add_update_listener(async_reload_entry))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Scarica l'integrazione."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        coordinator: SterilizzatoreCoordinator = hass.data[DOMAIN].pop(entry.entry_id)
        await coordinator.async_unload()
    return unload_ok


async def async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Ricarica l'integrazione al cambio opzioni/entità."""
    await hass.config_entries.async_reload(entry.entry_id)

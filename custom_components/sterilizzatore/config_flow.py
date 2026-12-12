"""Config Flow e Options Flow per UV Lamp Tracker (sterilizzatore)."""

from __future__ import annotations

from typing import Any
import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
import homeassistant.helpers.config_validation as cv
from homeassistant.helpers.selector import (
    DateSelector,
    EntitySelector,
    EntitySelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
)
from homeassistant.util import dt as dt_util

from .const import (
    CONF_COOLDOWN_HOURS,
    CONF_LAST_RESET_DATE,
    CONF_NOTIFY_ENABLED,
    CONF_RESET_ON_SAVE,
    CONF_SWITCH_ENTITY,
    CONF_TELEGRAM_CHAT_ID,
    CONF_THRESHOLD_DAYS,
    CONF_THRESHOLD_HOURS,
    DEFAULT_COOLDOWN_HOURS,
    DEFAULT_NAME,
    DEFAULT_THRESHOLD_DAYS,
    DEFAULT_THRESHOLD_HOURS,
    DOMAIN,
)


class SterilizzatoreConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Config Flow UI per UV Lamp Tracker."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Configurazione iniziale tramite UI."""
        errors: dict[str, str] = {}

        if user_input is not None:
            switch_entity = str(user_input.get(CONF_SWITCH_ENTITY, "")).strip()
            if not switch_entity.startswith("switch."):
                errors[CONF_SWITCH_ENTITY] = "invalid_entity"
            else:
                await self.async_set_unique_id(f"sterilizzatore_{switch_entity}")
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=DEFAULT_NAME,
                    data=user_input,
                )

        default_date = dt_util.now().date().isoformat()

        data_schema = vol.Schema(
            {
                vol.Required(CONF_SWITCH_ENTITY): EntitySelector(
                    EntitySelectorConfig(domain="switch")
                ),
                vol.Optional(
                    CONF_THRESHOLD_HOURS, default=DEFAULT_THRESHOLD_HOURS
                ): NumberSelector(
                    NumberSelectorConfig(
                        min=100,
                        max=50000,
                        step=100,
                        unit_of_measurement="h",
                        mode=NumberSelectorMode.BOX,
                    )
                ),
                vol.Optional(
                    CONF_THRESHOLD_DAYS, default=DEFAULT_THRESHOLD_DAYS
                ): NumberSelector(
                    NumberSelectorConfig(
                        min=0,
                        max=3650,
                        step=1,
                        unit_of_measurement="d",
                        mode=NumberSelectorMode.BOX,
                    )
                ),
                vol.Optional(CONF_LAST_RESET_DATE, default=default_date): DateSelector(),
                vol.Optional(CONF_NOTIFY_ENABLED, default=True): bool,
                vol.Optional(CONF_TELEGRAM_CHAT_ID, default=""): cv.string,
                vol.Optional(
                    CONF_COOLDOWN_HOURS, default=DEFAULT_COOLDOWN_HOURS
                ): NumberSelector(
                    NumberSelectorConfig(
                        min=1,
                        max=168,
                        step=1,
                        unit_of_measurement="h",
                        mode=NumberSelectorMode.BOX,
                    )
                ),
            }
        )

        return self.async_show_form(
            step_id="user",
            data_schema=data_schema,
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> SterilizzatoreOptionsFlowHandler:
        """Restituisce l'Options Flow handler."""
        return SterilizzatoreOptionsFlowHandler(config_entry)


class SterilizzatoreOptionsFlowHandler(config_entries.OptionsFlow):
    """Gestione opzioni per UV Lamp Tracker."""

    def __init__(self, config_entry: config_entries.ConfigEntry | None = None) -> None:
        self._config_entry_compat = config_entry

    @property
    def config_entry(self) -> config_entries.ConfigEntry:
        try:
            entry = super().config_entry
            if entry is not None:
                return entry
        except Exception:
            pass
        return self._config_entry_compat

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Modifica parametri, soglie ed entità sorgente."""
        errors: dict[str, str] = {}
        entry = self.config_entry
        cfg = {**entry.data, **entry.options}

        if user_input is not None:
            switch_entity = str(user_input.get(CONF_SWITCH_ENTITY, "")).strip()
            if not switch_entity.startswith("switch."):
                errors[CONF_SWITCH_ENTITY] = "invalid_entity"
            else:
                reset_now = bool(user_input.pop(CONF_RESET_ON_SAVE, False))
                if reset_now:
                    coordinator = self.hass.data.get(DOMAIN, {}).get(entry.entry_id)
                    if coordinator is not None:
                        await coordinator.async_reset_maintenance()
                return self.async_create_entry(title="", data=user_input)

        schema_dict: dict[Any, Any] = {
            vol.Required(
                CONF_SWITCH_ENTITY, default=cfg.get(CONF_SWITCH_ENTITY, "")
            ): EntitySelector(EntitySelectorConfig(domain="switch")),
        }

        schema_dict.update(
            {
                vol.Optional(
                    CONF_THRESHOLD_HOURS,
                    default=float(cfg.get(CONF_THRESHOLD_HOURS, DEFAULT_THRESHOLD_HOURS)),
                ): NumberSelector(
                    NumberSelectorConfig(
                        min=100,
                        max=50000,
                        step=100,
                        unit_of_measurement="h",
                        mode=NumberSelectorMode.BOX,
                    )
                ),
                vol.Optional(
                    CONF_THRESHOLD_DAYS,
                    default=int(cfg.get(CONF_THRESHOLD_DAYS, DEFAULT_THRESHOLD_DAYS)),
                ): NumberSelector(
                    NumberSelectorConfig(
                        min=0,
                        max=3650,
                        step=1,
                        unit_of_measurement="d",
                        mode=NumberSelectorMode.BOX,
                    )
                ),
                vol.Optional(
                    CONF_NOTIFY_ENABLED,
                    default=bool(cfg.get(CONF_NOTIFY_ENABLED, True)),
                ): bool,
                vol.Optional(
                    CONF_TELEGRAM_CHAT_ID,
                    default=str(cfg.get(CONF_TELEGRAM_CHAT_ID, "") or ""),
                ): cv.string,
                vol.Optional(
                    CONF_COOLDOWN_HOURS,
                    default=float(cfg.get(CONF_COOLDOWN_HOURS, DEFAULT_COOLDOWN_HOURS)),
                ): NumberSelector(
                    NumberSelectorConfig(
                        min=1,
                        max=168,
                        step=1,
                        unit_of_measurement="h",
                        mode=NumberSelectorMode.BOX,
                    )
                ),
                vol.Optional(CONF_RESET_ON_SAVE, default=False): bool,
            }
        )

        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(schema_dict),
            errors=errors,
        )

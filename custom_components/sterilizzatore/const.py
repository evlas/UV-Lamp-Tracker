"""Costanti per l'integrazione UV Lamp Tracker (sterilizzatore)."""

from homeassistant.const import Platform

DOMAIN = "sterilizzatore"
DEFAULT_NAME = "Sterilizzatore"

PLATFORMS: list[Platform] = [
    Platform.SWITCH,
    Platform.SENSOR,
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.DATE,
]

CONF_SWITCH_ENTITY = "switch_entity"
CONF_THRESHOLD_HOURS = "ore_soglia_manutenzione"
CONF_THRESHOLD_DAYS = "giorni_soglia_manutenzione"
CONF_LAST_RESET_DATE = "last_reset_date"
CONF_NOTIFY_ENABLED = "notify_enabled"
CONF_TELEGRAM_CHAT_ID = "telegram_chat_id"
CONF_COOLDOWN_HOURS = "notification_cooldown_hours"
CONF_RESET_ON_SAVE = "reset_on_save"

DEFAULT_THRESHOLD_HOURS = 8000.0
DEFAULT_THRESHOLD_DAYS = 365
DEFAULT_COOLDOWN_HOURS = 12.0

STORAGE_VERSION = 1
STORAGE_KEY_PREFIX = "sterilizzatore"

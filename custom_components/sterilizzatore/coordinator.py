"""Coordinator per UV Lamp Tracker (sterilizzatore)."""

from __future__ import annotations

from collections.abc import Callable
from datetime import date, datetime, timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_ON, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import CALLBACK_TYPE, Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.event import async_track_state_change_event, async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import (
    CONF_COOLDOWN_HOURS,
    CONF_NOTIFY_ENABLED,
    CONF_SWITCH_ENTITY,
    CONF_TELEGRAM_CHAT_ID,
    CONF_THRESHOLD_DAYS,
    CONF_THRESHOLD_HOURS,
    DEFAULT_COOLDOWN_HOURS,
    DEFAULT_NAME,
    DEFAULT_THRESHOLD_DAYS,
    DEFAULT_THRESHOLD_HOURS,
    DOMAIN,
    STORAGE_KEY_PREFIX,
    STORAGE_VERSION,
)

_LOGGER = logging.getLogger(__name__)


class SterilizzatoreCoordinator:
    """Gestisce tracciamento ore, reset, allarmi e notifiche per lo sterilizzatore UV."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        version: str | None = None,
    ) -> None:
        """Inizializza il coordinator."""
        self.hass = hass
        self.entry = entry
        self.version = version or "1.0.0"

        cfg = {**entry.data, **entry.options}
        self.switch_entity: str = cfg[CONF_SWITCH_ENTITY]
        self.threshold_hours: float = float(cfg.get(CONF_THRESHOLD_HOURS, DEFAULT_THRESHOLD_HOURS))
        self.threshold_days: int = int(cfg.get(CONF_THRESHOLD_DAYS, DEFAULT_THRESHOLD_DAYS))
        self.notify_enabled: bool = bool(cfg.get(CONF_NOTIFY_ENABLED, True))
        self.telegram_chat_id: str = str(cfg.get(CONF_TELEGRAM_CHAT_ID, "") or "").strip()
        self.cooldown_hours: float = float(cfg.get(CONF_COOLDOWN_HOURS, DEFAULT_COOLDOWN_HOURS))

        self._store = Store[dict[str, Any]](
            hass, STORAGE_VERSION, f"{STORAGE_KEY_PREFIX}_{entry.entry_id}"
        )
        self._operating_seconds: float = 0.0
        self._last_reset_date: date = dt_util.now().date()
        self._notified_alarms: dict[str, str] = {}
        self._active_alarms: set[str] = set()
        self._last_tick: datetime | None = None
        self._last_save: datetime | None = None
        self._was_on: bool = False

        self._listeners: list[Callable[[], None]] = []
        self._unsub_state: CALLBACK_TYPE | None = None
        self._unsub_timer: CALLBACK_TYPE | None = None
        self._inherited_area_id: str | None = None

    @property
    def device_info(self) -> DeviceInfo:
        """Restituisce i metadati del dispositivo Sterilizzatore."""
        return DeviceInfo(
            identifiers={(DOMAIN, self.entry.entry_id)},
            name=DEFAULT_NAME,
            manufacturer="UV Lamp Tracker",
            model="Sterilizzatore UV",
            sw_version=self.version,
        )

    @property
    def is_on(self) -> bool:
        """Restituisce True se la presa sottostante è accesa."""
        state = self.hass.states.get(self.switch_entity)
        return state is not None and state.state == STATE_ON

    @property
    def switch_available(self) -> bool:
        """Restituisce True se la presa sottostante è disponibile."""
        state = self.hass.states.get(self.switch_entity)
        return state is not None and state.state not in (STATE_UNAVAILABLE, STATE_UNKNOWN)

    @property
    def operating_hours(self) -> float:
        """Restituisce le ore di funzionamento accumulate dall'ultimo reset."""
        return round(self._operating_seconds / 3600.0, 2)

    @property
    def remaining_hours(self) -> float:
        """Restituisce le ore residue prima della manutenzione."""
        return round(max(0.0, self.threshold_hours - (self._operating_seconds / 3600.0)), 2)

    @property
    def last_reset_date(self) -> date:
        """Restituisce la data dell'ultimo reset."""
        return self._last_reset_date

    @property
    def days_since_reset(self) -> int:
        """Restituisce i giorni trascorsi dall'ultimo reset."""
        return max(0, (dt_util.now().date() - self._last_reset_date).days)

    @property
    def maintenance_due(self) -> bool:
        """ON se ore residue == 0 oppure giorni >= soglia giorni."""
        if self.remaining_hours <= 0.0:
            return True
        if self.threshold_days > 0 and self.days_since_reset >= self.threshold_days:
            return True
        return False

    @property
    def lamp_alarm(self) -> bool:
        """ON se la lampada UV ha raggiunto la soglia di ore residue == 0."""
        return self.remaining_hours <= 0.0

    async def async_setup(self, initial_last_reset_str: str | None = None) -> None:
        """Carica i dati persistiti, eredita l'area dalla presa e avvia i listener."""
        stored = await self._store.async_load()
        if isinstance(stored, dict):
            self._operating_seconds = float(stored.get("operating_seconds", 0.0))
            raw_date = stored.get("last_reset_date")
            if isinstance(raw_date, str):
                try:
                    self._last_reset_date = date.fromisoformat(raw_date)
                except ValueError:
                    pass
            notified = stored.get("notified_alarms")
            if isinstance(notified, dict):
                self._notified_alarms = {str(k): str(v) for k, v in notified.items()}
        elif initial_last_reset_str:
            try:
                self._last_reset_date = date.fromisoformat(initial_last_reset_str)
            except ValueError:
                pass
            await self._async_save_store()

        self._was_on = self.is_on
        self._last_tick = dt_util.utcnow()
        self._last_save = self._last_tick

        await self._async_sync_device_area()

        tracked = [self.switch_entity]

        self._unsub_state = async_track_state_change_event(
            self.hass, tracked, self._async_source_changed
        )
        self._unsub_timer = async_track_time_interval(
            self.hass, self._async_periodic_tick, timedelta(seconds=60)
        )

    async def async_unload(self) -> None:
        """Salva lo stato corrente e rimuove i listener."""
        self._accumulate_elapsed()
        await self._async_save_store()
        if self._unsub_state:
            self._unsub_state()
            self._unsub_state = None
        if self._unsub_timer:
            self._unsub_timer()
            self._unsub_timer = None
        self._listeners.clear()

    async def _async_sync_device_area(self) -> None:
        """Eredita l'area dall'entità/dispositivo della presa sorgente."""
        ent_reg = er.async_get(self.hass)
        dev_reg = dr.async_get(self.hass)

        source_ent = ent_reg.async_get(self.switch_entity)
        area_id = source_ent.area_id if source_ent else None
        if area_id is None and source_ent and source_ent.device_id:
            source_dev = dev_reg.async_get(source_ent.device_id)
            if source_dev:
                area_id = source_dev.area_id

        self._inherited_area_id = area_id
        device = dev_reg.async_get_or_create(
            config_entry_id=self.entry.entry_id,
            identifiers={(DOMAIN, self.entry.entry_id)},
            name=DEFAULT_NAME,
            manufacturer="UV Lamp Tracker",
            model="Sterilizzatore UV",
            sw_version=self.version,
        )
        if area_id and device.area_id is None:
            dev_reg.async_update_device(device.id, area_id=area_id)

    @callback
    def async_add_listener(self, update_callback: Callable[[], None]) -> CALLBACK_TYPE:
        """Registra un listener per aggiornare le entità."""
        self._listeners.append(update_callback)

        def _remove() -> None:
            if update_callback in self._listeners:
                self._listeners.remove(update_callback)

        return _remove

    def _notify_listeners(self) -> None:
        """Notifica tutte le entità registrate."""
        for cb in list(self._listeners):
            cb()

    def _accumulate_elapsed(self) -> None:
        """Accumula il tempo trascorso se lo sterilizzatore era acceso."""
        now = dt_util.utcnow()
        if self._last_tick is not None and self._was_on:
            delta = (now - self._last_tick).total_seconds()
            if delta > 0:
                self._operating_seconds += delta
        self._last_tick = now
        self._was_on = self.is_on

    async def _async_save_store(self) -> None:
        """Persiste i dati sullo storage di Home Assistant."""
        await self._store.async_save(
            {
                "operating_seconds": round(self._operating_seconds, 2),
                "last_reset_date": self._last_reset_date.isoformat(),
                "notified_alarms": self._notified_alarms,
            }
        )
        self._last_save = dt_util.utcnow()

    async def _async_source_changed(self, _event: Event[EventStateChangedData]) -> None:
        """Gestisce il cambio stato della presa o del sensore di potenza."""
        self._accumulate_elapsed()
        await self._async_save_store()
        await self._async_evaluate_alarms()
        self._notify_listeners()

    async def _async_periodic_tick(self, _now: datetime) -> None:
        """Aggiorna le ore ogni minuto mentre la presa è accesa."""
        self._accumulate_elapsed()
        now = dt_util.utcnow()
        if self._last_save is None or (now - self._last_save) >= timedelta(minutes=5):
            await self._async_save_store()
        await self._async_evaluate_alarms()
        self._notify_listeners()

    async def async_reset_maintenance(self, reset_date: date | None = None) -> None:
        """Azzera il contatore delle ore di funzionamento e salva la data di reset."""
        self._operating_seconds = 0.0
        self._last_reset_date = reset_date or dt_util.now().date()
        self._last_tick = dt_util.utcnow()
        self._was_on = self.is_on
        await self._async_save_store()
        await self._async_evaluate_alarms()
        self._notify_listeners()
        _LOGGER.info(
            "Manutenzione sterilizzatore resettata: ore=0, data=%s",
            self._last_reset_date.isoformat(),
        )

    async def async_set_last_reset_date(self, new_date: date) -> None:
        """Aggiorna manualmente la data dell'ultimo reset."""
        self._last_reset_date = new_date
        await self._async_save_store()
        await self._async_evaluate_alarms()
        self._notify_listeners()

    async def _async_evaluate_alarms(self) -> None:
        """Valuta gli allarmi attivi e invia notifiche con cooldown antispam."""
        if not self.notify_enabled or not self.hass.is_running:
            return

        now = dt_util.utcnow()
        cooldown = timedelta(hours=max(0.0, self.cooldown_hours))

        alarm_defs: dict[str, tuple[bool, str]] = {
            "lamp_alarm": (
                self.lamp_alarm,
                "Allarme lampada UV esaurita o guasta",
            ),
            "maintenance_due": (
                self.maintenance_due,
                f"Manutenzione scaduta ({self.operating_hours:.0f}h / {self.days_since_reset}gg)",
            ),
        }

        changed = False
        for key, (is_active, reason) in alarm_defs.items():
            notif_id = f"sterilizzatore_{self.entry.entry_id}_{key}"
            if is_active:
                self._active_alarms.add(key)
                last_str = self._notified_alarms.get(key)
                should_notify = False
                if not last_str:
                    should_notify = True
                else:
                    try:
                        last_dt = datetime.fromisoformat(last_str)
                        if (now - last_dt) >= cooldown:
                            should_notify = True
                    except ValueError:
                        should_notify = True

                if should_notify:
                    await self._async_send_notification(
                        notif_id=notif_id,
                        message=f"⚠️ Sterilizzatore: {reason}",
                        dismiss=False,
                    )
                    self._notified_alarms[key] = now.isoformat()
                    changed = True
            else:
                if key in self._active_alarms or key in self._notified_alarms:
                    self._active_alarms.discard(key)
                    if key in self._notified_alarms:
                        self._notified_alarms.pop(key, None)
                        await self._async_send_notification(
                            notif_id=notif_id,
                            message=f"✅ Sterilizzatore: {reason} rientrato",
                            dismiss=True,
                        )
                        changed = True

        if changed:
            await self._async_save_store()

    async def _async_send_notification(
        self, notif_id: str, message: str, dismiss: bool = False
    ) -> None:
        """Invia notifica persistente e (se configurato) via telegram_bot.send_message."""
        if dismiss:
            await self.hass.services.async_call(
                "persistent_notification",
                "dismiss",
                {"notification_id": notif_id},
                blocking=False,
            )
        else:
            await self.hass.services.async_call(
                "persistent_notification",
                "create",
                {
                    "title": DEFAULT_NAME,
                    "message": message,
                    "notification_id": notif_id,
                },
                blocking=False,
            )

        if self.telegram_chat_id and self.hass.services.has_service("telegram_bot", "send_message"):
            chat_id: int | str = (
                int(self.telegram_chat_id)
                if self.telegram_chat_id.lstrip("-").isdigit()
                else self.telegram_chat_id
            )
            try:
                await self.hass.services.async_call(
                    "telegram_bot",
                    "send_message",
                    {
                        "chat_id": chat_id,
                        "message": message,
                    },
                    blocking=False,
                )
            except Exception as err:
                _LOGGER.warning("Errore invio notifica Telegram Sterilizzatore: %s", err)

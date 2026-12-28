<p align="center">
  <img src="custom_components/sterilizzatore/brand/logo.png" alt="UV Lamp Tracker Logo" width="220">
</p>

# UV Lamp Tracker - Home Assistant Integration

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://github.com/hacs/default)
[![GitHub Release](https://img.shields.io/github/v/release/evlas/UV-Lamp-Tracker?color=blue&style=flat-square)](https://github.com/evlas/UV-Lamp-Tracker/releases)
[![Hassfest](https://github.com/evlas/UV-Lamp-Tracker/actions/workflows/hassfest.yml/badge.svg)](https://github.com/evlas/UV-Lamp-Tracker/actions/workflows/hassfest.yml)
[![HACS Action](https://github.com/evlas/UV-Lamp-Tracker/actions/workflows/hacs.yml/badge.svg)](https://github.com/evlas/UV-Lamp-Tracker/actions/workflows/hacs.yml)
[![License: GPL-3.0](https://img.shields.io/badge/License-GPLv3-blue.svg)](https://www.gnu.org/licenses/gpl-3.0)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2024.1%2B-41BDF5.svg)](https://www.home-assistant.io/)

🌐 *English version | [Versione in italiano](README.it.md)*

Custom Home Assistant integration (`sterilizzatore`) to track UV sterilizer lamp operating hours, remaining service life, maintenance reset dates, fault/end-of-life alarms, and automatic notifications with anti-spam cooldown — 100% UI-configured, replacing manual `history_stats`, helpers, scripts, and template sensors.

---

## Features

- **100% UI Configuration (`ConfigFlow` & `OptionsFlow`)**:
  - Pick the underlying smart plug (`switch.*`).
  - Configure operating-hour threshold (default `8000 h`), calendar-day threshold (default `365 d`), initial last-reset date, and notification settings.
  - Automatically inherits the **Area** from the selected source switch/device.
- **Native Device & Entities (`Sterilizzatore`)**:
  - `switch.sterilizzatore`: Bidirectional proxy switch synced with the underlying plug.
  - `sensor.sterilizzatore_ore_funzionamento` (`h`): Persistent cumulative operating hours since last reset.
  - `sensor.sterilizzatore_ore_residue_manutenzione` (`h`): Remaining hours before maintenance (`max(0, threshold - operating_hours)`).
  - `sensor.sterilizzatore_giorni_dall_ultimo_reset` (`d`): Days elapsed since the saved reset date.
  - `binary_sensor.sterilizzatore_manutenzione_scaduta`: `ON` when remaining hours reach `0` or days exceed threshold.
  - `binary_sensor.allarme_lampada_sterilizzatore`: `ON` when remaining operating hours reach `0`.
  - `button.sterilizzatore_reset_manutenzione`: Resets operating hours to `0` and saves today's date.
  - `date.sterilizzatore_ultimo_reset_manutenzione`: Native `date` entity storing/editing the last reset date.
- **Built-in Alarm & Recovery Notifications**:
  - Sends persistent notifications and optional `telegram_bot.send_message` alerts (`⚠️ Sterilizzatore: <reason>`) with a configurable anti-spam cooldown (default `12 h`).
  - Automatically dismisses the persistent notification and sends a recovery notice when the alarm clears.

---

## Installation

### HACS (Recommended)

1. Open **HACS** in Home Assistant.
2. Go to **Integrations** -> Top-right menu -> **Custom repositories**.
3. Add `https://github.com/evlas/UV-Lamp-Tracker` as **Integration**.
4. Download **UV Lamp Tracker** and restart Home Assistant.

### Manual

1. Copy `custom_components/sterilizzatore` into `/config/custom_components/sterilizzatore`.
2. Restart Home Assistant.
3. Go to **Settings -> Devices & Services -> Add Integration -> UV Lamp Tracker**.

---

## License

Released under [GNU General Public License v3.0](LICENSE).

---

## 🙏 Credits

This project was created with the support of **Antigravity** (Google DeepMind).

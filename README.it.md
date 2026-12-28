<p align="center">
  <img src="custom_components/sterilizzatore/brand/logo.png" alt="UV Lamp Tracker Logo" width="220">
</p>

# UV Lamp Tracker - Integrazione Home Assistant

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://github.com/hacs/default)
[![GitHub Release](https://img.shields.io/github/v/release/evlas/UV-Lamp-Tracker?color=blue&style=flat-square)](https://github.com/evlas/UV-Lamp-Tracker/releases)
[![Hassfest](https://github.com/evlas/UV-Lamp-Tracker/actions/workflows/hassfest.yml/badge.svg)](https://github.com/evlas/UV-Lamp-Tracker/actions/workflows/hassfest.yml)
[![HACS Action](https://github.com/evlas/UV-Lamp-Tracker/actions/workflows/hacs.yml/badge.svg)](https://github.com/evlas/UV-Lamp-Tracker/actions/workflows/hacs.yml)
[![License: GPL-3.0](https://img.shields.io/badge/License-GPLv3-blue.svg)](https://www.gnu.org/licenses/gpl-3.0)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2024.1%2B-41BDF5.svg)](https://www.home-assistant.io/)

🌐 *[English version](README.md) | Versione in italiano*

Integrazione personalizzata per **Home Assistant** (`sterilizzatore`) per tracciare le ore di funzionamento della lampada UV, le ore residue di manutenzione, la data dell'ultimo reset, gli allarmi di esaurimento/guasto lampada e le notifiche automatiche con cooldown antispam — interamente configurabile da UI, senza YAML, helper o script manuali.

---

## Funzionalità Principali

- **Configurazione 100% da UI (`ConfigFlow` e `OptionsFlow`)**:
  - Seleziona la presa intelligente (`switch.*`) che alimenta lo sterilizzatore.
  - Imposta la soglia in ore (predefinita `8000 h`), la soglia in giorni (`365 gg`), la data iniziale di ultimo reset e le opzioni di notifica.
  - Eredita automaticamente l'**Area** dalla presa sorgente.
- **Dispositivo Nativo `Sterilizzatore` ed Entità**:
  - `switch.sterilizzatore`: Proxy bidirezionale on/off sincronizzato con la presa sottostante.
  - `sensor.sterilizzatore_ore_funzionamento` (`h`): Ore cumulate di accensione dall'ultimo reset, salvate su storage persistente.
  - `sensor.sterilizzatore_ore_residue_manutenzione` (`h`): Ore residue prima della manutenzione (`max(0, soglia - ore_funzionamento)`).
  - `sensor.sterilizzatore_giorni_dall_ultimo_reset` (`d`): Giorni trascorsi dalla data dell'ultimo reset.
  - `binary_sensor.sterilizzatore_manutenzione_scaduta`: `ON` se `ore_residue == 0` oppure `giorni >= soglia`.
  - `binary_sensor.allarme_lampada_sterilizzatore`: `ON` se `ore_residue == 0` (lampada esaurita).
  - `button.sterilizzatore_reset_manutenzione`: Azzera il contatore delle ore e salva la data odierna.
  - `date.sterilizzatore_ultimo_reset_manutenzione`: Entità nativa `date` per visualizzare/modificare la data di ultimo reset.
- **Notifiche Allarme e Ripristino Integrate**:
  - Invia notifiche persistenti in Home Assistant e via `telegram_bot.send_message` (`⚠️ Sterilizzatore: <motivo>`) con cooldown antispam configurabile (default `12 h`).
  - Chiude la notifica persistente e invia un messaggio di rientro quando l'allarme torna `OFF`.

---

## Installazione

### HACS (Consigliato)

1. Apri **HACS** in Home Assistant.
2. Vai su **Integrazioni** -> Menu in alto a destra -> **Repository personalizzati**.
3. Aggiungi `https://github.com/evlas/UV-Lamp-Tracker` con categoria **Integrazione**.
4. Scarica **UV Lamp Tracker** e riavvia Home Assistant.

### Manuale

1. Copia la cartella `custom_components/sterilizzatore` dentro `/config/custom_components/sterilizzatore`.
2. Riavvia Home Assistant.
3. Vai su **Impostazioni -> Dispositivi e servizi -> Aggiungi integrazione -> UV Lamp Tracker**.

---

## Licenza

Distribuito sotto licenza GNU General Public License v3.0 (GPLv3). Consulta il file [LICENSE](LICENSE) per ulteriori dettagli.

---

## 🙏 Crediti

Questo progetto è stato creato con il supporto di **Antigravity** (Google DeepMind).

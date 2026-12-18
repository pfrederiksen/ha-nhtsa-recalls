<p align="center">
  <img src="docs/assets/header.jpg" alt="NHTSA Vehicle Recalls for Home Assistant" width="100%">
</p>

# NHTSA Vehicle Recalls for Home Assistant

[![Tests](https://github.com/pfrederiksen/ha-nhtsa-recalls/actions/workflows/test.yml/badge.svg)](https://github.com/pfrederiksen/ha-nhtsa-recalls/actions/workflows/test.yml)
[![HACS](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://hacs.xyz)
[![Open your Home Assistant instance and open a repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=pfrederiksen&repository=ha-nhtsa-recalls&category=integration)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Watch US vehicle safety recalls from Home Assistant. Add a vehicle by make, model and model year and the integration checks the free [NHTSA](https://www.nhtsa.gov/recalls) recalls service for you, gives you a recall count you can chart, and announces every **new** recall campaign so an automation can notify you.

- **No account, no API key.** It uses NHTSA's public recalls-by-vehicle endpoint.
- **Brand neutral.** Works for any make NHTSA tracks: cars, trucks, EVs, motorcycles, RVs.
- **One device per vehicle.** Add as many vehicles as you like; each is its own config entry.
- **A recall count that charts.** A numeric sensor with long-term statistics, plus the campaign list as attributes.
- **A "new recall" event that never spams.** Campaigns that already exist when you install are remembered silently, and the list survives restarts.
- **Polite polling.** Every 12 hours by default, adjustable from 1 hour to 7 days.

> **Model-level, not VIN-level.** NHTSA's recalls-by-vehicle service lists the campaigns that apply to a make, model and model year. It does not know whether *your* vehicle has had the remedy applied. Use [nhtsa.gov/recalls](https://www.nhtsa.gov/recalls) with your VIN (or a dealer) to confirm the status of an individual vehicle. This integration never asks for, stores or sends a VIN.

## Install

Home Assistant 2026.11 and newer includes the **Marketplace** (**Settings → Marketplace**), which replaced HACS and reads the same catalog. On older versions, use HACS.

### Marketplace or HACS (recommended)

1. Use the **Open in Marketplace** badge above, or open **Settings → Marketplace** (or HACS), open the menu and choose **Custom repositories**.
2. Add `https://github.com/pfrederiksen/ha-nhtsa-recalls` with category **Integration**.
3. Install **NHTSA Vehicle Recalls** and restart Home Assistant.

### Manual

Copy `custom_components/nhtsa_recalls` into your Home Assistant `config/custom_components/` folder and restart. See the [installation guide](docs/installation.md).

## Set up a vehicle

1. **Settings → Devices & services → Add integration → NHTSA Vehicle Recalls.**
2. Enter the make, model and model year, for example **Ford**, **F-150**, **2022**.
3. Repeat for each vehicle.

Spelling matters: use the make and model the way NHTSA lists them (`F-150`, not `F150`). If a vehicle shows zero recalls and you expected some, see [Troubleshooting](docs/troubleshooting.md).

## What you get

For every vehicle, for example **2022 Ford F-150**:

| Entity | Example ID | What it is |
| --- | --- | --- |
| Recall campaigns | `sensor.2022_ford_f_150_recall_campaigns` | Number of campaigns NHTSA lists. Attributes carry the campaign numbers and a compact summary of each. |
| Latest recall reported | `sensor.2022_ford_f_150_latest_recall_reported` | Date NHTSA received the most recent campaign report. |
| New recall | `event.2022_ford_f_150_new_recall` | Triggers once for each newly published campaign. |

The same announcement is also fired on the event bus as `nhtsa_recalls_new_recall`. Details: [Entities and events](docs/entities.md).

## Get notified of a new recall

```yaml
automation:
  - alias: "Vehicle recall announced"
    triggers:
      - trigger: event
        event_type: nhtsa_recalls_new_recall
    actions:
      - action: notify.notify
        data:
          title: "New recall: {{ trigger.event.data.title }}"
          message: >-
            {{ trigger.event.data.component }}. {{ trigger.event.data.summary }}
```

More recipes, including a persistent notification, a dashboard card and long-term charts, are in [Automations and dashboards](docs/automations.md).

## Documentation

| Guide | Contents |
| --- | --- |
| [Installation](docs/installation.md) | Marketplace, HACS and manual install, upgrading, removing |
| [Configuration](docs/configuration.md) | Adding vehicles, the polling option, multiple vehicles |
| [Entities and events](docs/entities.md) | Every entity, attribute and event payload |
| [Automations and dashboards](docs/automations.md) | Notifications, cards, Grafana and long-term statistics |
| [How it works](docs/how-it-works.md) | The NHTSA API, seeding, persistence and design choices |
| [Troubleshooting](docs/troubleshooting.md) | Zero recalls, unavailable sensors, diagnostics |
| [Development](docs/development.md) | Running the tests and the lint checks |

## Data source and disclaimer

Recall data comes from the U.S. National Highway Traffic Safety Administration's public API. This is an independent project, not affiliated with or endorsed by NHTSA or any vehicle manufacturer. Information is provided as is; always confirm safety-critical recall status with the manufacturer or NHTSA.

## License

[MIT](LICENSE)

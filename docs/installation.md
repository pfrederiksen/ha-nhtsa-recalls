# Installation

## Requirements

- Home Assistant **2025.8** or newer (the options flow uses `OptionsFlowWithReload`).
- Internet access from Home Assistant to `api.nhtsa.gov` over HTTPS.

## Marketplace or HACS

Home Assistant 2026.11 and newer includes the Marketplace (**Settings → Marketplace**), which replaced HACS and uses the same catalog. On older versions, use HACS.

1. Open **Settings → Marketplace** (or **HACS → Integrations**), choose the menu (⋮) and **Custom repositories**.
2. Add `https://github.com/pfrederiksen/ha-nhtsa-recalls`, category **Integration**.
3. Search for **NHTSA Vehicle Recalls**, install it, and restart Home Assistant.
4. Add vehicles as described in [Configuration](configuration.md).

The Marketplace and HACS show new releases as updates. Restart Home Assistant after updating.

## Manual

1. Download the latest release and unpack it.
2. Copy the `custom_components/nhtsa_recalls` folder into your Home Assistant configuration directory so the result is `config/custom_components/nhtsa_recalls/manifest.json`.
3. Restart Home Assistant.

## Removing

Delete each vehicle under **Settings → Devices & services → NHTSA Vehicle Recalls → ⋮ → Delete**. Deleting a vehicle also removes its stored list of already-announced campaigns. Then uninstall it through the Marketplace or HACS, or delete the folder.

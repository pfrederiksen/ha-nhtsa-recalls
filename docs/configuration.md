# Configuration

Everything is configured in the UI. There is no YAML.

## Add a vehicle

**Settings → Devices & services → Add integration → NHTSA Vehicle Recalls**

| Field | Example | Notes |
| --- | --- | --- |
| Make | `Ford` | Case-insensitive. An all-lowercase entry is capitalised for the title. |
| Model | `F-150` | Use NHTSA's spelling. Hyphens and spaces matter. |
| Model year | `2022` | Four-digit year. |

The title becomes **2022 Ford F-150**, and that name is used for the device and its entity IDs.

On submit the integration queries NHTSA once. If the service cannot be reached the form shows *Could not reach the NHTSA recalls service*; nothing is created until the check succeeds.

NHTSA answers "no recall records" and "I do not know that vehicle" the same way, so a mistyped model is accepted and simply shows **0** recalls. See [How it works](how-it-works.md#why-a-typo-shows-zero-recalls).

## Several vehicles

Run the flow again for each vehicle. Every vehicle is its own config entry with its own device, sensors, event entity and stored history. Adding the same make, model and year twice is rejected as already configured (the comparison ignores case).

## Options

**Settings → Devices & services → NHTSA Vehicle Recalls → Configure** on a vehicle.

| Option | Default | Range | Notes |
| --- | --- | --- | --- |
| Check every (hours) | 12 | 1 to 168 | Applied by reloading the vehicle. Recalls are published a few at a time, so the default is plenty. |

## Changing a vehicle

The make, model and year of an entry are fixed. To track a different vehicle, delete the entry and add a new one.

## Refreshing on demand

Use the `homeassistant.update_entity` action on any of the vehicle's sensors to poll immediately.

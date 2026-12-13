# Troubleshooting

## The sensor shows 0 recalls but I expected some

NHTSA returns the same empty answer for "no recalls" and "unknown vehicle". Check the spelling of the make and model against [nhtsa.gov/recalls](https://www.nhtsa.gov/recalls) (for example `F-150`, `Model 3`, `Mustang Mach-E`) and the model year. Delete the entry and add it again with the right values.

## The integration says "retrying" or the sensors are unavailable

The last poll failed: NHTSA was unreachable, timed out or returned an error. Setup retries on its own, and an installed vehicle recovers at the next poll. To see the reason, open **Settings → System → Logs** and search for `nhtsa_recalls`, or download the integration's diagnostics.

## I never got a notification for an old recall

By design. When you add a vehicle, campaigns that are already published are remembered silently so you are not flooded. Only campaigns published afterwards are announced.

## I got a notification twice

Each campaign is announced once per vehicle entry. If you added the same vehicle twice with a different spelling (`F-150` and `F 150`), they are separate entries. Delete one, or trigger on a single entry's event entity.

## I want to test my automation

Fire the bus event yourself under **Developer tools → Events**: event type `nhtsa_recalls_new_recall` with data such as:

```yaml
title: 2022 Ford F-150
campaign_number: 00V000000
component: EXAMPLE COMPONENT
summary: Example summary.
remedy: Example remedy.
park_it: false
park_outside: false
```

## Reset the remembered campaigns

Delete the vehicle and add it again. That clears its stored list and the next poll re-seeds it.

## Diagnostics

**Settings → Devices & services → NHTSA Vehicle Recalls → ⋮ → Download diagnostics** contains the vehicle fields, polling interval, campaign numbers and the seen-list size. It contains nothing personal.

## Debug logging

```yaml
logger:
  logs:
    custom_components.nhtsa_recalls: debug
```

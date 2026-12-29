# How it works

## The NHTSA endpoint

The integration calls

```
GET https://api.nhtsa.gov/recalls/recallsByVehicle?make=<make>&model=<model>&modelYear=<year>
```

No API key is required. It uses Home Assistant's shared HTTP session, with a 30 second timeout. Behaviour observed against the live service:

| Situation | Response | What the integration does |
| --- | --- | --- |
| Vehicle with recalls | `200`, `{"Count": n, "Message": ..., "results": [...]}` | Parses the campaigns. |
| Vehicle with no recall records, or one NHTSA does not know | `400` with `{"Count": 0, "Message": "Results returned successfully", "results": []}` | Treated as zero recalls (not an error). |
| Make or model in a different case | Same results | Case does not matter. |
| Wrong model spelling (`F150` for `F-150`) | Same `400` empty body | Zero recalls. |
| Missing `modelYear` | `400` empty body | Not sent; the form always requires a year. |
| Extra query parameters | Ignored | Not sent. |
| Any other status, bad JSON, timeout | n/a | Raises an error; the sensors go unavailable and setup retries. |

Each result has the fields `NHTSACampaignNumber`, `ReportReceivedDate` (`DD/MM/YYYY`), `Component`, `Summary`, `Consequence` (spelled `Conequence` in some older payloads, which is also handled), `Remedy`, `Notes`, `Manufacturer`, `parkIt`, `parkOutSide` and `overTheAirUpdate`. Campaign numbers are unique per campaign; duplicates are collapsed.

## Why a typo shows zero recalls

Because NHTSA returns the same empty answer for "no recalls" and "no such vehicle", the integration cannot tell the two apart. If you expect recalls and see none, compare your spelling with the model name on [nhtsa.gov/recalls](https://www.nhtsa.gov/recalls).

## Seeding and the seen list

Each vehicle keeps a small file in `.storage/nhtsa_recalls.<entry id>` with the campaign numbers it has already reported.

1. **First poll for a vehicle** (a fresh install, or a lost file): every published campaign is stored and nothing is announced.
2. **Later polls:** campaigns not in the stored list are announced once and then added to it. The file is written before the event fires.
3. **Restart:** the list is loaded again, so nothing is repeated. A campaign published while Home Assistant was stopped is found by the refresh during setup and announced once setup has finished.
4. **Delete the vehicle:** the file is removed.

Campaigns are never removed from the list, so a campaign that NHTSA withdraws and re-adds does not raise a second alert.

## Entities and updates

A `DataUpdateCoordinator` polls on the configured interval. The sensors and the event entity are coordinator entities; the event entity triggers from the coordinator's list of "new this poll" campaigns.

The refresh during setup runs before the event entity exists, so the event entity also checks that list when it is added. The bus event `nhtsa_recalls_new_recall` is fired through `async_at_started`: right away while Home Assistant is running, or once startup has finished when the campaign was found during startup, so automations are already listening. If the entry is unloaded before Home Assistant starts, that pending bus event is dropped.

## Privacy

Only the make, model and year you typed are sent to NHTSA. No VIN, location, account or Home Assistant identifier is sent or stored. Diagnostics contain the same vehicle fields and the campaign numbers.

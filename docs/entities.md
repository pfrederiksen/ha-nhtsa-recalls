# Entities and events

Each vehicle is one device (type *service*, manufacturer *NHTSA*). Entity IDs below use the vehicle **2022 Ford F-150**; yours follow the title you chose.

## Recall campaigns (sensor)

`sensor.2022_ford_f_150_recall_campaigns`

- **State:** the number of recall campaigns NHTSA lists for the make, model and model year (an integer, `0` if none).
- **State class:** `measurement`, so Home Assistant keeps long-term statistics and you can graph it forever.
- **Unavailable** when the last poll failed; it recovers on the next successful poll.

Attributes:

| Attribute | Meaning |
| --- | --- |
| `make`, `model`, `model_year` | The vehicle this sensor tracks. |
| `campaign_numbers` | Every campaign number, newest first. |
| `latest_campaign`, `latest_component`, `latest_summary` | The newest campaign. |
| `park_outside_advisories` | Number of campaigns NHTSA flags with a park-outside warning. |
| `do_not_drive_advisories` | Number of campaigns NHTSA flags with a do-not-drive ("park it") warning. |
| `recalls` | A compact list: campaign number, report date, component, summary (cut to 240 characters), and the three advisory flags. |

`recalls` is excluded from the recorder database to keep it small. Use the event payload or the attribute live; use the numeric state for history.

## Latest recall reported (sensor)

`sensor.2022_ford_f_150_latest_recall_reported` is a *date* sensor: the report-received date of the newest campaign, or *unknown* when there are none.

## New recall (event)

`event.2022_ford_f_150_new_recall` has the single event type `new_recall` and triggers once for every campaign that was not known before. Its attributes are the event payload below.

## Event bus: `nhtsa_recalls_new_recall`

The same payload is fired on the event bus. Use it when you want a trigger that does not depend on an entity ID.

| Field | Example |
| --- | --- |
| `entry_id` | The config entry ID. |
| `title` | `2022 Ford F-150` |
| `make`, `model`, `model_year` | `Ford`, `F-150`, `2022` |
| `campaign_number` | `22V000000` |
| `report_received_date` | `2022-03-25` (ISO date, may be `null`) |
| `component` | NHTSA's component text |
| `summary`, `consequence`, `remedy`, `notes` | Full, untruncated text from NHTSA |
| `manufacturer` | Manufacturer name as NHTSA reports it |
| `park_it`, `park_outside`, `over_the_air_update` | Booleans |

## When is an announcement made?

- Never on the first poll after you add a vehicle: everything already published is remembered silently.
- Once per campaign afterwards, even across restarts (the list is stored in Home Assistant's `.storage` folder).
- Also for a campaign first found by the refresh during setup, such as one published while Home Assistant was stopped. The event entity triggers when it is added, and the bus event is fired once Home Assistant has started.
- Not again if a campaign disappears and reappears.
- If several campaigns appear in one poll, each gets its own event.

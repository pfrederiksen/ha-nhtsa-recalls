# Automations and dashboards

## Notify on a new recall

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
            Campaign {{ trigger.event.data.campaign_number }}
            ({{ trigger.event.data.component }}).
            {{ trigger.event.data.remedy }}
```

## Trigger from the event entity instead

The event entity is handy in the automation editor and for per-vehicle automations:

```yaml
triggers:
  - trigger: state
    entity_id: event.2022_ford_f_150_new_recall
actions:
  - action: persistent_notification.create
    data:
      title: "{{ trigger.to_state.attributes.title }}"
      message: "{{ trigger.to_state.attributes.summary }}"
```

## Warn about do-not-drive advisories

```yaml
triggers:
  - trigger: event
    event_type: nhtsa_recalls_new_recall
conditions:
  - "{{ trigger.event.data.park_it or trigger.event.data.park_outside }}"
actions:
  - action: notify.notify
    data:
      title: "Urgent recall: {{ trigger.event.data.title }}"
      message: "{{ trigger.event.data.consequence }}"
```

## Dashboard

A simple entities card:

```yaml
type: entities
title: Vehicle recalls
entities:
  - sensor.2022_ford_f_150_recall_campaigns
  - sensor.2022_ford_f_150_latest_recall_reported
```

List every campaign with a Markdown card:

```yaml
type: markdown
title: 2022 Ford F-150 recalls
content: >-
  {% for r in state_attr('sensor.2022_ford_f_150_recall_campaigns', 'recalls') %}
  - **{{ r.campaign_number }}** ({{ r.report_received_date }}): {{ r.component }}
  {% endfor %}
```

## Charts and long-term history

The count sensor has state class `measurement`, so:

- The **history graph** and **statistics graph** cards work out of the box.
- Home Assistant keeps hourly long-term statistics indefinitely.
- Anything that reads numeric Home Assistant states (InfluxDB, Prometheus, Grafana through either) can chart it. A step up in the line is a new recall.

Because the per-campaign list is in the `recalls` attribute, which is excluded from the recorder, history stays small.

## Group several vehicles

A template sensor that adds up all vehicles:

```yaml
template:
  - sensor:
      - name: "Household recall campaigns"
        state_class: measurement
        state: >-
          {{ states.sensor
             | selectattr('entity_id', 'search', '_recall_campaigns$')
             | map(attribute='state') | map('int', 0) | sum }}
```

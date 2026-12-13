"""Recall count and latest-recall-date sensors."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import NhtsaRecallsConfigEntry, NhtsaRecallsCoordinator, RecallsData
from .entity import NhtsaRecallsEntity

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class NhtsaSensorDescription(SensorEntityDescription):
    """Sensor description with a value function."""

    value_fn: Callable[[RecallsData], int | date | None]


SENSORS: tuple[NhtsaSensorDescription, ...] = (
    NhtsaSensorDescription(
        key="recall_count",
        translation_key="recall_count",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: len(data.recalls),
    ),
    NhtsaSensorDescription(
        key="latest_recall_date",
        translation_key="latest_recall_date",
        device_class=SensorDeviceClass.DATE,
        value_fn=lambda data: max(
            (r.report_received_date for r in data.recalls if r.report_received_date),
            default=None,
        ),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: NhtsaRecallsConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Create the sensors for one vehicle."""
    coordinator = entry.runtime_data
    async_add_entities(NhtsaSensor(coordinator, d) for d in SENSORS)


class NhtsaSensor(NhtsaRecallsEntity, SensorEntity):
    """A sensor backed by the recall list."""

    entity_description: NhtsaSensorDescription
    # The per-campaign list can be long; keep it out of the recorder.
    _unrecorded_attributes = frozenset({"recalls"})

    def __init__(
        self, coordinator: NhtsaRecallsCoordinator, description: NhtsaSensorDescription
    ) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> int | date | None:
        return self.entity_description.value_fn(self.coordinator.data)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        if self.entity_description.key != "recall_count":
            return None
        recalls = self.coordinator.data.recalls
        latest = recalls[0] if recalls else None
        return {
            "make": self.coordinator.make,
            "model": self.coordinator.model,
            "model_year": self.coordinator.model_year,
            "campaign_numbers": [r.campaign_number for r in recalls],
            "latest_campaign": latest.campaign_number if latest else None,
            "latest_component": latest.component if latest else None,
            "latest_summary": latest.as_attribute()["summary"] if latest else None,
            "park_outside_advisories": sum(1 for r in recalls if r.park_outside),
            "do_not_drive_advisories": sum(1 for r in recalls if r.park_it),
            "recalls": [r.as_attribute() for r in recalls],
        }

"""Event entity that announces newly published recall campaigns."""

from __future__ import annotations

from homeassistant.components.event import EventEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import EVENT_TYPE_NEW_RECALL
from .coordinator import NhtsaRecallsConfigEntry, NhtsaRecallsCoordinator
from .entity import NhtsaRecallsEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: NhtsaRecallsConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Create the event entity for one vehicle."""
    async_add_entities([NhtsaNewRecallEvent(entry.runtime_data)])


class NhtsaNewRecallEvent(NhtsaRecallsEntity, EventEntity):
    """Triggers `new_recall` once for every campaign NHTSA newly publishes."""

    _attr_translation_key = "new_recall"
    _attr_event_types = [EVENT_TYPE_NEW_RECALL]

    def __init__(self, coordinator: NhtsaRecallsCoordinator) -> None:
        super().__init__(coordinator, "new_recall")

    @callback
    def _handle_coordinator_update(self) -> None:
        data = self.coordinator.data
        if data is not None:
            for recall in data.new_recalls:
                self._trigger_event(
                    EVENT_TYPE_NEW_RECALL, self.coordinator.event_payload(recall)
                )
        super()._handle_coordinator_update()

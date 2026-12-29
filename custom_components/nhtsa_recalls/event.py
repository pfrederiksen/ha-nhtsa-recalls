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
        # Campaigns already sent to this entity, so the setup refresh and a
        # later coordinator update never announce the same campaign twice.
        self._announced: set[str] = set()

    async def async_added_to_hass(self) -> None:
        """Announce campaigns found by the refresh that ran during setup.

        Setup refreshes the coordinator before the platforms are loaded, so a
        campaign first seen then (for example one published while Home
        Assistant was stopped) never reaches `_handle_coordinator_update`.
        """
        await super().async_added_to_hass()
        self._announce_new_recalls()

    @callback
    def _announce_new_recalls(self) -> None:
        data = self.coordinator.data
        if data is None:
            return
        for recall in data.new_recalls:
            if recall.campaign_number in self._announced:
                continue
            self._announced.add(recall.campaign_number)
            self._trigger_event(
                EVENT_TYPE_NEW_RECALL, self.coordinator.event_payload(recall)
            )

    @callback
    def _handle_coordinator_update(self) -> None:
        self._announce_new_recalls()
        super()._handle_coordinator_update()

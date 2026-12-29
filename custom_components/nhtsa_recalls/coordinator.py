"""Data update coordinator with a persisted list of already-seen campaigns."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import NhtsaError, NhtsaRecallsClient, Recall
from .const import (
    CONF_MAKE,
    CONF_MODEL,
    CONF_MODEL_YEAR,
    CONF_SCAN_INTERVAL_HOURS,
    DEFAULT_SCAN_INTERVAL_HOURS,
    DOMAIN,
    EVENT_NEW_RECALL,
    STORAGE_VERSION,
    STORE_KEY_SEEN,
    scan_interval,
)

_LOGGER = logging.getLogger(__name__)

type NhtsaRecallsConfigEntry = ConfigEntry[NhtsaRecallsCoordinator]


@dataclass(slots=True)
class RecallsData:
    """Result of one refresh."""

    recalls: list[Recall] = field(default_factory=list)
    # Campaigns first seen during this refresh. Empty on the very first
    # refresh, which only seeds the seen list.
    new_recalls: list[Recall] = field(default_factory=list)


class NhtsaRecallsCoordinator(DataUpdateCoordinator[RecallsData]):
    """Poll NHTSA for one vehicle and detect newly published campaigns."""

    config_entry: NhtsaRecallsConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: NhtsaRecallsConfigEntry,
        client: NhtsaRecallsClient,
    ) -> None:
        hours = entry.options.get(CONF_SCAN_INTERVAL_HOURS, DEFAULT_SCAN_INTERVAL_HOURS)
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} {entry.entry_id}",
            update_interval=scan_interval(hours),
        )
        self._client = client
        self._store: Store[dict[str, list[str]]] = Store(
            hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}"
        )
        # None until the store has been read; then None again if the vehicle
        # has never been polled, which makes the first refresh a silent seed.
        self._seen: set[str] | None = None

    @property
    def make(self) -> str:
        return self.config_entry.data[CONF_MAKE]

    @property
    def model(self) -> str:
        return self.config_entry.data[CONF_MODEL]

    @property
    def model_year(self) -> int:
        return int(self.config_entry.data[CONF_MODEL_YEAR])

    @property
    def seen_campaigns(self) -> frozenset[str]:
        return frozenset(self._seen or ())

    async def _async_setup(self) -> None:
        stored = await self._store.async_load()
        if stored and isinstance(stored.get(STORE_KEY_SEEN), list):
            self._seen = {str(n) for n in stored[STORE_KEY_SEEN]}

    async def _async_update_data(self) -> RecallsData:
        try:
            recalls = await self._client.async_get_recalls(
                self.make, self.model, self.model_year
            )
        except NhtsaError as err:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="update_failed",
                translation_placeholders={"error": str(err)},
            ) from err

        current = {r.campaign_number for r in recalls}
        if self._seen is None:
            # Fresh install (or lost store): remember everything that is
            # already published so it does not announce as new.
            self._seen = set(current)
            new_recalls: list[Recall] = []
            await self._async_save()
        else:
            new_recalls = [r for r in recalls if r.campaign_number not in self._seen]
            if new_recalls:
                self._seen |= {r.campaign_number for r in new_recalls}
                await self._async_save()

        for recall in new_recalls:
            self._async_fire_bus_event_when_started(recall)
        return RecallsData(recalls=recalls, new_recalls=new_recalls)

    def _async_fire_bus_event_when_started(self, recall: Recall) -> None:
        """Fire the bus event once automations are listening.

        The first refresh runs while the config entry is being set up, which
        during Home Assistant startup is before automations are loaded. Waiting
        for the started state keeps that announcement from being lost. When
        Home Assistant is already running the event fires right away.
        """
        event_data = self._event_payload(recall)

        @callback
        def _fire(_hass: HomeAssistant) -> None:
            self.hass.bus.async_fire(EVENT_NEW_RECALL, event_data)

        self.config_entry.async_on_unload(async_at_started(self.hass, _fire))

    def _event_payload(self, recall: Recall) -> dict[str, object]:
        return {
            "entry_id": self.config_entry.entry_id,
            "title": self.config_entry.title,
            "make": self.make,
            "model": self.model,
            "model_year": self.model_year,
            **recall.as_event_data(),
        }

    def event_payload(self, recall: Recall) -> dict[str, object]:
        """Public alias used by the event entity."""
        return self._event_payload(recall)

    async def _async_save(self) -> None:
        await self._store.async_save({STORE_KEY_SEEN: sorted(self._seen or ())})

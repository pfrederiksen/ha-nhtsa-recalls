"""NHTSA Vehicle Recalls: track US safety recalls for a vehicle."""

from __future__ import annotations

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.storage import Store

from .api import NhtsaRecallsClient
from .const import DOMAIN, STORAGE_VERSION
from .coordinator import NhtsaRecallsConfigEntry, NhtsaRecallsCoordinator

PLATFORMS: list[Platform] = [Platform.SENSOR, Platform.EVENT]


async def async_setup_entry(hass: HomeAssistant, entry: NhtsaRecallsConfigEntry) -> bool:
    """Set up one vehicle."""
    client = NhtsaRecallsClient(async_get_clientsession(hass))
    coordinator = NhtsaRecallsCoordinator(hass, entry, client)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: NhtsaRecallsConfigEntry) -> bool:
    """Unload one vehicle."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: NhtsaRecallsConfigEntry) -> None:
    """Forget the stored seen-campaign list when a vehicle is deleted."""
    await Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}").async_remove()

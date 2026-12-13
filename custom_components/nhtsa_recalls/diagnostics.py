"""Diagnostics: the vehicle, the polling setup and the campaign list."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant

from .const import CONF_SCAN_INTERVAL_HOURS, DEFAULT_SCAN_INTERVAL_HOURS
from .coordinator import NhtsaRecallsConfigEntry


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: NhtsaRecallsConfigEntry
) -> dict[str, Any]:
    """Return diagnostics. Nothing here is personal: no VIN is ever stored."""
    coordinator = entry.runtime_data
    data = coordinator.data
    return {
        "entry": {"title": entry.title, "data": dict(entry.data), "options": dict(entry.options)},
        "poll_interval_hours": entry.options.get(
            CONF_SCAN_INTERVAL_HOURS, DEFAULT_SCAN_INTERVAL_HOURS
        ),
        "last_update_success": coordinator.last_update_success,
        "recall_count": len(data.recalls) if data else None,
        "campaign_numbers": [r.campaign_number for r in data.recalls] if data else [],
        "seen_campaign_count": len(coordinator.seen_campaigns),
        "new_in_last_refresh": [r.campaign_number for r in data.new_recalls] if data else [],
    }

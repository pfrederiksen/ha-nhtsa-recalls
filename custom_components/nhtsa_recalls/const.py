"""Constants for the NHTSA Vehicle Recalls integration."""

from __future__ import annotations

from datetime import timedelta
from typing import Final

DOMAIN: Final = "nhtsa_recalls"

API_URL: Final = "https://api.nhtsa.gov/recalls/recallsByVehicle"
REQUEST_TIMEOUT: Final = 30

CONF_MAKE: Final = "make"
CONF_MODEL: Final = "model"
CONF_MODEL_YEAR: Final = "model_year"
CONF_SCAN_INTERVAL_HOURS: Final = "scan_interval_hours"

DEFAULT_SCAN_INTERVAL_HOURS: Final = 12
MIN_SCAN_INTERVAL_HOURS: Final = 1
MAX_SCAN_INTERVAL_HOURS: Final = 168

MIN_MODEL_YEAR: Final = 1950

# Fired on the Home Assistant event bus once per newly published campaign.
EVENT_NEW_RECALL: Final = "nhtsa_recalls_new_recall"
# Event type exposed by the event entity.
EVENT_TYPE_NEW_RECALL: Final = "new_recall"

STORAGE_VERSION: Final = 1
STORE_KEY_SEEN: Final = "seen_campaigns"

# Keep the per-recall summary in the sensor attributes short: Home Assistant
# will not record attributes larger than 16 KiB.
ATTRIBUTE_SUMMARY_LENGTH: Final = 240


def scan_interval(hours: int | float) -> timedelta:
    """Return the polling interval for a number of hours."""
    return timedelta(hours=hours)

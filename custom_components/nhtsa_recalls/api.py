"""Minimal client for the NHTSA recalls-by-vehicle endpoint.

The endpoint is public and needs no API key. Behaviour verified against the
live service:

* A vehicle with recalls answers 200 with a JSON object holding `Count`,
  `Message` and `results`.
* A vehicle with no recall records (or a make/model/year NHTSA does not know)
  answers HTTP 400 with `{"Count": 0, "Message": ..., "results": []}`. That is
  treated as "no recalls", not as an error.
* Field names are PascalCase; older payloads spell `Consequence` as
  `Conequence`. Dates are `DD/MM/YYYY`.
"""

from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any

import aiohttp

from .const import API_URL, ATTRIBUTE_SUMMARY_LENGTH, REQUEST_TIMEOUT


class NhtsaError(Exception):
    """Base class for errors talking to the NHTSA API."""


class NhtsaConnectionError(NhtsaError):
    """The NHTSA API could not be reached or timed out."""


class NhtsaResponseError(NhtsaError):
    """The NHTSA API answered with something unexpected."""


@dataclass(frozen=True, slots=True)
class Recall:
    """One recall campaign that applies to a make, model and model year."""

    campaign_number: str
    report_received_date: date | None
    component: str
    summary: str
    consequence: str
    remedy: str
    notes: str
    manufacturer: str
    park_it: bool
    park_outside: bool
    over_the_air_update: bool

    def as_event_data(self) -> dict[str, Any]:
        """Return the full, JSON-serialisable description of the recall."""
        return {
            "campaign_number": self.campaign_number,
            "report_received_date": (
                self.report_received_date.isoformat()
                if self.report_received_date
                else None
            ),
            "component": self.component,
            "summary": self.summary,
            "consequence": self.consequence,
            "remedy": self.remedy,
            "notes": self.notes,
            "manufacturer": self.manufacturer,
            "park_it": self.park_it,
            "park_outside": self.park_outside,
            "over_the_air_update": self.over_the_air_update,
        }

    def as_attribute(self) -> dict[str, Any]:
        """Return a compact form suitable for a state attribute."""
        summary = self.summary
        if len(summary) > ATTRIBUTE_SUMMARY_LENGTH:
            summary = summary[: ATTRIBUTE_SUMMARY_LENGTH - 1].rstrip() + "…"
        return {
            "campaign_number": self.campaign_number,
            "report_received_date": (
                self.report_received_date.isoformat()
                if self.report_received_date
                else None
            ),
            "component": self.component,
            "summary": summary,
            "park_it": self.park_it,
            "park_outside": self.park_outside,
            "over_the_air_update": self.over_the_air_update,
        }


def _parse_date(value: Any) -> date | None:
    """Parse NHTSA's `DD/MM/YYYY` report date."""
    if not isinstance(value, str):
        return None
    try:
        return datetime.strptime(value.strip(), "%d/%m/%Y").date()
    except ValueError:
        return None


def _text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def _flag(value: Any) -> bool:
    return value is True or (isinstance(value, str) and value.lower() == "true")


def parse_recalls(payload: Any) -> list[Recall]:
    """Turn a decoded API payload into recalls, newest first.

    Entries without a campaign number are skipped and repeated campaign numbers
    are collapsed, so the result has one item per campaign.
    """
    if not isinstance(payload, dict):
        raise NhtsaResponseError("Unexpected response shape")
    results = payload.get("results", payload.get("Results"))
    if results is None:
        results = []
    if not isinstance(results, list):
        raise NhtsaResponseError("Unexpected results shape")

    recalls: dict[str, Recall] = {}
    for item in results:
        if not isinstance(item, dict):
            continue
        number = _text(item.get("NHTSACampaignNumber") or item.get("CampaignNumber"))
        if not number or number in recalls:
            continue
        recalls[number] = Recall(
            campaign_number=number,
            report_received_date=_parse_date(item.get("ReportReceivedDate")),
            component=_text(item.get("Component")),
            summary=_text(item.get("Summary")),
            # Older payloads carry a misspelt key.
            consequence=_text(item.get("Consequence") or item.get("Conequence")),
            remedy=_text(item.get("Remedy")),
            notes=_text(item.get("Notes")),
            manufacturer=_text(item.get("Manufacturer")),
            park_it=_flag(item.get("parkIt")),
            park_outside=_flag(item.get("parkOutSide")),
            over_the_air_update=_flag(item.get("overTheAirUpdate")),
        )
    return sorted(
        recalls.values(),
        key=lambda r: (r.report_received_date or date.min, r.campaign_number),
        reverse=True,
    )


class NhtsaRecallsClient:
    """Fetch recalls for a vehicle through a shared aiohttp session."""

    def __init__(self, session: aiohttp.ClientSession) -> None:
        self._session = session

    async def async_get_recalls(
        self, make: str, model: str, model_year: int
    ) -> list[Recall]:
        """Return every recall campaign for a make, model and model year."""
        params = {"make": make, "model": model, "modelYear": str(model_year)}
        try:
            async with asyncio.timeout(REQUEST_TIMEOUT):
                async with self._session.get(API_URL, params=params) as response:
                    status = response.status
                    body = await response.text()
        except (TimeoutError, aiohttp.ClientError) as err:
            raise NhtsaConnectionError(
                f"Could not reach the NHTSA API: {err}"
            ) from err

        try:
            payload = json.loads(body)
        except ValueError as err:
            raise NhtsaResponseError(
                f"NHTSA API returned invalid JSON (HTTP {status})"
            ) from err

        if status == 400 and _is_empty_result(payload):
            return []
        if status != 200:
            raise NhtsaResponseError(f"NHTSA API returned HTTP {status}")
        return parse_recalls(payload)


def _is_empty_result(payload: Any) -> bool:
    """Return True for the `400` body NHTSA uses for "no recall records"."""
    return (
        isinstance(payload, dict)
        and not payload.get("results")
        and not payload.get("Results")
        and payload.get("Count", 0) == 0
    )

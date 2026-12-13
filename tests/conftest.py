"""Shared fixtures. All vehicles and campaigns here are synthetic."""

from __future__ import annotations

import copy
from typing import Any

import pytest

from custom_components.nhtsa_recalls.const import (
    CONF_MAKE,
    CONF_MODEL,
    CONF_MODEL_YEAR,
    DOMAIN,
)

from .ha_compat import MockConfigEntry

API = "https://api.nhtsa.gov/recalls/recallsByVehicle"


def make_item(number: str, date_: str = "01/03/2024", **over: Any) -> dict[str, Any]:
    """Build one synthetic API result item."""
    item: dict[str, Any] = {
        "Manufacturer": "Example Motors",
        "NHTSACampaignNumber": number,
        "parkIt": False,
        "parkOutSide": False,
        "overTheAirUpdate": False,
        "ReportReceivedDate": date_,
        "Component": "ELECTRICAL SYSTEM:EXAMPLE COMPONENT",
        "Summary": "Example Motors is recalling certain vehicles. A synthetic test fault.",
        "Consequence": "A synthetic consequence that increases the risk of a crash.",
        "Remedy": "Dealers will repair the synthetic fault free of charge.",
        "Notes": "Synthetic notes.",
        "ModelYear": "2024",
        "Make": "RIVIAN",
        "Model": "R1S",
    }
    item.update(over)
    return item


def payload(*items: dict[str, Any]) -> dict[str, Any]:
    return {"Count": len(items), "Message": "Results returned successfully", "results": list(items)}


EMPTY_BODY = {"Count": 0, "Message": "Results returned successfully", "results": []}

ITEMS = [
    make_item("99V001000", "10/01/2024", Component="SERVICE BRAKES", parkOutSide=True),
    make_item("99V002000", "15/06/2024", Component="STEERING", parkIt=True),
    make_item("99V003000", "20/09/2024", overTheAirUpdate=True),
]


@pytest.fixture
def items() -> list[dict[str, Any]]:
    return copy.deepcopy(ITEMS)


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    yield


@pytest.fixture
def entry() -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN,
        title="2024 Rivian R1S",
        unique_id="rivian-r1s-2024",
        data={CONF_MAKE: "Rivian", CONF_MODEL: "R1S", CONF_MODEL_YEAR: 2024},
    )

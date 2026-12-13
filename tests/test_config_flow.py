"""Config flow and options flow."""

from __future__ import annotations

from unittest.mock import patch

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.nhtsa_recalls.api import NhtsaConnectionError
from custom_components.nhtsa_recalls.const import (
    CONF_MAKE,
    CONF_MODEL,
    CONF_MODEL_YEAR,
    CONF_SCAN_INTERVAL_HOURS,
    DOMAIN,
)

from .conftest import API, make_item, payload


async def _start(hass: HomeAssistant, user_input: dict):
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    return await hass.config_entries.flow.async_configure(result["flow_id"], user_input)


async def test_user_flow_creates_entry(hass, aioclient_mock):
    aioclient_mock.get(API, json=payload(make_item("99V020000")))
    result = await _start(hass, {CONF_MAKE: "Rivian", CONF_MODEL: "R1S", CONF_MODEL_YEAR: 2024})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "2024 Rivian R1S"
    assert result["data"] == {CONF_MAKE: "Rivian", CONF_MODEL: "R1S", CONF_MODEL_YEAR: 2024}
    await hass.async_block_till_done()


async def test_user_flow_tidies_lowercase_and_float_year(hass, aioclient_mock):
    aioclient_mock.get(API, status=400, json={"Count": 0, "results": []})
    result = await _start(
        hass, {CONF_MAKE: "  ford ", CONF_MODEL: "f-150", CONF_MODEL_YEAR: 2022.0}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "2022 Ford F-150"
    assert result["data"][CONF_MODEL_YEAR] == 2022
    assert isinstance(result["data"][CONF_MODEL_YEAR], int)
    await hass.async_block_till_done()


async def test_user_flow_keeps_mixed_case_make(hass, aioclient_mock):
    aioclient_mock.get(API, json=payload())
    result = await _start(hass, {CONF_MAKE: "BMW", CONF_MODEL: "iX", CONF_MODEL_YEAR: 2024})
    assert result["title"] == "2024 BMW iX"
    await hass.async_block_till_done()


async def test_user_flow_blank_vehicle(hass):
    result = await _start(hass, {CONF_MAKE: "   ", CONF_MODEL: "R1S", CONF_MODEL_YEAR: 2024})
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "invalid_vehicle"}


async def test_user_flow_cannot_connect_then_recovers(hass, aioclient_mock):
    user_input = {CONF_MAKE: "Rivian", CONF_MODEL: "R1S", CONF_MODEL_YEAR: 2024}
    with patch(
        "custom_components.nhtsa_recalls.config_flow.NhtsaRecallsClient.async_get_recalls",
        side_effect=NhtsaConnectionError("down"),
    ):
        result = await _start(hass, user_input)
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}

    aioclient_mock.get(API, json=payload())
    result = await hass.config_entries.flow.async_configure(result["flow_id"], user_input)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()


async def test_duplicate_vehicle_aborts(hass, aioclient_mock, entry):
    aioclient_mock.get(API, json=payload())
    entry.add_to_hass(hass)
    result = await _start(
        hass, {CONF_MAKE: "rivian", CONF_MODEL: "r1s", CONF_MODEL_YEAR: 2024}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_two_vehicles_can_coexist(hass, aioclient_mock, entry):
    aioclient_mock.get(API, json=payload())
    entry.add_to_hass(hass)
    result = await _start(hass, {CONF_MAKE: "Ford", CONF_MODEL: "F-150", CONF_MODEL_YEAR: 2022})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert len(hass.config_entries.async_entries(DOMAIN)) == 2


async def test_options_flow_sets_poll_interval(hass, aioclient_mock, entry, items):
    aioclient_mock.get(API, json=payload(*items))
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "init"
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_SCAN_INTERVAL_HOURS: 6.0}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {CONF_SCAN_INTERVAL_HOURS: 6}
    await hass.async_block_till_done()
    # The entry reloads, so the new coordinator uses the new interval.
    assert entry.runtime_data.update_interval.total_seconds() == 6 * 3600


async def test_options_flow_defaults_to_twelve_hours(hass, aioclient_mock, entry, items):
    aioclient_mock.get(API, json=payload(*items))
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    result = await hass.config_entries.options.async_init(entry.entry_id)
    key = next(k for k in result["data_schema"].schema if k == CONF_SCAN_INTERVAL_HOURS)
    assert key.default() == 12

"""Tests for the NHTSA client and payload parsing."""

from __future__ import annotations

from datetime import date

import aiohttp
import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from custom_components.nhtsa_recalls.api import (
    NhtsaConnectionError,
    NhtsaRecallsClient,
    NhtsaResponseError,
    parse_recalls,
)

from .conftest import API, EMPTY_BODY, make_item, payload


def test_parse_sorts_newest_first_and_maps_fields(items):
    recalls = parse_recalls(payload(*items))
    assert [r.campaign_number for r in recalls] == ["99V003000", "99V002000", "99V001000"]
    first = recalls[-1]
    assert first.report_received_date == date(2024, 1, 10)
    assert first.park_outside is True and first.park_it is False
    assert first.manufacturer == "Example Motors"
    assert recalls[0].over_the_air_update is True


def test_parse_reads_misspelt_consequence_key():
    item = make_item("99V010000")
    del item["Consequence"]
    item["Conequence"] = "Old spelling"
    assert parse_recalls(payload(item))[0].consequence == "Old spelling"


def test_parse_dedupes_and_skips_bad_items():
    items = [make_item("99V011000"), make_item("99V011000"), {"Summary": "no number"}, "junk"]
    recalls = parse_recalls({"results": items})
    assert [r.campaign_number for r in recalls] == ["99V011000"]


def test_parse_accepts_capitalised_results_and_missing_results():
    assert len(parse_recalls({"Results": [make_item("99V012000")]})) == 1
    assert parse_recalls({"Count": 0}) == []
    assert parse_recalls({"results": None}) == []


@pytest.mark.parametrize("bad", ["x", [], 3, {"results": "nope"}])
def test_parse_rejects_unexpected_shapes(bad):
    with pytest.raises(NhtsaResponseError):
        parse_recalls(bad)


def test_unparseable_date_becomes_none_and_sorts_last():
    recalls = parse_recalls(
        payload(make_item("99V013000", "not-a-date"), make_item("99V014000", "01/01/2020"))
    )
    assert recalls[0].campaign_number == "99V014000"
    assert recalls[1].report_received_date is None
    assert recalls[1].as_event_data()["report_received_date"] is None
    assert recalls[1].as_attribute()["report_received_date"] is None


def test_missing_date_is_none():
    item = make_item("99V017000")
    item["ReportReceivedDate"] = None
    assert parse_recalls(payload(item))[0].report_received_date is None


def test_attribute_summary_is_truncated():
    recall = parse_recalls(payload(make_item("99V015000", Summary="word " * 200)))[0]
    summary = recall.as_attribute()["summary"]
    assert len(summary) <= 240 and summary.endswith("…")
    assert len(recall.as_event_data()["summary"]) > 240


def test_string_flags_are_understood():
    recall = parse_recalls(payload(make_item("99V016000", parkIt="true", parkOutSide="False")))[0]
    assert recall.park_it is True and recall.park_outside is False


async def test_client_sends_expected_query(hass: HomeAssistant, aioclient_mock, items):
    aioclient_mock.get(API, json=payload(*items))
    client = NhtsaRecallsClient(async_get_clientsession(hass))
    recalls = await client.async_get_recalls("Rivian", "R1S", 2024)
    assert len(recalls) == 3
    _, url, *_ = aioclient_mock.mock_calls[0]
    assert dict(url.query) == {"make": "Rivian", "model": "R1S", "modelYear": "2024"}


async def test_client_treats_400_with_empty_body_as_no_recalls(hass, aioclient_mock):
    aioclient_mock.get(API, status=400, json=EMPTY_BODY)
    client = NhtsaRecallsClient(async_get_clientsession(hass))
    assert await client.async_get_recalls("Nobody", "Nothing", 2022) == []


async def test_client_400_with_results_is_an_error(hass, aioclient_mock, items):
    aioclient_mock.get(API, status=400, json=payload(*items))
    client = NhtsaRecallsClient(async_get_clientsession(hass))
    with pytest.raises(NhtsaResponseError):
        await client.async_get_recalls("Rivian", "R1S", 2024)


async def test_client_400_with_non_object_body_is_an_error(hass, aioclient_mock):
    aioclient_mock.get(API, status=400, json=["unexpected"])
    client = NhtsaRecallsClient(async_get_clientsession(hass))
    with pytest.raises(NhtsaResponseError):
        await client.async_get_recalls("Rivian", "R1S", 2024)


@pytest.mark.parametrize("status", [404, 429, 500, 503])
async def test_client_http_errors(hass, aioclient_mock, status):
    aioclient_mock.get(API, status=status, json={"message": "no"})
    client = NhtsaRecallsClient(async_get_clientsession(hass))
    with pytest.raises(NhtsaResponseError, match=str(status)):
        await client.async_get_recalls("Rivian", "R1S", 2024)


async def test_client_invalid_json(hass, aioclient_mock):
    aioclient_mock.get(API, text="<html>gateway</html>")
    client = NhtsaRecallsClient(async_get_clientsession(hass))
    with pytest.raises(NhtsaResponseError, match="invalid JSON"):
        await client.async_get_recalls("Rivian", "R1S", 2024)


@pytest.mark.parametrize("exc", [aiohttp.ClientError("boom"), TimeoutError()])
async def test_client_network_errors(hass, aioclient_mock, exc):
    aioclient_mock.get(API, exc=exc)
    client = NhtsaRecallsClient(async_get_clientsession(hass))
    with pytest.raises(NhtsaConnectionError):
        await client.async_get_recalls("Rivian", "R1S", 2024)

"""Sensors, the event entity and diagnostics."""

from __future__ import annotations

from datetime import timedelta

from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant.common import async_fire_time_changed

from custom_components.nhtsa_recalls.const import CONF_MAKE, CONF_MODEL, CONF_MODEL_YEAR, DOMAIN
from custom_components.nhtsa_recalls.diagnostics import async_get_config_entry_diagnostics

from .conftest import API, EMPTY_BODY, make_item, payload
from .ha_compat import MockConfigEntry

COUNT = "sensor.2024_rivian_r1s_recall_campaigns"
LATEST = "sensor.2024_rivian_r1s_latest_recall_reported"
EVENT = "event.2024_rivian_r1s_new_recall"


async def _setup(hass, entry) -> None:
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def test_count_sensor_state_and_attributes(hass, aioclient_mock, entry, items):
    aioclient_mock.get(API, json=payload(*items))
    await _setup(hass, entry)
    state = hass.states.get(COUNT)
    assert state.state == "3"
    assert state.attributes["state_class"] == "measurement"
    assert state.attributes["campaign_numbers"] == ["99V003000", "99V002000", "99V001000"]
    assert state.attributes["latest_campaign"] == "99V003000"
    assert state.attributes["park_outside_advisories"] == 1
    assert state.attributes["do_not_drive_advisories"] == 1
    assert state.attributes["make"] == "Rivian"
    assert state.attributes["model_year"] == 2024
    assert len(state.attributes["recalls"]) == 3
    assert state.attributes["recalls"][0]["over_the_air_update"] is True


async def test_latest_date_sensor(hass, aioclient_mock, entry, items):
    aioclient_mock.get(API, json=payload(*items))
    await _setup(hass, entry)
    state = hass.states.get(LATEST)
    assert state.state == "2024-09-20"
    assert state.attributes["device_class"] == "date"
    assert "recalls" not in state.attributes


async def test_vehicle_with_no_recalls(hass, aioclient_mock, entry):
    aioclient_mock.get(API, status=400, json=EMPTY_BODY)
    await _setup(hass, entry)
    state = hass.states.get(COUNT)
    assert state.state == "0"
    assert state.attributes["latest_campaign"] is None
    assert state.attributes["recalls"] == []
    assert hass.states.get(LATEST).state == "unknown"


async def test_recalls_attribute_is_not_recorded(hass, aioclient_mock, entry, items):
    aioclient_mock.get(API, json=payload(*items))
    await _setup(hass, entry)
    ent = hass.data["entity_components"]["sensor"].get_entity(COUNT)
    assert "recalls" in ent._unrecorded_attributes


async def test_device_and_registry(hass, aioclient_mock, entry, items):
    aioclient_mock.get(API, json=payload(*items))
    await _setup(hass, entry)
    (device,) = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    assert (DOMAIN, entry.entry_id) in device.identifiers
    assert device.name == "2024 Rivian R1S"
    assert device.manufacturer == "NHTSA"
    entries = er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    assert {e.domain for e in entries} == {"sensor", "event"}
    assert len(entries) == 3


async def test_event_entity_triggers_for_new_recall_only(hass, aioclient_mock, entry, items):
    aioclient_mock.get(API, json=payload(*items))
    await _setup(hass, entry)
    assert hass.states.get(EVENT).state == "unknown"

    aioclient_mock.clear_requests()
    aioclient_mock.get(API, json=payload(*items, make_item("99V007000", "02/02/2025")))
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(hours=12, minutes=1))
    await hass.async_block_till_done()
    state = hass.states.get(EVENT)
    assert state.state != "unknown"
    assert state.attributes["event_type"] == "new_recall"
    assert state.attributes["campaign_number"] == "99V007000"
    assert state.attributes["model_year"] == 2024


async def test_multiple_vehicles_have_separate_devices(hass, aioclient_mock, entry, items):
    aioclient_mock.get(API, json=payload(*items))
    other = MockConfigEntry(
        domain=DOMAIN,
        title="2022 Ford F-150",
        unique_id="ford-f-150-2022",
        data={CONF_MAKE: "Ford", CONF_MODEL: "F-150", CONF_MODEL_YEAR: 2022},
    )
    await _setup(hass, entry)
    await _setup(hass, other)
    assert hass.states.get("sensor.2022_ford_f_150_recall_campaigns") is not None
    assert hass.states.get(COUNT) is not None
    assert len(dr.async_get(hass).devices) == 2


async def test_unload_marks_entities_unavailable(hass, aioclient_mock, entry, items):
    aioclient_mock.get(API, json=payload(*items))
    await _setup(hass, entry)
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(COUNT).state == "unavailable"


async def test_diagnostics(hass, aioclient_mock, entry, items):
    aioclient_mock.get(API, json=payload(*items))
    await _setup(hass, entry)
    diag = await async_get_config_entry_diagnostics(hass, entry)
    assert diag["recall_count"] == 3
    assert diag["seen_campaign_count"] == 3
    assert diag["poll_interval_hours"] == 12
    assert diag["new_in_last_refresh"] == []
    assert diag["entry"]["data"] == {"make": "Rivian", "model": "R1S", "model_year": 2024}
    assert diag["last_update_success"] is True


async def test_event_entity_announces_recall_found_during_setup(
    hass, aioclient_mock, entry, items
):
    """A campaign first seen by the setup refresh reaches the event entity."""
    aioclient_mock.get(API, json=payload(*items))
    await _setup(hass, entry)
    assert hass.states.get(EVENT).state == "unknown"
    assert await hass.config_entries.async_unload(entry.entry_id)

    aioclient_mock.clear_requests()
    aioclient_mock.get(API, json=payload(*items, make_item("99V008000", "02/02/2025")))
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    state = hass.states.get(EVENT)
    assert state.state != "unknown"
    assert state.attributes["event_type"] == "new_recall"
    assert state.attributes["campaign_number"] == "99V008000"

    # The next poll with nothing new does not announce it again.
    before = state.state
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(hours=12, minutes=1))
    await hass.async_block_till_done()
    assert hass.states.get(EVENT).state == before


async def test_event_entity_stays_quiet_on_fresh_install(hass, aioclient_mock, entry, items):
    aioclient_mock.get(API, json=payload(*items))
    await _setup(hass, entry)
    assert hass.states.get(EVENT).state == "unknown"


async def test_event_entity_does_not_repeat_setup_recall_on_update(
    hass, aioclient_mock, entry, items
):
    """Re-processing the same coordinator data never announces a campaign twice."""
    aioclient_mock.get(API, json=payload(*items))
    await _setup(hass, entry)
    assert await hass.config_entries.async_unload(entry.entry_id)

    aioclient_mock.clear_requests()
    aioclient_mock.get(API, json=payload(*items, make_item("99V008000", "02/02/2025")))
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    entity = hass.data["entity_components"]["event"].get_entity(EVENT)
    before = hass.states.get(EVENT).state
    assert entity.coordinator.data.new_recalls

    entity._handle_coordinator_update()
    await hass.async_block_till_done()
    assert hass.states.get(EVENT).state == before

    entity.coordinator.data = None
    entity._announce_new_recalls()

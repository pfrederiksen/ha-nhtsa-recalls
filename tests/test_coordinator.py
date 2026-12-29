"""Coordinator: seeding, new-campaign detection and persistence."""

from __future__ import annotations

from datetime import timedelta

from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import EVENT_HOMEASSISTANT_STARTED
from homeassistant.core import CoreState, HomeAssistant
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util
from pytest_homeassistant.common import async_fire_time_changed

from custom_components.nhtsa_recalls.const import (
    CONF_SCAN_INTERVAL_HOURS,
    EVENT_NEW_RECALL,
    STORE_KEY_SEEN,
)

from .conftest import API, EMPTY_BODY, make_item, payload


async def _setup(hass: HomeAssistant, entry) -> None:
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def _poll(hass: HomeAssistant, hours: int = 12) -> None:
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(hours=hours, minutes=1))
    await hass.async_block_till_done()


async def test_first_refresh_seeds_without_events(hass, aioclient_mock, entry, items):
    aioclient_mock.get(API, json=payload(*items))
    fired = []
    hass.bus.async_listen(EVENT_NEW_RECALL, fired.append)
    await _setup(hass, entry)
    coordinator = entry.runtime_data
    assert entry.state is ConfigEntryState.LOADED
    assert len(coordinator.data.recalls) == 3
    assert coordinator.data.new_recalls == []
    assert fired == []
    stored = await Store(hass, 1, f"nhtsa_recalls.{entry.entry_id}").async_load()
    assert stored[STORE_KEY_SEEN] == ["99V001000", "99V002000", "99V003000"]


async def test_new_campaign_fires_one_bus_event(hass, aioclient_mock, entry, items):
    aioclient_mock.get(API, json=payload(*items))
    fired = []
    hass.bus.async_listen(EVENT_NEW_RECALL, fired.append)
    await _setup(hass, entry)

    aioclient_mock.clear_requests()
    aioclient_mock.get(API, json=payload(*items, make_item("99V004000", "01/12/2024")))
    await _poll(hass)
    assert [e.data["campaign_number"] for e in fired] == ["99V004000"]
    data = fired[0].data
    assert data["entry_id"] == entry.entry_id
    assert data["make"] == "Rivian" and data["model"] == "R1S" and data["model_year"] == 2024
    assert data["report_received_date"] == "2024-12-01"
    assert data["remedy"].startswith("Dealers")

    # A further poll with the same data must not repeat the announcement.
    await _poll(hass, hours=25)
    assert len(fired) == 1


async def test_seen_list_survives_restart(hass, aioclient_mock, entry, items):
    aioclient_mock.get(API, json=payload(*items))
    fired = []
    hass.bus.async_listen(EVENT_NEW_RECALL, fired.append)
    await _setup(hass, entry)
    await _poll(hass)
    assert fired == []

    assert await hass.config_entries.async_unload(entry.entry_id)
    aioclient_mock.clear_requests()
    aioclient_mock.get(API, json=payload(*items, make_item("99V005000")))
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    # The fresh coordinator loaded the persisted list, so only the new
    # campaign is announced and the three old ones are not repeated.
    assert [e.data["campaign_number"] for e in fired] == ["99V005000"]


async def test_withdrawn_campaign_is_not_announced_again(hass, aioclient_mock, entry, items):
    aioclient_mock.get(API, json=payload(*items))
    fired = []
    hass.bus.async_listen(EVENT_NEW_RECALL, fired.append)
    await _setup(hass, entry)

    aioclient_mock.clear_requests()
    aioclient_mock.get(API, json=payload(*items[:2]))
    await _poll(hass)
    aioclient_mock.clear_requests()
    aioclient_mock.get(API, json=payload(*items))
    await _poll(hass, hours=25)
    assert fired == []


async def test_empty_vehicle_seeds_then_announces_first_recall(hass, aioclient_mock, entry):
    aioclient_mock.get(API, status=400, json=EMPTY_BODY)
    fired = []
    hass.bus.async_listen(EVENT_NEW_RECALL, fired.append)
    await _setup(hass, entry)
    assert entry.runtime_data.data.recalls == []

    aioclient_mock.clear_requests()
    aioclient_mock.get(API, json=payload(make_item("99V006000")))
    await _poll(hass)
    assert [e.data["campaign_number"] for e in fired] == ["99V006000"]


async def test_api_failure_on_setup_retries(hass, aioclient_mock, entry):
    aioclient_mock.get(API, status=500, json={})
    entry.add_to_hass(hass)
    assert not await hass.config_entries.async_setup(entry.entry_id)
    assert entry.state is ConfigEntryState.SETUP_RETRY


async def test_api_failure_after_setup_marks_unavailable_then_recovers(
    hass, aioclient_mock, entry, items
):
    aioclient_mock.get(API, json=payload(*items))
    await _setup(hass, entry)
    state = hass.states.get("sensor.2024_rivian_r1s_recall_campaigns")
    assert state.state == "3"

    aioclient_mock.clear_requests()
    aioclient_mock.get(API, status=503, json={})
    await _poll(hass)
    assert hass.states.get("sensor.2024_rivian_r1s_recall_campaigns").state == "unavailable"

    aioclient_mock.clear_requests()
    aioclient_mock.get(API, json=payload(*items))
    await _poll(hass, hours=25)
    assert hass.states.get("sensor.2024_rivian_r1s_recall_campaigns").state == "3"


async def test_poll_interval_follows_option(hass, aioclient_mock, entry, items):
    aioclient_mock.get(API, json=payload(*items))
    entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(entry, options={CONF_SCAN_INTERVAL_HOURS: 3})
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.runtime_data.update_interval == timedelta(hours=3)


async def test_removing_entry_deletes_store(hass, aioclient_mock, entry, items):
    aioclient_mock.get(API, json=payload(*items))
    await _setup(hass, entry)
    store = Store(hass, 1, f"nhtsa_recalls.{entry.entry_id}")
    assert await store.async_load() is not None
    await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert await Store(hass, 1, f"nhtsa_recalls.{entry.entry_id}").async_load() is None


async def test_bus_event_from_setup_waits_until_started(hass, aioclient_mock, entry, items):
    """A campaign found by the setup refresh during startup is fired after start."""
    aioclient_mock.get(API, json=payload(*items))
    await _setup(hass, entry)
    assert await hass.config_entries.async_unload(entry.entry_id)

    # Home Assistant is starting again: automations are not listening yet.
    hass.set_state(CoreState.starting)
    fired = []
    hass.bus.async_listen(EVENT_NEW_RECALL, fired.append)
    aioclient_mock.clear_requests()
    aioclient_mock.get(API, json=payload(*items, make_item("99V008000")))
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert fired == []

    hass.set_state(CoreState.running)
    hass.bus.async_fire(EVENT_HOMEASSISTANT_STARTED)
    await hass.async_block_till_done()
    assert [e.data["campaign_number"] for e in fired] == ["99V008000"]


async def test_pending_bus_event_is_dropped_when_entry_unloads(
    hass, aioclient_mock, entry, items
):
    aioclient_mock.get(API, json=payload(*items))
    await _setup(hass, entry)
    assert await hass.config_entries.async_unload(entry.entry_id)

    hass.set_state(CoreState.starting)
    fired = []
    hass.bus.async_listen(EVENT_NEW_RECALL, fired.append)
    aioclient_mock.clear_requests()
    aioclient_mock.get(API, json=payload(*items, make_item("99V009000")))
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert await hass.config_entries.async_unload(entry.entry_id)

    hass.set_state(CoreState.running)
    hass.bus.async_fire(EVENT_HOMEASSISTANT_STARTED)
    await hass.async_block_till_done()
    assert fired == []

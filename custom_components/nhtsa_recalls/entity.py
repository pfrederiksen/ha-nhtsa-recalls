"""Shared entity base class."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import NhtsaRecallsCoordinator


class NhtsaRecallsEntity(CoordinatorEntity[NhtsaRecallsCoordinator]):
    """Base entity: one device per vehicle."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: NhtsaRecallsCoordinator, key: str) -> None:
        super().__init__(coordinator)
        entry = coordinator.config_entry
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="NHTSA",
            model=f"{coordinator.make} {coordinator.model} ({coordinator.model_year})",
            entry_type=DeviceEntryType.SERVICE,
            configuration_url="https://www.nhtsa.gov/recalls",
        )

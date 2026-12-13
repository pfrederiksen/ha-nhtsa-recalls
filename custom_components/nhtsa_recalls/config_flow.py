"""Config and options flow: one config entry per vehicle."""

from __future__ import annotations

import re
from datetime import date
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult, OptionsFlowWithReload
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    TextSelector,
)

from .api import NhtsaError, NhtsaRecallsClient
from .const import (
    CONF_MAKE,
    CONF_MODEL,
    CONF_MODEL_YEAR,
    CONF_SCAN_INTERVAL_HOURS,
    DEFAULT_SCAN_INTERVAL_HOURS,
    DOMAIN,
    MAX_SCAN_INTERVAL_HOURS,
    MIN_MODEL_YEAR,
    MIN_SCAN_INTERVAL_HOURS,
)
from .coordinator import NhtsaRecallsConfigEntry


def _tidy(value: str) -> str:
    """Collapse whitespace and capitalise an all-lowercase name."""
    value = " ".join(value.split())
    return value.title() if value.islower() else value


def _slug(*parts: object) -> str:
    return re.sub(r"[^a-z0-9]+", "-", "-".join(str(p) for p in parts).lower()).strip("-")


class NhtsaRecallsConfigFlow(ConfigFlow, domain=DOMAIN):
    """Add a vehicle by make, model and model year."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        defaults = user_input or {}
        if user_input is not None:
            make = _tidy(user_input[CONF_MAKE])
            model = _tidy(user_input[CONF_MODEL])
            year = int(user_input[CONF_MODEL_YEAR])
            if not make or not model:
                errors["base"] = "invalid_vehicle"
            else:
                await self.async_set_unique_id(_slug(make, model, year))
                self._abort_if_unique_id_configured()
                client = NhtsaRecallsClient(async_get_clientsession(self.hass))
                try:
                    await client.async_get_recalls(make, model, year)
                except NhtsaError:
                    errors["base"] = "cannot_connect"
                else:
                    return self.async_create_entry(
                        title=f"{year} {make} {model}",
                        data={
                            CONF_MAKE: make,
                            CONF_MODEL: model,
                            CONF_MODEL_YEAR: year,
                        },
                    )

        max_year = date.today().year + 2
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_MAKE, default=defaults.get(CONF_MAKE, vol.UNDEFINED)
                ): TextSelector(),
                vol.Required(
                    CONF_MODEL, default=defaults.get(CONF_MODEL, vol.UNDEFINED)
                ): TextSelector(),
                vol.Required(
                    CONF_MODEL_YEAR, default=defaults.get(CONF_MODEL_YEAR, vol.UNDEFINED)
                ): NumberSelector(
                    NumberSelectorConfig(
                        min=MIN_MODEL_YEAR,
                        max=max_year,
                        step=1,
                        mode=NumberSelectorMode.BOX,
                    )
                ),
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: NhtsaRecallsConfigEntry) -> NhtsaRecallsOptionsFlow:
        return NhtsaRecallsOptionsFlow()


class NhtsaRecallsOptionsFlow(OptionsFlowWithReload):
    """Change how often NHTSA is polled."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(
                data={CONF_SCAN_INTERVAL_HOURS: int(user_input[CONF_SCAN_INTERVAL_HOURS])}
            )
        current = self.config_entry.options.get(
            CONF_SCAN_INTERVAL_HOURS, DEFAULT_SCAN_INTERVAL_HOURS
        )
        schema = vol.Schema(
            {
                vol.Required(CONF_SCAN_INTERVAL_HOURS, default=current): NumberSelector(
                    NumberSelectorConfig(
                        min=MIN_SCAN_INTERVAL_HOURS,
                        max=MAX_SCAN_INTERVAL_HOURS,
                        step=1,
                        mode=NumberSelectorMode.BOX,
                        unit_of_measurement="h",
                    )
                )
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)

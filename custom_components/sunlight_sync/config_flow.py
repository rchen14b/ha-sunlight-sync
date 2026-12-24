"""Config flow for the Sunlight Sync integration."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import (
    CONF_DAY_KELVIN,
    CONF_EVENING_KELVIN,
    CONF_INTERVAL_MINUTES,
    CONF_LIGHTS,
    CONF_NIGHT_KELVIN,
    CONF_NIGHT_START,
    DEFAULT_DAY_KELVIN,
    DEFAULT_EVENING_KELVIN,
    DEFAULT_INTERVAL_MINUTES,
    DEFAULT_NIGHT_KELVIN,
    DEFAULT_NIGHT_START,
    DOMAIN,
)


def _schema(defaults: dict[str, Any]) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(
                CONF_LIGHTS, default=defaults.get(CONF_LIGHTS, [])
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="light", multiple=True)
            ),
            vol.Required(
                CONF_DAY_KELVIN,
                default=defaults.get(CONF_DAY_KELVIN, DEFAULT_DAY_KELVIN),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=1000, max=20000, step=50, mode=selector.NumberSelectorMode.BOX
                )
            ),
            vol.Required(
                CONF_EVENING_KELVIN,
                default=defaults.get(CONF_EVENING_KELVIN, DEFAULT_EVENING_KELVIN),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=1000, max=20000, step=50, mode=selector.NumberSelectorMode.BOX
                )
            ),
            vol.Required(
                CONF_NIGHT_KELVIN,
                default=defaults.get(CONF_NIGHT_KELVIN, DEFAULT_NIGHT_KELVIN),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=1000, max=20000, step=50, mode=selector.NumberSelectorMode.BOX
                )
            ),
            vol.Required(
                CONF_NIGHT_START,
                default=defaults.get(CONF_NIGHT_START, DEFAULT_NIGHT_START),
            ): selector.TimeSelector(selector.TimeSelectorConfig()),
            vol.Required(
                CONF_INTERVAL_MINUTES,
                default=defaults.get(
                    CONF_INTERVAL_MINUTES, DEFAULT_INTERVAL_MINUTES
                ),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=1, max=240, step=1, mode=selector.NumberSelectorMode.BOX
                )
            ),
        }
    )


def _normalize(user_input: dict[str, Any]) -> dict[str, Any]:
    """Store values in plain, JSON-serializable types."""
    data = dict(user_input)
    data[CONF_LIGHTS] = list(data.get(CONF_LIGHTS) or [])
    for key in (CONF_DAY_KELVIN, CONF_EVENING_KELVIN, CONF_NIGHT_KELVIN):
        data[key] = int(data[key])
    data[CONF_INTERVAL_MINUTES] = int(data[CONF_INTERVAL_MINUTES])
    night_start = data[CONF_NIGHT_START]
    # The time selector returns a datetime.time; store its ISO string.
    data[CONF_NIGHT_START] = (
        night_start.isoformat()
        if hasattr(night_start, "isoformat")
        else str(night_start)
    )
    return data


class SunlightSyncConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Sunlight Sync."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ):
        errors: dict[str, str] = {}
        if user_input is not None:
            data = _normalize(user_input)
            if not data[CONF_LIGHTS]:
                errors[CONF_LIGHTS] = "no_lights"
            else:
                return self.async_create_entry(title="Sunlight Sync", data=data)
        return self.async_show_form(
            step_id="user", data_schema=_schema({}), errors=errors
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return SunlightSyncOptionsFlow()


class SunlightSyncOptionsFlow(OptionsFlow):
    """Handle options for Sunlight Sync."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ):
        errors: dict[str, str] = {}
        if user_input is not None:
            data = _normalize(user_input)
            if not data[CONF_LIGHTS]:
                errors[CONF_LIGHTS] = "no_lights"
            else:
                return self.async_create_entry(data=data)
        current = {**self.config_entry.data, **self.config_entry.options}
        return self.async_show_form(
            step_id="init", data_schema=_schema(current), errors=errors
        )

"""Sunlight Sync: keep the color temperature of lights that are on in sync
with the time of day.

Three bands are derived from the sun:

* Day - while the sun is above the horizon.
* Evening - from sunset until the configured night start time.
* Night - from the night start time until sunrise.

Only lights that are currently on are touched, and only their color
temperature. Lights are never switched on or off by this integration.
"""

from __future__ import annotations

import logging
from datetime import time as dt_time, timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_HOMEASSISTANT_STARTED
from homeassistant.core import CoreState, Event, HomeAssistant, ServiceCall, callback
from homeassistant.helpers.event import (
    async_call_later,
    async_track_state_change_event,
    async_track_time_interval,
)
from homeassistant.util import dt as dt_util

from .const import (
    CONF_DAY_KELVIN,
    CONF_EVENING_KELVIN,
    CONF_INTERVAL_MINUTES,
    CONF_LIGHTS,
    CONF_NIGHT_KELVIN,
    CONF_NIGHT_START,
    DOMAIN,
    KELVIN_TOLERANCE,
    SERVICE_APPLY_NOW,
    TURN_ON_DELAY_SECONDS,
)

_LOGGER = logging.getLogger(__name__)


def _parse_time(value: Any) -> dt_time:
    """Parse a time value coming from the config or options flow."""
    if isinstance(value, dt_time):
        return value
    parsed = dt_util.parse_time(str(value))
    if parsed is None:
        return dt_time(21, 0)
    return parsed


class SunlightSyncManager:
    """Applies the current time-of-day color temperature to configured lights."""

    def __init__(self, hass: HomeAssistant, config: dict[str, Any]) -> None:
        self.hass = hass
        self._config = config
        self._unsubscribers: list[Any] = []

    @property
    def lights(self) -> list[str]:
        return list(self._config.get(CONF_LIGHTS, []))

    def target_kelvin(self) -> int:
        """Return the color temperature for the current band."""
        sun = self.hass.states.get("sun.sun")
        if sun is not None and sun.state == "above_horizon":
            return int(self._config[CONF_DAY_KELVIN])

        night_start = _parse_time(self._config[CONF_NIGHT_START])
        now = dt_util.now()

        if now.time() >= night_start:
            return int(self._config[CONF_NIGHT_KELVIN])

        # Before the night start time: this is the evening band, except for
        # the pre-dawn hours, which still belong to the night band because
        # the sun has not risen yet.
        if sun is not None:
            next_rising_raw = sun.attributes.get("next_rising")
            if next_rising_raw is not None:
                next_rising = dt_util.parse_datetime(str(next_rising_raw))
                if (
                    next_rising is not None
                    and now < next_rising
                    and next_rising.date() == now.date()
                ):
                    return int(self._config[CONF_NIGHT_KELVIN])

        return int(self._config[CONF_EVENING_KELVIN])

    async def async_apply(self, entity_id: str | None = None) -> None:
        """Run one sync pass, either for one light or for all configured lights."""
        target = self.target_kelvin()
        entity_ids = [entity_id] if entity_id is not None else self.lights
        for light_id in entity_ids:
            await self._async_apply_to_light(light_id, target)

    async def _async_apply_to_light(self, entity_id: str, target: int) -> None:
        state = self.hass.states.get(entity_id)
        if state is None or state.state != "on":
            return

        attributes = state.attributes

        # Skip group lights: setting a group would also switch on members
        # that are currently off. Members are handled individually when
        # they are configured themselves.
        if isinstance(attributes.get("entity_id"), list):
            _LOGGER.debug("Skipping %s: it is a group light", entity_id)
            return

        modes = attributes.get("supported_color_modes") or []
        if "color_temp" not in modes and "color_temp_kelvin" not in modes:
            _LOGGER.debug("Skipping %s: no color temperature support", entity_id)
            return

        kelvin = target
        min_kelvin = attributes.get("min_color_temp_kelvin")
        max_kelvin = attributes.get("max_color_temp_kelvin")
        if min_kelvin is not None:
            kelvin = max(kelvin, int(min_kelvin))
        if max_kelvin is not None:
            kelvin = min(kelvin, int(max_kelvin))

        current = attributes.get("color_temp_kelvin")
        if current is not None and abs(int(current) - kelvin) <= KELVIN_TOLERANCE:
            return

        _LOGGER.debug(
            "Setting %s to %s K (was %s K, band target %s K)",
            entity_id,
            kelvin,
            current,
            target,
        )
        await self.hass.services.async_call(
            "light",
            "turn_on",
            {"entity_id": entity_id, "color_temp_kelvin": kelvin},
            blocking=False,
        )

    async def async_start(self) -> None:
        """Register the triggers that run sync passes."""
        interval = timedelta(
            minutes=max(1, int(self._config[CONF_INTERVAL_MINUTES]))
        )
        self._unsubscribers.append(
            async_track_time_interval(self.hass, self._interval_tick, interval)
        )

        lights = self.lights
        if lights:
            self._unsubscribers.append(
                async_track_state_change_event(
                    self.hass, lights, self._light_state_changed
                )
            )

        if self.hass.state == CoreState.running:
            self._schedule_initial_apply()
        else:
            self._unsubscribers.append(
                self.hass.bus.async_listen_once(
                    EVENT_HOMEASSISTANT_STARTED, self._started
                )
            )

    async def _started(self, _event: Event) -> None:
        self._schedule_initial_apply()

    def _schedule_initial_apply(self) -> None:
        self._unsubscribers.append(
            async_call_later(
                self.hass, TURN_ON_DELAY_SECONDS, self._delayed_full_apply
            )
        )

    async def _delayed_full_apply(self, _now: Any) -> None:
        await self.async_apply()

    async def _interval_tick(self, _now: Any) -> None:
        await self.async_apply()

    @callback
    def _light_state_changed(self, event: Event) -> None:
        new_state = event.data.get("new_state")
        old_state = event.data.get("old_state")
        if new_state is None or new_state.state != "on":
            return
        if old_state is not None and old_state.state == "on":
            return
        entity_id = event.data.get("entity_id")

        async def _apply_turned_on(_now: Any, _entity_id: str = entity_id) -> None:
            await self.async_apply(_entity_id)

        async_call_later(self.hass, TURN_ON_DELAY_SECONDS, _apply_turned_on)

    async def async_stop(self) -> None:
        """Unregister all triggers."""
        for unsub in self._unsubscribers:
            unsub()
        self._unsubscribers.clear()


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Sunlight Sync from a config entry."""
    config = {**entry.data, **entry.options}
    manager = SunlightSyncManager(hass, config)
    await manager.async_start()

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = manager
    entry.async_on_unload(manager.async_stop)
    entry.async_on_unload(entry.add_update_listener(_async_reload_entry))

    _async_register_services(hass)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    managers = hass.data.get(DOMAIN, {})
    managers.pop(entry.entry_id, None)
    if not managers:
        hass.services.async_remove(DOMAIN, SERVICE_APPLY_NOW)
    return True


async def _async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


@callback
def _async_register_services(hass: HomeAssistant) -> None:
    if hass.services.has_service(DOMAIN, SERVICE_APPLY_NOW):
        return

    async def _apply_now(call: ServiceCall) -> None:
        managers = hass.data.get(DOMAIN, {})
        for manager in managers.values():
            await manager.async_apply()

    hass.services.async_register(DOMAIN, SERVICE_APPLY_NOW, _apply_now)

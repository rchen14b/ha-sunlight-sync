"""Number entity for the Sunlight Sync interval."""

from __future__ import annotations

from typing import Any

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, INTERVAL_MAX_MINUTES, INTERVAL_MIN_MINUTES
from .entity import SunlightSyncEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the sync interval number."""
    manager = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([SunlightSyncIntervalNumber(manager, entry)])


class SunlightSyncIntervalNumber(SunlightSyncEntity, NumberEntity):
    """Sync interval in minutes.

    Changing it persists the value to the entry options and reschedules
    the periodic timer immediately.
    """

    _attr_translation_key = "sync_interval"
    _attr_native_min_value = INTERVAL_MIN_MINUTES
    _attr_native_max_value = INTERVAL_MAX_MINUTES
    _attr_native_step = 1
    _attr_native_unit_of_measurement = "min"
    _attr_mode = NumberMode.BOX

    def __init__(self, manager: Any, entry: ConfigEntry) -> None:
        super().__init__(manager, entry)
        self._attr_unique_id = f"{entry.entry_id}_interval"

    @property
    def native_value(self) -> int:
        return self._manager.interval_minutes

    async def async_set_native_value(self, value: float) -> None:
        await self._manager.async_set_interval(int(value))

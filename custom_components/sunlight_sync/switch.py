"""Master switch for Sunlight Sync automatic syncing."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .entity import SunlightSyncEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the master enable switch."""
    manager = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([SunlightSyncEnabledSwitch(manager, entry)])


class SunlightSyncEnabledSwitch(SunlightSyncEntity, SwitchEntity):
    """Turn automatic syncing (interval and turn-on triggers) on or off.

    The Sync now button and the sunlight_sync.apply_now service still run
    a pass while this is off.
    """

    _attr_translation_key = "enabled"

    def __init__(self, manager: Any, entry: ConfigEntry) -> None:
        super().__init__(manager, entry)
        self._attr_unique_id = f"{entry.entry_id}_enabled"

    @property
    def is_on(self) -> bool:
        return self._manager.enabled

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._manager.async_set_enabled(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._manager.async_set_enabled(False)

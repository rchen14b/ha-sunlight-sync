"""Button to run a Sunlight Sync pass immediately."""

from __future__ import annotations

from typing import Any

from homeassistant.components.button import ButtonEntity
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
    """Set up the Sync now button."""
    manager = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([SunlightSyncSyncNowButton(manager, entry)])


class SunlightSyncSyncNowButton(SunlightSyncEntity, ButtonEntity):
    """Run one full sync pass across all groups right away.

    Works even when automatic syncing is switched off.
    """

    _attr_translation_key = "sync_now"

    def __init__(self, manager: Any, entry: ConfigEntry) -> None:
        super().__init__(manager, entry)
        self._attr_unique_id = f"{entry.entry_id}_sync_now"

    async def async_press(self) -> None:
        await self._manager.async_apply()

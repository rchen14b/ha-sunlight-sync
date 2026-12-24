"""Base entity for the Sunlight Sync device page."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceEntryType
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity import DeviceInfo, Entity

from . import SunlightSyncManager
from .const import DOMAIN


class SunlightSyncEntity(Entity):
    """An entity that reflects the state of one entry's sync manager."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, manager: SunlightSyncManager, entry: ConfigEntry) -> None:
        self._manager = manager
        self._entry = entry

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(
            identifiers={(DOMAIN, self._entry.entry_id)},
            name="Sunlight Sync",
            model="Sunlight Sync",
            entry_type=DeviceEntryType.SERVICE,
        )

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(
            async_dispatcher_connect(
                self.hass, self._manager.signal, self._handle_manager_update
            )
        )

    @callback
    def _handle_manager_update(self) -> None:
        self.async_write_ha_state()

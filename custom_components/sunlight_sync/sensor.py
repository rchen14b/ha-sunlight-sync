"""Sensors for the Sunlight Sync device page.

The status sensor shows the current band of the first template. Each
group also gets its own sensor whose state is the group's current target
color temperature. Group sensors are created when the entry is set up,
so after adding or removing groups in the Configure menu they appear or
disappear when the entry reloads (saving the options reloads it).
"""

from __future__ import annotations

import re
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import CONF_GROUP_NAME, DOMAIN
from .entity import SunlightSyncEntity


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_")
    return slug or "group"


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the status sensor and one sensor per group."""
    manager = hass.data[DOMAIN][entry.entry_id]
    entities: list[SensorEntity] = [SunlightSyncStatusSensor(manager, entry)]
    for group in manager.groups:
        entities.append(SunlightSyncGroupSensor(manager, entry, group))
    async_add_entities(entities)


class SunlightSyncStatusSensor(SunlightSyncEntity, SensorEntity):
    """Current band of the first template, with sync metadata."""

    _attr_translation_key = "status"

    def __init__(self, manager: Any, entry: ConfigEntry) -> None:
        super().__init__(manager, entry)
        self._attr_unique_id = f"{entry.entry_id}_status"

    @property
    def native_value(self) -> str | None:
        band = self._manager.status()["band"]
        return band.capitalize() if band is not None else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        status = self._manager.status()
        last_sync = self._manager.last_sync
        return {
            "target_kelvin": status["target_kelvin"],
            "last_sync": last_sync.isoformat() if last_sync is not None else None,
            "groups_count": self._manager.groups_count,
            "templates_count": self._manager.templates_count,
        }


class SunlightSyncGroupSensor(SunlightSyncEntity, SensorEntity):
    """Current target color temperature of one group."""

    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = "K"

    def __init__(self, manager: Any, entry: ConfigEntry, group: dict) -> None:
        super().__init__(manager, entry)
        self._group = group
        group_name = group[CONF_GROUP_NAME]
        self._attr_name = group_name
        self._attr_unique_id = f"{entry.entry_id}_group_{group_name}"
        self._attr_suggested_object_id = (
            f"{DOMAIN}_{_slugify(group_name)}"
        )

    @property
    def native_value(self) -> int | None:
        status = self._manager.group_status(self._group)
        return status["target_kelvin"] if status is not None else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        status = self._manager.group_status(self._group)
        if status is None:
            return {}
        return {
            "template": status["template"],
            "band": status["band"],
            "lights_count": status["lights_count"],
            "lights": status["lights"],
        }

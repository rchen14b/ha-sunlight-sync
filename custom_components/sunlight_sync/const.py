"""Constants for the Sunlight Sync integration."""

from __future__ import annotations

DOMAIN = "sunlight_sync"

# Top-level config keys.
CONF_TEMPLATES = "templates"
CONF_GROUPS = "groups"
CONF_INTERVAL_MINUTES = "interval_minutes"
CONF_ENABLED = "enabled"

# Platforms that provide the device page (status and controls).
PLATFORMS = ["sensor", "switch", "number", "button"]

# Template keys. A template is a named, reusable color temperature profile.
CONF_TEMPLATE_NAME = "name"
CONF_DAY_KELVIN = "day_kelvin"
CONF_EVENING_KELVIN = "evening_kelvin"
CONF_NIGHT_KELVIN = "night_kelvin"
CONF_NIGHT_START = "night_start"

# Group keys. A group is a named set of lights that follow one template.
CONF_GROUP_NAME = "name"
CONF_GROUP_LIGHTS = "lights"
CONF_GROUP_TEMPLATE = "template"

# Legacy (0.1.x) flat config keys, used only by the migration.
CONF_LIGHTS = "lights"

DEFAULT_TEMPLATE_NAME = "Default"
DEFAULT_GROUP_NAME = "All lights"

DEFAULT_DAY_KELVIN = 5000
DEFAULT_EVENING_KELVIN = 3500
DEFAULT_NIGHT_KELVIN = 2700
DEFAULT_NIGHT_START = "21:00:00"
DEFAULT_INTERVAL_MINUTES = 10
DEFAULT_ENABLED = True

# Range of the sync interval number entity on the device page.
INTERVAL_MIN_MINUTES = 1
INTERVAL_MAX_MINUTES = 120

# Band identifiers returned by the sync engine. The status sensor shows
# them capitalized ("Day", "Evening", "Night").
BAND_DAY = "day"
BAND_EVENING = "evening"
BAND_NIGHT = "night"

# If a light is already within this many Kelvin of the target, leave it alone.
KELVIN_TOLERANCE = 100

SERVICE_APPLY_NOW = "apply_now"

# Delay (seconds) after a light turns on before its color temperature is
# applied, so the light has time to reach a stable state.
TURN_ON_DELAY_SECONDS = 10

"""Constants for the Sunlight Sync integration."""

from __future__ import annotations

DOMAIN = "sunlight_sync"

CONF_LIGHTS = "lights"
CONF_DAY_KELVIN = "day_kelvin"
CONF_EVENING_KELVIN = "evening_kelvin"
CONF_NIGHT_KELVIN = "night_kelvin"
CONF_NIGHT_START = "night_start"
CONF_INTERVAL_MINUTES = "interval_minutes"

DEFAULT_DAY_KELVIN = 5000
DEFAULT_EVENING_KELVIN = 3500
DEFAULT_NIGHT_KELVIN = 2700
DEFAULT_NIGHT_START = "21:00:00"
DEFAULT_INTERVAL_MINUTES = 10

# If a light is already within this many Kelvin of the target, leave it alone.
KELVIN_TOLERANCE = 100

SERVICE_APPLY_NOW = "apply_now"

# Delay (seconds) after a light turns on before its color temperature is
# applied, so the light has time to reach a stable state.
TURN_ON_DELAY_SECONDS = 10

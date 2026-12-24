# Sunlight Sync

A minimal Home Assistant custom integration that keeps the **color
temperature** of lights that are **currently on** in sync with the time of
day:

| Band    | When                                  | Default |
| ------- | ------------------------------------- | ------- |
| Day     | Sun above the horizon                 | 5000 K  |
| Evening | Sunset until night start              | 3500 K  |
| Night   | Night start (default 21:00) → sunrise | 2700 K  |

Sunlight Sync never switches a light on or off. It only adjusts the color
temperature of lights that are already on.

## Design philosophy

Sunlight Sync is deliberately minimal. It does exactly one thing — color
temperature, in three bands, on lights that are on — and nothing else:

- No brightness control, no color (RGB/XY) control, no scenes.
- No manual-override detection heuristics, no sleep modes, no transition
  choreography.
- A few plain settings, all visible in one config screen.

If you want a full circadian lighting system with continuous curves and
per-light profiles, use [Adaptive Lighting](https://github.com/basnijholt/adaptive-lighting)
instead. Sunlight Sync exists for everyone who found that more than they
needed.

## Installation

### HACS (custom repository)

1. Open HACS → ⋮ (top right) → **Custom repositories**.
2. Add `https://github.com/rchen14b/ha-sunlight-sync` with category
   **Integration**, then click **Add**.
3. Find **Sunlight Sync** in HACS and click **Download**.
4. Restart Home Assistant.
5. Go to **Settings → Devices & services → Add integration** and search for
   **Sunlight Sync**.

### Manual installation

1. Copy the `custom_components/sunlight_sync` folder from this repository
   into the `custom_components` folder of your Home Assistant configuration.
2. Restart Home Assistant.
3. Go to **Settings → Devices & services → Add integration** and search for
   **Sunlight Sync**.

## Configuration

All settings are available in the UI, both during setup and later under the
integration's **Configure** button:

| Setting            | Default | Description                                            |
| ------------------ | ------- | ------------------------------------------------------ |
| Lights             | —       | Lights to keep in sync. Only color-temperature lights are adjusted. |
| Day color temp     | 5000 K  | Used while the sun is above the horizon.               |
| Evening color temp | 3500 K  | Used from sunset until the night start time.           |
| Night color temp   | 2700 K  | Used from the night start time until sunrise.          |
| Night starts at    | 21:00   | Local time when the night band begins.                 |
| Sync interval      | 10 min  | How often a sync pass runs.                            |

### Service

`sunlight_sync.apply_now` runs one sync pass immediately, applying the
current band's color temperature to all configured lights that are on.

## How it works

A sync pass runs:

- every *N* minutes (configurable, default 10),
- about 10 seconds after a configured light turns on, and
- shortly after Home Assistant starts.

For each configured light, a pass:

1. Skips the light unless it is **on**.
2. Skips **group lights** (lights whose attributes contain a member
   `entity_id` list). Setting a group would also switch on members that are
   off, so groups are never touched — configure the member lights instead.
3. Skips lights that do not support color temperature
   (`supported_color_modes` without `color_temp` / `color_temp_kelvin`).
4. Clamps the band target to the light's own
   `min_color_temp_kelvin` / `max_color_temp_kelvin` range.
5. Skips the light if it is already within 100 K of the target.
6. Otherwise calls `light.turn_on` with `color_temp_kelvin`.

The current band is derived from the `sun.sun` entity (above/below horizon,
plus its next-sunrise attribute for the pre-dawn hours) and the configured
night start time, so the bands follow the seasons automatically.

## Limitations

- Color temperature only. Brightness is never changed.
- Bands switch in steps at band boundaries; there is no gradual fading
  between bands.
- Only individual lights are supported; group lights are skipped by design.
- Requires the Sun integration (`sun.sun`), which is part of Home
  Assistant's default configuration.

## Roadmap

- Brightness sync based on illuminance sensors.
- Optional smooth transitions between bands.

## License

MIT — see [LICENSE](LICENSE).

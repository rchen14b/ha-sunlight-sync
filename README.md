# Sunlight Sync

<p align="center">
  <img src="custom_components/sunlight_sync/icon.png" alt="Sunlight Sync icon" width="128">
</p>

A minimal Home Assistant custom integration that keeps the **color
temperature** of lights that are **currently on** in sync with the time of
day. It is built from two independent concepts:

- **Templates** — named, reusable color temperature profiles. Each template
  defines three bands derived from the sun:

  | Band    | When                                  | Default |
  | ------- | ------------------------------------- | ------- |
  | Day     | Sun above the horizon                 | 5000 K  |
  | Evening | Sunset until night start              | 3500 K  |
  | Night   | Night start (default 21:00) → sunrise | 2700 K  |

- **Groups** — named sets of lights. Each group follows exactly one
  template, and one template can serve many groups. Edit a template once
  and every group that uses it follows.

Sunlight Sync never switches a light on or off. It only adjusts the color
temperature of lights that are already on.

## Design philosophy

Sunlight Sync is deliberately minimal. It does exactly one thing — color
temperature, in three bands, on lights that are on — and nothing else:

- No brightness control, no color (RGB/XY) control, no scenes.
- No manual-override detection heuristics, no sleep modes, no transition
  choreography.
- Two plain concepts — templates and groups — configured entirely in the UI.

If you want a full circadian lighting system with continuous curves, use
[Adaptive Lighting](https://github.com/basnijholt/adaptive-lighting)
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

### Initial setup

Setup asks for two things, in order:

1. **A template** — its name and the three band color temperatures plus
   the night start time.
2. **A group** — its name and the lights it contains. The group follows
   the template you just created.

The sync interval defaults to 10 minutes and can be changed afterwards.

### Managing templates and groups

Open the integration's **Configure** button to manage everything:

- Add, edit, or remove **templates**. Renaming a template keeps its groups
  attached. A template that is still used by a group cannot be removed —
  point those groups at another template first.
- Add, edit, or remove **groups**. Each group picks its template from a
  dropdown of the existing template names.
- Change the **sync interval** (default 10 minutes).

Changes take effect when you choose **Save and finish** in the menu.

### Device page

Each Sunlight Sync entry has a device page (**Settings → Devices &
services → Sunlight Sync**) with live status and controls:

- **Automatic sync** (switch) — the master switch for automatic syncing.
  When it is off, the interval timer and the sync-after-turn-on trigger
  do nothing. The **Sync now** button and the `sunlight_sync.apply_now`
  service still work.
- **Sync interval** (number) — how often a sync pass runs, in minutes
  (1–120). Changing it takes effect immediately: the value is saved to
  the entry's options and the timer is rescheduled on the spot. The
  Configure menu offers the same setting; whichever you changed last
  wins.
- **Sync now** (button) — runs one full sync pass across all groups
  immediately.
- **Status** (sensor) — the current band of the first template
  (Day / Evening / Night). Its attributes show that template's current
  target color temperature, when the last sync pass completed
  (`last_sync`), and how many groups and templates exist.
- **One sensor per group** — named after the group. Its state is the
  group's current target color temperature, computed live from the
  group's template and the sun. Attributes: the template name, the
  current band, the number of lights, and the member light entity IDs.

Group sensors are created when the entry is set up. Saving changes in
the Configure menu reloads the entry, so sensors for added groups appear
(and removed groups disappear) right after saving — no restart needed.

### Example

Two templates, three groups:

| Template      | Day    | Evening | Night  | Night start |
| ------------- | ------ | ------- | ------ | ----------- |
| Default       | 5000 K | 3500 K  | 2700 K | 21:00       |
| Gentle        | 4000 K | 3000 K  | 2200 K | 20:30       |

| Group         | Lights                                       | Template |
| ------------- | -------------------------------------------- | -------- |
| Living areas  | `light.living_room`, `light.kitchen`         | Default  |
| Bedroom       | `light.bedroom`, `light.bedroom_nightstand`  | Gentle   |
| Desk          | `light.desk_lamp`                            | Default  |

The bedroom lights follow the warmer *Gentle* profile, while the living
areas and the desk share *Default* — adjusting *Default* once updates both
groups.

### Upgrading from 0.1.x

Existing 0.1.x configurations migrate automatically on upgrade: the old
global color temperatures become a template named **Default**, and the old
light list becomes a group named **All lights** that uses it. No user
action is needed and no setting is lost.

### Service

`sunlight_sync.apply_now` runs one sync pass immediately, applying the
current band's color temperature from each group's template to all lights
in all groups that are on.

## How it works

A sync pass runs:

- every *N* minutes (configurable, default 10),
- about 10 seconds after a configured light turns on, and
- shortly after Home Assistant starts.

For each group, the current band target is computed from the group's
template. Then, for each light in the group, a pass:

1. Skips the light unless it is **on**.
2. Skips **group lights** (lights whose attributes contain a member
   `entity_id` list). Setting a group entity would also switch on members
   that are off, so group entities are never touched — configure the
   member lights instead. (This is unrelated to Sunlight Sync's own
   groups, which are just named light lists.)
3. Skips lights that do not support color temperature
   (`supported_color_modes` without `color_temp` / `color_temp_kelvin`).
4. Clamps the band target to the light's own
   `min_color_temp_kelvin` / `max_color_temp_kelvin` range.
5. Skips the light if it is already within 100 K of the target.
6. Otherwise calls `light.turn_on` with `color_temp_kelvin`.

The current band is derived from the `sun.sun` entity (above/below horizon,
plus its next-sunrise attribute for the pre-dawn hours) and the template's
night start time, so the bands follow the seasons automatically.

## Limitations

- Color temperature only. Brightness is never changed.
- Bands switch in steps at band boundaries; there is no gradual fading
  between bands.
- Light group entities are skipped by design; add their member lights to
  a Sunlight Sync group instead.
- Requires the Sun integration (`sun.sun`), which is part of Home
  Assistant's default configuration.

## Roadmap

- Brightness sync based on illuminance sensors.
- Optional smooth transitions between bands.

## License

Sunlight Sync is licensed under the **PolyForm Noncommercial License
1.0.0** — see [LICENSE](LICENSE).

It is free to use, copy, modify, and share for any **noncommercial**
purpose: personal projects, research, education, and use by charitable,
educational, public research, public safety or health, environmental, and
government organizations. **Commercial use is not permitted.**

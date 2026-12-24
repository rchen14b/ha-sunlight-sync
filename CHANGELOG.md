# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.2.0] - 2026-12-24

### Added

- Brand images: `icon.png`, `icon@2x.png`, and `logo.png` in the
  integration folder, also shown at the top of the README.

### Changed

- Configuration is now built from two independent concepts:
  - **Templates**: named, reusable color temperature profiles (day,
    evening, and night Kelvin values plus a night start time).
  - **Groups**: named sets of lights, each following exactly one template.
    One template can serve many groups, and editing a template changes
    every group that uses it.
- The initial setup creates one template and one group. The options
  (Configure) menu manages templates and groups — add, edit, remove —
  and the sync interval. A template that is still used by a group cannot
  be removed.
- License changed to the **PolyForm Noncommercial License 1.0.0**:
  free for noncommercial use; commercial use is not permitted.

### Migration

- Config entries created with 0.1.x migrate automatically: the old global
  color temperatures become a template named "Default" and the old light
  list becomes a group named "All lights" that uses it. No user action is
  needed and no setting is lost.

## [0.1.0] - 2026-12-24

### Added

- Initial release.
- Keeps the color temperature of configured lights that are on in sync with
  the time of day, using three bands derived from the sun: day (5000 K),
  evening (3500 K), and night (2700 K from the configurable night start time,
  default 21:00, until sunrise).
- Sync passes run on a configurable interval (default every 10 minutes),
  shortly after a configured light turns on, and when Home Assistant starts.
- Group lights are skipped so their members are never switched on
  accidentally; targets are clamped to each light's own supported Kelvin
  range; lights already within 100 K of the target are left alone.
- UI config flow and options flow.
- `sunlight_sync.apply_now` service to run a sync pass immediately.

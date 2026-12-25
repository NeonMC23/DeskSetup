# Hardware-specific configuration

This directory is reserved for settings that depend on a specific machine or
device and must not be applied automatically by a portable restore.

Examples: monitor/output layout, scaling and refresh rate, GPU sync/HDR/VRR
options, touchpad/input-device mappings, device serials, battery/power tuning,
and per-host overrides.

Keep machine identifiers, serial numbers, and private data out of committed
files. Prefer documented templates or clearly marked reviewed fragments over
blind copies of live files. See `../../docs/migration.md`.

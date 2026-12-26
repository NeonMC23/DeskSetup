# Configurations

Portable application and desktop settings live here in their native formats,
organised by application. Future restore operations must validate, show a
dry-run diff, back up existing files, and never overwrite blindly.

Subdirectories:

- `kde/` — portable KDE/Plasma settings.
- `dolphin/` — Dolphin preferences and stylesheet.
- `dock/` — Dark Forest dock QML + native Plasma Task Manager plugin build sources.
- `ghostty/` — reviewed portable Ghostty terminal configuration and manifest.
- `shell/` — portable shell, prompt, and tooling configuration.
- `hardware/` — hardware/display/device-specific fragments, kept separate and
  never applied automatically.

Do not place credentials, histories, caches, private application data, machine
identifiers, or generated state here. See `../docs/migration.md`.

# Dolphin configuration

The reviewed portable Dolphin resource manifest and source assets live under
`resources/`:

- `resources/forest.qss` — original Dark Forest Dolphin stylesheet (targets the
  user config root as `dolphin/forest.qss`).
- `resources/assets/dark-forest-dolphin.svg` — original Dark Forest Dolphin
  icon (targets the user data root as
  `icons/hicolor/scalable/apps/dark-forest-dolphin.svg`).
- `resources/bin/dark-forest-dolphin` — executable portable QSS launcher
  wrapper (targets the user data root as
  `desksetup/dolphin/dark-forest-dolphin`, mode `0755`).
- `resources/applications/org.kde.dolphin.desktop` — minimal user-level
  portable Dolphin desktop entry activating the wrapper without personal paths.
- `resources/manifest.json` — explicit ownership manifest with checksums,
  sizes, modes, provenance, activation files, and the 24 reviewed `dolphinrc`
  keys.

Dolphin's native `dolphinrc` is managed key-by-key, not copied as a full live
file. Bookmarks, recent files, open tabs/splits, window/session state,
per-directory view metadata, personal-path content from pre-existing launcher overrides, MIME
associations, and unrelated KDE configuration are excluded.

See [`docs/dolphin.md`](../../docs/dolphin.md) for the full audit,
classification, provenance, exclusions, lifecycle, and CLI documentation, and
[`docs/dolphin-activation.md`](../../docs/dolphin-activation.md) for the
portable QSS activation design, deployment evidence, and manual acceptance.

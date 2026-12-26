# Dolphin configuration

The reviewed portable Dolphin resource manifest and source assets live under
`resources/`:

- `resources/forest.qss` — original Dark Forest Dolphin stylesheet (targets the
  user config root as `dolphin/forest.qss`).
- `resources/assets/dark-forest-dolphin.svg` — original Dark Forest Dolphin
  icon (targets the user data root as
  `icons/hicolor/scalable/apps/dark-forest-dolphin.svg`).
- `resources/manifest.json` — explicit ownership manifest with checksums,
  sizes, provenance, and the 24 reviewed `dolphinrc` keys.

Dolphin's native `dolphinrc` is managed key-by-key, not copied as a full live
file. Bookmarks, recent files, open tabs/splits, window/session state,
per-directory view metadata, launcher overrides with personal paths, MIME
associations, and unrelated KDE configuration are excluded.

See [`docs/dolphin.md`](../../docs/dolphin.md) for the full audit,
classification, provenance, exclusions, lifecycle, and CLI documentation.

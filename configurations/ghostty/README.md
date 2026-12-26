# Ghostty configuration

Portable Ghostty terminal configuration lives under `resources/`:

- `resources/config` — reviewed, cleaned Ghostty configuration for the managed
  `ghostty/config` target (mode `0644`). It preserves the accepted font fallback
  order, `font-style = Medium`, effective `font-size = 10`, inline Forest Retro
  palette, cursor/selection colors, 124×30 initial-window target, opacity/blur,
  padding and GTK tab/toolbar settings.
- `resources/manifest.json` — explicit ownership manifest with checksum, mode,
  provenance, exclusions, external prerequisites and Ghostty validation
  metadata.

The domain manages only `<config-root>/ghostty/config`. It does not modify or
adopt `ghostty/config.ghostty` (an alternate file loaded later by Ghostty 1.4
that can override managed settings) or `ghostty/config.backup`. Active
non-comment settings in `config.ghostty` are a hard deployment conflict.

Fonts, packages, named themes and shell configuration are not bundled. See
[`docs/ghostty.md`](../../docs/ghostty.md) for the accepted settings, external
dependencies and font fallback, load-order/conflict protection, exclusions,
licensing caveats, lifecycle workflows and manual acceptance checklist.

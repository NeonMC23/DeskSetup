# KDE / Plasma portable settings and effect packages

The reviewed declarative manifest lives at `resources/manifest.json`. It owns
24 exact configuration keys across `kwinrc` and `plasmarc` plus two KWin
scripted effect packages:

- `resources/effects/darkforestgeometry/` — original MIT three-file package for
  restrained 220 ms OutCubic snap/geometry and Dock-target minimize/restore.
- `resources/effects/scale/` — minimal modified-upstream KWin 6.8.4 Scale
  package (GPL-2.0-or-later with license text bundled) that preserves the
  accepted opening path and adds a close-only refinement: `CloseDuration=180`
  with `OutQuad` easing and `OutScale=0.975` (2.5% shrink).

Also managed: DarkForest decoration keys and selection of the managed
`DarkForest` Plasma Style (`plasmarc [Theme] name=DarkForest`) whose assets are
owned by `kde-appearance`. No full KDE configuration files are copied.

See [`docs/kde-plasma.md`](../../docs/kde-plasma.md) for the audit, exact
owned keys/files, licensing, exclusions, compatibility assumptions, lifecycle,
and CLI documentation, and [`docs/kwin-motion.md`](../../docs/kwin-motion.md)
for the window motion architecture, close refinement, reduced-motion commands,
runtime evidence, and limits.

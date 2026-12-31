# KDE / Plasma portable settings and geometry effect

The reviewed declarative manifest lives at `resources/manifest.json`. It owns
23 exact configuration keys across `kwinrc` and `plasmarc` plus one original
three-file KWin scripted effect package under `resources/effects/darkforestgeometry/`:
restrained native KWin window motion flags and supported Scale/Slide options
with the managed `darkforestgeometry` 220 ms OutCubic geometry and
minimize/restore effect, DarkForest decoration keys, and selection of the
managed `DarkForest` Plasma Style (`plasmarc [Theme] name=DarkForest`) whose
assets are owned by `kde-appearance`. No full KDE configuration files are
copied and no third-party code or assets are bundled.

See [`docs/kde-plasma.md`](../../docs/kde-plasma.md) for the audit, exact
owned keys/files, exclusions, compatibility assumptions, lifecycle, and CLI
documentation, and [`docs/kwin-motion.md`](../../docs/kwin-motion.md) for the
window motion architecture, reduced-motion commands, runtime evidence, and
limits.

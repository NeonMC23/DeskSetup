# KDE / Plasma portable settings

The reviewed declarative manifest lives at
`resources/manifest.json`. It owns only 22 exact configuration keys across
`kwinrc` and `plasmarc`: expressive native KWin window motion effect flags and
supported Scale/Magic Lamp/Slide options, DarkForest decoration keys, and
selection of the managed
`DarkForest` Plasma Style (`plasmarc [Theme] name=DarkForest`) whose assets
are owned by `kde-appearance`; no full KDE configuration files are copied and
no asset files are bundled by this keys-only domain.

See [`docs/kde-plasma.md`](../../docs/kde-plasma.md) for the audit, exact
owned keys, exclusions, compatibility assumptions, lifecycle, and CLI
documentation, and [`docs/kwin-motion.md`](../../docs/kwin-motion.md) for the
window motion system, reduced-motion commands, runtime evidence, and limits.

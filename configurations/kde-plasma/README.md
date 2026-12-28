# KDE / Plasma portable settings

The reviewed declarative manifest lives at
`resources/manifest.json`. It owns only nine exact configuration keys across
`kwinrc` and `plasmarc`, including selection of the managed `DarkForest`
Plasma Style (`plasmarc [Theme] name=DarkForest`) whose assets are owned by
`kde-appearance`; no full KDE configuration files are copied and no asset
files are bundled by this keys-only domain.

See [`docs/kde-plasma.md`](../../docs/kde-plasma.md) for the audit, exact
owned keys, exclusions, compatibility assumptions, lifecycle, and CLI
documentation.

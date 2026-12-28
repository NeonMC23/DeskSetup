# Dark Forest dock configuration

Canonical dock sources live under `resources/`:

- `resources/qml/` — complete customized Task Manager QML tree (Dark Forest
  dock modifications plus unchanged upstream KDE Plasma 6.8.4 QML/JS);
- `resources/plugin/` — native Plasma Task Manager C++ backend sources
  (byte-identical to upstream 6.8.4), upstream metadata, modified config schema
  (`main.xml`) and portable CMake build recipe;
- `resources/ecm/` — vendored extra-cmake-modules build-only CMake modules with
  ECM licenses;
- `resources/licenses/` — upstream KDE GPL/LGPL license texts;
- `resources/compatibility.json` — upstream version, supported Plasma/Qt/KF6
  ranges and deployment identity;
- `resources/manifest.json` — explicit source inventory, provenance, licenses
  and the two generated deployment targets (user-local plugin `.so` and scoped
  systemd drop-in).

Generated plugin binaries, object files, stage directories and personal paths
are excluded from canonical sources. CMake is discovered through
`DESKSETUP_DOCK_CMAKE`, `CMAKE_BIN`, or the user-local
`desksetup/toolchain.json` configuration (see
[`docs/dock.md`](../../docs/dock.md)). No binary or personal absolute path is
stored in the repository.

See [`docs/dock.md`](../../docs/dock.md) for architecture, provenance,
compatibility, deployment, lifecycle, safety and clean-machine prerequisites.

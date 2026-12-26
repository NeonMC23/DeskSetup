# Dolphin Configuration Domain

Status: **Configuration and asset audit complete; narrow portable scope defined.
Implementation and isolated testing are in progress.** No live Dolphin
configuration was changed during this audit.

## Audit summary

The audit inspected the local Dolphin customization read-only:

- `~/.config/dolphinrc` — Dolphin native KConfig preferences.
- `~/.config/dolphin/forest.qss` — original Dark Forest Dolphin stylesheet.
- `~/.local/share/icons/hicolor/scalable/apps/dark-forest-dolphin.svg` —
  original Dark Forest Dolphin launcher icon.
- `~/.local/share/kxmlgui5/dolphin/dolphinui.rc` — KXmlGui toolbar/menu state.
- `~/.local/share/applications/org.kde.dolphin.desktop` — personal launcher
  override.
- `~/.local/share/dolphin/view_properties/global/` — per-directory view
  metadata/xattrs.
- `~/.local/state/dolphinstaterc` and
  `~/.config/session/dolphin_dolphin_dolphin` — runtime/session state.
- `~/.local/share/user-places.xbel` — places/bookmarks.
- Existing `~/.dark-forest-backups/` evidence and snapshots.

No full live Dolphin configuration directory will be copied into the
repository.

## Candidate classification

| Candidate | Classification | Decision |
|---|---|---|
| `forest.qss` | Original Dark Forest project asset | Include as exact reviewed static file; matches accepted Phase 5.7 evidence checksum. |
| `dark-forest-dolphin.svg` | Original Dark Forest project asset | Include as exact reviewed static file; matches accepted Phase 5.3 chosen-icon evidence checksum. |
| Selected `dolphinrc` general/display keys | Portable user preferences | Include as explicit key-level ownership only. |
| Selected view-mode keys (`ColumnsMode`, `CompactMode`, `DetailsMode`, `IconsMode`) | Portable user preferences | Include as explicit key-level ownership only. |
| `PlacesPanel/IconSize` | Portable user preference | Include as explicit key-level ownership only. |
| `KFileDialog Settings` keys | Portable file-dialog preferences | Exclude from initial main-window scope; possible future extension. |
| `MenuBar` root and `[MainWindow]` values | Ambiguous duplicate KConfig layout state | Exclude; menu/toolbar layout is launcher/UI state outside this slice. |
| `GlobalViewProps`, `Version`, `ViewPropsTimestamp` | Runtime/generated view-state metadata | Exclude. |
| `[PreviewSettings] Plugins` | Machine/package-dependent plugin availability | Exclude. |
| `dolphinui.rc` | KXmlGui version-specific UI layout; includes a Ghostty service-menu action | Exclude to avoid version/application coupling and unrelated service-menu state. |
| `org.kde.dolphin.desktop` launcher override | Contains a personal absolute QSS path and local launcher integration | Exclude; QSS activation remains a local/manual launcher concern. |
| `view_properties/global` | Per-directory metadata/xattrs, machine state | Exclude. |
| `dolphinstaterc`, session file, open tabs/splits/current locations | Runtime/session/personal state | Exclude. |
| `user-places.xbel`, bookmarks, recently used/history | Personal paths/state | Exclude. |
| `mimeapps.list` and MIME associations | Machine-specific associations | Exclude. |
| Dolphin/KDE/Qt binaries and libraries | External dependencies | Not bundled or managed. |

## Selected narrow scope

### Managed files (2)

| Repository source | Target | Root | Role |
|---|---|---|---|
| `forest.qss` | `dolphin/forest.qss` | config root (`~/.config`) | Dark Forest Dolphin stylesheet |
| `assets/dark-forest-dolphin.svg` | `icons/hicolor/scalable/apps/dark-forest-dolphin.svg` | data root (`~/.local/share`) | Dark Forest Dolphin launcher icon |

The QSS uses Forest palette values documented in `palettes/forest-sage/`.
It is kept byte-for-byte identical to the accepted local asset unless a later
milestone introduces a reviewed palette-token generator. The explicit
ownership manifest records SHA-256 checksums, sizes, provenance, target root,
and licensing.

### Managed configuration keys (24)

Only these exact single-line keys are owned; all other `dolphinrc` content is
preserved.

| Section | Keys |
|---|---|
| `General` | `AlwaysShowTabBar`, `LockPanels`, `ShowCloseButtonOnTabs`, `ShowFullPath`, `ShowFullPathInTitlebar`, `ShowToolTips`, `TabStyle` |
| `ColumnsMode` | `DynamicColumnWidth`, `IconSize`, `MaxVisibleColumns`, `MinColumnWidth`, `PreviewSize` |
| `CompactMode` | `IconSize`, `MaximumTextWidthIndex`, `PreviewSize` |
| `DetailsMode` | `IconSize`, `PreviewSize`, `RightPadding` |
| `IconsMode` | `CompactSpacing`, `IconSize`, `MaximumTextLines`, `PreviewSize`, `TextWidthIndex` |
| `PlacesPanel` | `IconSize` |

## Provenance and licensing

- **Dolphin stylesheet** — original Dark Forest project asset; local header
  identifies Dark Forest-only visual polish with colors derived from the Forest
  palette and no global theme changes. No third-party attribution is embedded.
- **Dolphin icon** — original Dark Forest project asset; custom artwork selected
  in the accepted Phase 5.3 evidence. No embedded third-party attribution or
  external package ownership was identified.
- **Configuration values** — portable Dolphin preferences, not copied source
  code or third-party assets.
- **Dolphin/KDE/Qt** — external applications/libraries retaining their own
  licenses; not bundled or relicensed.

Both original assets are covered by the repository MIT policy as original Dark
Forest project resources. The manifest and this document are their explicit
provenance record because the files carry no embedded license metadata.

## Planned implementation boundaries

- Domain id: `dolphin`, implemented through the existing domain adapter contract
  and `managed_resources.py` lifecycle engine.
- Capabilities: `status`, `build`, `validate`, `install`, `update`, `backup`,
  `verify`, `restore`, `recover`.
- Explicit manifest with checksums and sizes; exact key-level config ownership.
- Previews, adoption, pre-operation backup, atomic writes, verification,
  rollback, and interrupted-operation recovery matching existing domains.
- No live deployment, no Dolphin restart/visual modification, and no changes to
  Top Bar or KDE Appearance management in this milestone.

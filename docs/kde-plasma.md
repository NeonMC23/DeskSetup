# Portable KDE / Plasma Settings Domain

Status: **Read-only KDE/Plasma configuration audit complete; narrow portable
scope defined. Implementation and isolated tests follow in separate published
units.** No live KDE configuration is changed by this audit.

## Audit scope and ownership boundaries

Audited live configuration read-only:

- `kdeglobals`
- `kwinrc`
- `plasmarc`
- `plasma-localerc`
- `kcminputrc`
- Supporting KDE/Plasma config files checked for portable candidates and
  explicitly excluded where they contain hardware, session, security, shortcut,
  notification, indexing, MIME, or personal state.

Existing domain ownership was checked before selecting keys:

- `kde-appearance` owns `kdeglobals [General] ColorScheme`,
  `kdeglobals [Icons] Theme`, `kcminputrc [Mouse] cursorTheme`, and
  `kwinrc [org.kde.kdecoration2] library` / `theme`.
- `dolphin` owns 24 `dolphinrc` keys and activation resources.
- `topbar` owns Top Bar files/state.
- This domain must not overlap or modify those resources.

## Selected narrow portable scope (9 keys, 0 managed files)

| File | Group | Key | Current / proposed value | Classification | Rationale and risks |
|---|---|---|---|---|---|
| `kwinrc` | `Plugins` | `glideEnabled` | `true` | Portable visual behavior preference | Accepted KWin built-in window effect selection. Requires compatible KWin built-in plugin; unavailable plugin names are ignored by older/other KWin versions. |
| `kwinrc` | `Plugins` | `magiclampEnabled` | `true` | Portable visual behavior preference | Accepted KWin built-in window effect selection. Same compatibility caveat. |
| `kwinrc` | `Plugins` | `scaleEnabled` | `false` | Portable visual behavior preference | Accepted KWin built-in effect policy; avoids changing scale behavior in the intended desktop. |
| `kwinrc` | `Plugins` | `squashEnabled` | `false` | Portable visual behavior preference | Accepted KWin built-in effect policy; complements glide/magiclamp selection. |
| `kwinrc` | `org.kde.kdecoration2` | `BorderSize` | `Tiny` | Portable window-decoration preference | Matches accepted DarkForest 1 px frame styling; complements `kde-appearance` decoration library/theme ownership. |
| `kwinrc` | `org.kde.kdecoration2` | `BorderSizeAuto` | `false` | Portable window-decoration preference | Keeps explicit border sizing rather than letting the decoration engine choose. |
| `kwinrc` | `org.kde.kdecoration2` | `ButtonsOnLeft` | empty | Portable window-decoration preference | Explicit empty left titlebar button list for the accepted layout. |
| `kwinrc` | `org.kde.kdecoration2` | `ButtonsOnRight` | `IAX` | Portable window-decoration preference | Accepted DarkForest right-side Minimize/Maximize/Close order. |
| `plasmarc` | `Theme` | `name` | `default` | Portable built-in Plasma style selection | Uses Plasma's built-in default desktop theme (owned by `libplasma`); does not bundle third-party theme assets or touch wallpaper keys. |

Compatibility assumptions and dependencies:

- KDE Plasma 6 / KWin 6.8-series as present in the accepted environment
  (`kwin 6.8.4-3.1`, `plasma-workspace 6.8.4-1.1`, `libplasma 6.8.4-1.1`,
  `plasma-desktop 6.8.4-1.1`); all are external `LGPL-2.0-or-later` components,
  never bundled.
- The four KWin effect flags are stored as `<effect>Enabled` keys in
  `kwinrc [Plugins]`; built-in effect metadata/config plugins are supplied by
  KWin itself.
- `plasmarc [Theme] name=default` references the distribution-provided
  `default` Plasma style; no style assets are copied into DeskSetup.
- Deploying `kwinrc` keys may require a Plasma/KWin refresh or logout/login to
  take effect; this domain never restarts the session automatically.

## Candidate classifications and exclusions

### Portable defaults selected

The 9 keys above only. No files are installed; exact single-line keys are
edited while all unrelated file content is preserved.

### Machine-specific settings excluded

- `kwinrc [Tiling]...` entries (activity UUIDs and tiling state).
- `kwinrc [Xwayland]`, `kwinrc [NightColor]`, display/GPU/compositing backend
  and renderer values in `kwinrc`/`kwinoutputconfig.json`.
- `kcminputrc` device-specific `[Libinput][vendor][product][device]` touchpad
  and mouse tuning (hardware identifiers/preferences); only the already-owned
  `Mouse/cursorTheme` belongs to `kde-appearance`.
- `kded5rc` module autoload/runtime state, `baloofilerc` index/database state,
  display/output configuration, and hardware/package-dependent settings.
- `plasmarc [Wallpapers]` personal wallpaper paths/slideshow state.

### Personal preferences and private state excluded

- `kdeglobals [General] BrowserApplication` and personal font choices
  (including external Google Sans dependency and `Xft*` font rendering).
- `plasma-localerc` language/locale (`LANG`) preferences.
- `kscreenlockerrc` lock/timeout and wallpaper/security preferences.
- `ksmserverrc` saved session application list, geometry, IDs, and user paths.
- `kglobalshortcutsrc`, `plasmanotifyrc`, `kwinrulesrc`, recent files,
  bookmarks/places, MIME associations, application history, and session state.
- Full copies of `kdeglobals`, `kwinrc`, `plasmarc`, `plasma-localerc`,
  `kcminputrc`, or any KDE config directory.

### Runtime-generated / Plasma-internal / conflicting state excluded

- `kdeglobals [General] ColorSchemeHash` and generated color-scheme colors.
- `kdeglobals [KDE] LookAndFeelPackage` (`org.kde.breezedark.desktop`):
  look-and-feel packages can aggregate/override color scheme, icon, cursor and
  Plasma style selections already owned by `kde-appearance`; managing it would
  risk conflicting appearance frameworks. The individual accepted selections
  remain in their owning domains.
- `kdeglobals [KDE] contrast` / `frameContrast`: undocumented tuning relative
  to display/accessibility preferences and external style internals; excluded
  pending a concrete stable specification.
- `kdeglobals [KDE] widgetStyle`: current value is the distribution default and
  not explicitly stored; excluded as redundant/unnecessary global style control.
- `plasmarc` wallpaper slideshow keys and other runtime Plasma shell state.
- Panel/activity/applet configuration (`plasma-org.kde.plasma.desktop-appletsrc`,
  `plasmashellrc`) is categorically excluded.

## Planned implementation architecture

- Domain id: `kde-plasma`.
- Canonical source root: `configurations/kde-plasma/resources/` with a
  declarative manifest (zero `files`, nine `settings`, explicit provenance).
- Uses `managed_resources.py` directly for exact key editing, conflict
  detection, adoption, dry-run previews, backups, verification, restore,
  rollback, and interrupted-operation recovery.
- Capabilities: `status`, `build`, `validate`, `install`, `update`, `backup`,
  `verify`, `restore`, `recover`.
- No shared-engine expansion is expected unless implementation/testing reveals
  a real zero-file-domain gap; any such change must be backward-compatible and
  regression-tested across existing domains.
- Existing domains remain independent; no panel, activity, wallpaper, font,
  hardware, terminal, shell, or system package changes are permitted.

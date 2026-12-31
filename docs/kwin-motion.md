# KWin Window Motion & Animation System

Status: **Restrained baseline restored and redeployed through the Dark Forest
theme manager on 2026-12-31** (final transition `20261231T013924Z-30484aec`,
applied `2026-12-31T01:39:25Z`). This supersedes the earlier restrained native
deployment (`20261231T002336Z-d3a09b77`), the rejected expressive Magic Lamp
refinement (`20261231T010023Z-5c071c54`), and the first scripted-geometry
integration (`20261231T012950Z-db06c2b2`). Technical validation is recorded
below; manual visual acceptance of the current motion is not claimed and
remains pending.

This remains a native KWin window-management change. It does not modify the
Dark Forest Top Bar, Top Bar motion, Dock QML/behavior, Plasma Style, Aurorae
decoration, Dolphin, Ghostty, GTK, graphics drivers, PRIME configuration,
kernel parameters, packages, or NVIDIA services.

## 1. Installed-environment audit

Read-only inspection of the live environment:

- **Versions**: KDE Plasma `6.8.4`, KWin `6.8.4`, Qt `6.12.1`, Wayland
  session, `kwin 6.8.4-3.1`, `plasma-workspace 6.8.4-1.1`,
  `plasma-desktop 6.8.4-1.1`, `libplasma 6.8.4-1.1`.
- **Compositor**: active OpenGL ES compositor (`gl2` D-Bus property, EGL,
  OpenGL ES 3.2 Mesa Intel UHD Graphics TGL GT1) with Blur active.
- **Hybrid graphics**: Intel UHD Graphics (`i915`) and NVIDIA GeForce RTX
  3050 Laptop GPU (`nvidia` driver `620.85.02`) present; `nvidia-smi` showed
  active KWin and Discord contexts on the NVIDIA GPU while KWin rendered on the
  Intel GPU. No driver, PRIME, kernel, or service changes were made.
- **Decoration**: `org.kde.kwin.aurorae.v2` / `__aurorae__svg__DarkForest`
  preserved; `Tiny` border, empty left buttons, `IAX` right buttons, Dark
  Forest color scheme and DarkForest Plasma Style preserved.
- **Available native effects in KWin 6.8.4** (from installed
  `/usr/share/kwin/effects` metadata/config schemas and
  `/usr/share/kwin/builtin-effects`):
  - Open/close exclusive group: `scale` (scripted, `Duration`, `InScale`,
    `OutScale`), `glide` (native C++, 3D rotation/distance/opacity), `fade`.
  - Minimize exclusive group: `squash` (scripted 2D scale/translation/opacity,
    hard-coded `250 ms`), `magiclamp` (native spatial warp).
  - Maximize exclusive group: `maximize` (scripted geometry size/translation
    OutCubic + crossfade, hard-coded `250 ms`).
  - Fullscreen exclusive group: `fullscreen` (scripted geometry size/position
    OutCubic + crossfade, hard-coded `250 ms`).
  - Desktop switching exclusive group: `slide` (native spring,
    `HorizontalGap`, `VerticalGap`, `SlideBackground`), `fadedesktop`.
  - Other effects: `fadingpopups`, `slidingpopups`, `wobblywindows`, etc.
- **No native generic effect**: KWin 6.8.4 has no native generic effect for
  quick-tile/snap geometry changes. Native `maximize` only handles maximize
  state changes and cannot animate Meta+Arrow half/quarter/restore transitions.
  Interactive move/resize and rule/layout geometry changes also have no generic
  native geometry animation.
- **Native reduced-motion mechanism**: KWin 6.8.4 effect code has no
  `Qt.styleHints.accessibility.motionPreference` hook. Native effects and the
  scripted effect host honor `AnimationDurationFactor`; value `0` ("Instant")
  reduces `animationTime(...)` durations to 1 ms and Slide's spring snaps
  immediately. In this installed build `Options` reads the factor from
  `kwinrc [KDE] AnimationDurationFactor`; a `kdeglobals [KDE]`-only value was
  verified not to alter effect durations, while `kwinrc` value `0` plus reload
  did. The key remains intentionally unmanaged as a user accessibility
  preference.
- **Limitations**:
  - Maximize, fullscreen, squash, fadingpopups and slidingpopups have no
    duration option in installed schemas; only `scale`, `glide`, `magiclamp`
    and `slide` expose supported options.
  - KWin Magic Lamp's warp is inherently curved/old-fashioned, exposes no warp
    strength, and uses a linear timeline; it was rejected for the requested
    modern restrained direction.
  - The Dark Forest task manager publishes task icon geometry with zero width
    (observed `846,1036,0x36`). KWin Squash requires non-zero width/height and
    falls back to a degenerate target, causing Blur framebuffer warnings.

### Squash framebuffer warning investigation

Native Squash reproduced three Blur warnings per minimize and per restore
(`Invalid framebuffer status: GL_FRAMEBUFFER_INCOMPLETE_ATTACHMENT` /
`Failed to create an offscreen framebuffer`). Root cause: Squash forces
`WindowForceBlurRole` while animating window size toward the published task
icon geometry; the task manager publishes a degenerate `0×36` geometry and
Squash falls back to window-center size `0×0`, causing Blur to attempt
zero-size offscreen framebuffer allocation. The custom effect below constructs
a valid square target from the published icon height and does **not** force the
Blur role for minimize/restore, eliminating those warnings.

## 2. Selected motion architecture

The current design restores the earlier restrained baseline (`49aff19`) and
adds one original, focused KWin scripted effect package for the geometry and
minimize/restore gaps that native KWin 6.8.4 cannot animate. The intermediate
expressive direction (Scale `340 ms` `0.82/0.84`, Magic Lamp `320 ms`, Slide
gaps `96/48`) was explicitly rejected.

### Native effects (restored restrained baseline)

| Effect / group | Setting | Value | Reason |
|---|---|---:|---|
| `[Plugins]` | `scaleEnabled` | `true` | Restrained 2D window open/close |
| `[Plugins]` | `glideEnabled` | `false` | Disable 3D tilt/travel and reversed ease curves |
| `[Plugins]` | `squashEnabled` | `false` | Disable center-only Squash and its zero-size Blur warnings |
| `[Plugins]` | `magiclampEnabled` | `false` | Disable old-fashioned curved warp minimize/restore |
| `[Plugins]` | `darkforestgeometryEnabled` | `true` | Enable the original Dark Forest geometry/minimize effect |
| `[Plugins]` | `maximizeEnabled` | `true` | Keep native maximize/restore geometry animation |
| `[Plugins]` | `fullscreenEnabled` | `true` | Keep native fullscreen geometry animation |
| `[Plugins]` | `slideEnabled` | `true` | Keep native virtual-desktop sliding transition |
| `[Plugins]` | `slidingpopupsEnabled` | `true` | Keep native sliding popup/notification effect |
| `[Plugins]` | `fadingpopupsEnabled` | `true` | Keep native popup/menu fade effect |
| `[Plugins]` | `wobblywindowsEnabled` | `false` | Keep move/resize stable without wobble/bounce |
| `[Effect-scale]` | `Duration` | `200` | Restore restrained 200 ms open/close (scaled by global speed) |
| `[Effect-scale]` | `InScale` | `0.94` | Restore restrained 94% opening scale |
| `[Effect-scale]` | `OutScale` | `0.96` | Restore restrained 96% closing scale |
| `[Effect-slide]` | `HorizontalGap` | `0` | Restore seamless horizontal desktop sliding |
| `[Effect-slide]` | `VerticalGap` | `0` | Restore seamless vertical desktop sliding |
| `[Effect-slide]` | `SlideBackground` | `true` | Slide the desktop background coherently |
| `[Effect-darkforestgeometry]` | `Duration` | `220` | 220 ms geometry and minimize/restore duration (scaled by global speed) |

### Original custom effect package

The `kde-plasma` domain now manages one original MIT-licensed three-file KWin
JavaScript effect package under `kwin/effects/darkforestgeometry/`:

- `metadata.json` — `KWin/Effect` KPackage metadata, id
  `darkforestgeometry`, `EnabledByDefault: false`.
- `contents/config/main.xml` — KConfigXT schema for `Duration` (default 220).
- `contents/code/main.js` — `DarkForestGeometryEffect` implementation.

Behavior of the scripted effect:

- **Snap/quick-tile and non-maximized geometry transitions**: listens for
  `windowFrameGeometryChanged` and interpolates the visual rect from the
  previous/current interpolated rect to the new `window.geometry()` using
  `Effect.Size` + `Effect.Translation` with `OutCubic`, default `220 ms`.
  Rapid successive snaps start from the current mid-flight interpolated rect,
  so there is no teleport. It forces `WindowForceBlurRole` only during these
  geometry transitions and clears it when the animation ends.
- **Native hand-off**: maximize state changes set a skip flag because native
  Maximize already animates them; fullscreen geometry changes are detected
  against the screen geometry and left to native Fullscreen. Interactive
  move/resize starts cancel geometry animation and set a user-moving guard so
  pointer tracking stays immediate with no added latency.
- **Minimize/restore**: uses `Effect.Size` + `Effect.Translation` +
  `Effect.Opacity`, `InCubic` minimize / `OutCubic` restore, default `220 ms`.
  The target is the Dock icon rect from `iconGeometry`; when the published
  geometry has zero width (`846,1036,0x36`), it constructs a 36×36 square
  centered at `(846,1054)`. It does not force the Blur role, supports
  mid-flight reversal, and uses `animationTime(...)` so
  `AnimationDurationFactor=0` collapses motion to the reduced-motion floor.
- **Scope guards**: skips deleted/unmanaged/invisible/minimized windows, docks,
  desktop backgrounds, splash screens, popups, outlines, lock screens, applet
  popups, and active fullscreen effects.

### Durations, easing and amplitude

- **Open**: native Scale, `200 ms`, OutCubic scale `0.94 → 1.0` + opacity.
- **Close**: native Scale, `200 ms`, InCubic scale `1.0 → 0.96` + opacity.
- **Snap / quick tile / geometry change**: custom effect, `220 ms` OutCubic
  linear size+translation interpolation; no overshoot, bounce, elastic, warp or
  excessive fade/scale.
- **Minimize**: custom effect, `220 ms` InCubic size+translation toward Dock
  icon + opacity `1 → 0`; no forced blur role.
- **Restore**: custom effect, `220 ms` OutCubic size+translation from Dock
  icon + opacity `0 → 1`.
- **Maximize / restore**: native Maximize, hard-coded `250 ms`, OutCubic
  size/translation + crossfade.
- **Fullscreen / exit**: native Fullscreen, hard-coded `250 ms`, OutCubic
  size/position + crossfade.
- **Virtual desktop switch**: native Slide spring, `gaps 0/0`, background
  slides; overdamped/no overshoot (KWin 6.8.4 has no duration option).
- **Popup menus / tooltips / notifications**: existing native `fadingpopups`
  and `slidingpopups` kept enabled with defaults; Top Bar/Dock animation code
  untouched.

## 3. Operation coverage and limitations

| Operation | Mechanism | Result |
|---|---|---|
| Window open / close | Native Scale (`200 ms`, OutCubic/InCubic, 94%/96%) | Restored restrained 2D scale+fade; verified captures. |
| Minimize / restore | Custom `darkforestgeometry` (`220 ms`, InCubic/OutCubic, Dock icon target) | Smooth spatial travel to/from Dock icon; zero framebuffer warnings; verified QML and Dolphin windows. |
| Decorated dialogs / tool windows | Scale for open/close; custom geometry/minimize paths | Verified QML small/large, GTK `zenity` dialog and XWayland `xmessage`; all open/close cleanly. |
| Maximize / restore | Native Maximize (`250 ms` OutCubic) | Animated size+translation+crossfade; verified captures and state probes. |
| Fullscreen / exit | Native Fullscreen (`250 ms` OutCubic) | Animated size+position+crossfade; verified. |
| Meta+Left/Right/Up/Down snap | Custom geometry effect (`220 ms` OutCubic) | Continuous interpolated geometry across halves, all four corners, half↔quarter; measured 11–13 frames (~183–217 ms); actual injected key chords verified. |
| Snapped ↔ maximized | Native Maximize hand-off; custom effect skips maximize transitions | Measured 13–14 frames (~217–233 ms) each way; final state correct. |
| Snapped → normal / restore | Dragging away uses native direct manipulation; custom effect animates any non-user geometry change | Drag-detach restored `642×453` at new position immediately while following pointer; no artificial drag latency. No direct Meta+Arrow “restore normal from snap” shortcut exists in KWin 6.8.4. |
| Rapid successive snaps | Custom effect re-targets from current interpolated rect | 5 commands 60 ms apart formed one continuous 28-frame (~467 ms) motion to final left half `0,32,960×1048`; no teleport or stuck animation. |
| Rapid minimize/restore | Custom effect cancels/retargets and reverses mid-flight | Multiple rapid cycles settle `min=false active=true` with original geometry; zero warnings. |
| Normal move / resize | Native direct pointer tracking; custom effect ignores while moving; Wobbly disabled | Meta+drag and Meta+right-drag verified: move follows pointer over 33 frames (~550 ms) and settles immediately at `839,429,642×453`; resize ends `839,429,742×503`; no trailing animation latency. |
| Moving between screens | Single-output environment; no native transition | Not runtime-tested across multiple outputs; documented limitation. |
| Moving between virtual desktops | Native per-window desktop assignment | Immediate per-window move; desktop switching is animated by Slide. |
| Rule/layout geometry changes | Custom effect animates non-maximized geometry changes if emitted | Supported by same path; no window rules configured in live test. |

Deliberately not animated: interactive move/resize while the pointer is held,
dragging a snapped window away (native direct manipulation), arbitrary
maximize/fullscreen internal curves beyond KWin 6.8.4, and any continuous/idle
motion. No forced cursor/input automation is part of the deployed design.

## 4. Reduced-motion configuration (native, reversible)

KWin 6.8.4 does not expose Qt's `motionPreference` to effects. Its
`AnimationDurationFactor=0` ("Instant") mode shortens nonessential effect
motion: native Scale/Maximize/Fullscreen/FadingPopups/SlidingPopups durations
collapse to the 1 ms floor, Slide snaps immediately, and the custom effect's
`animationTime(220)` also collapses to 1 ms. On this installed build the
effective key is `kwinrc [KDE] AnimationDurationFactor` (tested). The key is
intentionally unmanaged so users can enable reduced motion without theme
drift.

Enable reduced motion and reload KWin live (no logout/restart required):

```sh
kwriteconfig6 --file kwinrc --group KDE --key AnimationDurationFactor 0
qdbus6 org.kde.KWin /KWin reconfigure
for e in scale darkforestgeometry maximize fullscreen slide slidingpopups fadingpopups; do
  qdbus6 org.kde.KWin /Effects org.kde.kwin.Effects.reconfigureEffect "$e"
done
```

Restore normal motion:

```sh
kwriteconfig6 --file kwinrc --group KDE --key AnimationDurationFactor 1
qdbus6 org.kde.KWin /KWin reconfigure
for e in scale darkforestgeometry maximize fullscreen slide slidingpopups fadingpopups; do
  qdbus6 org.kde.KWin /Effects org.kde.kwin.Effects.reconfigureEffect "$e"
done
```

(`--delete` instead of setting `1` restores the default normal factor.) This
configuration is separate from theme deployment and reversible without
changing other settings.

## 5. Deployment, files, backup and rollback

Repository resources for the final state:

- `configurations/kde-plasma/resources/manifest.json` — 23 declarative keys
  (17 KWin motion flags/options + 4 decoration keys + 1 Plasma Style
  selection) and 3 original managed effect files.
- `configurations/kde-plasma/resources/effects/darkforestgeometry/metadata.json`
  — SHA-256 `f38c3ee62fb2bb9846320ce5e36daaf84c9d4dbf786aacba19729299f6d47166`
  (432 bytes).
- `configurations/kde-plasma/resources/effects/darkforestgeometry/contents/config/main.xml`
  — SHA-256 `f5c81e0fe9939b40cf8a6a3dd08f37e2b24814504311a5173f8cca765f4d347a`
  (506 bytes).
- `configurations/kde-plasma/resources/effects/darkforestgeometry/contents/code/main.js`
  — SHA-256 `ce21ab150ac428a927319840c598e4ca7ac9f1e8fa0cf615882c2a93ef7b1263`
  (12554 bytes).
- `tools/desksetup/domains/kde_plasma.py` — approved 23-key set, exact
  three-file allowlist/validator, file-aware backup/verify reporting.
- `docs/kde-plasma.md`, `docs/kwin-motion.md`, `docs/cli.md`,
  `docs/gtk-appearance-audit.md`, `docs/kde-gtk-integration.md`,
  `configurations/kde-plasma/README.md`, `README.md` — updated selection,
  files, deployment and evidence.
- `tests/kde_plasma/test_kde_plasma.py`,
  `tests/kde_gtk/test_kde_gtk_integration.py` — updated isolated lifecycle,
  manifest, file, docs and ownership expectations.

Live files changed by deployment:

- `kwinrc`: restored `[Plugins] squashEnabled=false`,
  `magiclampEnabled=false`, added `darkforestgeometryEnabled=true`; restored
  `[Effect-scale] Duration=200`, `InScale=0.94`, `OutScale=0.96`; added
  `[Effect-darkforestgeometry] Duration=220`; restored
  `[Effect-slide] HorizontalGap=0`, `VerticalGap=0`, kept
  `SlideBackground=true`; previously managed `[Effect-magiclamp]
  AnimationDuration` removed. Decoration keys and `plasmarc [Theme]
  name=DarkForest` unchanged; all unrelated `kwinrc` content preserved.
- Installed three managed files under
  `<target-root>/kwin/effects/darkforestgeometry/` with mode `0644`; live
  installed `main.js` SHA-256 matches the repository
  `ce21ab150ac428a927319840c598e4ca7ac9f1e8fa0cf615882c2a93ef7b1263`.
- `kdeglobals`, Top Bar, Dock QML, Plasma Style, Dolphin, Ghostty, GTK,
  panel/widget/activity/applet layout and hardware state were not modified. No
  full KDE config files were copied.
- Live deployed `kwinrc` SHA-256:
  `f3c2e6b9a05b375516022c1ac6188c8dd89bba9582585c02e0fd9b6514f354da`
  (normal motion; no `AnimationDurationFactor` override present).

Deployment used only the established public theme workflow:

```sh
./desksetup --theme dark-forest --json
```

Final transition/result:

- `ok: true`, `status: applied`, active theme `dark-forest`, transition
  `20261231T013924Z-30484aec`, applied `2026-12-31T01:39:25Z`, transition
  content digest
  `903f2ad2eb86c8e509a8b8255f496d5252280ba17f1918ec85b12197ed063e43`.
- `kde-plasma` update: 1 replacement (`contents/code/main.js`, adding the
  interactive move/resize guard), 0 creates/removes/conflicts, 25 unchanged;
  post-deploy verification `3/3` files and `23/23` settings, `managed-ok`;
  package digest
  `5c1c48457367269c0b49b5839dcf0cba15ded282b67650ac28e5dfef9f3e08d5`;
  source manifest SHA-256
  `4619c5ea77edff1f0b67edae92b93fac1ac5ddb0311cb58eb15bb72d1ca3a473`.
- Pre-change recovery point for `kde-plasma`: backup
  `20261231T013924Z-theme-pre-change-20261231T013924Z-30484aec`, 26 entries
  (3 files + 23 settings), content digest
  `50453e0822a0d5071d97278f0acd4bbc476e0e5858fdc31640fc71ddbbbe6d56`,
  previous package digest
  `f09f3a363fd3ddf890afd2c102c1179909df88c354bf58677d06db643dda74f1`;
  backup verification passed; restore dry-run planned 1 replacement
  (`main.js`), 25 unchanged, 0 conflicts and no side effects.
- Earlier integration transition `20261231T012950Z-db06c2b2` (applied
  `2026-12-31T01:29:50Z`) created the three effect files and replaced the
  expressive keys, moving the domain to 23 keys + 3 files; its pre-change
  backup (27 entries) also verified/restored cleanly.
- Neighboring domains in the final transition were verified: `topbar`
  unchanged 45/45 (backup digest `9c351626314a670486ff8c9c18ba11f8fd983907e940a58520a19c27e5cbc671`);
  `kde-appearance` unchanged 105 files + 5 keys (186 entries, backup
  `e82e7ae075b18155b6ec5e62c8d719307c346810b2b0217309c89ce8f5ad4125`);
  `dolphin` unchanged 4 files + 24 keys (28 entries, backup
  `e2452668eb422af06f1cb798caa7c6e315acdfd91ac32d6f6013b0727d76375a`);
  `ghostty` unchanged 1 file (backup
  `d7b0d47550d225f8c192469db2920ac4d1fafa20109dafd4117d91000aff6c10`);
  `dock` rebuilt only its known non-bit-reproducible generated plugin `.so`
  (backup digest
  `77217ce9d27876f5a0969119b22d0ae1dd8fb0177c248dde5ce158d0ec464743`).
  All domain backup verifications and restore dry-runs passed; no full live
  config copies are stored in backups.
- Live activation used the native `/KWin reconfigure` method and
  `org.kde.kwin.Effects` `loadEffect`/`unloadEffect`/`reconfigureEffect` D-Bus
  methods; no KWin/Plasma service restart, logout/login, package operation or
  unrelated service change was required. Rollback using `./desksetup
  --restore --json` or the verified pre-change backup restores the exact
  pre-final-build state; restoring the `20261231T010023Z` backup returns the
  prior expressive configuration.

## 6. Technical validation and runtime evidence

Validation used the final deployed configuration with live KWin effects
reloaded; window captures were 1920×1080 at 60 fps on the existing Intel/NVIDIA
hybrid session. Metrics come from frame analysis and KWin scripting state
probes; they are technical evidence, not a claim of subjective visual
acceptance.

- **Automated checks**: full repository suite **18 modules / 151 tests, 0
  failures**, including manifest file allowlist/rollback, motion-selection/
  reduced-motion/documentation invariants and all existing Top Bar, KDE
  appearance, Dolphin, Dock, Ghostty, theme-manager and CLI suites.
  `kde-plasma` stage validation passed (`3` files, `23` settings); final
  status/verification across all six domains was `managed-ok` (`topbar` 45/45,
  `kde-appearance` 105 files + 76 symlinks + 5/5 keys, `dolphin` 4 files +
  24/24 keys, `kde-plasma` 3 files + 23/23 keys, `dock` 2/2 files, `ghostty`
  1/1 file).
- **Meta+Arrow key chords (actual injected key events)**: Meta+Left, Meta+Right,
  Meta+Up, Meta+Down produced all halves and all four corners
  (`left 0,32,960×1048`, `top-left 0,32,960×524`,
  `bottom-left 0,556,960×524`, `right 960,32,960×1048`,
  `top-right 960,32,960×524`, `bottom-right 960,556,960×524`). Frame analysis
  found 11–13 transition frames per move (~183–217 ms against the 220 ms
  target), continuous travels with no single-frame teleport, and zero
  framebuffer warnings.
- **Native snapped/maximized/fullscreen paths**: maximize from normal and from
  snapped, restore to normal, snapped right from maximized, maximize from
  snapped right each measured 13–14 frames (~217–233 ms) and ended at the
  correct geometry/maximize state. Fullscreen enter/exit previously verified
  15–16 frames with no leftover layer; native hand-off remains active in the
  final effect.
- **Custom minimize/restore**: final capture showed travel between the window
  and Dock icon over 10 visible frames (~167 ms before opacity completes) with
  no Blur-role forcing; state settled `min=true` then `min=false active=true`
  at original `639,329,642×453`. Rapid 3-cycle minimize/restore and Dolphin
  minimize/restore settled correctly; zero `Failed to create an offscreen
  framebuffer` or `GL_FRAMEBUFFER_INCOMPLETE_ATTACHMENT` warnings.
- **Rapid successive snaps**: five Quick Tile commands 60 ms apart (Left,
  Right, Top, Bottom, Left) formed one continuous 28-frame (~467 ms) frame run
  with no jump, ending at left half `0,32,960×1048`; no stuck animation.
- **Interactive move/resize**: final capture showed Meta+drag move following
  pointer continuously across 33 frames (~550 ms) and settling immediately at
  `839,429,642×453`; Meta+right-drag resize ended at `839,429,742×503` with no
  trailing animation. Dragging a snapped-left window away restored normal
  `642×453` at the drag position.
- **Mixed window types/sizes**: QML 320×220, 1200×800, 320×160 tool window,
  Dolphin, GTK `zenity` dialog (536×240 frame) and XWayland `xmessage`
  (178×85 frame) opened/closed and snapped cleanly with active state/decoration
  preserved; zero new framebuffer warnings.
- **Reduced motion**: with `kwinrc [KDE] AnimationDurationFactor=0` and reload,
  capture showed single-frame changes for snap, minimize/restore and native
  effects with no intermediate animation; zero warnings. Restoring the exact
  deployed `kwinrc` and reloading returned intermediate frames; final config
  verification remained `3/3` files + `23/23` settings.
- **Compositor/GPU stability**: `org.kde.kwin.Compositing` remained active
  (`gl2`, EGL, OpenGL ES 3.2 Mesa Intel UHD, no software renderer);
  `nvidia-smi` remained operational with RTX 3050 driver `620.85.02`. No
  driver, PRIME, kernel, compositor backend or NVIDIA service change occurred;
  no crash, freeze, flicker/trail artifact or stuck animation was observed.
  Pre-existing background `Failed to allocate a graphics buffer for a swapchain`
  log lines continued independently of this change.

## 7. Acceptance and future extensions

- **Technical validation**: complete for the operations listed above; manual
  visual acceptance by the user is still pending and is not implied by tests or
  captures. The custom effect intentionally uses linear size/translation
  interpolation with OutCubic easing rather than perspective, warp, bounce or
  overshoot; manual aesthetic acceptance remains open.
- **Not provided by KWin 6.8.4 natively**: generic snap/tile geometry animation
  and configurable duration for Maximize/Fullscreen. The original
  `darkforestgeometry` effect fills the geometry/minimize gap with a small
  MIT-licensed KWin scripted effect instead of external automation or fragile
  input injection; future KWin versions adding native geometry animation or
  accessibility motion preference integration can replace it while keeping the
  same managed policy.

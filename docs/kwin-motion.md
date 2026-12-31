# KWin Window Motion & Animation System

Status: **Close-animation refinement deployed through the Dark Forest theme
manager on 2026-12-31** (final transition `20261231T055852Z-4fcc5f1f`, applied
`2026-12-31T05:58:53Z`). Only closing motion changed: the accepted opening
animation, `darkforestgeometry` snapping/minimize/restore behavior, maximize,
fullscreen, desktop and popup effects remain in place. This supersedes the
restrained/geometry baseline transitions `20261231T013924Z-30484aec` and
`20261231T012950Z-db06c2b2`, the rejected expressive Magic Lamp refinement
(`20261231T010023Z-5c071c54`), and the first restrained native deployment
(`20261231T002336Z-d3a09b77`). Technical validation is recorded below; manual
visual acceptance of the refined close is not claimed and remains pending.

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

The accepted design restores the earlier restrained baseline (`49aff19`) and
uses one original scripted effect for geometry/minimize gaps plus a minimal
managed override of the native KWin Scale effect for the close-only refinement.
KWin 6.8.4's Scale effect schema exposes only one shared `Duration` for both
open and close, so changing native `Duration` cannot shorten closing without
also changing opening. The managed Scale override keeps the upstream opening
path unchanged and adds a separate close-only duration and easing. No new
effect id is introduced: the user-level package overrides the existing `scale`
effect package at `kwin/effects/scale/`. The intermediate expressive direction
(Scale `340 ms` `0.82/0.84`, Magic Lamp `320 ms`, Slide gaps `96/48`) remains
rejected.

### Effect configuration

| Effect / group | Setting | Value | Reason |
|---|---|---:|---|
| `[Plugins]` | `scaleEnabled` | `true` | Restrained 2D window open/close (managed Scale override for close refinement) |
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
| `[Effect-scale]` | `Duration` | `200` | Preserve the existing 200 ms opening animation and default close fallback (scaled by global speed) |
| `[Effect-scale]` | `CloseDuration` | `180` | Close-only 180 ms refined fade (scaled by global speed) |
| `[Effect-scale]` | `InScale` | `0.94` | Preserve the restrained 94% opening scale |
| `[Effect-scale]` | `OutScale` | `0.975` | Refine closing to a subtle 97.5% scale (2.5% shrink) |
| `[Effect-slide]` | `HorizontalGap` | `0` | Restore seamless horizontal desktop sliding |
| `[Effect-slide]` | `VerticalGap` | `0` | Restore seamless vertical desktop sliding |
| `[Effect-slide]` | `SlideBackground` | `true` | Slide the desktop background coherently |
| `[Effect-darkforestgeometry]` | `Duration` | `220` | 220 ms geometry and minimize/restore duration (scaled by global speed) |

### Managed effect packages

The `kde-plasma` domain manages two effect packages (8 files total):

**`darkforestgeometry`** — original MIT-licensed three-file package under
`kwin/effects/darkforestgeometry/`:

- `metadata.json` — `KWin/Effect` KPackage metadata, id
  `darkforestgeometry`, `EnabledByDefault: false`.
- `contents/config/main.xml` — KConfigXT schema for `Duration` (default 220).
- `contents/code/main.js` — `DarkForestGeometryEffect` implementation.

**`scale`** — minimal modified-upstream GPL-2.0-or-later package under
`kwin/effects/scale/` overriding the installed KWin 6.8.4 Scale effect:
- `metadata.json` — upstream Scale metadata retained unchanged (id `scale`,
  same name/category/exclusive group; no additional effect).
- `contents/config/main.xml` — upstream schema extended only with
  `CloseDuration` (default 0 meaning fall back to `Duration`).
- `contents/ui/config.ui` — upstream config UI with one added
  `CloseDuration` row.
- `contents/code/main.js` — upstream Scale implementation with only the close
  path changed: `CloseDuration` (180 ms managed) and `OutQuad` easing; the
  `slotWindowAdded` opening path, blacklist, forced roles and all width/height
  thresholds are unchanged.
- `LICENSE` — verbatim GNU GPL version 2 license text; upstream copyright/SPDX
  header (`Vlad Zahorodnii`, `GPL-2.0-or-later`) preserved.

Behavior of the `darkforestgeometry` scripted effect (unchanged by close refinement):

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

Behavior of the close-only Scale override:

- **Opening untouched**: still runs upstream `slotWindowAdded` with
  `Duration=200`, `InScale=0.94`, `OutCubic`, opacity `0 → 1`, identical
  eligibility and forced blur/background-contrast roles.
- **Closing refined**: `slotWindowClosed` uses `CloseDuration=180`,
  `OutQuad` easing, scale `1.0 → 0.975` and opacity `1 → 0`; it still cancels
  an in-flight opening animation and uses the same forced roles/cleanup.
- **Reduced motion**: both durations use `animationTime(...)`;
  `AnimationDurationFactor=0` collapses close/open to the 1 ms floor.

### Durations, easing and amplitude

- **Open (unchanged)**: Scale, `200 ms`, OutCubic scale `0.94 → 1.0` + opacity.
- **Close (refined)**: Scale override, `180 ms`, OutQuad scale `1.0 → 0.975`
  + opacity `1 → 0`; subtle 2.5% shrink, no motion toward Dock/edges, no
  overshoot/elastic/bounce, no warp/deformation.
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
| Window open | Scale (`200 ms`, OutCubic, `InScale=0.94`) | Unchanged accepted opening path; final capture measured 12 frames (~200 ms) and matches prior opening. |
| Window close | Managed Scale override (`180 ms`, OutQuad, `OutScale=0.975`) | Smooth restraint fade with subtle 2.5% shrink; final captures measured 10–11 visible frames (~167–183 ms) on normal, maximized and snapped windows; no flicker/trails. |
| Minimize / restore | Custom `darkforestgeometry` (`220 ms`, InCubic/OutCubic, Dock icon target) | Unchanged; smooth spatial travel to/from Dock icon; zero framebuffer warnings; verified QML and Dolphin windows. |
| Decorated dialogs / tool windows | Scale override open/close; custom geometry/minimize paths | Verified QML, Dolphin, GTK `zenity` dialog and XWayland `xmessage`; all close cleanly with refined fade. |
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
motion: the Scale override's `animationTime(200)` and `animationTime(180)`,
native Maximize/Fullscreen/FadingPopups/SlidingPopups durations, and the custom
effect's `animationTime(220)` all collapse to the 1 ms floor; Slide snaps
immediately. On this installed build the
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

Repository resources for the final close-refined state:

- `configurations/kde-plasma/resources/manifest.json` — 24 declarative keys
  (19 KWin motion flags/options including `CloseDuration` + 4 decoration keys
  + 1 Plasma Style selection) and 8 managed effect files (3 original
  `darkforestgeometry` + 5 modified-upstream `scale` including its license
  text).
- `configurations/kde-plasma/resources/effects/darkforestgeometry/metadata.json`
  — SHA-256 `f38c3ee62fb2bb9846320ce5e36daaf84c9d4dbf786aacba19729299f6d47166`
  (432 bytes).
- `configurations/kde-plasma/resources/effects/darkforestgeometry/contents/config/main.xml`
  — SHA-256 `f5c81e0fe9939b40cf8a6a3dd08f37e2b24814504311a5173f8cca765f4d347a`
  (506 bytes).
- `configurations/kde-plasma/resources/effects/darkforestgeometry/contents/code/main.js`
  — SHA-256 `ce21ab150ac428a927319840c598e4ca7ac9f1e8fa0cf615882c2a93ef7b1263`
  (12554 bytes); unchanged.
- `configurations/kde-plasma/resources/effects/scale/metadata.json` — SHA-256
  `c78cae39bf0c6f87f5dee93cf76600d67f1d830bb1aecfd5de834a08e542fca5`
  (9357 bytes).
- `configurations/kde-plasma/resources/effects/scale/contents/config/main.xml`
  — SHA-256 `a0394a697aa6a3b6c14102d4970fde73ed3db2ce17c3922207fad0024bc7db30`
  (744 bytes).
- `configurations/kde-plasma/resources/effects/scale/contents/ui/config.ui` —
  SHA-256 `851195cdb40c0cb799095344ff938d48b64bd8c941c62a279c3f08971f66153f`
  (3389 bytes).
- `configurations/kde-plasma/resources/effects/scale/contents/code/main.js` —
  SHA-256 `29faaee9ce9e16c9b54959904890f04eef0e982f1ccaca11245ad38317d10746`
  (5826 bytes).
- `configurations/kde-plasma/resources/effects/scale/LICENSE` — SHA-256
  `b58671fb4d9e9efeb9a6af1bdba02e61ac69af654855b45a372efe8f52413f83`
  (17277 bytes).
- `tools/desksetup/domains/kde_plasma.py` — approved 24-key set, exact
  eight-file allowlist/validator with per-file origin/license checks, and
  file-aware backup/verify reporting.
- `docs/kde-plasma.md`, `docs/kwin-motion.md`, `docs/cli.md`,
  `docs/gtk-appearance-audit.md`, `docs/kde-gtk-integration.md`,
  `configurations/kde-plasma/README.md`, `README.md` — updated selection,
  files, licensing, deployment and evidence.
- `tests/kde_plasma/test_kde_plasma.py`,
  `tests/kde_gtk/test_kde_gtk_integration.py`,
  `tests/themes/test_theme_transitions.py` — updated isolated lifecycle,
  manifest/file/licensing, docs and ownership expectations.

Live files changed by deployment:

- `kwinrc`: `[Effect-scale] OutScale=0.96 → 0.975`; created
  `[Effect-scale] CloseDuration=180`; `Duration=200` and `InScale=0.94`
  unchanged. All other managed/unrelated `kwinrc` content preserved;
  decoration keys and `plasmarc [Theme] name=DarkForest` unchanged.
- Created 5 managed upstream-modified Scale files under
  `<target-root>/kwin/effects/scale/` with mode `0644` (metadata, config
  schema, config UI, main.js, LICENSE). The 3 accepted
  `kwin/effects/darkforestgeometry/` files remain byte-identical.
- `kdeglobals`, Top Bar, Dock QML, Plasma Style, Dolphin, Ghostty, GTK,
  panel/widget/activity/applet layout and hardware state were not modified. No
  full KDE config files were copied.
- Live deployed `kwinrc` SHA-256:
  `252fb839ab3841bd20c74e874ef013db0165d57b1f4e7bd38f1d25a178bde845`
  (normal motion; no `AnimationDurationFactor` override present).

Deployment used only the established public theme workflow:

```sh
./desksetup --theme dark-forest --json
```

Final transition/result:

- `ok: true`, `status: applied`, active theme `dark-forest`, transition
  `20261231T055852Z-4fcc5f1f`, applied `2026-12-31T05:58:53Z`, transition
  content digest
  `6dbfbab674e35ac8c059bdcb749b8d6400257cec50d947a23105c2cb6032f5b3`.
- `kde-plasma` update: 6 creates (5 Scale effect files +
  `kwinrc [Effect-scale] CloseDuration`), 1 replacement
  (`OutScale=0.96 → 0.975`), 0 removes, 0 conflicts, 25 unchanged; post-deploy
  verification `8/8` files and `24/24` settings, `managed-ok`; package digest
  `a1a8faff8afbc5bdccbe5bf7761f2204bec61bad8cb5c66146bde97eccc1cb95`;
  source manifest SHA-256
  `f65c56fce2532239231188079d8f049c0b67069045101201bfa68f2771d63d0d`.
- Pre-change recovery point for `kde-plasma`: backup
  `20261231T055852Z-theme-pre-change-20261231T055852Z-4fcc5f1f`, 32 entries
  (8 files + 24 settings), content digest
  `ffec725f9e55495606170b530f20bd1f2b8b43c25fd938bc5310e8ddc392591a`,
  previous package digest
  `5c1c48457367269c0b49b5839dcf0cba15ded282b67650ac28e5dfef9f3e08d5`;
  backup verification passed; restore dry-run planned 1 replacement
  (`OutScale`), 6 removals (5 Scale files + `CloseDuration`), 25 unchanged,
  0 conflicts and no side effects.
- Earlier accepted transitions remain recorded: `20261231T013924Z-30484aec`
  (restrained baseline + finalized geometry effects), `20261231T012950Z-db06c2b2`
  (first geometry integration), `20261231T010023Z-5c071c54` (rejected
  expressive), and `20261231T002336Z-d3a09b77` (initial restrained). Their
  backups verified/restored cleanly.
- Neighboring domains in the final transition verified: `topbar` unchanged
  45/45 (backup digest
  `310da00b056165965901dd9e6edc458bcfc4e8d98e9665a2c94fcc574562f496`);
  `kde-appearance` unchanged 105 files + 5 keys (186 entries, backup
  `e119a9a24c8e7c6e9d8252961d0c9bae0b58f34936141aaa3a8a0dd3813979d9`);
  `dolphin` unchanged 4 files + 24 keys (28 entries, backup
  `10f1fb934d82ffe0189716a8e428f727cff6dd731b9d8089a19e52ca6992e834`);
  `ghostty` unchanged 1 file (backup
  `ace7248ac411d8754dd581af9ce4b982aeac3b89e7fb99bbfd9ebbe78dd3f7eb`);
  `dock` rebuilt only its known non-bit-reproducible generated plugin `.so`
  (backup digest
  `8a43de65139e7c73521287826a0c029199e181e2283fae1312865dc205163e9f`).
  All domain backup verifications and restore dry-runs passed; restore dry-run
  for `kde-plasma` had no side effects.
- Live activation used `/KWin reconfigure` and `org.kde.kwin.Effects`
  `loadEffect`/`reconfigureEffect` D-Bus methods; no KWin/Plasma service
  restart, logout/login, package operation or unrelated service change was
  required. Rollback using `./desksetup --restore --json` or the verified
  pre-change backup restores the exact prior geometry configuration.

## 6. Technical validation and runtime evidence

Validation used the final deployed configuration with live KWin effects
reloaded; window captures were 1920×1080 at 60 fps on the existing Intel/NVIDIA
hybrid session. Metrics come from frame analysis and KWin scripting state
probes; they are technical evidence, not a claim of subjective visual
acceptance.

- **Automated checks**: full repository suite **18 modules / 151 tests, 0
  failures**, including manifest file allowlist/licensing/rollback,
  close-only motion selection, documentation invariants and all existing Top
  Bar, KDE appearance, Dolphin, Dock, Ghostty, theme-manager and CLI suites.
  `kde-plasma` stage validation passed (`8` files, `24` settings); final
  status/verification across all six domains was `managed-ok` (`topbar` 45/45,
  `kde-appearance` 105 files + 76 symlinks + 5/5 keys, `dolphin` 4 files +
  24/24 keys, `kde-plasma` 8 files + 24/24 keys, `dock` 2/2 files, `ghostty`
  1/1 file).
- **Close refinement (final deployed build)**: QML normal close (`640×420`
  client) configured `180 ms` with `OutQuad` and `OutScale=0.975`; capture
  showed monotonic fade/scale over 10–11 visible frames (~167–183 ms to visual
  disappearance at 60 fps), subtle bbox/shape shrink with no bounce, warp,
  movement toward Dock/edges, flicker or trails. Maximized close and snapped
  left-half close showed the same ~10-frame refined fade (`193–203` energy tail
  frames `164–174` / `163–174`) and clean disappearance. No additional effect or
  dependency was introduced; the same `scale` effect id is used.
- **Opening preserved**: final capture measured the unchanged opening path at
  12 frames (~200 ms), OutCubic with `InScale=0.94`; source comparison shows
  `slotWindowAdded`, blacklist, eligibility, forced roles, duration and scale
  handling unchanged.
- **App-type coverage**: Dolphin (KDE/Qt), GTK `zenity` dialog (536×240 frame)
  and XWayland `xmessage` (214×85 frame) all closed with the refined fade; no
  flicker/trails or leftover windows; frame tails showed smooth energy decay
  over ~10 frames. QML tool windows and normal/maximized/snapped states also
  verified.
- **Geometry transitions preserved**: actual injected Meta+Left/Right/Up/Down
  chords produced all halves and four corners with 11–13 transition frames
  (~183–217 ms), continuous travel and zero warnings; final `darkforestgeometry`
  files are byte-identical. Rapid 5-command snap run formed one continuous
  29-frame (~483 ms) motion ending at left half `0,32,960×1048`; no damaged
  geometry path.
- **Minimize/restore preserved**: final capture showed unchanged custom travel
  to/from the Dock icon over 10 visible frames (~167 ms), settling
  `min=true` → `min=false active=true` at `639,329,642×453`; zero framebuffer
  warnings. Maximize/restore/snapped-maximize remained native at ~233–250 ms and
  fullscreen/desktop/popup effects were not modified.
- **Rapid/interference checks**: closing during the opening transition and
  closing mid-snap both completed cleanly; a follow-up open/close settled
  normally at `639,329,642×453` with no stuck animation, leftover window or
  warnings.
- **Reduced motion**: with `kwinrc [KDE] AnimationDurationFactor=0` and reload,
  close capture showed a single-frame disappearance (frame 91→92) with no
  intermediate fade and zero warnings; restoring the exact deployed `kwinrc`
  and reloading returned the refined multi-frame close. Final verification
  remained `8/8` files + `24/24` settings.
- **Warning/artifact check**: zero `Failed to create an offscreen framebuffer`
  and `Invalid framebuffer status: GL_FRAMEBUFFER_INCOMPLETE_ATTACHMENT`
  warnings during the final close, app-type, geometry, rapid and reduced-motion
  runs. No KWin crash, freeze, flicker, trail, ghost layer or leftover test
  window was observed.
- **Compositor/GPU stability**: compositor remained active OpenGL ES (`gl2`,
  EGL, Mesa Intel UHD Graphics); no driver, PRIME, kernel, compositor backend
  or NVIDIA service change occurred. Pre-existing unrelated swapchain log
  lines continued independently.

## 7. Acceptance and future extensions

- **Technical validation**: complete for close refinement and regression
  coverage above; manual visual/aesthetic acceptance of the refined close is
  still pending and is not implied by tests or captures. The accepted opening
  and geometry/minimize behavior were preserved, and the close uses restrained
  2D fade/scale with `OutQuad` easing and no overshoot.
- **Not provided by KWin 6.8.4 natively**: separate close duration in the stock
  Scale schema, generic snap/tile geometry animation, and configurable duration
  for Maximize/Fullscreen. The managed Scale override covers the close-only
  gap with the same effect id; the original `darkforestgeometry` effect covers
  geometry/minimize. Future KWin versions adding native separate close timing
  or geometry animation can replace these managed overrides while keeping the
  same policy.

# KWin Window Motion & Animation System

Status: **Implemented and deployed through the established Dark Forest theme
manager on 2026-12-31** (transition `20261231T002336Z-d3a09b77`, applied
`2026-12-31T00:23:36Z`). Technical validation is recorded below; subjective
visual acceptance is not claimed and remains pending.

This is a native KWin window-management refinement. It does not change the
Dark Forest Top Bar, Top Bar motion, Dock QML, Plasma Style, Aurorae
decoration, Dolphin, Ghostty, GTK, graphics drivers, PRIME configuration,
kernel parameters, packages, or NVIDIA services.

## 1. Installed-environment audit

Read-only inspection of the live environment before changes:

- **Versions**: KDE Plasma `6.8.4`, KWin `6.8.4`, Qt `6.12.1`, Wayland
  session, `kwin 6.8.4-3.1`, `plasma-workspace 6.8.4-1.1`,
  `plasma-desktop 6.8.4-1.1`, `libplasma 6.8.4-1.1`.
- **Compositor**: active OpenGL ES compositor (`gl2` D-Bus property, EGL,
  OpenGL ES 3.2 Mesa Intel UHD Graphics TGL GT1) with the Blur effect active.
- **Hybrid graphics**: Intel UHD Graphics (`i915`) and NVIDIA GeForce RTX
  3050 Laptop GPU (`nvidia` driver `620.85.02`) present; `nvidia-smi` showed
  active KWin and Discord contexts on the NVIDIA GPU while KWin rendered on the
  Intel GPU. No driver, PRIME, kernel, or service changes were made.
- **Decoration**: `org.kde.kwin.aurorae.v2` / `__aurorae__svg__DarkForest`
  preserved; `Tiny` border, empty left buttons, `IAX` right buttons, Dark Forest
  color scheme and DarkForest Plasma Style preserved.
- **Baseline `kwinrc`**: `[Plugins] glideEnabled=true`,
  `magiclampEnabled=true`, `scaleEnabled=false`, `squashEnabled=false`.
  Default-loaded effects included maximize, fullscreen, slide, slidingpopups,
  fadingpopups, blendchanges, dimscreen, dialogparent, windowaperture, blur and
  others; no `[Effect-*]` overrides, no custom KWin scripts, no window rules
  (`kwinrulesrc` absent).
- **Available native effects in KWin 6.8.4** (from installed
  `/usr/share/kwin/effects` metadata/config schemas and
  `/usr/share/kwin/builtin-effects`):
  - Open/close exclusive group: `scale` (scripted, configurable `Duration`,
    `InScale`, `OutScale`, OutCubic open / InCubic close with opacity),
    `glide` (native C++, configurable 3D rotation/distance/opacity),
    `fade` (scripted opacity fade).
  - Minimize exclusive group: `squash` (scripted 2D size/translation/opacity,
    InCubic minimize / OutCubic restore, hard-coded `animationTime(250)`),
    `magiclamp` (native C++ curved warp, configurable duration, linear
    timeline).
  - Maximize exclusive group: `maximize` (scripted geometry size/translation
    OutCubic + crossfade, hard-coded `animationTime(250)`, no option schema).
  - Fullscreen exclusive group: `fullscreen` (scripted geometry size/position
    OutCubic + crossfade, hard-coded `animationTime(250)`, no option schema).
  - Desktop switching exclusive group: `slide` (native C++ spring
    mass-spring-damper, configurable `HorizontalGap`, `VerticalGap`,
    `SlideBackground`; spring constant `300 / animationTimeFactor`, damping
    ratio `1.1`), `fadedesktop`.
  - Other effects: `fadingpopups` (scripted popup/menu fade; hard-coded
    150 ms linear in / 600 ms OutQuart out), `slidingpopups` (native Wayland
    slide, configurable `SlideInTime`/`SlideOutTime`, default 200 ms),
    `wobblywindows`, `windowaperture`, `sheet`, `fallapart`, etc.
- **Native reduced-motion mechanism**: KWin 6.8.4's effect code has no
  `Qt.styleHints.accessibility.motionPreference` hook. Its native effects honor
  the global animation-speed factor `AnimationDurationFactor`; value `0`
  ("Instant") reduces `animationTime(...)` durations to the 1 ms floor and the
  Slide spring treats infinite spring constant as an immediate snap. In this
  installed KWin 6.8.4 build, `Options` reads the factor from
  `kwinrc [KDE] AnimationDurationFactor`; a `kdeglobals [KDE]`-only value was
  verified not to alter effect durations, while `kwinrc` value `0` plus reload
  did. The key is intentionally not managed by the theme so it remains an
  accessible user preference rather than theme drift.
- **Limitations identified before implementation**:
  - KWin 6.8.4 has no native generic effect for interactive move/resize
    motion, arbitrary geometry interpolation, quick-tile/snap geometry
    changes, moving windows between outputs, or moving a window to another
    virtual desktop. These operations remain immediate/direct by native KWin
    design; adding a custom script/effect was rejected as a fragile workaround.
  - Maximize, fullscreen, squash, fadingpopups and slidingpopups have no
    duration option in their installed schemas; only `scale`, `glide`,
    `magiclamp` and `slide` expose supported options.
  - The Dark Forest task manager publishes task icon geometry with zero width
    (observed `846,1036,0x36`). KWin Squash requires non-zero width/height and
    therefore falls back to the window center for its 2D scale/fade target.

## 2. Selected native effects and configuration

All motion keys are managed by the keys-only `kde-plasma` domain in
`configurations/kde-plasma/resources/manifest.json` (21 reviewed keys total,
including the original 9 decoration/Plasma Style keys). No files are bundled
and no full KDE configuration files are stored.

| Effect / group | Setting | Value | Reason |
|---|---|---:|---|
| `[Plugins]` | `scaleEnabled` | `true` | Restrained 2D open/close motion |
| `[Plugins]` | `glideEnabled` | `false` | Disable Glide 3D tilt/travel and reduced opacity |
| `[Plugins]` | `squashEnabled` | `true` | Cubic minimize/restore scale+fade |
| `[Plugins]` | `magiclampEnabled` | `false` | Disable curved Magic Lamp warp |
| `[Plugins]` | `maximizeEnabled` | `true` | Native maximize/restore geometry animation |
| `[Plugins]` | `fullscreenEnabled` | `true` | Native fullscreen geometry animation |
| `[Plugins]` | `slideEnabled` | `true` | Native virtual-desktop sliding transition |
| `[Plugins]` | `slidingpopupsEnabled` | `true` | Keep native sliding popup/notification effect |
| `[Plugins]` | `fadingpopupsEnabled` | `true` | Keep native popup/menu fade effect |
| `[Plugins]` | `wobblywindowsEnabled` | `false` | Keep move/resize stable without wobble/bounce |
| `[Effect-scale]` | `Duration` | `200` | 200 ms scale+fade open/close (still scaled by global animation speed) |
| `[Effect-scale]` | `InScale` | `0.94` | Restrained 94% opening scale (default was 80%) |
| `[Effect-scale]` | `OutScale` | `0.96` | Restrained 96% closing scale (default was 80%) |
| `[Effect-slide]` | `HorizontalGap` | `0` | Seamless horizontal desktop slide, no background gap |
| `[Effect-slide]` | `VerticalGap` | `0` | Seamless vertical desktop slide, no background gap |
| `[Effect-slide]` | `SlideBackground` | `true` | Desktop background slides with desktops |

### Durations and easing

- **Open**: Scale scripted effect, `200 ms`, `OutCubic` (decelerating) on
  scale `0.94 → 1.0` and opacity `0 → 1`.
- **Close**: Scale scripted effect, `200 ms`, `InCubic` on scale `1.0 → 0.96`
  and opacity `1 → 0`.
- **Minimize / restore**: Squash scripted effect, hard-coded `250 ms`,
  `InCubic` minimize (`1 → 0` opacity) and `OutCubic` restore, scaling and
  translating toward the published icon geometry (observed degenerate 0×36
  geometry falls back to window-center scale/fade).
- **Maximize / restore**: Maximize scripted effect, hard-coded `250 ms`,
  `OutCubic` size/translation plus `250 ms` OutCubic cross-fade. Not
  configurable in KWin 6.8.4.
- **Fullscreen / exit**: Fullscreen scripted effect, hard-coded `250 ms`,
  `OutCubic` size/position plus `OutCubic` cross-fade. Not configurable in
  KWin 6.8.4.
- **Virtual desktop switch**: Slide native spring (`springConstant = 300 /
  AnimationDurationFactor`, `dampingRatio = 1.1`, overdamped — no overshoot),
  seamless gap `0` horizontally and vertically; duration is not user
  configurable in KWin 6.8.4; observed desktop travel settled within roughly
  0.2–0.7 s depending on distance/direction.
- **Popup menus / tooltips / notifications**: existing native `fadingpopups`
  (150 ms fade-in linear, 600 ms OutQuart fade-out hard-coded) and
  `slidingpopups` (200 ms in/out default) kept enabled with defaults; no
  supported duration keys were changed and Top Bar/Dock animation code was not
  touched.

The selected effects use restrained 2D scale/translate/opacity and geometry
interpolation only: no bounce, elastic motion, overshoot, exaggerated 3D
perspective, continuous animation, or custom animation scripts.

## 3. Operation coverage and limitations

| Operation | Mechanism | Result |
|---|---|---|
| Window open / close | Native Scale (`200 ms`, OutCubic/InCubic, 94%/96%) | Animated 2D scale+fade; verified in captures. |
| Minimize / restore | Native Squash (`250 ms`, InCubic/OutCubic) | Animated 2D scale+fade; verified in captures (fallback to center due 0×36 icon geometry from task manager). |
| Decorated dialogs / tool windows | Scale for decorated managed windows; native fadingpopups for popup/utility surfaces | Verified with QML tool window, GTK zenity dialog and XWayland xmessage; all opened/closed cleanly. |
| Maximize / restore | Native Maximize (`250 ms` OutCubic) | Animated size+translation+crossfade; verified frame progression. |
| Fullscreen / exit | Native Fullscreen (`250 ms` OutCubic) | Animated size+position+crossfade; verified. |
| Normal move / resize | Native direct pointer tracking; Wobbly Windows disabled | Immediate, no latency/inertia; verified interactive move/resize geometry and state. |
| Snap left/right/top/bottom/corner | Native quick-tile geometry assignment (no generic geometry animation effect in KWin 6.8.4) | Immediate single-frame geometry change; verified all six tile positions and bottom-right corner state. |
| Restore from snapped geometry | Drag away detaches immediately (normal size restored); maximize then restore animates through Maximize effect | Verified drag detach to normal `642×453`; maximize/restore animated. |
| Snapped ↔ maximized | Maximize effect handles maximize state change | Animated from quarter-tile geometry to maximized and back to restore geometry; verified. |
| Geometry from window rules/layout changes | No native animation in KWin 6.8.4; no rules configured | Immediate; documented limitation, no fragile workaround added. |
| Dragging / moving windows | Direct pointer tracking, no inertia; Wobbly disabled | Immediate stable movement; no bounce. |
| Moving between screens | Single-output environment; no native transition in KWin 6.8.4 | Not runtime-tested across multiple outputs; documented limitation. |
| Moving a window between virtual desktops | Native per-window desktop assignment | Window moves to target desktop immediately; no spatial per-window transition. Verified move to Desktop 2/back and desktop switch. |
| Switching virtual desktops | Native Slide spring, gaps 0, background slides | Smooth seamless horizontal translation, overdamped (no overshoot); verified 1→2→1 and rapid switching. |
| Rapid repeated operations | Native cancel/retarget behavior in scale/squash/maximize/fullscreen/slide | Verified rapid maximize/restore, minimize/restore, snapping, desktop switching and move-while-another-window-opens/closes; final state correct, no stuck animations or leftover windows. |

Deliberately **not** animated: interactive move/resize, snapping/quick tiling
itself, direct untile-by-drag, arbitrary rule/layout geometry changes, window
moves between outputs/virtual desktops, and any continuous/idle motion. These
operations remain immediate rather than introducing timers, custom KWin
scripts, or forced geometry interpolation.

## 4. Reduced-motion configuration (native, reversible)

KWin 6.8.4 does not expose Qt's `motionPreference` to effects. Its native
`AnimationDurationFactor=0` ("Instant") mode disables/shortens nonessential
effect motion: Scale/Squash/Maximize/Fullscreen/FadingPopups/SlidingPopups
durations collapse to the 1 ms floor, and Slide's infinite spring constant
snaps immediately. On this installed build the effective key is `kwinrc
[KDE] AnimationDurationFactor` (tested; see audit). The key is intentionally
unmanaged so users can enable reduced motion without triggering theme drift.

Enable reduced motion and reload KWin live (no logout/restart required):

```sh
kwriteconfig6 --file kwinrc --group KDE --key AnimationDurationFactor 0
qdbus6 org.kde.KWin /KWin reconfigure
for e in scale squash maximize fullscreen slide slidingpopups fadingpopups; do
  qdbus6 org.kde.KWin /Effects org.kde.kwin.Effects.reconfigureEffect "$e"
done
```

Restore normal motion:

```sh
kwriteconfig6 --file kwinrc --group KDE --key AnimationDurationFactor 1
qdbus6 org.kde.KWin /KWin reconfigure
for e in scale squash maximize fullscreen slide slidingpopups fadingpopups; do
  qdbus6 org.kde.KWin /Effects org.kde.kwin.Effects.reconfigureEffect "$e"
done
```

(`--delete` instead of setting `1` restores the default normal factor.) This
configuration is separate from the theme deployment and reversible without
changing other settings.

## 5. Deployment, files, backup and rollback

Repository resources changed for this milestone:

- `configurations/kde-plasma/resources/manifest.json` — 21 declarative keys
  (16 KWin motion flags/options + 4 decoration keys + 1 Plasma Style selection).
- `tools/desksetup/domains/kde_plasma.py` — approved key set/validator and
  domain description updated for native window motion settings.
- `docs/kde-plasma.md`, `docs/kwin-motion.md`, `docs/cli.md`,
  `docs/gtk-appearance-audit.md`, `docs/kde-gtk-integration.md`,
  `configurations/kde-plasma/README.md`, `README.md` — ownership, configuration,
  reduced-motion, limitations and evidence documentation.
- `tests/kde_plasma/test_kde_plasma.py`,
  `tests/themes/test_theme_transitions.py`, `tests/themes/test_theme_cli.py`,
  `tests/kde_gtk/test_kde_gtk_integration.py` — updated isolated lifecycle,
  manifest, docs and ownership expectations; added motion selection/
  reduced-motion documentation invariants.

Live files changed by deployment:

- `kwinrc`: `[Plugins]` replaced `glideEnabled=true→false`,
  `magiclampEnabled=true→false`, `scaleEnabled=false→true`,
  `squashEnabled=false→true`; created `fadingpopupsEnabled=true`,
  `fullscreenEnabled=true`, `maximizeEnabled=true`, `slideEnabled=true`,
  `slidingpopupsEnabled=true`, `wobblywindowsEnabled=false`;
  created `[Effect-scale] Duration=200`, `InScale=0.94`, `OutScale=0.96`;
  created `[Effect-slide] HorizontalGap=0`, `VerticalGap=0`,
  `SlideBackground=true`. Existing `[org.kde.kdecoration2]` keys and all
  unrelated `kwinrc` content preserved unchanged.
- `plasmarc [Theme] name=DarkForest` unchanged. `kdeglobals`, Top Bar, Dock QML,
  Plasma Style, Dolphin, Ghostty, GTK, panel/widget/activity/applet layout and
  hardware state were not modified. No full KDE config files were copied.
- Live deployment config SHA-256 of deployed `kwinrc`:
  `5ad71f8c3b26d388906863ebedb03f336df05723f12b1d6e56109a4f4a6f2bc4`
  (normal motion; no `AnimationDurationFactor` override present).

Deployment used only the established public theme workflow:

```sh
./desksetup --theme dark-forest --json
```

Transition/result:

- `ok: true`, `status: applied`, active theme `dark-forest`, transition
  `20261231T002336Z-d3a09b77`, applied `2026-12-31T00:23:36Z`, transition
  content digest
  `6fd8ab8ebe38de3f6e9c42ee4b889b9cfbcc57cff8613fa0b8b17ab87a83c618`.
- `kde-plasma` update: 12 creates, 4 replacements, 0 removes, 0 conflicts,
  5 unchanged; post-deploy verification `21/21` settings, 0 files, `managed-ok`;
  package digest
  `35dd3657e8d3700a22d9f34c37fa103ce64efe9d7105c10071cab3f3070848f2`;
  source manifest SHA-256
  `cd784f600bbc37cda160fb032703bb6131cfa6d867afcaf9a7e19ca3237cf4c1`.
- Pre-change recovery point for `kde-plasma`: backup
  `20261231T002336Z-theme-pre-change-20261231T002336Z-d3a09b77`, 21 entries
  (0 files + 21 settings), content digest
  `c2f4e59f9e2e8eab1ed2b6130b910f8f033758862717d75794b0f0098bc8d896`,
  previous package digest
  `b86986afa20f64d35060a2da36ac8927e90b7b63842bb4c6eca4ac992e6f8dbe`;
  backup verification passed; restore dry-run planned 4 replacements,
  12 removals, 5 unchanged, 0 conflicts and no side effects.
- Other domains in the same transition were verified: `topbar` unchanged
  45/45 (backup digest `d62f1477c9d39a67a79d07721978ffebb3591b0504332df62f1e53264bd5f159`);
  `kde-appearance` unchanged 105 files + 5 keys (186 entries, backup
  `e64660c9312023dc7cc79d90eb4ad7f658ec9965dcd0b355b0dbbfc80a42dde6`);
  `dolphin` unchanged 4 files + 24 keys (backup
  `50bf19a780682468abd82fa847a3c3130402afff66d1b62075fc6f63337c4d99`);
  `ghostty` unchanged 1 file (backup
  `bd0a0e4ec10760233d8d719d8e82047c281f85a880a77ddf72d791e589b9fb30`);
  `dock` rebuilt only its known non-bit-reproducible generated plugin
  `.so` (backup digest
  `c1be20a039a8a45393d3c79ba0a831632a8e2161ca7adc3be21c186d1b3fd9df`).
  All domain backup verifications and restore dry-runs passed; no full live
  config copies are stored in backups.
- Live activation used the native `/KWin reconfigure` method and
  `org.kde.kwin.Effects` `loadEffect`/`unloadEffect`/`reconfigureEffect` D-Bus
  methods; no KWin/Plasma service restart, logout/login, package operation or
  unrelated service change was required. Rollback using `./desksetup
  --restore --json` or the verified pre-change backup returns the prior
  9-key motion configuration (4 replacements + 12 removals + 5 unchanged).

## 6. Technical validation and runtime evidence

Validation used the final deployed configuration with live KWin effects
reloaded; window captures were 1920×1080 at 60 fps on the existing Intel/NVIDIA
hybrid session. Metrics come from frame analysis and KWin scripting state
probes; they are technical evidence, not a claim of subjective visual
acceptance.

- **Automated checks**: full repository suite **18 modules / 151 tests, 0
  failures**, including the new isolated motion-selection/reduced-motion/
  documentation invariants and all existing Top Bar, KDE appearance, Dolphin,
  Dock, Ghostty, theme-manager and CLI suites. `kde-plasma` stage validation
  passed (`0` files, `21` settings); final status/verification across all six
  domains was `managed-ok` (`topbar` 45/45, `kde-appearance` 105 files +
  76 symlinks + 5/5 keys, `dolphin` 4 files + 24/24 keys, `kde-plasma` 21/21
  keys, `dock` 2/2 files, `ghostty` 1/1 file).

- **Open/close**: Scale open progressed over frames 51–61 (~200 ms configured;
  bounding width `608→640 px`, relative magenta energy `0.435→1.0`); close
  progressed over the final ~10 frames with shrinking scale/fade and settled to
  background. No intermediate cardinal jump or unfinished state.
- **Minimize/restore**: Squash capture showed a 250 ms-scale center
  shrink/fade and restore (restore visible width `268→640 px` across ~14
  frames, `233–250 ms`). Dismiss/restore of a real Dolphin window also
  completed and returned to normal geometry.
- **Maximize/restore**: captured width `640→1920 px` over frames 96–110
  (15 frames ≈ 250 ms); restore `1920→640 px` over frames 154–169 (≈267 ms);
  max/restore from bottom-right snap also animated to full and back to original
  `639,329,642×453` geometry.
- **Fullscreen/exit**: enter `640×420→1920×1040 px` (client region below top
  bar) over frames 210–224 (15 frames ≈ 250 ms); exit returned to
  `640×420` over frames 268–283 (≈267 ms), continuous frame sequence with no
  gap/leftover fullscreen layer.
- **Snapping**: Quick Tile Left (`0,32,960×1048`), Right, Top, Bottom, Top Left
  and Bottom Right (`960,556,960×524`) each changed in a single frame (native
  immediate geometry); Top Left gave `0,64,960×492` client capture. Dragging a
  left-snapped window away restored normal geometry
  `642×453`; maximize/restore transitions animated.
- **Move/resize**: interactive Window Move changed frame from
  `639,329,642×453` to `875.6,471.4,642×453`; interactive Window Resize changed
  size to `955×609`, ending with `move=false resize=false`; direct manipulation
  has no animation latency (Wobbly disabled).
- **Virtual desktops**: 1→2 moved the window smoothly off-screen left
  monotonically (x extent `1264→...→0`) with seamless desktop background
  translation; 2→1 moved it back monotonically to `x=640..1280` with no
  overshoot (damping ratio 1.1); rapid 8-switch sequence settled on Desktop 1
  with the window back at original position and active.
- **Mixed window types/sizes**: QML 320×220, 1200×800, 320×160 tool window,
  GTK `zenity` dialog (536×240 frame) and XWayland `xmessage` (184×85 frame)
  all opened/closed cleanly with active state/decoration preserved; no new
  errors in the journal during the mixed-type pass.
- **Rapid repeated state changes**: 6 rapid maximize/restore toggles
  (35 ms apart) settled at original `639,329,642×453`, `max=0`; 4 rapid
  minimize/restore cycles (30 ms) ended `min=false min=false active=true`;
  rapid snap sequence ended at bottom-right `960,556,960×524` and
  maximize/restore returned to original; moving the test window while a second
  window opened and was closed completed at `752.5,385.7,642×453` with second
  window gone; no stuck animation, ghost body, or leftover test process/window.
- **Reduced motion**: with `kwinrc [KDE] AnimationDurationFactor=0` and reload,
  capture showed single-frame jumps at frames 49 (open), 109 (maximize), 146
  (restore), 182 (minimize), 219 (restore), 255 (desktop 2), 291 (desktop 1)
  and 328 (close), with no intermediate animation frames. Restoring the exact
  deployed `kwinrc` and reloading returned normal 200/250 ms intermediate
  frames; final config verification remained `21/21` settings.
- **Compositor/GPU stability**: `org.kde.kwin.Compositing` remained
  `active: true`, `compositingPossible: true`, `compositingType: gl2`,
  `openGLIsBroken: false`, `supportedOpenGLPlatformInterfaces: egl`.
  `supportInformation` reported OpenGL ES 3.2 Mesa Intel UHD (EGL, EGL/GLES
  3.20) with no software renderer; `nvidia-smi` remained operational with the
  RTX 3050 driver `620.85.02` and active KWin/Discord contexts. No driver,
  PRIME, compositor backend, kernel, or NVIDIA service changes occurred; no
  KWin crash, freeze, flicker/trail artifact was observed in captured frame
  sequences or state probes.
- **Known KWin warning caveat**: during Squash minimize/restore of test windows
  (QML and Dolphin), KWin 6.8.4 logged three Blur warnings per animation
  (`Invalid framebuffer status: GL_FRAMEBUFFER_INCOMPLETE_ATTACHMENT` /
  `Failed to create an offscreen framebuffer`). Capture frames showed the
  animation completed cleanly without visible trail/flicker and the compositor
  stayed healthy; the warning correlates with Squash forcing the blur role
  while animating toward the task manager's degenerate 0×36 icon geometry.
  Eliminating it through supported configuration would require disabling Blur
  (breaking Dark Glass) or changing Dock icon geometry (outside scope), so it
  was left as a native KWin/build caveat rather than adding a fragile
  workaround. Pre-existing background `Failed to allocate a graphics buffer
  for a swapchain` log lines also continued independently of this change.

## 7. Acceptance and future extensions

- **Technical validation**: complete for the operations listed above; manual
  visual acceptance by the user is still pending and is not implied by tests or
  captures.
- **Not provided by KWin 6.8.4 natively**: generic snap/tile/resize/move/output
  transfer animation; these are explicitly documented rather than emulated with
  unsupported scripts. Future KWin versions adding native geometry effects or
  accessibility motion preference integration can map the same managed
  effect-selection policy to those capabilities.

# KWin Window Motion & Animation System

Status: **Refined and redeployed through the Dark Forest theme manager on
2026-12-31** (transition `20261231T010023Z-5c071c54`, applied
`2026-12-31T01:00:23Z`), superseding the first restrained native KWin motion
deployment (`20261231T002336Z-d3a09b77`). Technical validation is recorded
below; subjective visual acceptance is not claimed and remains pending.

This is a native KWin window-management refinement. It does not change the
Dark Forest Top Bar, Top Bar motion, Dock QML/behavior, Plasma Style, Aurorae
decoration, Dolphin, Ghostty, GTK, graphics drivers, PRIME configuration,
kernel parameters, packages, or NVIDIA services.

## 1. Installed-environment audit

Read-only inspection of the live environment before refinement:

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
- **First deployed motion baseline** (superseded by this refinement):
  Scale `Duration=200`, `InScale=0.94`, `OutScale=0.96`; Squash minimize
  (`250 ms` hard-coded); Slide gaps `0`; Glide/Magic Lamp/Wobbly disabled;
  Maximize/Fullscreen/Sliding Popups/Fading Popups default enabled.
- **Available native effects in KWin 6.8.4** (from installed
  `/usr/share/kwin/effects` metadata/config schemas and
  `/usr/share/kwin/builtin-effects`):
  - Open/close exclusive group: `scale` (scripted, `Duration`, `InScale`,
    `OutScale`; OutCubic open / InCubic close with opacity), `glide` (native
    C++, 3D rotation/distance/opacity, explicit Duration bypasses animation
    speed factor), `fade`.
  - Minimize exclusive group: `squash` (scripted 2D scale/translation/opacity,
    InCubic minimize / OutCubic restore, hard-coded `250 ms`), `magiclamp`
    (native spatial warp, configurable `AnimationDuration`, linear timeline).
  - Maximize exclusive group: `maximize` (scripted geometry size/translation
    OutCubic + crossfade, hard-coded `250 ms`, no option schema).
  - Fullscreen exclusive group: `fullscreen` (scripted geometry size/position
    OutCubic + crossfade, hard-coded `250 ms`, no option schema).
  - Desktop switching exclusive group: `slide` (native spring mass-spring-damper,
    `HorizontalGap`, `VerticalGap`, `SlideBackground`; spring constant
    `300 / animationTimeFactor`, damping ratio `1.1`), `fadedesktop`.
  - Other effects: `fadingpopups` (150 ms linear in / 600 ms OutQuart out
    hard-coded), `slidingpopups` (default 200 ms in/out), `wobblywindows`,
    `windowaperture`, `sheet`, `fallapart`, etc.
- **Native reduced-motion mechanism**: KWin 6.8.4 effect code has no
  `Qt.styleHints.accessibility.motionPreference` hook. Its native effects honor
  `AnimationDurationFactor`; value `0` ("Instant") reduces `animationTime(...)`
  durations to 1 ms and Slide's infinite spring constant snaps immediately. In
  this installed build `Options` reads the factor from
  `kwinrc [KDE] AnimationDurationFactor`; a `kdeglobals [KDE]`-only value was
  verified not to alter effect durations, while `kwinrc` value `0` plus reload
  did. The key remains intentionally unmanaged as a user accessibility
  preference.
- **Limitations**:
  - No native generic effect for interactive move/resize motion, arbitrary
    geometry interpolation, quick-tile/snap geometry changes, moving windows
    between outputs, or moving a window to another virtual desktop.
  - Maximize, fullscreen, squash, fadingpopups and slidingpopups have no
    duration option in installed schemas; only `scale`, `glide`, `magiclamp`
    and `slide` expose supported options.
  - Glide belongs to the open/close exclusive group (not minimize), and its
    explicit `Duration` value is returned without the global animation-speed
    factor, which conflicts with reduced-motion support for an expressive
    duration. Its open/close curves are InCurve (opening) / OutCurve (closing),
    opposite the requested smooth-open/controlled-close shape.
  - KWin Magic Lamp exposes only `AnimationDuration`; warp strength is not
    configurable. Its native warp is inherently curved and its timeline is
    linear.
  - The Dark Forest task manager publishes task icon geometry with zero width
    (observed `846,1036,0x36`). KWin Squash requires non-zero width/height and
    therefore falls back to the window center for its 2D scale/fade target.

## 2. Reassessment and candidate comparison

Candidates were deployed live via temporary native `kwinrc`/D-Bus effect
reconfiguration and captured at 1920×1080 / 60 fps; the pre-refinement
configuration was then restored before theme-manager deployment.

| Candidate | Open/close | Minimize/restore | Slide | Runtime observation |
|---|---|---|---|---|
| **Base (first deployment)** | Scale 200 ms, 0.94/0.96 | Squash 250 ms | gap 0 | Fade/scale barely perceptible; Squash collapses at window center (no spatial travel) and logs Blur framebuffer warnings; desktop motion subtle. |
| **A** | Scale 300 ms, 0.86/0.88 | Squash 250 ms | gap 56/32 | Clearer open/close scale with smooth deceleration; still restrained; Squash warnings and center fade remain. |
| **B** | Scale 340 ms, 0.82/0.84 | Squash 250 ms | gap 72/40 | Noticeably expressive window growth/shrink and stronger desktop travel; selected Scale/Slide amplitudes. |
| **M1** | Scale 320 ms, 0.84/0.86 | Magic Lamp 320 ms | gap 64/36 | Window visibly travels toward the task bar; open/close strong; **zero Squash framebuffer warnings**; selected minimize/restore approach. |
| **D1** | — | — | gap 64, `SlideBackground=false` | Windows slide over a static next-desktop wallpaper; rejected as less spatially coherent than whole-desktop slide. |
| **D2** | — | — | gap 96/48, `SlideBackground=true` | Whole desktops translate with a clearer gap/travel; selected Slide values. |
| **G (Glide test)** | Glide 320 ms, 2° tilt, travel 36, opacity 0.75/0.15 | — | — | Added visible 3D tilt/depth and opacity; rejected for unnecessary perspective/rotation, reversed easing curves, and reduced-motion incompatibility for explicit expressive durations. |

### Squash framebuffer warning investigation

Squash reproduced three Blur warnings per minimize and per restore
(`Invalid framebuffer status: GL_FRAMEBUFFER_INCOMPLETE_ATTACHMENT` /
`Failed to create an offscreen framebuffer`). Root cause: Squash forces
`WindowForceBlurRole` while animating window size toward the published task
icon geometry; the task manager publishes a degenerate `0×36` geometry, and
Squash falls back to window-center size `0×0` at the end of the animation,
causing Blur to attempt zero-size offscreen framebuffer allocation. The
warnings did not crash the compositor and captured frames completed cleanly,
but switching to native **Magic Lamp** avoids them completely: final
expressive runtime captures, rapid interactions, mixed-window tests and
reduced-motion tests logged **zero** `Failed to create an offscreen framebuffer`
warnings. Magic Lamp uses the published geometry point as its spatial target
without forcing the Blur role during the warp.

## 3. Selected native effects and configuration

All motion keys are managed by the keys-only `kde-plasma` domain in
`configurations/kde-plasma/resources/manifest.json` (22 reviewed keys total,
including the original 9 decoration/Plasma Style keys). No files are bundled
and no full KDE configuration files are stored.

| Effect / group | Setting | Value | Reason |
|---|---|---:|---|
| `[Plugins]` | `scaleEnabled` | `true` | Expressive 2D open/close motion |
| `[Plugins]` | `glideEnabled` | `false` | Disable 3D tilt/travel and reversed ease curves |
| `[Plugins]` | `squashEnabled` | `false` | Disable center-only Squash and its zero-size Blur warnings |
| `[Plugins]` | `magiclampEnabled` | `true` | Spatial minimize/restore travel toward the task bar |
| `[Plugins]` | `maximizeEnabled` | `true` | Native maximize/restore geometry animation |
| `[Plugins]` | `fullscreenEnabled` | `true` | Native fullscreen geometry animation |
| `[Plugins]` | `slideEnabled` | `true` | Native virtual-desktop sliding transition |
| `[Plugins]` | `slidingpopupsEnabled` | `true` | Keep native sliding popup/notification effect |
| `[Plugins]` | `fadingpopupsEnabled` | `true` | Keep native popup/menu fade effect |
| `[Plugins]` | `wobblywindowsEnabled` | `false` | Keep move/resize stable without wobble/bounce |
| `[Effect-scale]` | `Duration` | `340` | 340 ms open/close scale+fade (scaled by global animation speed) |
| `[Effect-scale]` | `InScale` | `0.82` | Noticeable 82% opening scale (was 94%) |
| `[Effect-scale]` | `OutScale` | `0.84` | Noticeable 84% closing scale (was 96%) |
| `[Effect-magiclamp]` | `AnimationDuration` | `320` | 320 ms spatial minimize/restore (scaled by global animation speed) |
| `[Effect-slide]` | `HorizontalGap` | `96` | Visible 96 px separation/travel between horizontal desktops |
| `[Effect-slide]` | `VerticalGap` | `48` | Visible 48 px separation/travel between vertical desktops |
| `[Effect-slide]` | `SlideBackground` | `true` | Whole desktop background slides coherently |

### Durations, easing and amplitude

- **Open**: Scale scripted effect, `340 ms`, `OutCubic` deceleration on scale
  `0.82 → 1.0` and opacity `0 → 1`.
- **Close**: Scale scripted effect, `340 ms`, `InCubic` acceleration on scale
  `1.0 → 0.84` and opacity `1 → 0`.
- **Minimize / restore**: Magic Lamp native effect, `320 ms`; its native
  timeline is Linear (KWin 6.8.4 exposes no easing selector for it), while the
  curved mesh warp moves window geometry toward and back from the published
  task-bar icon geometry over `320 ms` (capture showed spatial centroid travel
  from `(958, 570)` to `(766, 734)`, ~236 px).
- **Maximize / restore**: native Maximize effect, hard-coded `250 ms`,
  OutCubic size/translation + OutCubic cross-fade; not configurable in
  KWin 6.8.4.
- **Fullscreen / exit**: native Fullscreen effect, hard-coded `250 ms`,
  OutCubic size/position + crossfade; not configurable in KWin 6.8.4.
- **Virtual desktop switch**: native Slide spring (`springConstant = 300 /
  AnimationDurationFactor`, `dampingRatio = 1.1`, overdamped/no overshoot),
  gaps `96/48`, background slides; duration is not user configurable in
  KWin 6.8.4; observed settle up to ~0.8 s for full-screen travel.
- **Popup menus / tooltips / notifications**: existing native `fadingpopups`
  and `slidingpopups` kept enabled with defaults; no supported duration keys
  were changed and Top Bar/Dock animation code was not touched.

Selected effects use 2D scale/translate/opacity, native geometry interpolation,
and native spatial warp: no custom scripts, no bounce/elastic overshoot, no
continuous animation. The native Magic Lamp curvature is the one deliberate
geometric distortion; it is constrained by its 320 ms duration and no stronger
duration was selected, but KWin 6.8.4 offers no warp-strength control. Manual
visual acceptance remains pending for that tradeoff.

## 4. Operation coverage and limitations

| Operation | Mechanism | Result |
|---|---|---|
| Window open / close | Native Scale (`340 ms`, OutCubic/InCubic, 82%/84%) | Clearly visible 2D scale+fade; verified in captures. |
| Minimize / restore | Native Magic Lamp (`320 ms`) | Visible spatial travel toward task bar; zero framebuffer warnings; verified on QML and Dolphin windows. |
| Decorated dialogs / tool windows | Scale for decorated managed windows; native popups effects | Verified with QML tool window, GTK zenity dialog and XWayland xmessage; all opened/closed cleanly. |
| Maximize / restore | Native Maximize (`250 ms` OutCubic) | Animated size+translation+crossfade; verified frame progression. |
| Fullscreen / exit | Native Fullscreen (`250 ms` OutCubic) | Animated size+position+crossfade; verified. |
| Normal move / resize | Native direct pointer tracking; Wobbly Windows disabled | Immediate, no latency/inertia; verified interactive move/resize geometry and state. |
| Snap left/right/top/bottom/corner | Native quick-tile geometry assignment (no generic geometry animation effect in KWin 6.8.4) | Immediate single-frame geometry change; verified all six tile positions and bottom-right corner state. |
| Restore from snapped geometry | Drag away detaches immediately (normal size restored); maximize then restore animates through Maximize | Verified drag detach to normal geometry; maximize/restore animated. |
| Snapped ↔ maximized | Maximize effect handles maximize state change | Animated from quarter-tile geometry to maximized and back to restore geometry; verified. |
| Geometry from window rules/layout changes | No native animation in KWin 6.8.4; no rules configured | Immediate; documented limitation, no fragile workaround added. |
| Dragging / moving windows | Direct pointer tracking, no inertia; Wobbly disabled | Immediate stable movement; no bounce. |
| Moving between screens | Single-output environment; no native transition in KWin 6.8.4 | Not runtime-tested across multiple outputs; documented limitation. |
| Moving a window between virtual desktops | Native per-window desktop assignment | Window moves to target desktop immediately; no spatial per-window transition. Verified move to Desktop 2/back and desktop switch. |
| Switching virtual desktops | Native Slide spring, gaps 96/48, background slides | Seamless expressive spatial translation, overdamped (no overshoot); verified 1→2→1 and rapid switching. |
| Rapid repeated operations | Native cancel/retarget behavior in scale/magiclamp/maximize/fullscreen/slide | Verified rapid maximize/restore, minimize/restore, snapping, desktop switching and move-while-another-window-opens/closes; final state correct, no stuck animations or leftover windows. |

Deliberately **not** animated: interactive move/resize, snapping/quick tiling
itself, direct untile-by-drag, arbitrary rule/layout geometry changes, window
moves between outputs/virtual desktops, and any continuous/idle motion. These
operations remain immediate rather than introducing timers, custom KWin
scripts, or forced geometry interpolation.

## 5. Reduced-motion configuration (native, reversible)

KWin 6.8.4 does not expose Qt's `motionPreference` to effects. Its native
`AnimationDurationFactor=0` ("Instant") mode disables/shortens nonessential
effect motion: Scale/MagicLamp/Maximize/Fullscreen/FadingPopups/SlidingPopups
durations collapse to the 1 ms floor, and Slide's infinite spring constant
snaps immediately. On this installed build the effective key is `kwinrc
[KDE] AnimationDurationFactor` (tested). The key is intentionally unmanaged so
users can enable reduced motion without theme drift.

Enable reduced motion and reload KWin live (no logout/restart required):

```sh
kwriteconfig6 --file kwinrc --group KDE --key AnimationDurationFactor 0
qdbus6 org.kde.KWin /KWin reconfigure
for e in scale magiclamp maximize fullscreen slide slidingpopups fadingpopups; do
  qdbus6 org.kde.KWin /Effects org.kde.kwin.Effects.reconfigureEffect "$e"
done
```

Restore normal motion:

```sh
kwriteconfig6 --file kwinrc --group KDE --key AnimationDurationFactor 1
qdbus6 org.kde.KWin /KWin reconfigure
for e in scale magiclamp maximize fullscreen slide slidingpopups fadingpopups; do
  qdbus6 org.kde.KWin /Effects org.kde.kwin.Effects.reconfigureEffect "$e"
done
```

(`--delete` instead of setting `1` restores the default normal factor.) This
configuration is separate from theme deployment and reversible without
changing other settings.

## 6. Deployment, files, backup and rollback

Repository resources changed for this refinement:

- `configurations/kde-plasma/resources/manifest.json` — 22 declarative keys
  (17 KWin motion flags/options + 4 decoration keys + 1 Plasma Style selection).
- `tools/desksetup/domains/kde_plasma.py` — approved key set/validator and
  domain description updated for the expressive native motion selection.
- `docs/kde-plasma.md`, `docs/kwin-motion.md`, `docs/cli.md`,
  `docs/gtk-appearance-audit.md`, `docs/kde-gtk-integration.md`,
  `configurations/kde-plasma/README.md`, `README.md` — configuration,
  candidate comparison, reduced-motion, warnings, limitations and evidence.
- `tests/kde_plasma/test_kde_plasma.py`,
  `tests/themes/test_theme_transitions.py`, `tests/themes/test_theme_cli.py`,
  `tests/kde_gtk/test_kde_gtk_integration.py` — updated isolated lifecycle,
  manifest, docs and ownership expectations.

Live files changed by deployment:

- `kwinrc`: `[Plugins]` replaced `squashEnabled=true→false`,
  `magiclampEnabled=false→true`; created `[Effect-magiclamp]
  AnimationDuration=320`; replaced `[Effect-scale] Duration=340`, `InScale=0.82`,
  `OutScale=0.84`; replaced `[Effect-slide] HorizontalGap=96`, `VerticalGap=48`;
  `SlideBackground=true`, `glideEnabled=false`, `scaleEnabled=true`,
  `maximizeEnabled=true`, `fullscreenEnabled=true`, `slideEnabled=true`,
  `slidingpopupsEnabled=true`, `fadingpopupsEnabled=true`,
  `wobblywindowsEnabled=false`, decoration keys and `plasmarc [Theme]
  name=DarkForest` unchanged. All unrelated `kwinrc` content preserved.
- `kdeglobals`, Top Bar, Dock QML, Plasma Style, Dolphin, Ghostty, GTK,
  panel/widget/activity/applet layout and hardware state were not modified. No
  full KDE config files were copied.
- Live deployed `kwinrc` SHA-256:
  `da46b2b047048b25cb8f3d2324e39d5bc72552eb1d5270fb14f1f017fcd423a9`
  (normal motion; no `AnimationDurationFactor` override present).

Deployment used only the established public theme workflow:

```sh
./desksetup --theme dark-forest --json
```

Transition/result:

- `ok: true`, `status: applied`, active theme `dark-forest`, transition
  `20261231T010023Z-5c071c54`, applied `2026-12-31T01:00:23Z`, transition
  content digest
  `c685959874275ef18ba182160a2a2591ef76ac2a0fb01df95c7a0957c07374c9`.
- `kde-plasma` update: 1 create, 7 replacements, 0 removes, 0 conflicts,
  14 unchanged; post-deploy verification `22/22` settings, 0 files, `managed-ok`;
  package digest
  `73fd647e0906a2b6f58c945ed24df0e9976cf433a8c6e65516b356dbae66e191`;
  source manifest SHA-256
  `b9b8e0ca42b7855aa4bc45ff638bba8649916479a44418d3fe414f5b0bcc24be`.
- Pre-change recovery point for `kde-plasma`: backup
  `20261231T010023Z-theme-pre-change-20261231T010023Z-5c071c54`, 22 entries
  (0 files + 22 settings), content digest
  `d775e7ae9ed946602f4f03519880e46491af75faff51fe11310f464d8020033d`,
  previous package digest
  `35dd3657e8d3700a22d9f34c37fa103ce64efe9d7105c10071cab3f3070848f2`;
  backup verification passed; restore dry-run planned 7 replacements,
  1 removal, 14 unchanged, 0 conflicts and no side effects.
- Other domains in the same transition were verified: `topbar` unchanged
  45/45 (backup digest `9043a7e91ef54615f380512651bc247e39399639d0cf14dad4c00d8618291a62`);
  `kde-appearance` unchanged 105 files + 5 keys (186 entries, backup
  `177d7a300952b2dcb6805466dab264e1d1e3586c05dd0528124bd55b982bf875`);
  `dolphin` unchanged 4 files + 24 keys (backup
  `fc39d9bf8adbefe8002b678cee8a077773327fd97a729fa8bc84221cc3a34514`);
  `ghostty` unchanged 1 file (backup
  `72b4957ccb4e80f6890368aa6ffd1d84505a1656082a6f57fb4d89ac573afef5`);
  `dock` rebuilt only its known non-bit-reproducible generated plugin
  `.so` (backup digest
  `d4518061fda192de75730de3b6b64cd2df9649cd3eb1b0b25a50a5f04a0e7a9b`).
  All domain backup verifications and restore dry-runs passed; no full live
  config copies are stored in backups.
- Live activation used the native `/KWin reconfigure` method and
  `org.kde.kwin.Effects` `loadEffect`/`unloadEffect`/`reconfigureEffect` D-Bus
  methods; no KWin/Plasma service restart, logout/login, package operation or
  unrelated service change was required. Rollback using `./desksetup
  --restore --json` or the verified pre-change backup returns the previous
  21-key restrained configuration (7 replacements + 1 removal + 14 unchanged).

## 7. Technical validation and runtime evidence

Validation used the final deployed configuration with live KWin effects
reloaded; window captures were 1920×1080 at 60 fps on the existing Intel/NVIDIA
hybrid session. Metrics come from frame analysis and KWin scripting state
probes; they are technical evidence, not a claim of subjective visual
acceptance.

- **Automated checks**: full repository suite **18 modules / 151 tests, 0
  failures**, including motion-selection/reduced-motion/documentation
  invariants and all existing Top Bar, KDE appearance, Dolphin, Dock, Ghostty,
  theme-manager and CLI suites. `kde-plasma` stage validation passed (`0` files,
  `22` settings); final status/verification across all six domains was
  `managed-ok` (`topbar` 45/45, `kde-appearance` 105 files + 76 symlinks +
  5/5 keys, `dolphin` 4 files + 24/24 keys, `kde-plasma` 22/22 keys, `dock`
  2/2 files, `ghostty` 1/1 file).
- **Open/close**: final Scale capture showed window width visibly growing
  `560→640 px` during the 340 ms transition (captured progression over ~17
  visible frames ≈ 283 ms once opacity threshold is reached), with smooth
  OutCubic deceleration; close showed reduced-scale fade through the final
  frames (scale `0.84`, InCubic). Before/after: baseline `0.94/0.96` at 200 ms
  was barely perceptible; refined `0.82/0.84` at 340 ms is clearly visible but
  does not bounce or overshoot.
- **Minimize/restore**: final Magic Lamp (`320 ms`) capture showed spatial
  warp and centroid travel from `(958,570)` toward the task bar at
  `(766,734)` during minimize (≈333 ms visible over ~20 frames) and the
  reverse restore; zero framebuffer warnings. Before/after: baseline Squash
  collapsed around the window center with no spatial travel and logged three
  Blur framebuffer warnings per animation; refined Magic Lamp visibly travels
  and eliminates those warnings. Native Magic Lamp timeline is linear and its
  warp curvature is fixed by KWin 6.8.4; manual visual acceptance of that
  character is pending.
- **Maximize/restore**: captured width `640→1920 px` over 15 frames
  (≈250 ms); restore `1920→640 px` over ~16 frames (≈267 ms); max/restore from
  bottom-right snap also animated to full and back to original
  `639,329,642×453` geometry.
- **Fullscreen/exit**: enter `640×420→1920×1040 px` client region over 15 frames
  (≈250 ms); exit returned continuously to `640×420` over ~16 frames (≈267 ms),
  no gap/leftover fullscreen layer.
- **Snapping**: Quick Tile Left/Right/Top/Bottom/Top Left/Bottom Right each
  changed in a single frame (native immediate quick-tile geometry); bottom-right
  state `960,556,960×524`; dragging a snapped window away restored normal
  geometry; maximize/restore transitions animated.
- **Move/resize**: interactive Window Move changed frame from
  `639,329,642×453` to `875.6,471.4,642×453`; interactive Window Resize changed
  size to `955×609`, ending with `move=false resize=false`; direct manipulation
  has no animation latency (Wobbly disabled).
- **Virtual desktops**: final Slide (`HorizontalGap=96`, `VerticalGap=48`,
  `SlideBackground=true`) showed whole-desktop translation with visible gap
  travel; window moved monotonically off-screen left on 1→2 and back
  monotonically to `x=640..1280` on 2→1 with no overshoot (damping ratio 1.1);
  rapid 8-switch sequence settled on Desktop 1 with the window back at original
  position and active. Before/after: baseline gap 0 was seamless but subtle;
  gap 96/48 adds clear movement amplitude without changing Top Bar/Dock.
- **Mixed window types/sizes**: QML 320×220, 1200×800, 320×160 tool window,
  GTK `zenity` dialog (536×240 frame) and XWayland `xmessage` (178×85 frame)
  all opened/closed cleanly with active state/decoration preserved; zero new
  framebuffer warnings.
- **Rapid repeated state changes**: 6 rapid maximize/restore toggles
  (35 ms apart) settled at original `639,329,642×453`, `max=0`; 4 rapid
  minimize/restore cycles (30 ms) ended `min=false active=true`; rapid snap
  sequence ended at bottom-right `960,556,960×524` and maximize/restore returned
  to original; moving the test window while a second window opened and closed
  completed at `752.5,385.8,642×453` with second window gone; zero warnings; no
  stuck animation, ghost body, or leftover test process/window.
- **Reduced motion**: with `kwinrc [KDE] AnimationDurationFactor=0` and reload,
  capture showed single-frame changes at frames 49 (open), 102 (maximize),
  138 (restore), 175 (minimize hidden), 212 (restore), 247/284 (desktop
  switch), 333 (close), with no intermediate animation frames; zero warnings.
  Restoring the exact deployed `kwinrc` and reloading returned normal
  intermediate frames; final config verification remained `22/22` settings.
- **Compositor/GPU stability**: `org.kde.kwin.Compositing` remained
  `active: true`, `compositingPossible: true`, `compositingType: gl2`,
  `openGLIsBroken: false`, `supportedOpenGLPlatformInterfaces: egl`.
  `supportInformation` reported OpenGL ES 3.2 Mesa Intel UHD (EGL, GLES 3.20)
  with no software renderer; `nvidia-smi` remained operational with the RTX
  3050 driver `620.85.02` and active KWin/Discord contexts. No driver, PRIME,
  compositor backend, kernel, or NVIDIA service changes occurred; no KWin
  crash, freeze, flicker/trail artifact was observed in captured frame
  sequences or state probes. Pre-existing background `Failed to allocate a
  graphics buffer for a swapchain` log lines continued independently of this
  change.
- **Squash warnings eliminated**: final expressive runtime captures, mixed
  window tests, rapid interactions and reduced-motion tests all logged zero
  `Failed to create an offscreen framebuffer` / `Invalid framebuffer status`
  warnings after switching from Squash to Magic Lamp.

## 8. Acceptance and future extensions

- **Technical validation**: complete for the operations listed above; manual
  visual acceptance by the user is still pending and is not implied by tests or
  captures. The native Magic Lamp curvature/linear timeline and fixed 250 ms
  Maximize/Fullscreen durations are known native KWin 6.8.4 characteristics,
  not claimed as finalized aesthetics.
- **Not provided by KWin 6.8.4 natively**: generic snap/tile/resize/move/output
  transfer animation and additional expression for fixed-duration
  Maximize/Fullscreen effects; these are documented rather than emulated with
  unsupported scripts. Future KWin versions adding native geometry effects,
  Magic Lamp warp controls, or accessibility motion preference integration can
  map the same managed effect-selection policy to those capabilities.

# Dark Forest — local Aurorae theme

Original, user-level KDE Plasma 6 Aurorae window decoration built for the Dark Forest desktop.

- Theme id / folder: `DarkForest`
- Source: original SVG artwork and configuration authored for this desktop; no third-party theme files are included.
- Frame:
  - 12 px corner radius on all four corners for active and inactive normal windows (matching the Dark Forest Top Bar popup radius); 1 px outline; 32 px titlebar; no shadow padding; flat fills (no gradients/gloss).
  - Active surface: Forest `[WM]` charcoal `#232723` at 86% opacity with 1 px outline `#394438`.
  - Inactive surface: `#141514` at 84% opacity with 1 px outline `#2b2f2b`.
  - Maximized frames (`decoration-maximized`, `decoration-maximized-inactive`) use only a flat squared center surface with no rounded corners or side/top borders so the decoration clips cleanly at screen edges.
  - Real decoration blur support: black `mask-*` slices in `decoration.svg` define the rounded frame region consumed by KWin's existing Blur effect through the `org.kde.kwin.aurorae.v2` decoration plugin (`FrameSvg::mask()` / `setBlurRegion`); metadata also declares `X-KDE-PluginInfo-blur=true`. No fake blur image is embedded. If blur is disabled by the compositor, the restrained translucent surface remains.
- Title: left aligned, active `#c5c6ba`, inactive `#969b91`, no text shadow.
- Controls: right side, left-to-right **Minimize (I) → Maximize/Restore (A) → Close (X)** via `RightButtons=IAX`; 28×24 hit areas with compact 16×16 rounded-square visual chips (`rx=5`, centered at 14,12).
  - No button glyphs, symbols, labels, icons, outlines, or alternative action indicators exist in any state.
  - Rest (active): subtle neutral charcoal `#2b302b` at 55% opacity; rest (inactive): `#1c201c` at 42% opacity; no semantic color at rest.
  - Hover / hover-inactive: the corresponding Forest semantic color only — Minimize `#b6a989` (neutral warm beige), Maximize/Restore `#89957e` (muted sage), Close `#ae7069` (desaturated red).
  - Pressed / pressed-inactive: restrained darker shade of the same semantic color — `#9c9175`, `#75806c`, `#95605a`.
  - Deactivated / deactivated-inactive: faint neutral chip (`#2b302b` at 18% opacity / `#1c201c` at 14% opacity), never semantic color.
- Hover animation setting: `Animation=150` in `DarkForestrc` requests a 150 ms crossfade on engines that honor it. KWin 6.8.4's `org.kde.kwin.aurorae.v2` C++ SVG backend selects state frames directly and does not interpolate this value; switching to the legacy QML Aurorae engine was deliberately avoided to preserve the existing Decoration selection. State changes remain restrained through low-contrast rest chips and semantic-only hover fills.
- SVGs: `decoration.svg` (active/inactive nine-slice frames, maximized centers and `mask-*` blur region), `minimize.svg`, `maximize.svg`, `restore.svg`, `close.svg` (active/inactive/hover/hover-inactive/pressed/pressed-inactive/deactivated/deactivated-inactive states).
- No system-installed theme files were modified. Installed under `~/.local/share/aurorae/themes/DarkForest/`.

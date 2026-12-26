# Dark Forest — local Aurorae theme

Original, user-level KDE Plasma 6 Aurorae window decoration built for the Dark Forest desktop.

- Theme id / folder: `DarkForest`
- Source: original SVG artwork and configuration authored for this desktop; no third-party theme files are included.
- Frame: Forest `[WM]` palette — active `#232723`, inactive `#141514`, active border `#394438`, inactive border `#2b2f2b`; 1 px side/bottom borders; 8 px corner radius; 32 px titlebar; no shadow padding; flat fills (no gradients/gloss).
- Title: left aligned, active `#c5c6ba`, inactive `#969b91`, no text shadow.
- Buttons: right side, left-to-right **Minimize (I) → Maximize/Restore (A) → Close (X)** via `RightButtons=IAX`; 28×24 hit areas with 16 px visual discs.
- Button rest: neutral charcoal disc (`#2b302b` active, `#1c201c` inactive) with neutral glyph; no semantic color at rest.
- Button hover / pressed: Forest semantic disc with dark `#141514` glyph — Minimize `#b6a989` (Forest neutral), Maximize/Restore `#89957e` (Forest positive), Close `#ae7069` (Forest negative). Pressed uses a slightly darker shade of the same color.
- SVGs: `decoration.svg` (9-slice active/inactive frame and size hints), `minimize.svg`, `maximize.svg`, `restore.svg`, `close.svg` (active/inactive/hover/pressed/deactivated states).
- No system-installed theme files were modified. Installed under `~/.local/share/aurorae/themes/DarkForest/`.

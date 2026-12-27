# Metadata conventions

Metadata is intentionally small and JSON-based. Keep formats explicit and
readable; do not add a framework schema before a migration needs it.

## General rules

- Use UTF-8 JSON with a trailing newline.
- Directory names and `id` values are lowercase kebab-case and must match.
- Theme metadata lives at `themes/<id>/theme.json`.
- Palette metadata lives at `palettes/<id>/palette.json`.
- Palette token names are camelCase semantic names, not application-specific
  settings. Use `#RRGGBB` hex colors; adapters derive opacity or native color
  syntax when needed.
- Keep theme-specific components and adapters alongside the theme later, in
  their native formats or as small local adapters.

## Theme metadata

Required fields:

- `id` — theme identifier, matching the directory name.
- `name` — human-readable display name.

Optional fields:

- `description` — short summary of the visual identity.
- `defaultPalette` — suggested palette id. This is a hint only; it does not
  make the theme depend on that palette.

Required composition field (Milestone 13):

- `domains` — non-empty ordered list of domain entries. Each entry has:
  - `id` — registered built-in domain id;
  - optional `sourceDir` — repository-relative source root for a domain with
    theme-owned source assets (Top Bar);
  - optional `inventory` — repository-relative source inventory JSON (Top Bar;
    requires `sourceDir`);
  - optional `resourceDir` — repository-relative canonical resource root for a
    manifest-driven domain. `sourceDir` and `resourceDir` are mutually
    exclusive. All paths must be safe repository-relative paths inside the
    repository root and must exist.

Domain order in `domains` is the deterministic application order used by the
theme transition manager. A theme does not have to use every domain. Generic
orchestration contains no theme-specific values or paths.

Example (`themes/dark-forest/theme.json`):

```json
{
  "id": "dark-forest",
  "name": "Dark Forest",
  "description": "Dark, forest-toned desktop identity for KDE Plasma with custom top-bar components.",
  "defaultPalette": "forest-sage",
  "domains": [
    {"id": "kde-appearance", "resourceDir": "themes/dark-forest/kde-appearance"},
    {"id": "kde-plasma", "resourceDir": "configurations/kde-plasma/resources"},
    {"id": "topbar", "sourceDir": "themes/dark-forest/plasma", "inventory": "docs/topbar-source-inventory.json"},
    {"id": "dock", "resourceDir": "configurations/dock/resources"},
    {"id": "dolphin", "resourceDir": "configurations/dolphin/resources"},
    {"id": "ghostty", "resourceDir": "configurations/ghostty/resources"}
  ]
}
```

## Palette metadata

Required fields:

- `id` — palette identifier, matching the directory name.
- `name` — human-readable display name.
- `appearance` — `"dark"` or `"light"`.
- `tokens` — object of semantic color tokens using `#RRGGBB` values.

Optional fields:

- `description` — short summary or provenance note.

Initial semantic token set:

- Backgrounds and surfaces: `background`, `surface`, `surfaceRaised`,
  `surfaceStrong`
- Text: `text`, `textMuted`, `textStrong`
- Accents: `accent`, `accentMuted`, `accentText`
- Interaction and borders: `border`, `hover`, `pressed`
- Semantic statuses: `success`, `warning`, `error`

Additional semantic tokens may be added when an adapter needs them. Do not add
application-specific names such as `dolphinTabSelected` or copy a palette's
token table into a theme. Adapters translate tokens into native formats.

Example (`palettes/forest-sage/palette.json`):

```json
{
  "id": "forest-sage",
  "name": "Forest Sage",
  "appearance": "dark",
  "description": "Dark forest neutrals with sage accents, seeded from the Forest KDE color scheme.",
  "tokens": {
    "background": "#141514",
    "surface": "#181a18",
    "surfaceRaised": "#1f221f",
    "surfaceStrong": "#2b2f2b",
    "text": "#c5c6ba",
    "textMuted": "#969b91",
    "textStrong": "#e5e7da",
    "accent": "#89957e",
    "accentMuted": "#59664f",
    "accentText": "#e5e7da",
    "border": "#2b2f2b",
    "hover": "#232723",
    "pressed": "#30342d",
    "success": "#89957e",
    "warning": "#b6a989",
    "error": "#ae7069"
  }
}
```

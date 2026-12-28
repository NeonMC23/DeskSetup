# Dark Forest Top Bar — Licensing and Provenance

Status: **Milestone 2.2 MIT licensing formalization complete.** This document
records the owner-confirmed MIT decision, supersedes the unresolved-audit
status from Milestone 2.1, and preserves the earlier audit findings as history.
It is not legal advice.

Machine-readable companion inventory:
[`topbar-licensing-inventory.json`](topbar-licensing-inventory.json) (schema
version 2).

## 1. Current repository licensing policy

- **Repository license:** MIT License (`LICENSE` at repository root).
- **Copyright notice:** `Copyright (c) 2026 NeonMC23`.
- **Confirmed owner decisions:**
  - NeonMC23 is the author, copyright holder, and rights holder of the original
    Top Bar applets, shared Top Bar styles, and DFAudio source/build files.
  - No third-party code of unknown ownership was incorporated into those
    original sources.
  - MIT is the repository-wide license and permits permissive use and
    proprietary derivatives.
  - Third-party dependencies retain their own licenses and are not relicensed
    by DeskSetup's MIT grant.
  - The launcher SVG remains excluded from the repository; its provenance and
    redistribution rights have not been established, and it is not claimed to
    be MIT-licensed.
- **Scope of the MIT grant in this repository:** original DeskSetup project
  files, imported original Top Bar applets/QML/JavaScript/config schemas,
  shared styles, DFAudio C++ source/header/build files, original documentation,
  tests, and tools that are authored as part of this project.
- **Files updated for consistency:**
  - `LICENSE` added with canonical MIT text and the confirmed copyright notice.
  - Five applet `metadata.json` files now declare `"License": "MIT"` and
    `"Authors": [{"Name": "NeonMC23"}]`; prior `GPL-2.0+` declarations are
    superseded.
  - Original QML/JavaScript sources, shared styles, DFAudio C++ source/header,
    build/module files, config XML files, and DeskSetup tools/tests carry
    SPDX MIT identifiers and NeonMC23 copyright notices.
  - JSON and Markdown files that cannot carry comment headers are covered by
    the root `LICENSE`; JSON applet metadata carries the MIT declaration.

## 2. Historical audit findings (Milestone 2.1 — superseded)

The Milestone 2.1 audit at commit
`2042fde298b8730d02b405f577911dd5439b0e76` recorded the evidence available at
that time:

- Four applet metadata files declared `GPL-2.0+` and author label
  `"Dark Forest local"`; no source file carried a file-level license or
  copyright header.
- Shared styles and DFAudio files had no independent license declaration.
- The repository had no `LICENSE` file, and README/migration documentation
  stated that no repository-wide license had been selected.
- The launcher SVG was already excluded, with no embedded author/license
  metadata and unresolved redistribution rights.
- Owner decisions OD-1 through OD-7 were open, and third-party dependencies /
  Open-Meteo attribution were documented separately.
- No file ownership or redistribution permission was inferred from repository
  commit authorship.

Those findings are preserved as historical evidence. The owner's confirmed
decisions in Milestone 2.2 supersede them as follows:

- Prior `GPL-2.0+` applet metadata and the placeholder author label
  `"Dark Forest local"` are replaced by MIT metadata and `NeonMC23` attribution.
- The repository now has a root MIT `LICENSE` and SPDX/copyright notices on
  original source/tool files; shared styles and DFAudio are explicitly covered.
- The launcher SVG remains excluded and unresolved; this part of the historical
  audit is intentionally unchanged.
- Historical `GPL-2.0+` references remain only in preserved baseline/audit docs
  to explain superseded findings; they are not current license declarations.

## 3. Evidence and confidence levels

- **Owner-confirmed** — explicit Milestone 2.2 owner decisions: MIT license,
  NeonMC23 copyright holder/author/rights holder of original sources, no
  unknown-ownership third-party code in original sources, launcher SVG
  excluded, third-party dependencies separate.
- **High** — directly observable implementation evidence in the current
  repository: `LICENSE` text/copyright notice, applet metadata MIT declarations,
  SPDX/copyright headers, tests, and documented dependency license metadata.
- **Medium** — local artifact, timeline, or backup evidence that does not by
  itself prove ownership or rights (for example, launcher SVG local history).
- **Low** — not established or missing authorization (for example, launcher SVG
  authorship/rights or future binary redistribution notice compliance).

### Current confirmed state

- Root `LICENSE` contains MIT license text and `Copyright (c) 2026 NeonMC23`.
- All five applet metadata files declare MIT and author `NeonMC23`.
- All in-scope original QML/JavaScript, shared styles, DFAudio C++/header/build
  files, config schemas, DeskSetup tooling, and tests carry consistent
  `SPDX-License-Identifier: MIT` and `Copyright (c) 2026 NeonMC23` notices.
- The excluded launcher SVG is not present in the repository and is not
  MIT-licensed.
- Third-party dependencies, license texts, binaries, `.moc` files, and runtime
  state are not bundled in the repository.
- Open-Meteo attribution (`Weather data and place search by Open-Meteo.com`)
  and CC BY 4.0 data/place-search documentation remain preserved in source and
  documentation.

### Remaining unconfirmed matters

- Authorship/copyright ownership and redistribution terms for the excluded
  launcher SVG remain unestablished (OD-4).
- No legal compatibility/notice plan for future binary redistribution of
  dependency-linked outputs has been approved; no compatibility ruling is made
  here (OD-5, OD-6 future-distribution caveats).
- Third-party system assets encountered in the accepted environment (Colloid
  icon theme, system font, Plasma default theme) remain external prerequisites;
  their redistribution terms are not verified or granted by this repository.
- Note (2026-12-28): the reviewed `DarkForest-Graphite` Xcursor theme (adapted
  from `vinceliuice/Graphite-cursors`, KDE Store content `1651517`,
  `GPL-3.0-only`) was imported into KDE Appearance for Dark Forest. Its upstream
  GNU GPL v3 `LICENSE` is preserved verbatim in the theme tree and installed
  with the theme, and the complete adapted SVG/config source plus the original
  MIT build helper are bundled. In the same milestone, nine
  `DarkForest-Colloid` application icon SVG overrides derived from the
  installed `colloid-everforest-theme` (`GPL-3.0-or-later`) package were
  bundled under their own GPL terms while preserving original logo artwork and
  leaving the installed Colloid package unmodified. These are the reviewed
  bundled third-party materials in the repository; the repository MIT grant
  does not relicense them. The Colloid base icon theme remains an external GPL
  prerequisite.

## 4. Component inventory summary

Full per-file/group entries with paths are in
[`topbar-licensing-inventory.json`](topbar-licensing-inventory.json). All
original entries below are `mit-owner-confirmed` unless noted.

| Inventory entry | Resulting license / evidence | Scope notes |
|---|---|---|
| `center-package-metadata-config` | MIT in `metadata.json`; SPDX/copyright comments in config XML | Prior GPL metadata superseded |
| `center-qml-js` | MIT SPDX/copyright headers in all files | Original QML/JS; external APIs separate |
| `center-weather-documentation` | MIT via repository LICENSE; Open-Meteo attribution preserved | Open-Meteo data terms separate from code license |
| `center-dfaudio` | MIT SPDX/copyright notices in C++/header/build/qmldir; README via LICENSE | Qt/PipeWire dependencies not relicensed |
| `tray-package-metadata-config` | MIT in metadata; SPDX/copyright comments in config XML | Prior GPL metadata superseded |
| `tray-qml-js` | MIT SPDX/copyright headers in all files | Original QML/JS; external APIs separate |
| `workspaces-applet` | MIT metadata, config, and QML notices | Original source under owner confirmation |
| `showdesktop-applet` | MIT metadata, config, and QML notices | Original source under owner confirmation |
| `activewindow-applet` | MIT metadata/config/QML/JS SPDX/copyright notices | Original Phase 12 source; TaskManager/Plasma/Qt dependencies separate |
| `shared-topbar-styles` | MIT SPDX/copyright headers | Explicitly covered after owner confirmation |
| `excluded-launcher-svg` | **Not MIT; withheld from repository** | Provenance/redistribution rights unresolved |
| `repository-theme-palette-metadata` | MIT via repository LICENSE | JSON metadata cannot carry comments |
| `repository-governance-docs` | MIT via repository LICENSE | Historical GPL references marked superseded |
| `repository-license-file` | Canonical MIT text; `Copyright (c) 2026 NeonMC23` | Root `LICENSE`; third-party/excluded material outside scope |
| `licensing-audit-documentation` | MIT via repository LICENSE | Preserves superseded audit history |
| `repository-tooling-and-skeleton` | MIT SPDX/copyright headers in desk/tools/tests | Original DeskSetup tooling |
| `repository-configuration-placeholders` | MIT via repository LICENSE | Original placeholder docs |

## 5. Third-party dependencies and attribution obligations

DeskSetup's MIT license **does not cover and does not relicense** these
dependencies. Except for the reviewed bundled `DarkForest-Graphite` GPL-3.0-only
cursor theme (with upstream GNU GPL v3 `LICENSE` and complete adapted source)
and the nine GPL-3.0-or-later DarkForest-Colloid overlay SVGs, dependencies are
not bundled in this repository. Observed package-manager license metadata is
recorded as evidence, not legal advice.

| Dependency group | Category | Observed upstream license metadata | Use | Distribution status / implication |
|---|---|---|---|---|
| Plasma Workspace / Desktop / KWin / libksysguard | System/runtime | `LGPL-2.0-or-later` | Plasma APIs, native popups, private MPRIS, task/workspace DBus, KSysGuard, KWin integration | Installed separately; future binary distribution requires separate upstream obligation review |
| KDE Frameworks (Kirigami, KItemModels, KWindowSystem) | System/runtime | `LGPL-2.0-only`, `LGPL-3.0-only` | Theme tokens/icons, tray proxies, Show Desktop integration | Installed separately; no assets bundled |
| Qt 6 (`qt6-base`, `qt6-declarative`) | System/runtime + build-time | `GPL-3.0-only`, `LGPL-3.0-only`, `LicenseRef-Qt-Commercial`, `Qt-GPL-exception-1.0` | QML runtime/controls/engine, XMLHttpRequest, QtCore/Qml APIs, moc/plugin build | Installed separately; multiple Qt licensing routes exist; confirm applicable route/notices/relinking obligations before any binary distribution |
| PipeWire / WirePlumber / libpipewire | System/runtime + build-time | `MIT`, `LGPL-2.1-or-later` (`libpipewire` MIT) | DFAudio sink-monitor, SPA DSP headers, runtime linking | Installed separately; upstream notices/obligations apply to those components |
| Open-Meteo | External service | Documented CC BY 4.0 for weather/place-search data in source | Forecast and geocoding requests | No data bundled; preserve “Weather data and place search by Open-Meteo.com” attribution in UI/docs |
| Colloid Green Everforest Dark icon theme | System asset prerequisite | `GPL-3.0-or-later` (package metadata) | Accepted environment symbolic icon visuals | Not bundled; separate notice/redistribution review required if ever bundled |
| `DarkForest-Graphite` cursors (adapted from `vinceliuice/Graphite-cursors`) | Bundled third-party asset (KDE Appearance) | `GPL-3.0-only` (upstream `LICENSE` GNU GPL v3; KDE Store `1651517` metadata `gplv3`) | Dark Forest cursor theme; 47 Xcursor shapes, 71 alias symlinks, `index.theme`, upstream `LICENSE`, complete adapted SVG/config source + original MIT build helper | Bundled with upstream GNU GPL v3 `LICENSE` and complete adapted source preserved; repository MIT does not relicense the derivative; other Graphite variants excluded |
| DarkForest-Colloid overlay (`colloid-everforest-theme 2026.08.10-1` derivatives) | Bundled third-party asset (KDE Appearance) | `GPL-3.0-or-later` (package metadata; upstream `vinceliuice/Colloid-icon-theme`) | Nine targeted application icon SVG overrides + five aliases inheriting the external Colloid base theme | Bundled as source SVG derivatives with original logos; installed Colloid package unmodified; repository MIT does not relicense; GPL source/notice obligations remain with the derived files |
| System Google Sans font / Plasma `default` theme assets | System asset prerequisite | Not established by repository evidence/package-owner query | Accepted typography and native Plasma popup/theme rendering | External environment state; terms unverified; keep out of repository unless separately reviewed |
| Python runtime | Test runtime | `PSF-2.0` | Static tests and staging tool (stdlib only) | Tooling-time only; not bundled or required by installed applets |
| GCC / pkgconf | Build-time | `GPL-3.0-or-later WITH GCC-exception-3.1`, `GFDL-1.3-or-later`, `ISC` | Compile staged DFAudio plugin; pkg-config flags | Build-time tools only; generated staging binaries remain local and are not released |

## 6. Use-context distinctions

| Context | Current state | Licensing treatment |
|---|---|---|
| **Local use** | Installed environment and local files | MIT applies to original DeskSetup/Top Bar code; third-party dependencies retain their own terms. No new redistribution is created by local use. |
| **Local staging** | Repository sources copied to git-ignored `build/`; DFAudio compiled locally; manifest/checksums generated | Original project code is MIT-licensed; generated binaries are local staging artifacts, not committed or released; external dependencies retain their own licenses. |
| **Public source publication** | Public DeskSetup repository includes root MIT `LICENSE`, MIT applet metadata, SPDX/copyright headers, docs/tests/tools | Original project source has a consistent MIT position. Third-party material is not bundled or relicensed; excluded launcher SVG remains absent and outside the grant. |
| **Binary redistribution** | No releases or binary packages published; staging output is local only | MIT terms apply to original project code together with its copyright/notice. Any future binary distribution must also satisfy third-party license/notice/source/relinking obligations (especially Qt/KDE/PipeWire) and keep Open-Meteo attribution; no such release plan is approved here. |

## 7. Owner decisions — resolved and remaining

### Resolved in Milestone 2.2

- **OD-1 — Repository-wide license: resolved.** MIT selected; `LICENSE` added
  with `Copyright (c) 2026 NeonMC23`; permissive/proprietary derivatives
  allowed by the confirmed license choice. No owner authorization is missing for
  the repository MIT decision.
- **OD-2 — Ownership, authorship, originality: resolved.** Owner confirmed
  NeonMC23 as author, copyright holder, and rights holder of original Top Bar
  applets, shared styles, and DFAudio and confirmed no unknown-ownership
  third-party code was incorporated. Metadata author attribution and headers
  now use NeonMC23.
- **OD-3 — Shared styles and DFAudio coverage: resolved.** Confirmed original
  and covered by MIT; SPDX/copyright notices added and root LICENSE applies.
- **OD-7 — Documentation, tests, tools license: resolved.** Covered by root
  MIT LICENSE; tool/test source carries SPDX/copyright notices.

### Remaining owner decisions / caveats

- **OD-4 — Launcher SVG authorship and redistribution rights: still open.**
  Missing: author/copyright owner identity, original source/creation record,
  and explicit redistribution/license permission for
  `dark-forest-launcher-symbolic.svg`; alternatively the owner must confirm it
  remains excluded/replaced. It must not be imported, MIT-licensed, or
  redistributed until resolved.
- **OD-5 — Future binary distribution notice/attribution plan: partially
  resolved for current source scope.** The repository currently distributes no
  third-party material, and dependencies keep their own licenses. If binaries
  are ever distributed, the owner must approve an upstream notice/attribution
  plan (including Qt/KDE/PipeWire and preserved Open-Meteo attribution) and how
  source/relinking/notice obligations will be satisfied.
- **OD-6 — Future dependency compatibility review: partially resolved for
  repository source scope.** Repository MIT is formalized; dependency license
  metadata is documented without a legal compatibility ruling. Qualified review
  remains advisable before any binary/combined-work distribution; no further
  metadata change is authorized by this milestone.

## 8. Constraints observed

- Root `LICENSE` added with canonical MIT text and `Copyright (c) 2026 NeonMC23`.
- No claim is made that MIT covers third-party dependencies or excluded assets.
- No third-party license texts, dependencies, generated binaries, `.moc` files,
  or runtime configuration were added to the repository.
- The excluded launcher SVG was not included or MIT-licensed.
- No live Plasma files, user configuration, panel state, applet installation,
  deployment, backup/restore, CLI installation, or Phase 12 work was changed.

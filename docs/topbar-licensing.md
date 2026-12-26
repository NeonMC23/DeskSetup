# Dark Forest Top Bar — Licensing and Provenance Audit

Status: **evidence-gathering and owner-decision preparation only**. This audit
does not assign a license, claim copyright ownership, change any GPL metadata or
source header, or authorize redistribution. It is not legal advice.

Machine-readable companion inventory:
[`topbar-licensing-inventory.json`](topbar-licensing-inventory.json).

## Scope and evidence method

Audited read-only on 2026-12-26:

- all 37 canonical files under `themes/dark-forest/plasma/`;
- four applet `metadata.json` declarations and config schemas;
- shared Top Bar styles;
- DFAudio C++ source, header, build recipe, QML descriptor, and documentation;
- Weather module documentation and Open-Meteo attribution text;
- repository metadata and governance docs (`README.md`, `docs/metadata.md`,
  `docs/migration.md`, Top Bar docs/inventory, theme/palette metadata);
- repository Git history (all five commits through the current baseline);
- the excluded local launcher SVG and local backup evidence, without importing
  or reproducing the SVG in the repository;
- installed system package license metadata (`pacman -Qi`) and local license
  file paths for runtime/build dependencies.

No live Plasma files or configuration were modified.

### Evidence confidence levels

- **High** — directly observed text, metadata, Git history, or installed
  package metadata. High confidence applies to the *existence* of the evidence,
  not to legal validity, ownership, or redistribution rights.
- **Medium** — observed local artifact, file metadata, or backup timeline;
  suggests local presence/use but does not prove authorship or rights.
- **Low** — not established; missing authorization or absence of evidence.
  Absence of a conflicting header is not proof of ownership or license grant.

## 1. Confirmed findings versus unconfirmed conclusions

### Confirmed by direct evidence

- All four applet `metadata.json` files contain:
  - `"Authors": [{"Name": "Dark Forest local"}]`
  - `"License": "GPL-2.0+"`
  - Versions: center/workspaces/Show Desktop `1.0`; tray `7.1`.
- No non-metadata canonical Top Bar file contains a copyright notice, SPDX
  identifier, or file-level license grant in its header/opening lines.
- The shared styles `TopBarStyle.qml` and `TrayStyle.qml` are outside the four
  applet package `metadata.json` files and have no separate license statement.
- DFAudio files have no independent author/copyright/license notices.
- `WeatherREADME.md`, the weather UI, and related docs record Open-Meteo
  attribution and CC BY 4.0 data/place-search terms; Open-Meteo attribution is
  preserved in `WeatherModule.qml`, `WeatherPopup.qml`, `WeatherApi.js`, and
  `WeatherREADME.md`.
- Repository root has no `LICENSE` file. `README.md` states no repository-wide
  license has been selected yet; `docs/migration.md` lists repository-wide
  licensing as unresolved.
- Theme/palette metadata (`theme.json`, `palette.json`) contain no license,
  author, or copyright fields.
- Repository Git history records commit actions by the same repository author
  account (`27a5b22`, `c2f2e63`, `bb1f425`, `f19c1fb`, `2ff4f18`). This is
  evidence of repository commits only; it is **not** treated as proof of
  copyright ownership or authority to license.
- The launcher SVG is absent from the repository and remains excluded. The
  local file (`~/.local/share/icons/hicolor/scalable/apps/dark-forest-launcher-symbolic.svg`)
  is a 958-byte SVG with paths and a symbolic `currentColor` style only; it has
  no embedded author, copyright, license, source URL, title, description, or RDF
  metadata.
- A matching launcher SVG exists in the local backup evidence directory
  `~/.dark-forest-backups/phase7.1-evidence-20261225-194141/packages/icons/hicolor/scalable/apps/`
  with local mtime `2026-12-25 19:38`. Local presence and timeline are evidence
  of local artifact history only, not authorship or redistribution rights.
- A search for the launcher SVG's path data found no match in local/system icon
  themes; no upstream source reference was found. Originality/derivation remains
  unconfirmed.

### Unconfirmed or unresolved

- Legal identity of the author/copyright holder behind the label
  `"Dark Forest local"`.
- Whether all or any canonical source files are original project work, derived
  from upstream/third-party code, or contributed by another party.
- Whether the four package-level `GPL-2.0+` metadata declarations are legally
  valid grants and whether they were intended to cover every file in each
  package, the shared `topbar/` styles, and embedded DFAudio files.
- Whether repository docs, tests, and tools are covered by any future
  repository license.
- Authorship, copyright ownership, and redistribution permission for the
  excluded launcher SVG.
- Compatibility of declared `GPL-2.0+` metadata with dependency licenses and
  distribution obligations; no legal compatibility conclusion is made.
- Sufficiency of third-party notices/attribution for any future binary
  distribution.

## 2. Per-component licensing/provenance summary

Full per-file/group entries are in
[`topbar-licensing-inventory.json`](topbar-licensing-inventory.json).

| Inventory entry | Declared license | Authorship/provenance evidence | Redistribution status | Confidence |
|---|---|---|---|---|
| `center-package-metadata-config` | `metadata.json`: `GPL-2.0+`; config XML: none | Author label `"Dark Forest local"`; no legal identity; no upstream notice | Unclear | High for metadata text; low for ownership |
| `center-qml-js` | No file-level declaration; center metadata `GPL-2.0+` | No headers; uses Plasma/KDE/Qt APIs; import commit only; origin unconfirmed | Unclear | High for absence of headers; low for grant |
| `center-weather-documentation` | No docs/code license; documents Open-Meteo CC BY 4.0 data terms | No author/copyright; Open-Meteo attribution recorded; no copied upstream notice found | Unclear | High for attribution text; low for docs license |
| `center-dfaudio` | No file-level declaration; center metadata `GPL-2.0+` | No headers; Qt QML plugin + PipeWire APIs; no third-party source marker found; origin unconfirmed | Unclear | High for headers/deps; low for license coverage |
| `tray-package-metadata-config` | `metadata.json`: `GPL-2.0+`; config XML: none | Author label `"Dark Forest local"` only; no upstream notice | Unclear | High for metadata text; low for ownership |
| `tray-qml-js` | No file-level declaration; tray metadata `GPL-2.0+` | No headers; native Plasma/KDE/Qt APIs; import commit only | Unclear | High for absence of headers; low for grant |
| `workspaces-applet` | `metadata.json`: `GPL-2.0+`; config/QML: none | Author label `"Dark Forest local"` only; uses TaskManager/KWin DBus APIs; no upstream notice | Unclear | High for metadata text; low for ownership |
| `showdesktop-applet` | `metadata.json`: `GPL-2.0+`; config/QML: none | Author label `"Dark Forest local"` only; uses KWindowSystem APIs; no upstream notice | Unclear | High for metadata text; low for ownership |
| `shared-topbar-styles` | None declared; outside applet metadata | No headers; colors from `Kirigami.Theme`; import commit only; no upstream notice | Unclear | High for absence of license; low for coverage |
| `excluded-launcher-svg` | None declared | No embedded author/license; local backup/history evidence only; no matching theme path data; rights unconfirmed | Withheld from repository | High for metadata absence/exclusion; low for rights |
| `repository-theme-palette-metadata` | None declared | Repository metadata only; no license/author fields; commit history not ownership proof | Unclear | High for omission; low for ownership |
| `repository-governance-docs` | No repository-wide license selected | Committed docs; no per-file headers; docs state license undecided | Unclear | High for decision gap; low for ownership |
| `licensing-audit-documentation` | None declared | Prepared for this audit; no license grant | Unclear | High for method; low for ownership |
| `repository-tooling-and-skeleton` | No file-level declaration; no repo license | Repository commits; standard-library Python/shell/tests; no vendored third-party source found | Unclear | High for header absence; low for ownership |
| `repository-configuration-placeholders` | None declared | Repository placeholder docs; no upstream copied text identified | Unclear | High for omission; low for ownership |

## 3. Third-party dependencies and attribution obligations

These are system/external dependencies, not vendored Top Bar source files. The
license values below are installed package-manager metadata and local license
file observations recorded as audit evidence; they are not a legal opinion or a
complete notice-compliance plan.

| Dependency group | Installed version(s) | Observed license metadata | Use | Bundled? | Notes / attribution |
|---|---|---|---|---|---|
| Plasma Workspace / Desktop / KWin / libksysguard | 6.8.4 family | `LGPL-2.0-or-later` | Plasma APIs, AppletPopup, MPRIS private module, task/workspace DBus, KSysGuard sensors, KWin integration | No | External prerequisites; any distribution obligations require review |
| KDE Frameworks (Kirigami, KItemModels, KWindowSystem) | 6.33.0 | `LGPL-2.0-only`, `LGPL-3.0-only` | Theme tokens/icons, tray proxies, Show Desktop integration | No | External prerequisites; no assets bundled |
| Qt 6 (`qt6-base`, `qt6-declarative`) | 6.12.1 | `GPL-3.0-only`, `LGPL-3.0-only`, `LicenseRef-Qt-Commercial`, `Qt-GPL-exception-1.0` | QML runtime/controls, QML engine, XMLHttpRequest, QtCore/Qml APIs, moc/plugin build | No | Multiple Qt licensing routes exist; owner must confirm applicable route and obligations before distribution |
| PipeWire / WirePlumber / libpipewire | 1.6.12 / 0.5.21 | `MIT`, `LGPL-2.1-or-later` (`libpipewire` MIT) | DFAudio capture/sink-monitor, SPA DSP headers, runtime linking | No | Local license files `/usr/share/licenses/libpipewire/COPYING`, `wireplumber/LICENSE` present; notices/obligations require review |
| Open-Meteo | External HTTPS service | Documented CC BY 4.0 for weather/place-search data in source README | Forecast and geocoding requests | No data bundled | Preserve “Weather data and place search by Open-Meteo.com” attribution in UI/docs; not a license grant for Top Bar code |
| Colloid Green Everforest Dark icon theme | `colloid-everforest-theme 2026.08.10-1` | `GPL-3.0-or-later` (package metadata) | Accepted environment symbolic icon visuals | No | External prerequisite; if bundled later, separate redistribution/notice decision required |
| System Google Sans font and Plasma `default` theme assets | Local/system files; no package owner reported by query | Not established by repository evidence/package ownership query | Accepted typography and native Plasma popup/theme rendering | No | External environment state; terms unverified; keep out of repo unless separately reviewed |
| Python runtime | 3.14.10 | `PSF-2.0` | Static tests and staging tool (stdlib only) | No | Tooling-time dependency |
| GCC / pkgconf | 16.2.1 / 3.0.11 | `GPL-3.0-or-later WITH GCC-exception-3.1`, `GFDL-1.3-or-later`, `ISC` | Compile staged DFAudio plugin; pkg-config flags | No | Build-time tools only; generated binaries remain local staging output, not releases |

### GPL-2.0+ metadata compatibility concerns

The four applet `metadata.json` files declare `GPL-2.0+`. This audit records the
following concerns without making a legal compatibility determination:

- No contradictory license headers were found in the canonical files, but
  absence of contrary evidence is not confirmation that the metadata declaration
  is a valid grant from a confirmed rights holder.
- The shared styles and embedded DFAudio files lack independent declarations;
  it is unconfirmed whether the package metadata declaration is intended to
  cover them.
- Dependencies use several licensing models (LGPL-2.0-only/LGPL-3.0-only,
  LGPL-2.0-or-later, GPL-3.0-only, Qt commercial/GPL exception, MIT). Qt
  linking/relinking/source/notice obligations and combined-work compatibility
  require owner/legal review before binary redistribution.
- Open-Meteo CC BY 4.0 is an attribution requirement for data/place-search
  results, not a license for the weather module source; it must remain
  preserved.
- No metadata or license headers may be changed until the owner approves a
  specific change.

## 4. Use-context distinctions

| Context | What exists now | Licensing/provenance status |
|---|---|---|
| **Local use** | Locally installed Top Bar files and local desktop environment | No new redistribution is created by local use; the metadata declarations and unresolved ownership/notice questions remain as recorded. |
| **Local staging** | Repository sources copied to git-ignored `build/`; DFAudio compiled locally; manifest/checksums generated | Local build/validation only; generated binaries are not published; unresolved provenance/license questions persist and no redistribution permission is created. |
| **Public source publication** | Public DeskSetup repository contains canonical Top Bar sources, docs, tests, and tools; no `LICENSE` file | Publicly visible source is not the same as an approved license grant. Four applet metadata declarations say `GPL-2.0+`, but source ownership/coverage, shared styles, DFAudio, docs/tools, and repository-wide license remain unresolved. |
| **Binary redistribution** | Local staging produces `libdfaudio.so`/MOC output; no releases published | Requires explicit resolution of Top Bar source rights, dependency notices/source/relinking obligations, attribution, and binary distribution plan. No redistribution permission is claimed. |

## 5. Owner decision list — exact missing information or authorization

- **OD-1 — Repository-wide license.** Missing: the owner's written choice of
  repository-wide license, confirmation of compatibility with the four
  `GPL-2.0+` applet metadata declarations, and authorization to add a `LICENSE`
  and notice policy in a separate approved change. Implication: without it,
  DeskSetup has no declared license for its Top Bar sources, docs, tests, or
  tools.
- **OD-2 — Copyright ownership, authorship, and originality.** Missing: legal
  copyright holder(s) for each source group; written confirmation whether each
  group is original project work or derived from upstream/third-party code; any
  contributor assignments or permissions; clarification of whether the
  `"Dark Forest local"` label should be replaced with a real attribution in a
  future change. Implication: the existing metadata label is not legal
  ownership proof, so GPL grants and derived-work obligations cannot be
  verified.
- **OD-3 — Shared styles and DFAudio license coverage.** Missing: explicit
  owner decision whether the `GPL-2.0+` applet metadata declaration is intended
  to cover `TopBarStyle.qml`/`TrayStyle.qml` and the embedded DFAudio
  source/build files, or designation of another license; authorization for any
  future file-level headers/notices. Implication: their redistribution rights
  and notice obligations remain unclear.
- **OD-4 — Launcher SVG authorship and rights.** Missing: identity of the
  author/copyright owner, original source/creation record, and explicit
  redistribution permission/license terms for
  `dark-forest-launcher-symbolic.svg`; authorization to import it with an
  approved notice or to exclude/replace it. Implication: the asset must remain
  withheld.
- **OD-5 — Third-party notices, attribution, and distribution model.** Missing:
  owner-approved notice/attribution policy covering Qt/KDE/PipeWire/Colloid and
  preserved Open-Meteo CC BY attribution; decision on whether external
  prerequisites remain unbundled; and, if binaries will ever be distributed, a
  plan for applicable source/notice/relinking obligations. Implication: local
  staging is permitted, but no binary release/redistribution can be treated as
  compliant until this is decided.
- **OD-6 — GPL-2.0+ metadata and dependency compatibility review.** Missing:
  owner-directed review (with qualified legal advice if needed) of the declared
  `GPL-2.0+` metadata against the recorded dependency licenses/terms, and
  separate approval before any metadata change. Implication: this audit makes
  no compatibility conclusion and cannot authorize metadata edits.
- **OD-7 — License for repository documentation, tests, and tooling.** Missing:
  confirmation that the repository-wide license chosen under OD-1 covers docs,
  audit files, tests, and tools (or separate terms). Implication: these files
  have no license headers today and public reuse terms remain unresolved.

## 6. Constraints observed

- No `LICENSE` file was added.
- No copyright/license headers were added or changed.
- No applet `GPL-2.0+` metadata was changed.
- The withheld launcher SVG was not imported or copied into the repository.
- No redistribution permission or ownership claim is made.
- Existing source files were not removed because provenance is incomplete.
- No live Plasma environment, deployment, backup/restore, CLI installation, or
  Phase 12 work was modified or started.

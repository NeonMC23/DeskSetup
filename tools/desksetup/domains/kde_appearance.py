# SPDX-License-Identifier: MIT
# Copyright (c) 2026 NeonMC23
"""KDE Appearance management domain.

Manages a deliberately narrow, reviewed set of Dark Forest KDE appearance
resources: the Forest color scheme, DarkForest Aurorae decoration files, the
official MIT-licensed M3E Graphite Xcursor theme, a targeted DarkForest-Colloid
application icon overlay inheriting from Colloid-Green-Everforest-Dark, and five
explicit KDE config keys. The Colloid Green Everforest Dark base icon theme
remains an external system prerequisite and is never modified in place.
"""

from __future__ import annotations

from pathlib import Path

from .. import managed_resources as resources
from ..platform_profile import default_config_root
from .base import (
    DomainAdapter,
    DomainDescriptor,
    DomainOperationError,
    DomainStatus,
    DomainStatusReport,
    DomainUnavailableError,
    OperationRequest,
)

REPO = Path(__file__).resolve().parents[3]
SOURCE_DIR = REPO / "themes/dark-forest/kde-appearance"
MANIFEST_PATH = SOURCE_DIR / "manifest.json"
DEFAULT_STAGE_DIR = REPO / "build/kde-appearance-stage"
DOMAIN_ID = "kde-appearance"

KDE_APPEARANCE_CAPABILITIES = (
    "status",
    "build",
    "validate",
    "install",
    "update",
    "backup",
    "verify",
    "restore",
    "recover",
)
KDE_APPEARANCE_DESCRIPTOR = DomainDescriptor(
    id=DOMAIN_ID,
    name="KDE Appearance",
    description=(
        "Reviewed Dark Forest KDE appearance subset: Forest color scheme, "
        "DarkForest Aurorae theme, M3E Graphite cursors, and explicit selection keys"
    ),
    capabilities=KDE_APPEARANCE_CAPABILITIES,
    expected_environment="Linux + KDE Plasma 6",
)

M3E_CURSOR_IDENTIFIER = "M3E-Graphite"
M3E_CURSOR_TARGET_DIR = "icons/M3E-Graphite"
M3E_CURSOR_UPSTREAM = "https://github.com/XDanfr/M3E-Cursors"
M3E_CURSOR_RELEASE = "v1.2.0"
M3E_CURSOR_TAG_COMMIT = "0461b3ebe0381b5b446e14b4d6bef413240963b9"
M3E_CURSOR_ASSET = "M3E-Graphite.tar.gz"
M3E_CURSOR_ASSET_SHA256 = "9e5553a9f36185570734f5e7afee92ec66d66d115ea053f326bad41513499384"
M3E_CURSOR_ORIGIN = "upstream-m3e-cursors-v1.2.0"
M3E_CURSOR_SHAPES = {
    'alias',
    'cell',
    'col-resize',
    'context-menu',
    'copy',
    'crosshair',
    'default',
    'e-resize',
    'ew-resize',
    'grab',
    'grabbing',
    'help',
    'move',
    'n-resize',
    'ne-resize',
    'nesw-resize',
    'not-allowed',
    'ns-resize',
    'nw-resize',
    'nwse-resize',
    'pencil',
    'pointer',
    'progress',
    'row-resize',
    's-resize',
    'se-resize',
    'sw-resize',
    'text',
    'up-arrow',
    'vertical-text',
    'w-resize',
    'wait',
    'zoom-in',
    'zoom-out',
}
M3E_CURSOR_ALIASES = {
    '00000000000000020006000e7e9ffc3f': 'progress',
    '00008160000006810000408080010102': 'ns-resize',
    '028006030e0e7ebffc7f7070c0600140': 'ew-resize',
    '03b6e0fcb3499374a867c041f52298f0': 'not-allowed',
    '08ffe1cb5fe6fc01f906f1c063814ccf': 'copy',
    '1081e37283d90000800003c07f3ef6bf': 'copy',
    '14fef782d02440884392942c11205230': 'col-resize',
    '2870a09082c103050810ffdffffe0204': 'row-resize',
    '3085a0e285430894940527032f8b26df': 'alias',
    '3ecb610c1bf2410f44200f48c40d3599': 'progress',
    '4498f0e0c1937ffe01fd06f973665830': 'move',
    '5c6cd98b3f3ebcb1f9c7f1c204630408': 'help',
    '6407b0e94181790501fd1e167b474872': 'copy',
    '640fb0e74195791501fd1ed57b41487f': 'alias',
    '9081237383d90e509aa00f00170e968f': 'move',
    '9d800788f1b08800ae810202380a0822': 'pointer',
    'a2a266d0498c3104214a47bd64ab0fc8': 'alias',
    'all-scroll': 'move',
    'arrow': 'default',
    'bd_double_arrow': 'nwse-resize',
    'bottom_left_corner': 'sw-resize',
    'bottom_right_corner': 'se-resize',
    'bottom_side': 's-resize',
    'c7088f0f3e6c8088236ef8e1e3e70000': 'nwse-resize',
    'center_ptr': 'up-arrow',
    'circle': 'not-allowed',
    'closedhand': 'grabbing',
    'cross': 'crosshair',
    'cross_reverse': 'crosshair',
    'crossed_circle': 'not-allowed',
    'd9ce0ab605698f320427677b8b5b0000': 'help',
    'diamond_cross': 'crosshair',
    'dnd-copy': 'copy',
    'dnd-link': 'alias',
    'dnd-move': 'move',
    'dnd-no-drop': 'not-allowed',
    'dnd-none': 'grabbing',
    'draft': 'pencil',
    'e29285e634086352946a0e7090d73106': 'pointer',
    'fcf1c3c7cd4491d801f1e1c78f100000': 'nesw-resize',
    'fd_double_arrow': 'nesw-resize',
    'fleur': 'move',
    'fleur-open': 'grab',
    'forbidden': 'not-allowed',
    'h_double_arrow': 'ew-resize',
    'half-busy': 'progress',
    'hand': 'pointer',
    'hand1': 'pointer',
    'hand2': 'pointer',
    'ibeam': 'text',
    'left-arrow': 'default',
    'left_ptr': 'default',
    'left_ptr_help': 'help',
    'left_ptr_watch': 'progress',
    'left_side': 'w-resize',
    'link': 'alias',
    'no-drop': 'not-allowed',
    'openhand': 'grab',
    'plus': 'cell',
    'pointing_hand': 'pointer',
    'question_arrow': 'help',
    'right_side': 'e-resize',
    'sb_h_double_arrow': 'col-resize',
    'sb_v_double_arrow': 'row-resize',
    'size_all': 'move',
    'size_bdiag': 'nesw-resize',
    'size_fdiag': 'nwse-resize',
    'size_hor': 'ew-resize',
    'size_ver': 'ns-resize',
    'split_h': 'col-resize',
    'split_v': 'row-resize',
    'tcross': 'crosshair',
    'top_left_arrow': 'default',
    'top_left_corner': 'nw-resize',
    'top_right_corner': 'ne-resize',
    'top_side': 'n-resize',
    'v_double_arrow': 'ns-resize',
    'watch': 'wait',
    'whats_this': 'help',
    'xterm': 'text',
}

M3E_CURSOR_FILE_TARGETS = {
    f"{M3E_CURSOR_TARGET_DIR}/index.theme",
    f"{M3E_CURSOR_TARGET_DIR}/LICENSE",
    *(f"{M3E_CURSOR_TARGET_DIR}/cursors/{name}" for name in M3E_CURSOR_SHAPES),
}
M3E_CURSOR_SYMLINK_TARGETS = {
    f"{M3E_CURSOR_TARGET_DIR}/cursors/{name}" for name in M3E_CURSOR_ALIASES
}

ICON_OVERLAY_IDENTIFIER = "DarkForest-Colloid"
ICON_OVERLAY_TARGET_DIR = "icons/DarkForest-Colloid"
ICON_OVERLAY_BASE_THEME = "Colloid-Green-Everforest-Dark"
ICON_OVERLAY_UPSTREAM = "https://github.com/vinceliuice/Colloid-icon-theme"
ICON_OVERLAY_PACKAGE = "colloid-everforest-theme"
ICON_OVERLAY_VERSION = "2026.08.10-1"
ICON_OVERLAY_ORIGIN = "colloid-gpl-derived-overlay"
ICON_OVERLAY_SVGS = {
    "preferences-system.svg",
    "firefox.svg",
    "btrfs-assistant.svg",
    "preferences-desktop-emoticons.svg",
    "protonvpn-gui.svg",
    "rustdesk.svg",
    "accessories-screenshot.svg",
    "multimedia-volume-control.svg",
    "vscodium.svg",
}
ICON_OVERLAY_ALIASES = {
    "systemsettings.svg": "preferences-system.svg",
    "proton-vpn-logo.svg": "protonvpn-gui.svg",
    "spectacle.svg": "accessories-screenshot.svg",
    "org.kde.spectacle.svg": "accessories-screenshot.svg",
    "org.pulseaudio.pavucontrol.svg": "multimedia-volume-control.svg",
}
ICON_OVERLAY_FILE_TARGETS = {
    f"{ICON_OVERLAY_TARGET_DIR}/index.theme",
    *(f"{ICON_OVERLAY_TARGET_DIR}/apps/scalable/{name}" for name in ICON_OVERLAY_SVGS),
}
ICON_OVERLAY_SYMLINK_TARGETS = {
    f"{ICON_OVERLAY_TARGET_DIR}/apps/scalable/{name}" for name in ICON_OVERLAY_ALIASES
}
ORIGINAL_TARGETS = {
    "color-schemes/Forest.colors",
    "aurorae/themes/DarkForest/DarkForestrc",
    "aurorae/themes/DarkForest/README.md",
    "aurorae/themes/DarkForest/close.svg",
    "aurorae/themes/DarkForest/decoration.svg",
    "aurorae/themes/DarkForest/maximize.svg",
    "aurorae/themes/DarkForest/metadata.desktop",
    "aurorae/themes/DarkForest/metadata.json",
    "aurorae/themes/DarkForest/minimize.svg",
    "aurorae/themes/DarkForest/restore.svg",
}
EXPECTED_SETTINGS = {
    ("kdeglobals", "General", "ColorScheme"): "Forest",
    ("kdeglobals", "Icons", "Theme"): ICON_OVERLAY_IDENTIFIER,
    ("kcminputrc", "Mouse", "cursorTheme"): M3E_CURSOR_IDENTIFIER,
    ("kwinrc", "org.kde.kdecoration2", "library"): "org.kde.kwin.aurorae.v2",
    ("kwinrc", "org.kde.kdecoration2", "theme"): "__aurorae__svg__DarkForest",
}
EXPECTED_TARGETS = ORIGINAL_TARGETS | M3E_CURSOR_FILE_TARGETS | ICON_OVERLAY_FILE_TARGETS
EXPECTED_SYMLINK_TARGETS = M3E_CURSOR_SYMLINK_TARGETS | ICON_OVERLAY_SYMLINK_TARGETS
EXPECTED_OWNED_DIRECTORIES = [
    "aurorae/themes/DarkForest",
    "icons/DarkForest-Colloid",
    "icons/M3E-Graphite",
]
EXPECTED_PREREQUISITES = {
    "colloid-green-everforest-dark-icons": "Colloid-Green-Everforest-Dark",
}
ALLOWED_CONFIG_FILES = {"kdeglobals", "kwinrc", "kcminputrc"}


def validate_manifest(manifest: dict) -> None:
    if manifest.get("license") != "MIT":
        raise resources.ResourceLifecycleError(
            "KDE appearance manifest must declare repository MIT licensing"
        )
    provenance = manifest.get("provenance")
    if not isinstance(provenance, dict) or not provenance.get("summary"):
        raise resources.ResourceLifecycleError(
            "KDE appearance manifest provenance summary is required"
        )
    bundled = provenance.get("bundledThirdParty")
    if not isinstance(bundled, list) or len(bundled) != 1 or not isinstance(bundled[0], dict):
        raise resources.ResourceLifecycleError(
            "KDE appearance manifest must record the bundled M3E Graphite cursor provenance"
        )
    m3e = bundled[0]
    for key, expected in (
        ("id", "m3e-graphite-cursors"),
        ("identifier", M3E_CURSOR_IDENTIFIER),
        ("upstream", M3E_CURSOR_UPSTREAM),
        ("release", M3E_CURSOR_RELEASE),
        ("tagCommit", M3E_CURSOR_TAG_COMMIT),
        ("asset", M3E_CURSOR_ASSET),
        ("assetSha256", M3E_CURSOR_ASSET_SHA256),
        ("license", "MIT"),
        ("licenseFile", "cursors/M3E-Graphite/LICENSE"),
    ):
        if m3e.get(key) != expected:
            raise resources.ResourceLifecycleError(
                f"KDE appearance bundled M3E cursor provenance mismatch for {key}"
            )
    overlay = provenance.get("derivedOverlay")
    if not isinstance(overlay, dict):
        raise resources.ResourceLifecycleError(
            "KDE appearance manifest must record the derived DarkForest-Colloid overlay provenance"
        )
    for key, expected in (
        ("id", "colloid-dark-forest-overlay"),
        ("identifier", ICON_OVERLAY_IDENTIFIER),
        ("baseTheme", ICON_OVERLAY_BASE_THEME),
        ("sourcePackage", ICON_OVERLAY_PACKAGE),
        ("observedVersion", ICON_OVERLAY_VERSION),
        ("upstream", ICON_OVERLAY_UPSTREAM),
        ("license", "GPL-3.0-or-later"),
        ("overrideSvgCount", len(ICON_OVERLAY_SVGS)),
        ("aliasSymlinkCount", len(ICON_OVERLAY_ALIASES)),
    ):
        if overlay.get(key) != expected:
            raise resources.ResourceLifecycleError(
                f"KDE appearance derived overlay provenance mismatch for {key}"
            )
    if not isinstance(overlay.get("notice"), str) or not overlay["notice"]:
        raise resources.ResourceLifecycleError(
            "KDE appearance derived overlay provenance notice is required"
        )
    if resources.normalize_owned_directories(manifest.get("ownedDirectories")) != EXPECTED_OWNED_DIRECTORIES:
        raise resources.ResourceLifecycleError(
            "KDE appearance manifest ownedDirectories must stay limited to DarkForest, DarkForest-Colloid, and M3E-Graphite"
        )
    files = manifest.get("files", [])
    actual_targets = {entry.get("target") for entry in files if isinstance(entry, dict)}
    if actual_targets != EXPECTED_TARGETS:
        raise resources.ResourceLifecycleError(
            "KDE appearance manifest file targets differ from the approved narrow resource set"
        )
    for entry in files:
        target = entry.get("target")
        source = entry.get("source")
        expected_license = "MIT"
        if target == "color-schemes/Forest.colors":
            expected_source = "color-schemes/Forest.colors"
            expected_origin = "original-dark-forest-project-asset"
        elif isinstance(target, str) and target.startswith("aurorae/themes/DarkForest/"):
            name = target.rsplit("/", 1)[1]
            expected_source = f"aurorae/DarkForest/{name}"
            expected_origin = "original-dark-forest-project-asset"
        elif target in M3E_CURSOR_FILE_TARGETS:
            relative = target[len(M3E_CURSOR_TARGET_DIR) + 1 :]
            expected_source = f"cursors/M3E-Graphite/{relative}"
            expected_origin = M3E_CURSOR_ORIGIN
        elif target in ICON_OVERLAY_FILE_TARGETS:
            expected_source = target
            if target.endswith("/index.theme"):
                expected_origin = "original-dark-forest-project-asset"
            else:
                expected_origin = ICON_OVERLAY_ORIGIN
                expected_license = "GPL-3.0-or-later"
        else:
            raise resources.ResourceLifecycleError(
                f"unexpected KDE appearance file target: {target!r}"
            )
        if source != expected_source:
            raise resources.ResourceLifecycleError(
                f"source/target mapping mismatch for {target}: {source}"
            )
        for key in ("role", "origin", "license", "licenseEvidence"):
            if not isinstance(entry.get(key), str) or not entry[key]:
                raise resources.ResourceLifecycleError(
                    f"missing ownership metadata {key} for {target}"
                )
        if entry.get("origin") != expected_origin:
            raise resources.ResourceLifecycleError(
                f"unexpected origin for {target}: {entry.get('origin')}"
            )
        if entry.get("license") != expected_license:
            raise resources.ResourceLifecycleError(
                f"unexpected license for {target}: {entry.get('license')} (expected {expected_license})"
            )
    symlinks = manifest.get("symlinks", [])
    if not isinstance(symlinks, list):
        raise resources.ResourceLifecycleError(
            "KDE appearance manifest symlinks must be a list"
        )
    actual_symlink_targets = {
        entry.get("target") for entry in symlinks if isinstance(entry, dict)
    }
    if actual_symlink_targets != EXPECTED_SYMLINK_TARGETS:
        raise resources.ResourceLifecycleError(
            "KDE appearance manifest symlink targets differ from the approved M3E and DarkForest-Colloid aliases"
        )
    for entry in symlinks:
        target = entry.get("target")
        alias = target.rsplit("/", 1)[1]
        if target in ICON_OVERLAY_SYMLINK_TARGETS:
            expected_source = target
            expected_link_target = ICON_OVERLAY_ALIASES[alias]
            expected_origin = "original-dark-forest-project-asset"
            expected_license = "MIT"
        else:
            expected_source = f"cursors/M3E-Graphite/cursors/{alias}"
            expected_link_target = M3E_CURSOR_ALIASES[alias]
            expected_origin = M3E_CURSOR_ORIGIN
            expected_license = "MIT"
        if entry.get("source") != expected_source:
            raise resources.ResourceLifecycleError(
                f"symlink source/target mapping mismatch for {target}: {entry.get('source')}"
            )
        if entry.get("linkTarget") != expected_link_target:
            raise resources.ResourceLifecycleError(
                f"symlink target mismatch for {target}: {entry.get('linkTarget')}"
            )
        if any(key in entry for key in ("sha256", "size", "mode")):
            raise resources.ResourceLifecycleError(
                f"symlink entry must not carry file payload metadata: {target}"
            )
        for key in ("role", "origin", "license", "licenseEvidence"):
            if not isinstance(entry.get(key), str) or not entry[key]:
                raise resources.ResourceLifecycleError(
                    f"missing symlink ownership metadata {key} for {target}"
                )
        if entry.get("origin") != expected_origin or entry.get("license") != expected_license:
            raise resources.ResourceLifecycleError(
                f"unexpected symlink provenance or license for {target}"
            )
    settings = resources.normalize_settings(manifest.get("settings"))
    actual_settings = {
        (entry["configFile"], entry["group"], entry["key"]): entry["value"]
        for entry in settings
    }
    if actual_settings != EXPECTED_SETTINGS:
        raise resources.ResourceLifecycleError(
            "KDE appearance manifest settings differ from the approved selection keys"
        )
    for entry in settings:
        if entry["configFile"] not in ALLOWED_CONFIG_FILES:
            raise resources.ResourceLifecycleError(
                f"unapproved KDE config file in manifest: {entry['configFile']}"
            )
    prerequisites = manifest.get("prerequisites", [])
    actual_prerequisites = {
        item.get("id"): item.get("identifier")
        for item in prerequisites
        if isinstance(item, dict)
    }
    if actual_prerequisites != EXPECTED_PREREQUISITES:
        raise resources.ResourceLifecycleError(
            "KDE appearance prerequisites must match the reviewed external Colloid icon selection"
        )
    for item in prerequisites:
        for key in ("kind", "package", "upstream", "license", "purpose"):
            if not isinstance(item.get(key), str) or not item[key]:
                raise resources.ResourceLifecycleError(
                    f"missing prerequisite metadata {key}: {item.get('id')}"
                )
        if item.get("bundled") is not False or item.get("managedAssets") is not False:
            raise resources.ResourceLifecycleError(
                f"external prerequisite must not be bundled or asset-managed: {item.get('id')}"
            )
        if item.get("license") == "MIT":
            raise resources.ResourceLifecycleError(
                f"external prerequisite must retain its own license metadata: {item.get('id')}"
            )


def _expected_manifest_brief(source_dir: Path = SOURCE_DIR) -> dict:
    manifest, _ = resources.load_source_manifest(
        source_dir / "manifest.json", DOMAIN_ID, validator=validate_manifest
    )
    brief = {
        "files": [
            {"path": entry["target"], "sha256": entry["sha256"], "size": entry["size"]}
            for entry in sorted(manifest["files"], key=lambda item: item["target"])
        ],
        "settings": resources.normalize_settings(manifest.get("settings")),
        "ownedDirectories": resources.normalize_owned_directories(
            manifest.get("ownedDirectories")
        ),
        "prerequisites": manifest.get("prerequisites", []),
    }
    if manifest.get("symlinks"):
        brief["symlinks"] = [
            {
                "path": entry["target"],
                "linkTarget": entry["linkTarget"],
                **(
                    {"root": entry["root"]}
                    if entry.get("root", "data") != "data"
                    else {}
                ),
            }
            for entry in sorted(manifest["symlinks"], key=lambda item: item["target"])
        ]
    return brief


def _prerequisites_summary(source_dir: Path = SOURCE_DIR) -> list[dict]:
    manifest, _ = resources.load_source_manifest(
        source_dir / "manifest.json", DOMAIN_ID, validator=validate_manifest
    )
    return [
        {
            "id": item["id"],
            "identifier": item["identifier"],
            "package": item["package"],
            "license": item["license"],
            "bundled": item["bundled"],
            "managedAssets": item["managedAssets"],
        }
        for item in manifest.get("prerequisites", [])
    ]


class KdeAppearanceDomain(DomainAdapter):
    descriptor = KDE_APPEARANCE_DESCRIPTOR

    @staticmethod
    def _source_dir(request: OperationRequest) -> Path:
        return request.resource_dir if request.resource_dir is not None else SOURCE_DIR

    def preflight(self, request: OperationRequest) -> None:
        source_dir = self._source_dir(request)
        try:
            manifest, manifest_path = resources.load_source_manifest(
                source_dir / "manifest.json", DOMAIN_ID, validator=validate_manifest
            )
            resources.validate_source_tree(source_dir, manifest, manifest_path)
        except resources.ResourceLifecycleError as exc:
            raise DomainUnavailableError(
                f"KDE appearance source manifest is unavailable or invalid: {exc}"
            ) from exc

    @staticmethod
    def _config_root(request: OperationRequest) -> Path:
        return (
            request.config_root
            if request.config_root is not None
            else default_config_root()
        )

    def _stage_dir(self, request: OperationRequest) -> Path:
        return (
            request.stage_dir
            if request.stage_dir is not None
            else DEFAULT_STAGE_DIR
        )

    def status(self, request: OperationRequest) -> DomainStatusReport:
        source_dir = self._source_dir(request)
        try:
            expected = _expected_manifest_brief(source_dir)
            raw = resources.status_report(
                request.target_root,
                self._config_root(request),
                request.state_dir_for(DOMAIN_ID),
                self._stage_dir(request),
                domain_id=DOMAIN_ID,
                expected_manifest=expected,
            )
        except resources.ResourceLifecycleError as exc:
            raise DomainOperationError(str(exc)) from exc
        except OSError as exc:
            raise DomainOperationError(f"filesystem operation failed: {exc}") from exc

        lifecycle_state = raw["state"]
        pending = bool(raw.get("interruptedDeployment"))
        if pending:
            status = DomainStatus.INCOMPLETE
            summary = "Interrupted KDE appearance operation requires recovery"
        elif lifecycle_state == "managed-ok":
            status = DomainStatus.INSTALLED
            summary = "Managed KDE appearance resources verified"
        elif lifecycle_state == "not-installed":
            status = DomainStatus.SUPPORTED
            summary = "Supported and ready to install; no managed or unmanaged resources detected"
        elif lifecycle_state == "unmanaged-existing":
            status = DomainStatus.UNMANAGED
            summary = "Existing unmanaged KDE appearance files or selection keys detected"
        elif lifecycle_state == "managed-degraded":
            status = DomainStatus.INCOMPLETE
            summary = "Managed KDE appearance state is incomplete or degraded"
        elif lifecycle_state == "invalid-installation-metadata":
            status = DomainStatus.INCOMPLETE
            summary = "Installation metadata is invalid; inspection is incomplete"
        else:
            status = DomainStatus.INCOMPLETE
            summary = "KDE appearance state is not fully recognized"

        installation = raw.get("installation") or {}
        verification = raw.get("verification")
        verification_summary = None
        if verification is not None:
            verification_summary = {
                key: verification.get(key)
                for key in (
                    "ok",
                    "checkedFiles",
                    "okFiles",
                    "missing",
                    "modified",
                    "checkedSymlinks",
                    "okSymlinks",
                    "missingSymlinks",
                    "modifiedSymlinks",
                    "checkedSettings",
                    "okSettings",
                    "missingSettings",
                    "modifiedSettings",
                )
            }
        details = {
            "lifecycleState": lifecycle_state,
            "targetRoot": raw.get("targetRoot"),
            "configRoot": raw.get("configRoot"),
            "stateDir": raw.get("stateDir"),
            "stageDir": raw.get("stageDir"),
            "managed": bool(installation.get("managed")),
            "managedFiles": installation.get("fileCount", 0),
            "managedSymlinks": installation.get("symlinkCount", 0),
            "managedSettings": installation.get("settingCount", 0),
            "packageDigest": installation.get("packageDigest"),
            "verification": verification_summary,
            "unmanagedFiles": raw.get("unmanagedFiles", []),
            "unmanagedSettings": raw.get("unmanagedSettings", []),
            "updateAvailable": bool(raw.get("updateAvailable")),
            "pendingRecovery": pending,
            "pendingTransactions": len(raw.get("pendingTransactions", [])),
            "backupCount": len(raw.get("backups", [])),
            "staged": raw.get("staged"),
            "externalPrerequisites": _prerequisites_summary(source_dir),
            "panelAndRuntimeExcluded": True,
        }
        return DomainStatusReport(
            descriptor=self.descriptor,
            status=status,
            summary=summary,
            details=details,
        )

    def execute(
        self, command: str, request: OperationRequest
    ) -> tuple[dict, int]:
        if request.source_dir is not None or request.inventory is not None:
            raise DomainOperationError(
                "kde-appearance uses its canonical ownership manifest; "
                "--source-dir/--inventory overrides are Top Bar-only"
            )
        target_root = request.target_root
        config_root = self._config_root(request)
        state_dir = request.state_dir_for(DOMAIN_ID)
        stage_dir = self._stage_dir(request)
        source_dir = self._source_dir(request)
        manifest_path = source_dir / "manifest.json"
        try:
            if command in {"build", "validate"}:
                stage_manifest, manifest_file = resources.prepare_stage(
                    source_dir,
                    manifest_path,
                    stage_dir,
                    DOMAIN_ID,
                    repo_root=REPO,
                    use_existing=(command == "validate"),
                    validator=validate_manifest,
                )
                result = {
                    "command": command,
                    "dryRun": False,
                    "domain": DOMAIN_ID,
                    "stage": {
                        "stageDir": str(stage_dir.resolve()),
                        "manifestPath": str(manifest_file),
                        "manifestSha256": resources.sha256_file(manifest_file),
                        "packageDigest": stage_manifest["packageDigest"],
                        "fileCount": len(stage_manifest["files"]),
                        "symlinkCount": len(stage_manifest.get("symlinks", [])),
                        "settingCount": len(stage_manifest["settings"]),
                        "sourceManifest": stage_manifest["sourceManifest"],
                    },
                }
                return result, 0
            if command in {"install", "update"}:
                stage_manifest, _ = resources.prepare_stage(
                    source_dir,
                    manifest_path,
                    stage_dir,
                    DOMAIN_ID,
                    repo_root=REPO,
                    use_existing=request.use_existing_stage,
                    validator=validate_manifest,
                )
                plan = resources.plan_install(
                    target_root,
                    config_root,
                    state_dir,
                    stage_dir,
                    stage_manifest,
                    domain_id=DOMAIN_ID,
                    mode=command,
                    adopt_existing=request.adopt_existing,
                    dry_run=request.dry_run,
                )
                if request.dry_run:
                    return plan, 0
                if plan["conflicts"]:
                    details = "; ".join(
                        f"{item['path']}: {item['reason']}"
                        for item in plan["conflicts"]
                    )
                    raise DomainOperationError(
                        "deployment blocked by conflicts: " + details
                    )
                return resources.apply_install_plan(
                    plan, stage_manifest, domain_id=DOMAIN_ID
                ), 0
            if command == "backup":
                installation = resources.load_installation(state_dir, DOMAIN_ID)
                if installation is None:
                    raise DomainOperationError(
                        "no managed KDE appearance installation found to back up"
                    )
                resources.verify_installation_or_raise(
                    target_root, config_root, state_dir, DOMAIN_ID
                )
                label = request.label or "backup"
                backup_manifest, destination = resources.create_backup(
                    target_root,
                    config_root,
                    state_dir,
                    domain_id=DOMAIN_ID,
                    previous_installation=installation,
                    files=installation["files"],
                    symlinks=installation.get("symlinks", []),
                    settings=installation["settings"],
                    owned_directories=installation.get("ownedDirectories", []),
                    label=label,
                )
                resources.verify_backup(destination, domain_id=DOMAIN_ID)
                return {
                    "command": "backup",
                    "domain": DOMAIN_ID,
                    "targetRoot": str(target_root.resolve()),
                    "configRoot": str(config_root.resolve()),
                    "stateDir": str(state_dir.resolve()),
                    "backup": {
                        "destination": str(destination),
                        "created": True,
                        "entryCount": len(backup_manifest.get("entries", [])),
                        "fileCount": len(installation["files"]),
                        "symlinkCount": len(installation.get("symlinks", [])),
                        "settingCount": len(installation["settings"]),
                        "packageDigest": backup_manifest.get("packageDigest"),
                        "contentDigest": backup_manifest.get("contentDigest"),
                        "label": backup_manifest.get("label"),
                        "createdAt": backup_manifest.get("createdAt"),
                    },
                    "verified": True,
                }, 0
            if command == "restore":
                if request.backup is None:
                    raise DomainOperationError(
                        "restore requires a backup directory (--backup PATH)"
                    )
                return resources.restore_backup(
                    request.backup,
                    target_root,
                    config_root,
                    state_dir,
                    dry_run=request.dry_run,
                    domain_id=DOMAIN_ID,
                ), 0
            if command == "verify":
                if request.backup is not None:
                    manifest, backup_dir = resources.verify_backup(
                        request.backup, domain_id=DOMAIN_ID
                    )
                    entries = manifest.get("entries", [])
                    return {
                        "command": "verify",
                        "domain": DOMAIN_ID,
                        "kind": "backup",
                        "ok": True,
                        "backupDir": str(backup_dir),
                        "entryCount": len(entries),
                        "fileCount": sum(
                            1 for item in entries if item.get("kind") == "file"
                        ),
                        "symlinkCount": sum(
                            1 for item in entries if item.get("kind") == "symlink"
                        ),
                        "settingCount": sum(
                            1 for item in entries if item.get("kind") == "setting"
                        ),
                        "packageDigest": manifest.get("packageDigest"),
                        "contentDigest": manifest.get("contentDigest"),
                    }, 0
                report = resources.verify_installation_report(
                    target_root.resolve(),
                    config_root.resolve(),
                    state_dir.resolve(),
                    DOMAIN_ID,
                )
                result = {
                    "command": "verify",
                    "domain": DOMAIN_ID,
                    "kind": "installation",
                    **report,
                }
                return result, 0 if report["ok"] else 1
            if command == "recover":
                return resources.recover_pending(
                    target_root,
                    config_root,
                    state_dir,
                    dry_run=request.dry_run,
                    domain_id=DOMAIN_ID,
                ), 0
            raise DomainOperationError(
                f"KDE appearance domain does not implement command: {command}"
            )
        except DomainOperationError:
            raise
        except resources.ResourceLifecycleError as exc:
            raise DomainOperationError(str(exc)) from exc
        except OSError as exc:
            raise DomainOperationError(
                f"filesystem operation failed: {exc}"
            ) from exc

    def snapshot_prechange(self, request: OperationRequest, *, label: str) -> dict:
        source_dir = self._source_dir(request)
        manifest_path = source_dir / "manifest.json"
        state_dir = request.state_dir_for(DOMAIN_ID)
        stage_dir = self._stage_dir(request)
        try:
            stage_manifest, _ = resources.prepare_stage(
                source_dir,
                manifest_path,
                stage_dir,
                DOMAIN_ID,
                repo_root=REPO,
                use_existing=True,
                validator=validate_manifest,
            )
            return resources.create_prechange_snapshot(
                request.target_root,
                self._config_root(request),
                state_dir,
                stage_dir,
                stage_manifest,
                domain_id=DOMAIN_ID,
                label=label,
            )
        except resources.ResourceLifecycleError as exc:
            raise DomainOperationError(str(exc)) from exc

    def format_result(self, command: str, result: dict) -> list[str]:
        if command in {"build", "validate"}:
            stage = result.get("stage", {})
            return [
                f"COMMAND {result.get('command', command)}",
                (
                    f"STAGE path={stage.get('stageDir')} "
                    f"files={stage.get('fileCount')} "
                    f"symlinks={stage.get('symlinkCount')} "
                    f"settings={stage.get('settingCount')} "
                    f"packageDigest={stage.get('packageDigest')}"
                ),
                f"MANIFEST {stage.get('manifestPath')}",
            ]
        if command == "backup":
            backup = result.get("backup", {})
            return [
                (
                    f"BACKUP destination={backup.get('destination')} "
                    f"entries={backup.get('entryCount')} "
                    f"files={backup.get('fileCount')} "
                    f"symlinks={backup.get('symlinkCount')} "
                    f"settings={backup.get('settingCount')} "
                    f"packageDigest={backup.get('packageDigest')} "
                    f"verified={result.get('verified')}"
                )
            ]
        if command == "verify":
            lines = [
                f"VERIFY ok={result.get('ok')} kind={result.get('kind')} "
                f"domain={result.get('domain')}"
            ]
            for key in (
                "checkedFiles",
                "okFiles",
                "missing",
                "modified",
                "checkedSymlinks",
                "okSymlinks",
                "missingSymlinks",
                "modifiedSymlinks",
                "checkedSettings",
                "okSettings",
                "missingSettings",
                "modifiedSettings",
                "backupDir",
                "entryCount",
                "symlinkCount",
                "contentDigest",
            ):
                if key in result:
                    lines.append(f"{key.upper()} {result[key]}")
            return lines

        lines = [f"COMMAND {result.get('command', command)}"]
        if result.get("dryRun") is not None:
            lines.append(
                f"DRY_RUN {'yes' if result.get('dryRun') else 'no'}"
            )
        if result.get("targetRoot"):
            lines.append(f"TARGET {result['targetRoot']}")
        if result.get("configRoot"):
            lines.append(f"CONFIG_ROOT {result['configRoot']}")
        if result.get("state"):
            lines.append(f"STATE {result['state']}")
        changes = result.get("changes")
        if changes:
            for key in ("create", "replace", "remove", "unchanged", "conflict"):
                items = changes.get(key, [])
                lines.append(f"{key.upper()} {len(items)}")
                for item_id in items:
                    lines.append(f"  {item_id}")
        if result.get("preserved"):
            lines.append(f"PRESERVE_UNMANAGED {len(result['preserved'])}")
            for rel in result["preserved"]:
                lines.append(f"  {rel}")
        if result.get("backup"):
            backup = result["backup"]
            lines.append(
                f"BACKUP destination={backup.get('destination')} "
                f"created={backup.get('created')} required={backup.get('required')}"
            )
        if result.get("stateChange"):
            lines.append(f"STATE_CHANGE {result['stateChange']}")
        if result.get("verification"):
            verification = result["verification"]
            lines.append(
                f"VERIFICATION ok={verification.get('ok')} "
                f"checkedFiles={verification.get('checkedFiles')} "
                f"checkedSettings={verification.get('checkedSettings')}"
            )
        if result.get("recovered") is not None:
            lines.append(
                f"RECOVERED {'yes' if result.get('recovered') else 'no'}"
            )
        if result.get("conflicts"):
            lines.append(f"CONFLICTS {len(result['conflicts'])}")
        return lines

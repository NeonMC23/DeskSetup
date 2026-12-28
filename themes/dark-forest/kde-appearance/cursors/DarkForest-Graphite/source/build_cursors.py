#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 NeonMC23
"""Build the DarkForest-Graphite Xcursor theme from bundled source assets.

Adapted from vinceliuice/Graphite-cursors source layout (commit
0249b10b36d30746f08fcb925d456fedb3c54b9d). The SVG sources are GPL-3.0-only
derivatives of upstream `src/svg-dark`; this build helper is original DeskSetup
MIT tooling. It requires `rsvg-convert` and ImageMagick (`magick`) at build time.
"""

from __future__ import annotations

import concurrent.futures
import os
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

THEME_DIR = Path(__file__).resolve().parent.parent
SOURCE_DIR = THEME_DIR / "source"
SVG_DIR = SOURCE_DIR / "svg"
CONFIG_DIR = SOURCE_DIR / "config"
CURSOR_LIST = SOURCE_DIR / "cursorList"
CURSORS_DIR = THEME_DIR / "cursors"

SIZE_PX = {
    "x1": 32,
    "x1_25": 40,
    "x1_5": 48,
    "x2": 64,
}


def parse_configs() -> dict[str, list[dict]]:
    configs: dict[str, list[dict]] = {}
    for config in sorted(CONFIG_DIR.glob("*.cursor")):
        rows = []
        for raw in config.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line:
                continue
            parts = line.split()
            nominal, hot_x, hot_y = int(parts[0]), int(parts[1]), int(parts[2])
            ref = Path(parts[3])
            delay = int(parts[4]) if len(parts) > 4 else 50
            rows.append(
                {
                    "nominal": nominal,
                    "hot_x": hot_x,
                    "hot_y": hot_y,
                    "stem": ref.stem,
                    "size_dir": ref.parts[0],
                    "delay": delay,
                }
            )
        if not rows:
            raise SystemExit(f"empty cursor config: {config}")
        configs[config.stem] = rows
    return configs


def render_png(stem: str, px: int, tmp: Path) -> tuple[str, int, Path]:
    svg = SVG_DIR / f"{stem}.svg"
    png = tmp / f"{stem}-{px}.png"
    subprocess.run(
        ["rsvg-convert", "-w", str(px), "-h", str(px), "-o", str(png), str(svg)],
        check=True,
        capture_output=True,
    )
    return stem, px, png


def premultiply(argb: int) -> int:
    value = argb & 0xFFFFFFFF
    alpha = (value >> 24) & 0xFF
    red = (value >> 16) & 0xFF
    green = (value >> 8) & 0xFF
    blue = value & 0xFF
    pr = (red * alpha + 127) // 255
    pg = (green * alpha + 127) // 255
    pb = (blue * alpha + 127) // 255
    return (alpha << 24) | (pr << 16) | (pg << 8) | pb


def encode_xcursor(images: list[dict]) -> bytes:
    header = bytearray(16 + 12 * len(images))
    header[0:4] = b"Xcur"
    struct.pack_into("<III", header, 4, 16, 0x10000, len(images))
    offset = len(header)
    chunks: list[bytes] = []
    for index, image in enumerate(images):
        nominal = image["nominal"]
        px = image["px"]
        struct.pack_into("<III", header, 16 + 12 * index, 0xFFFD0002, nominal, offset)
        chunk = bytearray(36 + px * px * 4)
        struct.pack_into(
            "<9I",
            chunk,
            0,
            36,
            0xFFFD0002,
            nominal,
            1,
            px,
            px,
            image["hot_x"],
            image["hot_y"],
            image["delay"],
        )
        rgba = image["rgba"]
        for pixel in range(px * px):
            red, green, blue, alpha = rgba[pixel * 4 : pixel * 4 + 4]
            value = (alpha << 24) | (red << 16) | (green << 8) | blue
            struct.pack_into("<I", chunk, 36 + pixel * 4, premultiply(value))
        chunks.append(bytes(chunk))
        offset += len(chunk)
    return bytes(header) + b"".join(chunks)


def generate_aliases() -> None:
    for raw in CURSOR_LIST.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line:
            continue
        alias_name, target = line.split()
        link = CURSORS_DIR / alias_name
        if os.path.lexists(link):
            continue
        os.symlink(target, link)


def main() -> int:
    for tool in ("rsvg-convert", "magick"):
        if shutil.which(tool) is None:
            raise SystemExit(f"required build tool not found: {tool}")
    configs = parse_configs()
    if CURSORS_DIR.exists():
        shutil.rmtree(CURSORS_DIR)
    CURSORS_DIR.mkdir(parents=True)
    with tempfile.TemporaryDirectory(prefix="darkforest-graphite-build-") as tmpdir:
        tmp = Path(tmpdir)
        needed = sorted(
            {
                (row["stem"], SIZE_PX[row["size_dir"]])
                for rows in configs.values()
                for row in rows
            }
        )
        pngs: dict[tuple[str, int], Path] = {}
        with concurrent.futures.ThreadPoolExecutor(
            max_workers=min(16, os.cpu_count() or 4)
        ) as pool:
            futures = [pool.submit(render_png, stem, px, tmp) for stem, px in needed]
            for future in concurrent.futures.as_completed(futures):
                stem, px, png = future.result()
                pngs[(stem, px)] = png
        raw_cache: dict[tuple[str, int], bytes] = {}

        def rgba_for(stem: str, px: int) -> bytes:
            key = (stem, px)
            if key not in raw_cache:
                raw_cache[key] = subprocess.run(
                    ["magick", str(pngs[key]), "-depth", "8", "rgba:-"],
                    check=True,
                    capture_output=True,
                ).stdout
            return raw_cache[key]

        for name, rows in sorted(configs.items()):
            images = []
            for row in rows:
                px = SIZE_PX[row["size_dir"]]
                images.append(
                    {
                        "nominal": row["nominal"],
                        "px": px,
                        "hot_x": row["hot_x"],
                        "hot_y": row["hot_y"],
                        "delay": row["delay"],
                        "rgba": rgba_for(row["stem"], px),
                    }
                )
            (CURSORS_DIR / name).write_bytes(encode_xcursor(images))
    generate_aliases()
    print(
        f"built {len(configs)} shapes and "
        f"{sum(1 for path in CURSORS_DIR.iterdir() if path.is_symlink())} aliases"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())

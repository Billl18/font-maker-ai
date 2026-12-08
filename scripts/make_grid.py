#!/usr/bin/env python3
"""Generate high-res Non-Photo Blue font grid templates for tracing."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

DEFAULT_SHEETS = [
    ("sheet_1_upper.png", "ABCDEFGHIJKLMNOPQRSTUVWXYZ", 7, 4),
    ("sheet_2_lower.png", "abcdefghijklmnopqrstuvwxyz", 7, 4),
    ("sheet_3_num_sym.png", "0123456789.,!?-&:'\"/()", 6, 4),
]


def generate_grids(out_dir: Path, cell_w: int = 360, cell_h: int = 360) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    margin = 48
    gap = 16
    manifest: dict = {
        "cell_w": cell_w,
        "cell_h": cell_h,
        "guides_rel": {
            "cap_y": 0.16,
            "x_height_y": 0.36,
            "baseline_y": 0.76,
            "descender_y": 0.92,
        },
        "sheets": [],
    }

    blue_border = (147, 197, 253)     # #93C5FD non-photo blue
    blue_guide = (191, 219, 254)      # lighter cyan-blue guides
    blue_label = (96, 165, 250)       # label blue (also auto-stripped during trace)
    font = ImageFont.load_default()

    for filename, chars, cols, rows in DEFAULT_SHEETS:
        w = margin * 2 + cols * cell_w + (cols - 1) * gap
        h = margin * 2 + rows * cell_h + (rows - 1) * gap
        img = Image.new("RGB", (w, h), (255, 255, 255))
        draw = ImageDraw.Draw(img)

        cells = []
        for idx, ch in enumerate(chars):
            r = idx // cols
            c = idx % cols
            x0 = margin + c * (cell_w + gap)
            y0 = margin + r * (cell_h + gap)
            x1 = x0 + cell_w
            y1 = y0 + cell_h

            draw.rectangle([x0, y0, x1, y1], outline=blue_border, width=2)
            for name, rel_y in manifest["guides_rel"].items():
                gy = int(y0 + rel_y * cell_h)
                color = blue_border if name == "baseline_y" else blue_guide
                draw.line([(x0 + 4, gy), (x1 - 4, gy)], fill=color, width=2 if name == "baseline_y" else 1)

            draw.text((x0 + 10, y0 + 8), ch, fill=blue_label, font=font)
            cells.append({"char": ch, "x0": x0, "y0": y0, "x1": x1, "y1": y1})

        out_path = out_dir / filename
        img.save(out_path, "PNG")
        manifest["sheets"].append({"file": str(out_path), "chars": chars, "cols": cols, "rows": rows, "cells": cells})

    manifest_path = out_dir / "grid_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"[ok] Generated {len(DEFAULT_SHEETS)} font grids + manifest at {out_dir}")
    return manifest_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Create Non-Photo Blue font grid sheets.")
    parser.add_argument("--out-dir", default="scratch/grids", help="Output directory for grid PNGs.")
    parser.add_argument("--cell-size", type=int, default=360, help="Cell pixel width/height.")
    args = parser.parse_args()
    generate_grids(Path(args.out_dir), args.cell_size, args.cell_size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

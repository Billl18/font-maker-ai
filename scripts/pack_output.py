#!/usr/bin/env python3
"""
Safely package deliverable files into a clean ZIP with exact root folders:
  File Asli/<EXACTLY 1 master file: .psd/.mp4/.ttf/.pdf/...>
  Thumbnail/<preview images>
Zero extra top-level wrapper folder when unzipped, refuses >1 master file in File Asli/.
"""

from __future__ import annotations

import argparse
import sys
import zipfile
from pathlib import Path

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}
MASTER_EXTS = {".psd", ".psb", ".mp4", ".ttf", ".otf", ".pdf", ".glb", ".stl", ".3mf", ".step", ".obj"}
SKIP_SUBSTRINGS = ("qa_sheet", "clip_audit", "preview_sheet", "comparison", ".opt.", "listing_info")


def should_skip(path: Path) -> bool:
    low = path.name.lower()
    if low.startswith(".") or low.endswith((".log", ".js", ".json", ".txt")):
        return True
    return any(tok in low for tok in SKIP_SUBSTRINGS)


def pack_folder(src_dir: Path, zip_path: Path) -> list[str]:
    masters: list[Path] = []
    thumbs: list[Path] = []

    for item in sorted(src_dir.rglob("*")):
        if not item.is_file() or item.resolve() == zip_path.resolve() or should_skip(item):
            continue
        ext = item.suffix.lower()
        if item.parent.name.lower() == "thumbnail" or ext in IMAGE_EXTS:
            thumbs.append(item)
        elif ext in MASTER_EXTS:
            masters.append(item)

    if len(masters) != 1:
        names = [m.name for m in masters]
        raise ValueError(
            f"Folder 'File Asli' wajib berisi TEPAT 1 file master, ditemukan {len(masters)}: {names}"
        )
    if not thumbs:
        raise ValueError(f"Tidak ditemukan gambar thumbnail (.png/.jpg) di {src_dir}")

    entries: list[str] = []
    used_arcs: set[str] = set()
    zip_path.parent.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        m = masters[0]
        comp_m = zipfile.ZIP_STORED if m.suffix.lower() == ".mp4" else zipfile.ZIP_DEFLATED
        arc_m = f"File Asli/{m.name}"
        zf.write(m, arcname=arc_m, compress_type=comp_m)
        entries.append(arc_m)

        for t in thumbs:
            arc_t = f"Thumbnail/{t.name}"
            if arc_t in used_arcs:
                arc_t = f"Thumbnail/{t.parent.name}_{t.name}"
            used_arcs.add(arc_t)
            zf.write(t, arcname=arc_t, compress_type=zipfile.ZIP_DEFLATED)
            entries.append(arc_t)

    return entries


def main() -> int:
    parser = argparse.ArgumentParser(description="Package deliverable folder into File Asli/ (1 file) + Thumbnail/ ZIP.")
    parser.add_argument("folder", help="Path to output folder containing master & thumbnail files.")
    parser.add_argument("--name", default=None, help="Optional output zip stem name (default: folder name).")
    parser.add_argument("--dest", default=None, help="Optional exact output .zip file path.")
    args = parser.parse_args()

    src_dir = Path(args.folder).resolve()
    if not src_dir.is_dir():
        print(f"[error] Folder not found: {src_dir}", file=sys.stderr)
        return 1

    if args.dest:
        zip_path = Path(args.dest).resolve()
    else:
        stem = args.name.strip() if args.name else src_dir.name
        zip_path = src_dir.parent / f"{stem}.zip"

    try:
        entries = pack_folder(src_dir, zip_path)
    except ValueError as exc:
        print(f"[error] {exc}", file=sys.stderr)
        return 1

    print(f"[ok] Created archive: {zip_path} ({zip_path.stat().st_size} bytes)")
    for e in entries:
        print(f"     - {e}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

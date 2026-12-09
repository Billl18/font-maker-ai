#!/usr/bin/env python3
"""
Safely package deliverable files into a clean ZIP with exact root folders:
  File Asli/<master files>
  Thumbnail/<preview images>
Zero extra top-level wrapper folder when unzipped, zero inline python3 -c!
"""

from __future__ import annotations

import argparse
import sys
import zipfile
from pathlib import Path

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}
SKIP_SUBSTRINGS = ("qa_sheet", "clip_audit", "preview_sheet", ".opt.")


def should_skip(path: Path) -> bool:
    low = path.name.lower()
    if low.startswith(".") or low.endswith((".log", ".js")):
        return True
    return any(tok in low for tok in SKIP_SUBSTRINGS)


def pack_folder(src_dir: Path, zip_path: Path) -> list[str]:
    entries: list[str] = []
    used_arcs: set[str] = set()
    zip_path.parent.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(zip_path, "w") as zf:
        for item in sorted(src_dir.rglob("*")):
            if not item.is_file() or item.resolve() == zip_path.resolve() or should_skip(item):
                continue

            ext = item.suffix.lower()
            is_thumb = (item.parent.name.lower() == "thumbnail") or (ext in IMAGE_EXTS)
            bucket = "Thumbnail" if is_thumb else "File Asli"
            arcname = f"{bucket}/{item.name}"
            if arcname in used_arcs:
                arcname = f"{bucket}/{item.parent.name}_{item.name}"
            used_arcs.add(arcname)

            comp = zipfile.ZIP_STORED if ext in {".mp4", ".psd"} else zipfile.ZIP_DEFLATED
            zf.write(item, arcname=arcname, compress_type=comp)
            entries.append(arcname)
    return entries


def main() -> int:
    parser = argparse.ArgumentParser(description="Package deliverable folder into File Asli/ + Thumbnail/ ZIP.")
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

    entries = pack_folder(src_dir, zip_path)
    if not entries:
        print(f"[error] No packable files found in: {src_dir}", file=sys.stderr)
        return 1

    print(f"[ok] Created archive: {zip_path} ({zip_path.stat().st_size} bytes)")
    for e in entries:
        print(f"     - {e}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

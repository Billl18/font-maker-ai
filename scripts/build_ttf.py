#!/usr/bin/env python3
"""
Universal Font Builder:
Extracts glyphs from Non-Photo Blue grid sheets (or individual PNGs), traces smooth
vector outlines via potracer -> fontTools Cu2Qu, computes Deskewed Optical Contour
Sidebearings & GPOS Pair Kerning, and writes a valid .ttf font.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np
import potrace
from PIL import Image, ImageDraw
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen

UPM = 1000
ASCENDER = 800
DESCENDER = -200
CAP_HEIGHT = 720
X_HEIGHT = 500

CAPS_ROUND = set("CGOSU")
LOWER_FLAT = set("mnrvwxz")
LOWER_ROUND = set("aceosu")
LOWER_ASC = set("bdhkl")
LOWER_DESC = set("gpqy")
DIGITS_ROUND = set("035689")
DIGITS_FLAT = set("1247")
PUNCT_KERN = set(".,:;'-!?\"")

CHAR_TO_GLYPH_NAME = {
    " ": "space",
    "0": "zero", "1": "one", "2": "two", "3": "three", "4": "four",
    "5": "five", "6": "six", "7": "seven", "8": "eight", "9": "nine",
    ".": "period", ",": "comma", "!": "exclam", "?": "question",
    "-": "hyphen", "&": "ampersand", ":": "colon", "'": "quotesingle",
    '"': "quotedbl", "/": "slash", "(": "parenleft", ")": "parenright",
    "_": "underscore", "+": "plus", "=": "equal", "@": "at",
    "#": "numbersign", "$": "dollar", "%": "percent", "*": "asterisk",
}


def glyph_name_for_char(ch: str) -> str:
    if ch in CHAR_TO_GLYPH_NAME:
        return CHAR_TO_GLYPH_NAME[ch]
    if ("A" <= ch <= "Z") or ("a" <= ch <= "z"):
        return ch
    return f"uni{ord(ch):04X}"


def extract_ink_mask(rgb_arr: np.ndarray, threshold: int = 165) -> np.ndarray:
    """Extract dark ink pixels while cleanly stripping non-photo blue grid lines."""
    r = rgb_arr[:, :, 0].astype(np.int16)
    g = rgb_arr[:, :, 1].astype(np.int16)
    b = rgb_arr[:, :, 2].astype(np.int16)
    # Non-photo blue / cyan lines have higher blue than red and lighter luminance
    is_blue_guide = (b - np.maximum(r, g) > 18) | ((b - r > 22) & (g > 110))
    luma = (0.299 * r + 0.587 * g + 0.114 * b)
    ink = (luma < threshold) & (~is_blue_guide)
    return ink


def trace_mask_to_recording(
    ink_mask: np.ndarray,
    baseline_px: float,
    scale_to_upm: float,
    alphamax: float,
    turdsize: int,
) -> tuple[RecordingPen | None, tuple[float, float, float, float] | None]:
    """Trace binary mask into a normalized RecordingPen using potracer."""
    if not np.any(ink_mask):
        return None, None

    bmp = potrace.Bitmap(~ink_mask.astype(bool))
    path = bmp.trace(turdsize=turdsize, alphamax=alphamax)

    rec = RecordingPen()
    for curve in path.curves:
        sx, sy = curve.start_point.x, curve.start_point.y
        rec.moveTo((sx * scale_to_upm, (baseline_px - sy) * scale_to_upm))
        for seg in curve.segments:
            ex, ey = seg.end_point.x * scale_to_upm, (baseline_px - seg.end_point.y) * scale_to_upm
            if seg.is_corner:
                cx, cy = seg.c.x * scale_to_upm, (baseline_px - seg.c.y) * scale_to_upm
                rec.lineTo((cx, cy))
                rec.lineTo((ex, ey))
            else:
                c1x, c1y = seg.c1.x * scale_to_upm, (baseline_px - seg.c1.y) * scale_to_upm
                c2x, c2y = seg.c2.x * scale_to_upm, (baseline_px - seg.c2.y) * scale_to_upm
                rec.curveTo((c1x, c1y), (c2x, c2y), (ex, ey))
        rec.closePath()

    bp = BoundsPen(None)
    rec.replay(bp)
    return rec, bp.bounds


def recording_to_tt_glyph(rec: RecordingPen, dx: float):
    tt_pen = TTGlyphPen(None)
    cu2qu_pen = Cu2QuPen(tt_pen, max_err=1.0, reverse_direction=True)
    if dx != 0:
        t_pen = TransformPen(cu2qu_pen, (1, 0, 0, 1, dx, 0))
        rec.replay(t_pen)
    else:
        rec.replay(cu2qu_pen)
    return tt_pen.glyph()


def transform_recording(rec: RecordingPen, scale: float, dy: float) -> tuple[RecordingPen, tuple[float, float, float, float] | None]:
    """Apply uniform scale and vertical baseline shift to a RecordingPen."""
    if abs(scale - 1.0) < 1e-6 and abs(dy) < 1e-6:
        bp = BoundsPen(None)
        rec.replay(bp)
        return rec, bp.bounds
    out = RecordingPen()
    t_pen = TransformPen(out, (scale, 0.0, 0.0, scale, 0.0, dy))
    rec.replay(t_pen)
    bp = BoundsPen(None)
    out.replay(bp)
    return out, bp.bounds


def compute_metric_adjustment(
    ch: str,
    bounds: tuple[float, float, float, float],
    ref_x_height: float,
    ref_asc_y: float,
    is_pixel: bool,
    swash_safe: bool = False,
) -> tuple[float, float]:
    """Return (uniform_scale, dy) to lock baseline, cap_height, x_height, and overshoot per glyph class."""
    _, y_min, _, y_max = bounds
    h = y_max - y_min
    if h <= 10.0:
        return 1.0, 0.0

    t_ymin: float | None = None
    t_ymax: float | None = None
    cap_f = float(CAP_HEIGHT)

    if "A" <= ch <= "Z":
        if ch == "J":
            t_ymax = cap_f
        elif ch == "Q":
            t_ymax = cap_f + 14.0
        elif ch == "A":
            t_ymin, t_ymax = 0.0, cap_f + 14.0
        elif ch in ("V", "W"):
            t_ymin, t_ymax = -14.0, cap_f
        elif ch in CAPS_ROUND:
            t_ymin, t_ymax = -14.0, cap_f + 14.0
        else:
            t_ymin, t_ymax = 0.0, cap_f
    elif "a" <= ch <= "z":
        if ch in LOWER_FLAT:
            t_ymin, t_ymax = 0.0, ref_x_height
        elif ch in LOWER_ROUND:
            t_ymin, t_ymax = -12.0, ref_x_height + 12.0
        elif ch in LOWER_ASC:
            t_ymin = -10.0 if ch == "b" else 0.0
            t_ymax = ref_asc_y
        elif ch in ("i", "t"):
            t_ymin = 0.0
        elif ch == "f":
            t_ymax = ref_asc_y
        elif ch in LOWER_DESC:
            t_ymax = ref_x_height + (10.0 if ch in ("g", "q") else 0.0)
        # 'j' has both dot and descender tail -> preserve natural alignment
    elif ch in DIGITS_ROUND:
        t_ymin, t_ymax = -12.0, cap_f + 12.0
    elif ch in DIGITS_FLAT:
        t_ymin, t_ymax = 0.0, cap_f

    if is_pixel:
        if t_ymin is not None:
            return 1.0, float(t_ymin - y_min)
        if t_ymax is not None:
            return 1.0, float(t_ymax - y_max)
        return 1.0, 0.0

    s_uni = 1.0
    if t_ymin is not None and t_ymax is not None and h > 40.0:
        target_h = t_ymax - t_ymin
        # Preserve sweeping decorative swashes without shrinking the glyph body
        if swash_safe and h > target_h * 1.18:
            dy = float(t_ymin - y_min) if abs(t_ymin - y_min) <= 55.0 else 0.0
            return 1.0, dy
        raw_s = target_h / h
        if abs(raw_s - 1.0) > 0.02:
            s_uni = max(0.86, min(1.14, raw_s))
        dy = t_ymin - y_min * s_uni
        return s_uni, float(dy)
    if t_ymin is not None:
        dy = float(t_ymin - y_min)
        if swash_safe and abs(dy) > 65.0:
            dy = 0.0
        return 1.0, dy
    if t_ymax is not None:
        dy = float(t_ymax - y_max)
        if swash_safe and abs(dy) > 65.0:
            dy = 0.0
        return 1.0, dy
    return 1.0, 0.0


def estimate_stroke_width_upm(ink_mask: np.ndarray, unit_scale: float) -> float | None:
    """Estimate median glyph stem thickness in font units via horizontal/vertical run-length scan."""
    if not np.any(ink_mask):
        return None
    runs: list[int] = []
    for axis_arr in (ink_mask, ink_mask.T):
        padded = np.pad(axis_arr.astype(np.int8), ((0, 0), (1, 1)), mode="constant")
        diffs = np.diff(padded, axis=1)
        starts = np.nonzero(diffs == 1)
        ends = np.nonzero(diffs == -1)
        lengths = ends[1] - starts[1]
        valid = lengths[lengths >= 3]
        if len(valid) > 0:
            # Take lower 40% of runs per scan to capture stem thickness rather than long horizontal bars
            runs.append(int(np.percentile(valid, 35)))
    if not runs:
        return None
    return float(min(runs) * unit_scale)


def estimate_slant_deg(masks: list[np.ndarray]) -> float:
    """Estimate dominant italic/calligraphy slant in degrees from glyph ink strokes."""
    slopes = []
    for m in masks:
        ys, xs = np.nonzero(m)
        if len(ys) < 40:
            continue
        yc = ys.mean()
        xc = xs.mean()
        dy = ys - yc
        dx = xs - xc
        denom = float(np.sum(dy * dy))
        if denom < 100.0:
            continue
        # Note: in image coords y goes down, so positive dx for negative dy => leaning right
        slope = -float(np.sum(dx * dy)) / denom
        deg = math.degrees(math.atan(slope))
        if -5.0 <= deg <= 35.0:
            slopes.append(deg)
    if not slopes:
        return 0.0
    med = float(np.median(slopes))
    return med if abs(med) >= 4.0 else 0.0


def build_scanline_envelope(
    ink_mask: np.ndarray,
    baseline_px: float,
    scale_to_upm: float,
    shift_x_font: float,
    slant_deg: float,
    y_samples: np.ndarray,
    glyph_scale: float = 1.0,
    dy_font: float = 0.0,
) -> tuple[np.ndarray, np.ndarray]:
    """
    Build deskewed left(y) and right(y) contour edges across y_samples in font units.
    Deskewing along slant_angle makes slanted stems/glyphs align vertically for accurate optical kerning.
    """
    tan_s = math.tan(math.radians(slant_deg))
    left = np.full(len(y_samples), np.inf, dtype=np.float64)
    right = np.full(len(y_samples), -np.inf, dtype=np.float64)

    ys_px, xs_px = np.nonzero(ink_mask)
    if len(ys_px) == 0:
        return left, right

    eff_scale = scale_to_upm * glyph_scale
    x_font = xs_px * eff_scale + shift_x_font
    y_font = (baseline_px - ys_px) * eff_scale + dy_font
    x_deskew = x_font - y_font * tan_s

    step = y_samples[1] - y_samples[0]
    idx = np.rint((y_font - y_samples[0]) / step).astype(np.int32)
    valid = (idx >= 0) & (idx < len(y_samples))
    for i, xd in zip(idx[valid], x_deskew[valid]):
        if xd < left[i]:
            left[i] = xd
        if xd > right[i]:
            right[i] = xd
    return left, right


def compute_optical_sidebearings(
    left_raw: np.ndarray,
    right_raw: np.ndarray,
    y_samples: np.ndarray,
    ch: str,
    x_min: float,
    x_max: float,
    base_sb: float,
    tightness_factor: float,
    ref_x_height: float,
) -> tuple[int, int]:
    """Compute shape-aware optical sidebearings based on core-zone contour inset."""
    min_sb = 16.0 * tightness_factor
    if ch in PUNCT_KERN:
        sb = int(round(max(min_sb, base_sb * 0.80)))
        return sb, sb

    y_hi = CAP_HEIGHT * 0.85 if ("A" <= ch <= "Z" or "0" <= ch <= "9") else ref_x_height * 0.90
    zone = (y_samples >= 24.0) & (y_samples <= y_hi)
    valid_l = left_raw[zone]
    valid_l = valid_l[np.isfinite(valid_l)]
    valid_r = right_raw[zone]
    valid_r = valid_r[np.isfinite(valid_r)]

    inset_l = float(np.mean(valid_l - x_min)) if len(valid_l) > 0 else 0.0
    inset_r = float(np.mean(x_max - valid_r)) if len(valid_r) > 0 else 0.0
    sb_l = max(min_sb, base_sb - 0.45 * min(95.0, max(0.0, inset_l)))
    sb_r = max(min_sb, base_sb - 0.45 * min(95.0, max(0.0, inset_r)))
    return int(round(sb_l)), int(round(sb_r))


def compute_core_optical_gap(
    l_right: np.ndarray,
    r_left: np.ndarray,
    y_samples: np.ndarray,
    core_y_min: float,
    core_y_max: float,
    adv_l: float,
) -> float | None:
    """Compute weighted optical visual gap in the target vertical zone."""
    core_mask = (y_samples >= core_y_min) & (y_samples <= core_y_max)
    valid_gaps = []
    for i in np.nonzero(core_mask)[0]:
        lr = l_right[i]
        if not np.isfinite(lr):
            continue
        lo = max(0, i - 2)
        hi = min(len(y_samples), i + 3)
        rl_slice = r_left[lo:hi]
        finite_rl = rl_slice[np.isfinite(rl_slice)]
        if len(finite_rl) > 0:
            gap = (float(np.min(finite_rl)) + adv_l) - lr
            valid_gaps.append(gap)
    if not valid_gaps:
        return None
    gaps = np.array(valid_gaps, dtype=np.float64)
    p15 = float(np.percentile(gaps, 15))
    med = float(np.median(gaps))
    return 0.30 * p15 + 0.70 * med


def min_collision_clearance(
    l_right: np.ndarray,
    r_left: np.ndarray,
    adv_l: float,
    kern: float,
    neighborhood: int = 2,
) -> float | None:
    """Minimum horizontal clearance across ALL vertical heights (including ascender/swash/descender)."""
    min_gap = None
    n = len(l_right)
    for i in range(n):
        lr = l_right[i]
        if not np.isfinite(lr):
            continue
        lo = max(0, i - neighborhood)
        hi = min(n, i + neighborhood + 1)
        rl_slice = r_left[lo:hi]
        finite_rl = rl_slice[np.isfinite(rl_slice)]
        if len(finite_rl) > 0:
            gap = (float(np.min(finite_rl)) + adv_l + kern) - lr
            if min_gap is None or gap < min_gap:
                min_gap = gap
    return min_gap


def check_cell_edge_clipping(ink_mask: np.ndarray, pad: int = 3) -> list[str]:
    """Detect glyph ink touching or sliced against top, bottom, left, or right cell boundaries."""
    h, w = ink_mask.shape
    sides: list[str] = []
    if h <= pad * 2 or w <= pad * 2:
        return sides
    if np.any(ink_mask[:pad, :]):
        sides.append("TOP")
    if np.any(ink_mask[-pad:, :]):
        sides.append("BOTTOM")
    if np.any(ink_mask[:, :pad]):
        sides.append("LEFT")
    if np.any(ink_mask[:, -pad:]):
        sides.append("RIGHT")
    return sides


def save_clip_audit_sheet(flagged: list[tuple[str, np.ndarray, list[str]]], out_path: Path) -> None:
    """Save visual QA sheet highlighting every glyph whose outline clipped a cell boundary."""
    if not flagged:
        return
    cols = min(6, len(flagged))
    rows = (len(flagged) + cols - 1) // cols
    tw, th = 220, 260
    sheet = Image.new("RGB", (cols * tw + 24, rows * th + 24), (250, 245, 245))
    draw = ImageDraw.Draw(sheet)
    for idx, (ch, mask, sides) in enumerate(flagged):
        r, c = divmod(idx, cols)
        ox, oy = 12 + c * tw, 12 + r * th
        # Render glyph mask inside padded box
        mh, mw = mask.shape
        rgb = np.full((mh, mw, 3), 255, dtype=np.uint8)
        rgb[mask] = (15, 23, 42)
        pil_m = Image.fromarray(rgb).resize((180, 210), Image.Resampling.NEAREST)
        sheet.paste(pil_m, (ox + 20, oy + 10))
        draw.rectangle([ox + 19, oy + 9, ox + 200, oy + 220], outline=(220, 38, 38), width=3)
        draw.text((ox + 20, oy + 226), f"'{ch}' CLIP: {','.join(sides)}", fill=(185, 28, 28))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, "PNG")


def build_font(config_path: Path, allow_clipped: bool = False) -> Path:
    cfg = json.loads(config_path.read_text(encoding="utf-8-sig"))
    font_name = cfg.get("font_name", "CustomFont").strip()
    slug = cfg.get("slug") or font_name.lower().replace(" ", "_")
    if "output_ttf" in cfg:
        out_ttf = Path(cfg["output_ttf"])
    elif "out_dir" in cfg:
        out_ttf = Path(cfg["out_dir"]) / f"{slug}.ttf"
    else:
        out_ttf = Path(f"output/{slug}.ttf")
    out_ttf.parent.mkdir(parents=True, exist_ok=True)

    style = cfg.get("style_profile") or cfg.get("style") or {}
    connection_mode = style.get("connection_mode", "separate")  # separate | swash_tuck | connected_script | monospace
    curve_mode = style.get("curve_mode", "smooth")              # smooth | balanced | sharp | pixel
    tightness = style.get("spacing_tightness", "normal")        # tight | normal | loose | float
    slant_cfg = style.get("slant_angle", "auto")
    kern_overrides: dict[str, int] = cfg.get("kern_overrides", {})

    alphamax_map = {"smooth": 1.15, "balanced": 0.85, "sharp": 0.25, "pixel": 0.0}
    alphamax = alphamax_map.get(curve_mode, 1.0)
    manifest_preset = "standard"

    # Load character masks either from grid manifest/sheets or explicit char->image map
    char_cells: list[tuple[str, np.ndarray, float]] = []  # (char, mask, baseline_px_in_cell)
    clipped_items: list[tuple[str, np.ndarray, list[str]]] = []
    missing_cells: list[str] = []
    gutter_leaks: list[str] = []
    manifest_path = cfg.get("manifest") or cfg.get("manifest_path")
    filled_sheets = cfg.get("filled_sheets") or cfg.get("rendered_sheets")
    if manifest_path:
        manifest = json.loads(Path(manifest_path).read_text(encoding="utf-8-sig"))
        manifest_preset = str(manifest.get("preset", "standard"))
        rel_base = manifest["guides_rel"]["baseline_y"]
        for idx, sh in enumerate(manifest["sheets"]):
            if filled_sheets and idx < len(filled_sheets):
                img_path = Path(filled_sheets[idx])
            else:
                img_path = Path(sh.get("rendered_image") or sh["file"])
            pil_img = Image.open(img_path).convert("RGB")
            exp_w = sh.get("expected_w")
            exp_h = sh.get("expected_h")
            if exp_w and exp_h and pil_img.size != (exp_w, exp_h):
                pil_img = pil_img.resize((int(exp_w), int(exp_h)), Image.Resampling.LANCZOS)
            arr = np.array(pil_img)

            # Check interior gutters between boxes for ink spilling or drifting outside cells
            sheet_ink = extract_ink_mask(arr)
            gutter_mask = sheet_ink.copy()
            min_x0 = min(c["x0"] for c in sh["cells"])
            min_y0 = min(c["y0"] for c in sh["cells"])
            max_x1 = max(c["x1"] for c in sh["cells"])
            max_y1 = max(c["y1"] for c in sh["cells"])
            for cell in sh["cells"]:
                x0, y0, x1, y1 = cell["x0"], cell["y0"], cell["x1"], cell["y1"]
                gutter_mask[max(0, y0 - 2):min(arr.shape[0], y1 + 2), max(0, x0 - 2):min(arr.shape[1], x1 + 2)] = False
                # Exclude small gutter character label zone directly above top-left of each cell
                gutter_mask[max(0, y0 - 28):y0, x0:min(arr.shape[1], x0 + 36)] = False
            inner_gutter = gutter_mask[min_y0:max_y1, min_x0:max_x1]
            leak_px = int(np.sum(inner_gutter))
            if leak_px >= 40:
                gutter_leaks.append(f"sheet_{idx + 1} ({img_path.name}: {leak_px}px ink spilled outside boxes)")

            for cell in sh["cells"]:
                ch = cell["char"]
                crop = arr[cell["y0"]:cell["y1"], cell["x0"]:cell["x1"]]
                mask = extract_ink_mask(crop)
                # Strip only outer 2px where the blue frame sits, then inspect 4px inner edge for clipped ink
                mask[:2, :] = False; mask[-2:, :] = False
                mask[:, :2] = False; mask[:, -2:] = False
                ink_count = int(np.sum(mask))
                if ink_count < 15 and (("A" <= ch <= "Z") or ("a" <= ch <= "z") or ("0" <= ch <= "9")):
                    missing_cells.append(ch)
                clip_sides = check_cell_edge_clipping(mask, pad=4)
                if clip_sides:
                    clipped_items.append((ch, mask.copy(), clip_sides))
                base_px = rel_base * crop.shape[0]
                if np.any(mask):
                    char_cells.append((ch, mask, base_px))
    elif "glyph_images" in cfg:
        rel_base = float(cfg.get("baseline_rel", 0.65))
        for ch, img_file in cfg["glyph_images"].items():
            arr = np.array(Image.open(img_file).convert("RGB"))
            mask = extract_ink_mask(arr)
            clip_sides = check_cell_edge_clipping(mask, pad=2)
            if clip_sides:
                clipped_items.append((ch, mask.copy(), clip_sides))
            if np.any(mask):
                char_cells.append((ch, mask, rel_base * arr.shape[0]))
    else:
        raise ValueError("Config must specify either 'manifest' or 'glyph_images'.")

    swash_safe = bool(style.get("swash_safe", connection_mode == "swash_tuck" or manifest_preset == "ornate"))
    default_turd = 2 if (swash_safe or manifest_preset == "ornate") else 4
    turdsize = int(style.get("turdsize", default_turd))

    if missing_cells or gutter_leaks:
        issues = []
        if missing_cells:
            issues.append(f"Missing/empty grid cells: {','.join(missing_cells)}")
        if gutter_leaks:
            issues.append(f"Gutter drift/spill outside boxes: {'; '.join(gutter_leaks)}")
        msg = f"[GRID-ERROR] {' | '.join(issues)}. Regenerate grid sheet with aligned letters strictly inside each frame!"
        if not allow_clipped:
            raise RuntimeError(msg)
        print(f"[warn] {msg}")

    if clipped_items:
        audit_path = out_ttf.parent / f"{slug}_clip_audit.png"
        save_clip_audit_sheet(clipped_items, audit_path)
        summary = "; ".join(f"'{ch}' ({','.join(sides)})" for ch, _, sides in clipped_items)
        msg = (
            f"[CLIP-ERROR] {len(clipped_items)} glyph(s) touched/clipped cell border: {summary}. "
            f"Audit sheet saved to: {audit_path}. "
            f"Fix glyph scale/padding inside grid boxes (top/bottom/left/right) before building TTF!"
        )
        if not allow_clipped:
            raise RuntimeError(msg)
        print(f"[warn] {msg}")
    else:
        print(f"[ok] Grid QA passed: {len(char_cells)} glyphs strictly inside boxes (0 clipped, 0 missing, 0 gutter leaks)")

    if not char_cells:
        raise RuntimeError("No glyph ink found in any input images.")

    # Compute unified scale across the font from uppercase cap-height (baseline -> top of capitals)
    upper_heights = []
    for ch, m, base_px in char_cells:
        if "A" <= ch <= "Z":
            ys = np.nonzero(m)[0]
            if len(ys) > 0:
                upper_heights.append(base_px - float(np.min(ys)))
    ref_cap_px = float(np.median(upper_heights)) if upper_heights else float(char_cells[0][1].shape[0] * 0.60)
    scale_to_upm = CAP_HEIGHT / max(20.0, ref_cap_px)

    # Trace all glyphs first so global metrics (x-height, ascender height, stroke weights) are calibrated together
    raw_items: list[dict] = []
    seen_gnames: set[str] = set()
    x_heights: list[float] = []
    asc_tops: list[float] = []

    for ch, mask, base_px in char_cells:
        gname = glyph_name_for_char(ch)
        if gname in seen_gnames or gname in (".notdef", "space"):
            continue
        rec, bounds = trace_mask_to_recording(mask, base_px, scale_to_upm, alphamax, turdsize)
        if rec is None or bounds is None:
            continue
        seen_gnames.add(gname)
        _, y_min, _, y_max = bounds
        if ch in (LOWER_FLAT | LOWER_ROUND):
            x_heights.append(float(y_max - y_min))
        if ch in LOWER_ASC:
            asc_tops.append(float(y_max))
        raw_items.append({"ch": ch, "gname": gname, "mask": mask, "base_px": base_px, "rec": rec, "bounds": bounds})

    ref_x_height = float(np.clip(np.median(x_heights), 420.0, 600.0)) if x_heights else float(X_HEIGHT)
    ref_asc_y = float(np.clip(np.median(asc_tops), float(CAP_HEIGHT) - 10.0, float(ASCENDER) + 60.0)) if asc_tops else float(max(CAP_HEIGHT, 740))
    metric_lock = bool(style.get("metric_lock", connection_mode != "connected_script" and not style.get("allow_bounce", False)))
    is_pixel = (curve_mode == "pixel")

    if slant_cfg == "auto":
        sample_masks = [it["mask"] for it in raw_items if ("A" <= it["ch"] <= "Z") or ("a" <= it["ch"] <= "z")]
        slant_deg = estimate_slant_deg(sample_masks)
    else:
        slant_deg = float(slant_cfg)

    if isinstance(tightness, (int, float)):
        tightness_factor = float(tightness)
    else:
        tightness_factor = {"tight": 0.78, "normal": 1.0, "loose": 1.32}.get(str(tightness), 1.0)
    base_sb = 54.0 * tightness_factor

    glyph_order = [".notdef", "space"]
    cmap: dict[int, str] = {0x20: "space"}
    glyphs: dict[str, object] = {}
    metrics: dict[str, tuple[int, int]] = {}

    # Empty .notdef and space
    empty_pen = TTGlyphPen(None)
    glyphs[".notdef"] = empty_pen.glyph()
    metrics[".notdef"] = (500, 0)
    glyphs["space"] = TTGlyphPen(None).glyph()
    metrics["space"] = (int(280 * tightness_factor), 0)

    y_samples = np.arange(-480.0, 1020.0, 4.0)
    envelopes: dict[str, tuple[np.ndarray, np.ndarray]] = {}
    char_by_gname: dict[str, str] = {}
    gname_by_char: dict[str, str] = {}
    global_y_min = float(DESCENDER)
    global_y_max = float(ASCENDER)
    upper_weights: dict[str, float] = {}
    lower_weights: dict[str, float] = {}

    mono_advance = int(round(max(580, 620 * tightness_factor)))

    for it in raw_items:
        ch = it["ch"]
        gname = it["gname"]
        mask = it["mask"]
        base_px = it["base_px"]
        rec = it["rec"]
        bounds = it["bounds"]

        if metric_lock:
            s_uni, dy_snap = compute_metric_adjustment(ch, bounds, ref_x_height, ref_asc_y, is_pixel, swash_safe=swash_safe)
        else:
            s_uni, dy_snap = 1.0, 0.0

        rec, bounds = transform_recording(rec, s_uni, dy_snap)
        if bounds is None:
            continue

        x_min, y_min, x_max, y_max = bounds
        global_y_min = min(global_y_min, float(y_min))
        global_y_max = max(global_y_max, float(y_max))
        raw_w = x_max - x_min

        sw = estimate_stroke_width_upm(mask, scale_to_upm * s_uni)
        if sw is not None:
            if "A" <= ch <= "Z":
                upper_weights[ch] = sw
            elif "a" <= ch <= "z":
                lower_weights[ch] = sw

        if connection_mode == "monospace":
            shift_x = int(round((mono_advance - raw_w) / 2.0 - x_min))
            lsb = int(round((mono_advance - raw_w) / 2.0))
            adv = mono_advance
        else:
            raw_l, raw_r = build_scanline_envelope(mask, base_px, scale_to_upm, 0.0, 0.0, y_samples, s_uni, dy_snap)
            sb_l, sb_r = compute_optical_sidebearings(raw_l, raw_r, y_samples, ch, x_min, x_max, base_sb, tightness_factor, ref_x_height)
            shift_x = int(round(sb_l - x_min))
            lsb = sb_l
            adv = int(round(raw_w + sb_l + sb_r))

        glyph = recording_to_tt_glyph(rec, shift_x)
        glyph_order.append(gname)
        cmap[ord(ch)] = gname
        glyphs[gname] = glyph
        metrics[gname] = (max(120, adv), lsb)
        char_by_gname[gname] = ch
        gname_by_char[ch] = gname

        # Finalize deskewed envelope in actual glyph coordinates
        envelopes[gname] = build_scanline_envelope(mask, base_px, scale_to_upm, shift_x, slant_deg, y_samples, s_uni, dy_snap)

    if metric_lock:
        print(f"[ok] Metric Lock active ({'pixel-snap' if is_pixel else 'class-normalized'}): cap={CAP_HEIGHT} xHeight={round(ref_x_height)} asc={round(ref_asc_y)}")

    weight_tol = 0.30 if swash_safe else 0.24
    for label, wmap in (("upper", upper_weights), ("lower", lower_weights)):
        if len(wmap) >= 4:
            med_w = float(np.median(list(wmap.values())))
            outliers = [f"'{c}'={w:.0f}u" for c, w in sorted(wmap.items()) if med_w > 0 and abs(w - med_w) / med_w > weight_tol]
            if outliers:
                print(f"[warn] Stroke weight outliers ({label} median={med_w:.0f}u): {', '.join(outliers[:10])}")
            else:
                print(f"[ok] Stroke weight consistent ({label} median={med_w:.0f}u)")

    # Compute Deskewed Optical Contour Pair Kerning (GPOS)
    kern_pairs: dict[tuple[str, str], int] = {}
    if connection_mode != "monospace":
        target_core_gap = (94.0 if connection_mode == "swash_tuck" else 104.0) * tightness_factor
        hard_min_gap = 54.0 * tightness_factor
        kern_glyphs = [
            g for g in glyph_order
            if g not in {".notdef", "space"} and (
                ("A" <= char_by_gname[g] <= "Z") or
                ("a" <= char_by_gname[g] <= "z") or
                ("0" <= char_by_gname[g] <= "9") or
                (char_by_gname[g] in PUNCT_KERN)
            )
        ]

        for lg in kern_glyphs:
            l_ch = char_by_gname[lg]
            adv_l = float(metrics[lg][0])
            _, l_right = envelopes[lg]
            l_is_punct = l_ch in PUNCT_KERN
            for rg in kern_glyphs:
                r_ch = char_by_gname[rg]
                r_left, _ = envelopes[rg]
                r_is_punct = r_ch in PUNCT_KERN
                if l_is_punct and r_is_punct:
                    continue

                # In connected_script, lowercase-to-lowercase joins around lower x-height
                if connection_mode == "connected_script" and ("a" <= l_ch <= "z") and ("a" <= r_ch <= "z"):
                    join_gap = compute_core_optical_gap(l_right, r_left, y_samples, 30.0, 260.0, adv_l)
                    if join_gap is None:
                        continue
                    delta = -4.0 - join_gap  # slight overlap at entry/exit stroke
                    min_clr = min_collision_clearance(l_right, r_left, adv_l, delta, neighborhood=1)
                    if min_clr is not None and min_clr < -14.0:
                        delta += (-14.0 - min_clr)
                    kval = int(round(delta))
                else:
                    y_lo, y_hi = 24.0, ref_x_height * 0.84
                    tgt_gap = target_core_gap
                    if l_is_punct or r_is_punct:
                        punct_env = l_right if l_is_punct else r_left
                        py = y_samples[np.isfinite(punct_env)]
                        if len(py) == 0:
                            continue
                        y_lo = float(np.min(py)) - 16.0
                        y_hi = float(np.max(py)) + 16.0
                        tgt_gap = target_core_gap * 0.85

                    core_gap = compute_core_optical_gap(l_right, r_left, y_samples, y_lo, y_hi, adv_l)
                    if core_gap is None:
                        continue
                    delta = tgt_gap - core_gap
                    # Guard against collision across full vertical span
                    min_clr = min_collision_clearance(l_right, r_left, adv_l, delta, neighborhood=2)
                    if min_clr is not None and min_clr < hard_min_gap:
                        delta += (hard_min_gap - min_clr)
                    kval = int(round(delta))

                if abs(kval) >= 6 and abs(kval) <= 480:
                    kern_pairs[(lg, rg)] = kval

    # Apply any explicit visual micro-tuning overrides from AI inspection
    for pair_str, adj in kern_overrides.items():
        if len(pair_str) == 2 and pair_str[0] in gname_by_char and pair_str[1] in gname_by_char:
            lg = gname_by_char[pair_str[0]]
            rg = gname_by_char[pair_str[1]]
            base_k = kern_pairs.get((lg, rg), 0)
            kern_pairs[(lg, rg)] = int(base_k + int(adj))

    # Compute true vertical bounds across all glyphs so renderers never shear tall swashes or deep descenders
    actual_asc = max(ASCENDER, int(math.ceil(global_y_max + 40)))
    actual_desc = min(DESCENDER, int(math.floor(global_y_min - 40)))

    # Build TTF with FontBuilder
    fb = FontBuilder(UPM, isTTF=True)
    fb.setupGlyphOrder(glyph_order)
    fb.setupCharacterMap(cmap)
    fb.setupGlyf(glyphs)
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=actual_asc, descent=actual_desc)
    fb.setupNameTable({
        "familyName": font_name,
        "styleName": "Regular",
        "uniqueFontIdentifier": f"{font_name}-Regular",
        "fullName": f"{font_name} Regular",
        "psName": f"{font_name.replace(' ', '')}-Regular",
        "version": "Version 1.0",
    })
    fb.setupOS2(
        sTypoAscender=actual_asc,
        sTypoDescender=actual_desc,
        sTypoLineGap=0,
        usWinAscent=actual_asc + 60,
        usWinDescent=abs(actual_desc) + 60,
        sxHeight=int(round(ref_x_height)),
        sCapHeight=CAP_HEIGHT,
    )
    fb.setupPost(italicAngle=-slant_deg)

    if kern_pairs:
        fea_lines = ["languagesystem DFLT dflt;", "languagesystem latn dflt;", "feature kern {"]
        for (lg, rg), val in sorted(kern_pairs.items()):
            if val != 0:
                fea_lines.append(f"  pos {lg} {rg} {val};")
        fea_lines.append("} kern;")
        addOpenTypeFeaturesFromString(fb.font, "\n".join(fea_lines))

    fb.save(str(out_ttf))
    print(f"[ok] Built TTF: {out_ttf} | glyphs={len(glyphs)} | slant={slant_deg:.1f}deg | kern_pairs={len(kern_pairs)}")
    return out_ttf


def main() -> int:
    parser = argparse.ArgumentParser(description="Build universal .ttf font with Deskewed Optical Kerning.")
    parser.add_argument("config", help="Path to JSON build configuration.")
    parser.add_argument("--allow-clipped", action="store_true", help="Proceed even if border-clipping QA flags glyphs (NOT recommended).")
    args = parser.parse_args()
    build_font(Path(args.config), allow_clipped=args.allow_clipped)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

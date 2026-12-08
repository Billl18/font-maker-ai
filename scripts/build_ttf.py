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
) -> tuple[np.ndarray, np.ndarray]:
    """
    Build deskewed left(y) and right(y) contour edges across y_samples in font units.
    Deskewing along slant_angle makes slanted stems/glyphs align vertically for accurate optical kerning.
    """
    h_px, w_px = ink_mask.shape
    tan_s = math.tan(math.radians(slant_deg))
    left = np.full(len(y_samples), np.inf, dtype=np.float64)
    right = np.full(len(y_samples), -np.inf, dtype=np.float64)

    ys_px, xs_px = np.nonzero(ink_mask)
    if len(ys_px) == 0:
        return left, right

    x_font = xs_px * scale_to_upm + shift_x_font
    y_font = (baseline_px - ys_px) * scale_to_upm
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


def compute_core_optical_gap(
    l_right: np.ndarray,
    r_left: np.ndarray,
    y_samples: np.ndarray,
    core_y_min: float,
    core_y_max: float,
    adv_l: float,
) -> float | None:
    """Compute area-weighted visual gap in the core zone (baseline .. x-height) ignoring swash overhangs."""
    core_mask = (y_samples >= core_y_min) & (y_samples <= core_y_max)
    # Dilate row-matching slightly within core so angled strokes interact cleanly
    valid_gaps = []
    for i in np.nonzero(core_mask)[0]:
        lr = l_right[i]
        if not np.isfinite(lr):
            continue
        # Look within +-12 font units vertically on right glyph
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
    # Emphasize the tightest 35% of core rows so optical gap tracks closest core contours
    gaps.sort()
    k = max(1, int(len(gaps) * 0.35))
    return float(np.mean(gaps[:k]))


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
    turdsize = int(style.get("turdsize", 4))

    # Load character masks either from grid manifest/sheets or explicit char->image map
    char_cells: list[tuple[str, np.ndarray, float]] = []  # (char, mask, baseline_px_in_cell)
    clipped_items: list[tuple[str, np.ndarray, list[str]]] = []
    missing_cells: list[str] = []
    gutter_leaks: list[str] = []
    manifest_path = cfg.get("manifest") or cfg.get("manifest_path")
    filled_sheets = cfg.get("filled_sheets") or cfg.get("rendered_sheets")
    if manifest_path:
        manifest = json.loads(Path(manifest_path).read_text(encoding="utf-8-sig"))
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

    if slant_cfg == "auto":
        sample_masks = [m for ch, m, _ in char_cells if ("A" <= ch <= "Z") or ("a" <= ch <= "z")]
        slant_deg = estimate_slant_deg(sample_masks)
    else:
        slant_deg = float(slant_cfg)

    if isinstance(tightness, (int, float)):
        tightness_factor = float(tightness)
    else:
        tightness_factor = {"tight": 0.78, "normal": 1.0, "loose": 1.32}.get(str(tightness), 1.0)
    base_sb = 52.0 * tightness_factor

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

    mono_advance = int(round(max(580, 620 * tightness_factor)))

    for ch, mask, base_px in char_cells:
        gname = glyph_name_for_char(ch)
        if gname in glyphs:
            continue
        rec, bounds = trace_mask_to_recording(mask, base_px, scale_to_upm, alphamax, turdsize)
        if rec is None or bounds is None:
            continue

        x_min, y_min, x_max, y_max = bounds
        global_y_min = min(global_y_min, float(y_min))
        global_y_max = max(global_y_max, float(y_max))
        raw_w = x_max - x_min

        if connection_mode == "monospace":
            shift_x = int(round((mono_advance - raw_w) / 2.0 - x_min))
            lsb = int(round((mono_advance - raw_w) / 2.0))
            adv = mono_advance
        else:
            sb_l = int(round(base_sb))
            sb_r = int(round(base_sb))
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
        envelopes[gname] = build_scanline_envelope(mask, base_px, scale_to_upm, shift_x, slant_deg, y_samples)

    # Compute Deskewed Optical Contour Pair Kerning (GPOS)
    kern_pairs: dict[tuple[str, str], int] = {}
    if connection_mode != "monospace":
        target_core_gap = (96.0 if connection_mode == "swash_tuck" else 108.0) * tightness_factor
        hard_min_gap = 78.0 * tightness_factor
        letter_names = [
            g for g in glyph_order
            if g not in {".notdef", "space"} and (
                ("A" <= char_by_gname[g] <= "Z") or
                ("a" <= char_by_gname[g] <= "z") or
                ("0" <= char_by_gname[g] <= "9")
            )
        ]

        for lg in letter_names:
            l_ch = char_by_gname[lg]
            adv_l = float(metrics[lg][0])
            _, l_right = envelopes[lg]
            for rg in letter_names:
                r_ch = char_by_gname[rg]
                r_left, _ = envelopes[rg]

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
                    core_gap = compute_core_optical_gap(l_right, r_left, y_samples, 20.0, X_HEIGHT * 0.90, adv_l)
                    if core_gap is None:
                        continue
                    delta = target_core_gap - core_gap
                    # Guard against ANY collision across full height (ascenders/swashes/descenders)
                    min_clr = min_collision_clearance(l_right, r_left, adv_l, delta, neighborhood=5)
                    if min_clr is not None and min_clr < hard_min_gap:
                        delta += (hard_min_gap - min_clr)
                    kval = int(round(delta))

                if abs(kval) >= 8 and abs(kval) <= 450:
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
        sxHeight=X_HEIGHT,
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

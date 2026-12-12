#!/usr/bin/env python3
"""
Render Themed Showcase (01_<slug>_thumbnail_bg.png) and Typography Specimen (02_<slug>_thumbnail_1.png)
using exact OpenType GPOS shaping from uharfbuzz + FreeType rendering via Pillow.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFilter, ImageFont


def shape_text(hb_font: hb.Font, text: str, font_px: float, upem: int) -> list[tuple[str, float, float, float]]:
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(hb_font, buf, {"kern": True})

    scale = font_px / float(upem)
    out = []
    for info, pos, ch in zip(buf.glyph_infos, buf.glyph_positions, text):
        out.append((
            ch,
            pos.x_offset * scale,
            pos.y_offset * scale,
            pos.x_advance * scale,
        ))
    return out


def measure_shaped_width(shaped: list[tuple[str, float, float, float]]) -> float:
    return sum(adv for _, _, _, adv in shaped)


def draw_shaped_text(
    draw: ImageDraw.ImageDraw,
    pil_font: ImageFont.FreeTypeFont,
    hb_font: hb.Font,
    upem: int,
    text: str,
    x: float,
    baseline_y: float,
    font_px: float,
    fill: tuple[int, int, int] | tuple[int, int, int, int],
    align: str = "left",
) -> None:
    shaped = shape_text(hb_font, text, font_px, upem)
    total_w = measure_shaped_width(shaped)
    pen_x = x
    if align == "center":
        pen_x = x - total_w / 2.0
    elif align == "right":
        pen_x = x - total_w

    for ch, x_off, y_off, x_adv in shaped:
        if ch != " ":
            draw.text((pen_x + x_off, baseline_y - y_off), ch, font=pil_font, fill=fill, anchor="ls")
        pen_x += x_adv


def render_specimen_clean(
    ttf_path: Path,
    font_name: str,
    out_path: Path,
    sample_word: str = "The AVATAR Wave",
) -> None:
    w, h = 1600, 1000
    img = Image.new("RGB", (w, h), (250, 249, 246))
    draw = ImageDraw.Draw(img)
    ui_font = ImageFont.load_default()

    blob = hb.Blob.from_file_path(str(ttf_path))
    face = hb.Face(blob)
    upem = face.upem
    hb_font = hb.Font(face)

    # Subtle header bar
    draw.text((80, 48), f"{font_name.upper()} — TYPOGRAPHY SPECIMEN & KERNING PROOF", fill=(100, 116, 139), font=ui_font)
    draw.line([(80, 74), (w - 80, 74)], fill=(226, 232, 240), width=2)

    lines = [
        (sample_word, 165, 255),
        ("The Quick Brown Fox", 110, 405),
        ("AVATAR Wave To Yo Typography", 82, 535),
        ("Hamburgefontsiv  MINIMUM  Type Coffee", 66, 645),
        ("ABCDEFGHIJKLMNOPQRSTUVWXYZ", 58, 755),
        ("abcdefghijklmnopqrstuvwxyz  0123456789 !?&", 54, 850),
    ]

    for text, px, by in lines:
        try:
            pil_f = ImageFont.truetype(str(ttf_path), size=px)
            draw_shaped_text(draw, pil_f, hb_font, upem, text, 80, by, px, (15, 23, 42), align="left")
        except Exception as exc:
            draw.text((80, by - px // 2), f"[Fallback: {text}] ({exc})", fill=(180, 30, 30), font=ui_font)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, "PNG")
    print(f"[ok] Specimen 1 written: {out_path}")


def render_showcase_bg(
    ttf_path: Path,
    font_name: str,
    out_path: Path,
    bg_image: Path | None = None,
    hero_word: str | None = None,
    subtitle: str | None = None,
    theme_mode: str = "light",
) -> None:
    w, h = 1600, 1000
    if bg_image and bg_image.is_file():
        bg = Image.open(bg_image).convert("RGB")
        # Cover crop preserving aspect ratio
        bw, bh = bg.size
        scale = max(w / bw, h / bh)
        nw, nh = int(round(bw * scale)), int(round(bh * scale))
        bg = bg.resize((nw, nh), Image.Resampling.LANCZOS)
        left = (nw - w) // 2
        top = (nh - h) // 2
        img = bg.crop((left, top, left + w, top + h)).convert("RGBA")
        # Gentle readability scrim without burying background art/ornaments
        scrim_alpha = 48 if theme_mode == "dark" else 56
        scrim_col = (24, 34, 52, scrim_alpha) if theme_mode == "dark" else (252, 250, 246, scrim_alpha)
        img = Image.alpha_composite(img, Image.new("RGBA", (w, h), scrim_col)).convert("RGB")
    else:
        # Procedural clean gradient fallback (warm daylight parchment vs balanced rich slate)
        img = Image.new("RGB", (w, h), (38, 52, 74) if theme_mode == "dark" else (248, 244, 236))
        d0 = ImageDraw.Draw(img)
        for y in range(h):
            t = y / (h - 1)
            if theme_mode == "dark":
                c = (int(36 + 18 * t), int(50 + 22 * t), int(72 + 26 * t))
            else:
                c = (int(251 - 12 * t), int(247 - 14 * t), int(240 - 16 * t))
            d0.line([(0, y), (w, y)], fill=c)

    draw = ImageDraw.Draw(img)
    blob = hb.Blob.from_file_path(str(ttf_path))
    face = hb.Face(blob)
    upem = face.upem
    hb_font = hb.Font(face)

    fg_main = (248, 250, 252) if theme_mode == "dark" else (24, 24, 27)
    fg_sub = (218, 226, 236) if theme_mode == "dark" else (63, 63, 70)
    hero_txt = hero_word or font_name
    sub_txt = subtitle or "Let every quiet moment bloom with grace"

    hero_px = 230
    pil_hero = ImageFont.truetype(str(ttf_path), size=hero_px)
    shaped_w = measure_shaped_width(shape_text(hb_font, hero_txt, hero_px, upem))
    if shaped_w > w * 0.84:
        hero_px = max(48, int(hero_px * (w * 0.84) / shaped_w))
        pil_hero = ImageFont.truetype(str(ttf_path), size=hero_px)

    draw_shaped_text(draw, pil_hero, hb_font, upem, hero_txt, w / 2, h * 0.51, hero_px, fg_main, align="center")

    sub_px = 68
    pil_sub = ImageFont.truetype(str(ttf_path), size=sub_px)
    sub_w = measure_shaped_width(shape_text(hb_font, sub_txt, sub_px, upem))
    if sub_w > w * 0.84:
        sub_px = max(28, int(sub_px * (w * 0.84) / sub_w))
        pil_sub = ImageFont.truetype(str(ttf_path), size=sub_px)
    draw_shaped_text(draw, pil_sub, hb_font, upem, sub_txt, w / 2, h * 0.67, sub_px, fg_sub, align="center")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, "PNG")
    print(f"[ok] Specimen BG written: {out_path}")


def render_qa_sheet(
    ttf_path: Path,
    font_name: str,
    out_path: Path,
    sample_word: str = "The AVATAR Wave",
) -> None:
    """Render typography proofing sheet with baseline, x-height, and cap-height guide lines."""
    w, h = 1600, 1000
    img = Image.new("RGB", (w, h), (255, 255, 255))
    draw = ImageDraw.Draw(img)
    ui_font = ImageFont.load_default()

    blob = hb.Blob.from_file_path(str(ttf_path))
    face = hb.Face(blob)
    upem = face.upem
    hb_font = hb.Font(face)

    tt = TTFont(str(ttf_path))
    os2 = tt["OS/2"]
    cap_h = float(getattr(os2, "sCapHeight", 720))
    x_h = float(getattr(os2, "sxHeight", 500))

    draw.text((80, 34), f"{font_name.upper()} — INTERNAL METRIC, WEIGHT & KERNING QA PROOF (NON-DELIVERABLE)", fill=(100, 116, 139), font=ui_font)
    draw.line([(80, 58), (w - 80, 58)], fill=(226, 232, 240), width=2)

    proof_lines = [
        ("HHHOOO HOH nnnooo non", 112, 200),
        (f"{sample_word}  The Veloce  The Sektor", 96, 360),
        ("Hamburgefontsiv  AVATAR  To Yo Wa Tr A-s", 84, 515),
        ("ABCDEFGHIJKLMNOPQRSTUVWXYZ", 62, 665),
        ("abcdefghijklmnopqrstuvwxyz", 62, 795),
        ("0123456789 . , ! ? - & : ' \" / ( )", 56, 915),
    ]

    for text, px, by in proof_lines:
        sc = px / float(upem)
        draw.line([(72, by), (w - 72, by)], fill=(34, 197, 94), width=1)
        draw.line([(72, by - x_h * sc), (w - 72, by - x_h * sc)], fill=(59, 130, 246), width=1)
        draw.line([(72, by - cap_h * sc), (w - 72, by - cap_h * sc)], fill=(239, 68, 68), width=1)
        try:
            pil_f = ImageFont.truetype(str(ttf_path), size=px)
            draw_shaped_text(draw, pil_f, hb_font, upem, text, 80, by, px, (15, 23, 42), align="left")
        except Exception as exc:
            draw.text((80, by - px // 2), f"[Fallback: {text}] ({exc})", fill=(180, 30, 30), font=ui_font)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, "PNG")
    print(f"[ok] QA Proof Sheet written: {out_path}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Render font thumbnail_1 and thumbnail_bg PNGs.")
    parser.add_argument("ttf", help="Path to generated .ttf file.")
    parser.add_argument("--font-name", required=True, help="Display font name.")
    parser.add_argument("--out-dir", default="output", help="Output directory.")
    parser.add_argument("--bg-image", default=None, help="Optional themed background image path.")
    parser.add_argument("--hero-word", default=None, help="Optional hero showcase text.")
    parser.add_argument("--subtitle", default=None, help="Short aesthetic quote line (no 'Handcrafted/Typeface' taglines).")
    parser.add_argument("--theme-mode", choices=["dark", "light"], default="light")
    parser.add_argument("--no-qa-sheet", action="store_true", help="Skip generating internal metric QA proof sheet.")
    args = parser.parse_args()

    ttf_path = Path(args.ttf)
    slug = ttf_path.stem
    out_dir = Path(args.out_dir)

    render_showcase_bg(
        ttf_path,
        args.font_name,
        out_dir / f"01_{slug}_thumbnail_bg.png",
        bg_image=Path(args.bg_image) if args.bg_image else None,
        hero_word=args.hero_word,
        subtitle=args.subtitle,
        theme_mode=args.theme_mode,
    )
    render_specimen_clean(ttf_path, args.font_name, out_dir / f"02_{slug}_thumbnail_1.png")
    if not args.no_qa_sheet:
        render_qa_sheet(ttf_path, args.font_name, out_dir / f"{slug}_qa_sheet.png", sample_word=args.hero_word or "The AVATAR Wave")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

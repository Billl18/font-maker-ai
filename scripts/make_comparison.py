#!/usr/bin/env python3
"""
Create a single clean side-by-side comparison PNG:
  LEFT : Referensi / Nano Banana generated concept image
  RIGHT: Final rendered production output by the AI engine
"""

from __future__ import annotations

import argparse
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def _load_font(size: int) -> ImageFont.ImageFont | ImageFont.FreeTypeFont:
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        r"C:\Windows\Fonts\segoeuib.ttf",
        r"C:\Windows\Fonts\arialbd.ttf",
    ]
    for cand in candidates:
        if Path(cand).is_file():
            try:
                return ImageFont.truetype(cand, size=size)
            except Exception:
                pass
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def _open_rgb_flat(path: Path) -> Image.Image:
    with Image.open(path) as im:
        if im.mode in ("RGBA", "LA") or ("transparency" in im.info):
            rgba = im.convert("RGBA")
            bg = Image.new("RGB", rgba.size, (255, 255, 255))
            bg.paste(rgba, mask=rgba.split()[3])
            return bg
        return im.convert("RGB")


def _fit_contain(img: Image.Image, max_w: int, max_h: int) -> Image.Image:
    iw, ih = img.size
    if iw <= 0 or ih <= 0:
        return img
    scale = min(max_w / iw, max_h / ih)
    nw = max(1, int(round(iw * scale)))
    nh = max(1, int(round(ih * scale)))
    if (nw, nh) == (iw, ih):
        return img
    return img.resize((nw, nh), Image.Resampling.LANCZOS)


def _stack_vertical(images: list[Image.Image], max_w: int, max_h: int, gap: int = 12) -> Image.Image:
    if len(images) == 1:
        return _fit_contain(images[0], max_w, max_h)
    avail_h = max(80, (max_h - gap * (len(images) - 1)) // len(images))
    fitted = [_fit_contain(im, max_w, avail_h) for im in images]
    total_w = max(im.width for im in fitted)
    total_h = sum(im.height for im in fitted) + gap * (len(fitted) - 1)
    canvas = Image.new("RGB", (total_w, total_h), (255, 255, 255))
    y = 0
    for im in fitted:
        x = (total_w - im.width) // 2
        canvas.paste(im, (x, y))
        y += im.height + gap
    return canvas


def build_comparison(
    ref_path: Path,
    result_paths: list[Path],
    out_path: Path,
    ref_label: str = "REFERENSI (NANO BANANA)",
    res_label: str = "HASIL PRODUKSI AI",
    panel_w: int = 760,
    panel_h: int = 720,
) -> Path:
    ref_img = _fit_contain(_open_rgb_flat(ref_path), panel_w, panel_h)
    res_imgs = [_open_rgb_flat(p) for p in result_paths]
    res_block = _stack_vertical(res_imgs, panel_w, panel_h)

    outer_pad = 24
    col_gap = 20
    inner_pad = 14
    header_h = 46

    box_w = panel_w + inner_pad * 2
    content_h = max(ref_img.height, res_block.height, 260)
    card_h = header_h + inner_pad + content_h + inner_pad

    total_w = outer_pad * 2 + box_w * 2 + col_gap
    total_h = outer_pad * 2 + card_h

    canvas = Image.new("RGB", (total_w, total_h), (241, 245, 249))
    draw = ImageDraw.Draw(canvas)
    font = _load_font(20)

    panels = [
        (outer_pad, ref_label, (15, 23, 42), ref_img),
        (outer_pad + box_w + col_gap, res_label, (37, 99, 235), res_block),
    ]

    for x0, title, hdr_color, content in panels:
        y0 = outer_pad
        draw.rectangle(
            [x0, y0, x0 + box_w, y0 + card_h],
            fill=(255, 255, 255),
            outline=(203, 213, 225),
            width=2,
        )
        draw.rectangle([x0, y0, x0 + box_w, y0 + header_h], fill=hdr_color)
        tb = draw.textbbox((0, 0), title, font=font)
        tw = tb[2] - tb[0]
        th = tb[3] - tb[1]
        draw.text(
            (x0 + (box_w - tw) // 2, y0 + (header_h - th) // 2 - tb[1]),
            title,
            fill=(255, 255, 255),
            font=font,
        )

        cx = x0 + inner_pad + (panel_w - content.width) // 2
        cy = y0 + header_h + inner_pad + (content_h - content.height) // 2
        canvas.paste(content, (cx, cy))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, "PNG", optimize=True)
    return out_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Create side-by-side comparison PNG (Reference vs AI Result).")
    parser.add_argument("--ref", required=True, help="Path to reference / Nano Banana image.")
    parser.add_argument("--result", nargs="+", required=True, help="Path(s) to AI result preview PNG(s).")
    parser.add_argument("--out", required=True, help="Output comparison PNG path.")
    parser.add_argument("--ref-label", default="REFERENSI (NANO BANANA)", help="Left header text.")
    parser.add_argument("--res-label", default="HASIL PRODUKSI AI", help="Right header text.")
    parser.add_argument("--panel-w", type=int, default=760, help="Max width per image panel.")
    parser.add_argument("--panel-h", type=int, default=720, help="Max height per image panel.")
    args = parser.parse_args()

    ref_p = Path(args.ref).resolve()
    res_ps = [Path(p).resolve() for p in args.result]
    out_p = Path(args.out).resolve()

    if not ref_p.is_file():
        raise SystemExit(f"[error] Reference image not found: {ref_p}")
    for rp in res_ps:
        if not rp.is_file():
            raise SystemExit(f"[error] Result image not found: {rp}")

    saved = build_comparison(
        ref_p,
        res_ps,
        out_p,
        ref_label=args.ref_label,
        res_label=args.res_label,
        panel_w=args.panel_w,
        panel_h=args.panel_h,
    )
    print(f"[ok] Comparison saved: {saved} ({saved.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

# Font Maker AI (`TTF Maker`)

Universal, AI-driven vector font generator producing clean TrueType (`.ttf`) fonts across **every typography style** (Serif, Sans-Serif, Display, Swash Calligraphy, Connected Script, Brush, Monospace, Pixel) with automated **Deskewed Optical Scanline Contour Kerning** (`GPOS`) and real HarfBuzz specimen previews.

## Architecture & Pipeline
1. **3-Sheet Non-Photo Blue Grid (`scripts/make_grid.py`)**: Generates structured `360×360` cells for `A-Z`, `a-z`, and `0-9` + punctuation so generated glyphs never drift or swap positions.
2. **Vector Tracing & Optical Kerning (`scripts/build_ttf.py`)**:
   - Extracts clean ink masks (ignoring light-blue guide lines).
   - Traces smooth quadratic TrueType curves or sharp pixel corners via `potracer` + `fontTools.pens.cu2quPen`.
   - Estimates slant angle and measures **contour scanline distances across the core optical body zone** (`y = 20 .. 0.90 × xHeight`) plus full-height collision clearance — solving the classic `"T   he"` swash gap vs collision problem on calligraphic, display, serif, and sans fonts automatically!
   - Supports instant `< 0.5s` micro-tuning via `kern_overrides` in `font_config.json`.
3. **Real-Shaping Specimen Renderer (`scripts/render_specimen.py`)**:
   - Shapes typography previews using `uharfbuzz` (`kern=True`) + FreeType (`Pillow`), producing:
     - `<slug>_thumbnail_1.png`: Clean white-background kerning & glyph specimen (`The Quick Brown Fox`, `AVATAR Wave To Yo`, `Hamburgefontsiv`, `MINIMUM`, full character set).
     - `<slug>_thumbnail_bg.png`: High-contrast themed showcase card matching the typeface mood/theme.

## Quick Start
```bash
bash scripts/setup.sh
python3 scripts/make_grid.py --out-dir work/grids
# Generate filled_sheet_1.png, filled_sheet_2.png, filled_sheet_3.png
python3 scripts/build_ttf.py work/font_config.json
python3 scripts/render_specimen.py output/wijaya/wijaya.ttf --font-name "Wijaya" --out-dir output/wijaya --subtitle "Every dawn writes a new story" --theme-mode light
```

See [`skill/ttf_maker.md`](skill/ttf_maker.md) for full autonomous workflow instructions (`TTF Maker` 3-tier priority `01_Wajib_Mirip` -> `02_Referensi_Gaya` -> balanced `AUTO MESIN` checking last 15–30 `MESIN_` records + WIB `Hasil Font/<Hari>, DD-MM-YYYY/<slug>.zip` + chat + `Sudah Dieksekusi`).

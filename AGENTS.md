# Agent Instructions (`Font-Maker-GitHub`)

All coding/task agents operating in this repository MUST read and obey [`skill/ttf_maker.md`](skill/ttf_maker.md) and [`GEMINI.md`](GEMINI.md).

## Key Rules
- Run `bash scripts/setup.sh` first.
- Never replace `scripts/build_ttf.py` or `scripts/render_specimen.py` with inline `python3 -c` scripts.
- Respect `TTF Maker` 3-mode priority (`01_Wajib_Mirip` -> `02_Referensi_Gaya` -> `AUTO MESIN` reading 15–25 newest `MESIN_` entries and visually inspecting 6–10 newest `MESIN_*.png` images in `Sudah Dieksekusi` for balanced category rotation: `Serif`, `SansSerif`, `Display`, `Handwritten`, `Formal`, `Brush`).
- Maintain **1 shared font-name registry file `_used_font_names.txt`** inside `Sudah Dieksekusi` (create if missing, never duplicate): always check it before picking a new `<slug>`/`font_name` so font names NEVER repeat across runs, and append the new `<slug> | <font_name>` entry after publishing.
- Generate side-by-side comparison PNG via `python3 scripts/make_comparison.py --ref <ref_img> --result output/<slug>/02_<slug>_thumbnail_1.png output/<slug>/01_<slug>_thumbnail_bg.png --out work/comparison_<slug>.png`.
- Package `.zip` via `scripts/pack_output.py output/<slug>` (`File Asli/<slug>.ttf` + `Thumbnail/` 2 PNGs), upload to WIB date folder `<Hari>, DD-MM-YYYY` in `Hasil Font`, archive reference / `work/comparison_<slug>.png` as `MESIN_<Kategori>_<slug>.png` (or `COMPARE_<slug>.png`, NO `.txt`) in `Sudah Dieksekusi`, and **send `.zip` + display `work/comparison_<slug>.png` in chat**.
- Always inspect generated grids and rendered specimen thumbnails visually before uploading.

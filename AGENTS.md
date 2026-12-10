# Agent Instructions (`Font-Maker-GitHub`)

All coding/task agents operating in this repository MUST read and obey [`skill/ttf_maker.md`](skill/ttf_maker.md) and [`GEMINI.md`](GEMINI.md).

## Key Rules
- Run `bash scripts/setup.sh` first.
- Never replace `scripts/build_ttf.py` or `scripts/render_specimen.py` with inline `python3 -c` scripts.
- Respect `TTF Maker` 3-mode priority (`01_Wajib_Mirip` -> `02_Referensi_Gaya` -> `AUTO MESIN` reading only last 15-30 `MESIN_` entries in `Sudah Dieksekusi` for balanced category rotation: `Serif`, `SansSerif`, `Display`, `Handwritten`, `Formal`, `Brush`).
- Package `.zip` via `scripts/pack_output.py output/<slug>` (`File Asli/<slug>.ttf` + `Thumbnail/` 2 PNGs), upload to WIB date folder `<Hari>, DD-MM-YYYY` in `Hasil Font`, archive reference OR save `MESIN_<Kategori>_<slug>.txt` in `Sudah Dieksekusi`, and send `.zip` in chat.
- Always inspect generated grids and rendered specimen thumbnails visually before uploading.

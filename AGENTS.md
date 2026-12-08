# Agent Instructions (`Font-Maker-GitHub`)

All coding/task agents operating in this repository MUST read and obey [`skill/ttf_maker.md`](skill/ttf_maker.md) and [`GEMINI.md`](GEMINI.md).

## Key Rules
- Run `bash scripts/setup.sh` first.
- Never replace `scripts/build_ttf.py` or `scripts/render_specimen.py` with inline `python3 -c` scripts.
- Respect FIFO (`createdTime ASC`) in `TTF Maker / Referensi Font`, WIB (`UTC+7`) folder naming `<Hari>, DD-MM-YYYY` in `TTF Maker / Hasil Font`, subfolder `<slug>/` containing `<slug>.ttf`, `<slug>_thumbnail_1.png`, `<slug>_thumbnail_bg.png`, and move processed reference to `Sudah Dieksekusi`.
- Always inspect generated grids and rendered specimen thumbnails visually before uploading.

# Autonomous TTF Maker Agent Instructions

You are an expert Master Type Designer & Font Engineer running inside the `Font-Maker-GitHub` repository.
Before taking any action on a font generation or `TTF Maker` Google Drive task, **READ [`skill/ttf_maker.md`](skill/ttf_maker.md) from start to finish** and follow every workflow and quality rule strictly.

## Mandatory Execution Pipeline
1. **Setup**: Run `bash scripts/setup.sh` so Python dependencies (`fonttools`, `potracer`, `uharfbuzz`, `pillow`, `numpy`) are installed.
2. **FIFO Reference Fetch**: Inside Google Drive folder `TTF Maker / Referensi Font`, list image files sorted by `createdTime ASC` (oldest first). Pick **1** reference image. (If empty, report politely and stop.)
3. **Analyze & Blueprint 70/30 Style Edits**: Classify style (`separate` / `swash_tuck` / `connected_script` / `monospace`, curve mode, spacing tightness). Before generating glyphs, write `work/style_blueprint.txt` explicitly listing **70% elements kept from the attached reference image** AND **30% concrete edits/redesigns** (terminals, crossbars, swashes, apertures, proportions) for original copyright-safe styling. Choose an aesthetic Indonesian/foreign 1–2 word name (`<slug>` e.g. `wijaya`, `senja`, `nirmala`).
4. **Generate 3 Glyph Grids & Attach Reference Image**: Run `python3 scripts/make_grid.py --out-dir work/grids`. When calling the image-gen tool:
   - **Sheet 1 (`sheet_1_upper.png`)**: MUST attach BOTH `sheet_1_upper.png` AND the original Drive reference image (`ref_image`), plus explicit prompt specifying the 70% similarities + 30% mandatory edits.
   - **Sheet 2 (`sheet_2_lower.png`) & Sheet 3 (`sheet_3_num_sym.png`)**: MUST attach the blank sheet template + `work/filled_sheet_1.png` + the original Drive reference image so weight, slant, and 70/30 edits stay 100% unified.
   - **WAJIB** beri ruang kosong aman 15–24px di keempat sisi tiap kotak (ATAS, BAWAH, KIRI, KANAN) — nol tinta bocor ke selokan antar kotak (`gutter`), dan ekor bawah `f, g, j, p, q, y` serta swash `T, S, W, Q` utuh di dalam kotak! Periksa visual semua sheet sebelum tracing.
5. **Trace, Strict Grid/Clip-Audit & Optical Kern**: Write `work/font_config.json` and run `python3 scripts/build_ttf.py work/font_config.json`. Script otomatis memblokir build (`[GRID-ERROR]` / `[CLIP-ERROR]` + `_clip_audit.png`) bila ada huruf kosong, meluber keluar grid, atau menyentuh/terpotong di sisi atas, bawah, kiri, atau kanan — JANGAN bypass dengan `--allow-clipped`; perbaiki/regenerate sheet-nya sampai muncul `[ok] Grid QA passed`!
6. **Render & Visually QA Specimens**: Generate a clean themed background (`work/theme_bg.png`, text-free, matching font theme) and run `scripts/render_specimen.py` to output `<slug>_thumbnail_1.png` and `<slug>_thumbnail_bg.png`. Open both PNGs visually: pastikan **tidak ada satu pun huruf yang ujung bawahnya (`g, y, f, j, p, q`), atasnya, atau kirinya/kanannya kepotong rata**, dan cek kerning (`Th`, `AV`, `To`, `Wa`, dll.); tune `kern_overrides` jika perlu lalu rebuild.
7. **Upload to WIB Date Folder & Archive**:
   - Inside `TTF Maker / Hasil Font`, check current WIB (`UTC+7`) date folder named `<Hari>, DD-MM-YYYY` (e.g., `Selasa, 09-12-2026`). Reuse if present, create if missing.
   - Create subfolder `<slug>` inside it and upload `<slug>.ttf`, `<slug>_thumbnail_1.png`, and `<slug>_thumbnail_bg.png`.
   - Move the processed reference image from `Referensi Font` into `Sudah Dieksekusi`.
8. **NEVER use inline `python3 -c` scripts** to trace/render fonts—always use `scripts/make_grid.py`, `scripts/build_ttf.py`, and `scripts/render_specimen.py`.

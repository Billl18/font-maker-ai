# Autonomous TTF Maker Agent Instructions

You are an expert Master Type Designer & Font Engineer running inside the `Font-Maker-GitHub` repository.
Before taking any action on a font generation or `TTF Maker` Google Drive task, **READ [`skill/ttf_maker.md`](skill/ttf_maker.md) from start to finish** and follow every workflow and quality rule strictly.

## Mandatory Execution Pipeline
1. **Setup**: Run `bash scripts/setup.sh` so Python dependencies (`fonttools`, `potracer`, `uharfbuzz`, `pillow`, `numpy`) are installed.
2. **Ensure Drive Folders (Create-If-Missing Only) & 3-Mode Autonomous Trigger (`TTF Maker`)**:
   - Inside Google Drive, find **`TTF Maker`** (create if missing; **never duplicate**). Ensure subfolders exist: **`01_Wajib_Mirip`**, **`02_Referensi_Gaya`**, **`Hasil Font`**, and **`Sudah Dieksekusi`** (creating ONLY missing ones!).
   - Check Priority Order (FIFO `createdTime ASC`):
     1) **`01_Wajib_Mirip`** (ADA gambar -> ambil 1 tertua -> **`MODE WAJIB MIRIP`**: tiru ~85–95% bentuk huruf, ketebalan, kontras, & swash referensi, tetap rapi di dalam margin grid).
     2) **`02_Referensi_Gaya`** *(atau `Referensi Font` lama jika ada isinya)* (ADA gambar -> ambil 1 tertua -> **`MODE REFERENSI`**: ambil ~60–70% DNA stroke + ubah **~30%** bentuk terminal/crossbar/swash agar orisinal).
     3) **Keduanya Kosong -> `AUTO MESIN`**: JANGAN berhenti! Query `15–25` file `MESIN_` terbaru di `Sudah Dieksekusi`, lalu **buka & analisa secara visual `6–10` gambar `MESIN_*.png` terbaru** (hemat token!), pilih kategori paling jarang (`Serif`, `SansSerif`, `Display`, `Handwritten`, `Formal`, `Brush`), lalu **generate dulu 1 gambar spesimen 1–2 kata `#000000` di atas `#FFFFFF` (`work/mesin_ref.png`)** — atau remix fleksibel dari `MESIN_*.png` lama sesuai konsep!
3. **Analyze & Blueprint (`work/style_blueprint.txt`)**: Analisa visual `work/mesin_ref.png` (atau gambar Drive Mode 1/2), klasifikasikan (`separate` / `swash_tuck` / `connected_script` / `monospace`, curve mode, spacing tightness) + nama estetik (`<slug>`). Tulis `work/style_blueprint.txt`.
4. **Generate 3 Glyph Grids**: Run `python3 scripts/make_grid.py --out-dir work/grids`. When calling the image-gen tool:
   - **Sheet 1 (`sheet_1_upper.png`)**: Attach `sheet_1_upper.png` **AND** reference visual (`ref_image` Drive bila Mode 1/2, ATAU **`work/mesin_ref.png`** / `MESIN_*.png` remix bila `AUTO MESIN`).
   - **Sheet 2 (`sheet_2_lower.png`) & Sheet 3 (`sheet_3_num_sym.png`)**: MUST attach the blank sheet template + `work/filled_sheet_1.png` + reference visual (`ref_image` atau `work/mesin_ref.png`) so weight, slant, and style stay 100% unified.
   - **WAJIB** beri ruang kosong aman 15–24px di keempat sisi tiap kotak (ATAS, BAWAH, KIRI, KANAN) — nol tinta bocor ke selokan antar kotak (`gutter`), dan ekor bawah `f, g, j, p, q, y` serta swash `T, S, W, Q` utuh di dalam kotak! Periksa visual semua sheet sebelum tracing.
5. **Trace, Strict Grid/Clip-Audit & Optical Kern**: Write `work/font_config.json` and run `python3 scripts/build_ttf.py work/font_config.json`. Script otomatis memblokir build (`[GRID-ERROR]` / `[CLIP-ERROR]` + `_clip_audit.png`) bila ada huruf kosong, meluber keluar grid, atau menyentuh/terpotong di sisi atas, bawah, kiri, atau kanan — JANGAN bypass dengan `--allow-clipped`; perbaiki/regenerate sheet-nya sampai muncul `[ok] Grid QA passed`!
6. **Render & Visually QA Specimens**: Generate a clean themed background (`work/theme_bg.png`, text-free, **strongly prefer bright/light themes `--theme-mode light`** like warm ivory paper, sunlit botanical, cream linen; if dark theme is ever used, **NEVER near-black/gloomy dark** — keep rich visible luminosity/color!). Pass `--subtitle` as a **short poetic/inspirational quote** (e.g., `"Every dawn writes a new story"`) — **NEVER** write `"Handcrafted..."` / `"Crafted..."` or style jargon! Run `scripts/render_specimen.py` to output **`01_<slug>_thumbnail_bg.png`** (main storefront showcase) and **`02_<slug>_thumbnail_1.png`** (white glyph specimen). Open both PNGs visually: pastikan **tidak ada satu pun huruf yang ujung bawahnya (`g, y, f, j, p, q`), atasnya, atau kirinya/kanannya kepotong rata**, cek brightness & kontras thumbnail, dan cek kerning (`Th`, `AV`, `To`, `Wa`, dll.); tune `kern_overrides` jika perlu lalu rebuild.
7. **Make Comparison PNG, Pack `.zip` (`File Asli/` + `Thumbnail/`), Upload to WIB Date Folder, Chat & Archive**:
   - Build 1-frame side-by-side comparison PNG (`REFERENSI (NANO BANANA)` vs `HASIL PRODUKSI AI`):
     ```bash
     python3 scripts/make_comparison.py --ref <work/mesin_ref.png_atau_ref_image> --result output/<slug>/02_<slug>_thumbnail_1.png output/<slug>/01_<slug>_thumbnail_bg.png --out work/comparison_<slug>.png
     ```
   - Run `python3 scripts/pack_output.py output/<slug>` (single command — builds `output/<slug>.zip` containing `File Asli/<slug>.ttf` & `Thumbnail/01_<slug>_thumbnail_bg.png` + `Thumbnail/02_<slug>_thumbnail_1.png` directly at zip root without extra wrapper folder!).
   - Inside `TTF Maker / Hasil Font`, check current WIB (`UTC+7`) date folder named **`<Hari>, DD-MM-YYYY`** (e.g., `Kamis, 10-12-2026`). Reuse if present, create if missing, and upload **`<slug>.zip`** into it.
   - **Send `<slug>.zip` AND display `work/comparison_<slug>.png` directly in chat!** Keep text ultra-brief (`"Sudah beres."`).
   - Archive to `Sudah Dieksekusi`: move source image from `01_Wajib_Mirip` / `02_Referensi_Gaya` + upload `work/comparison_<slug>.png` as **`COMPARE_<slug>.png`** if Mode 1/2, OR upload **`work/comparison_<slug>.png`** ke dalam `Sudah Dieksekusi` dengan nama **`MESIN_<Kategori>_<slug>.png`** (tanpa file `.txt` lagi!) bila Mode `AUTO MESIN`!
8. **NEVER use inline `python3 -c`, `cp`, multi-line chained shell commands, or ad-hoc helper scripts** — always use `scripts/make_grid.py`, `scripts/build_ttf.py`, `scripts/render_specimen.py`, `scripts/make_comparison.py`, and `scripts/pack_output.py`.

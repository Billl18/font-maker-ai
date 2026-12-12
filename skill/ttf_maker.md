# Universal TTF Font Maker & Optical Kerning Skill (`ttf_maker.md`)

> **READ THIS SKILL COMPLETELY BEFORE RUNNING ANY COMMAND OR SCRIPT.**
> Designed for creating commercial-grade `.ttf` fonts across **ALL typography styles** (Serif, Sans-Serif, Display, Swash Calligraphy, Connected Script, Brush, Monospace, Pixel) with automated **Deskewed Optical Scanline Contour Kerning**.

---

## 0. Hard Sandbox & Tooling Rules
1. **NEVER execute inline Python (`python3 -c "..."`)** for tracing, kerning, or image rendering. Always invoke the tested repo scripts:
   - `python3 scripts/make_grid.py ...`
   - `python3 scripts/build_ttf.py <font_config.json>`
   - `python3 scripts/render_specimen.py ...`
   Writing standalone ad-hoc Python files via `write_file` is ONLY allowed for temporary helper scripts (e.g., Drive upload helper or inspecting grid paths), NEVER to replace `build_ttf.py` or `render_specimen.py`.
2. **Pre-flight setup**: Run `bash scripts/setup.sh` at the start of every task so `fonttools`, `potracer`, `uharfbuzz`, `pillow`, and `numpy` are ready.

---

## 1. Visual Style Analysis & 3-Mode Execution Blueprint (`Wajib Mirip` / `Referensi` / `AUTO MESIN`)

Determine execution mode from Google Drive `TTF Maker` (details in Section 5):
- **Mode 1 (`01_Wajib_Mirip`)**: Copy **~85–95%** of the reference letterforms, contrast, posture, terminals, & swashes cleanly into the grid (while still guaranteeing 4-sided 15–24px grid safe margins).
- **Mode 2 (`02_Referensi_Gaya` or legacy `Referensi Font`)**: Keep **~60–70% style DNA** + design **~30–40% structural changes** in `work/style_blueprint.txt` so the font is original & copyright-safe.
- **Mode 3 (`AUTO MESIN` — When `01` & `02` are empty)**: Check the newest `15–25` `MESIN_` entries AND **visually inspect the `6–10` newest `MESIN_*.png` specimen images** in `Sudah Dieksekusi` (`Serif`, `SansSerif`, `Display`, `Handwritten`, `Formal`, `Brush`), then **simulate the manual ref workflow**:
  - **Path A (New Concept)**: First generate **`work/mesin_ref.png`** (a crisp 1–2 word black `#000000` specimen on pure `#FFFFFF` white background matching your artistic typography prompt), analyze that generated image visually, and attach **`work/mesin_ref.png`** when filling the 3 glyph grids!
  - **Path B (*Visual Remix* from Past `MESIN_*.png`)**: Optionally pick 1 past `MESIN_*.png` from `Sudah Dieksekusi`, analyze it, and attach it with flexible adaptation targets (e.g., ~50% kept visual traits + ~50% new stroke/terminal/proportion edits fitting the concept).

Classify the blueprint into `font_config.json` parameters:

### A. Typography Classification Matrix (`font_config.json` parameters)
| Detected Reference Style | `connection_mode` | `spacing_tightness` | `curve_mode` | Visual Design Rule |
|---|---|---|---|---|
| **Modern Sans / Geometric / Grotesk** | `separate` | `1.00` – `1.08` | `smooth` | Clean uniform or slight contrast stems, crisp terminals, geometric counters |
| **Editorial Serif / High-Contrast Serif** | `separate` | `0.95` – `1.02` | `smooth` | Wedge/bracketed/hairline serifs, clear vertical stress contrast |
| **Display / Retro / Groovy / Stencil / Techno** | `separate` | `0.90` – `1.00` | `smooth` | Bold silhouette personality, playful ink traps or flares |
| **Swash Calligraphy / Elegant Copperplate** | `swash_tuck` | `0.88` – `0.95` | `smooth` | Capital letters (`T`, `F`, `S`, `A`, `L`, `R`) have sweeping flourishes; lowercase letters remain upright/slanted cleanly **under** upper swash overhangs! |
| **Connected Script / Brush Cursive** | `connected_script` | `0.85` – `0.92` | `smooth` | Entry/exit hairline tails on `a–z` meet cleanly at consistent join height (~30–260 UPM) |
| **Monospace / Coding / Typewriter** | `monospace` | `1.00` | `balanced` | Fixed uniform advance width across every glyph, zero kerning |
| **Pixel / Arcade / Bitmap 8-bit** | `separate` | `1.05` | `pixel` | Sharp orthogonal pixel stair-steps (`curve_mode: "pixel"` keeps crisp grid corners without rounding!) |

### B. Explicit Design Plan (`work/style_blueprint.txt`)
Before calling any image generation tool, write `work/style_blueprint.txt`:
- **Mode 1 (`01_Wajib_Mirip`)**: Record stroke proportions, slant, serifs/terminals, and swashes to match **~85–95%** faithfully inside the 4-sided grid margin.
- **Mode 2 (`02_Referensi_Gaya`)**: Explicitly list **~60–70% DNA kept** AND **~30–40% concrete edits** (e.g., convert rounded ball terminals into crisp chiseled spurs, widen counters on `a/e/s`, redesign `T/S/R/Q` swashes, alter crossbar curve on `A/H/f/t`, adjust x-height proportion) so the generated font is copyright-safe.
- **Mode 3 (`AUTO MESIN`)**: State the balanced-selected **Category** (`Serif` / `SansSerif` / `Display` / `Handwritten` / `Formal` / `Brush`), confirm visual contrast against inspected `MESIN_*.png` specimens, specify your **1-Word Reference Concept Prompt** for `work/mesin_ref.png` (or flexible remix split e.g. ~50% kept / ~50% modified if remixing a past `MESIN_*.png`), stroke contrast, slant, terminals, and aesthetic personality.

### C. Pronounceable Random Naming Convention & Anti-Double Registry (`_used_font_names.txt`)
- **Mandatory Unique Name Check**: Before finalizing `<slug>` / `font_name`, ALWAYS read **`_used_font_names.txt`** inside Google Drive `TTF Maker / Sudah Dieksekusi/` (create it on first run if missing; keep ONLY **1** file `_used_font_names.txt` without duplicating) plus the queried `MESIN_` entries, and ensure your chosen `<slug>` / `font_name` is **100% unused** (case-insensitive check across ALL past Queue & Auto fonts)!
- **Random Pronounceable Name (Vowel–Consonant Pattern, No Meaning Required)**:
  - The font name does **NOT** have to be a real or meaningful aesthetic dictionary word!
  - Generate a **random, smooth-sounding 1-word name** (5–8 letters) built by alternating **consonants and vowels** (`CVCVCV` / `CVCVC` / `VCVCV`, avoiding harsh consonant clusters) so it rolls off the tongue effortlessly even with zero dictionary meaning.
  - Examples of vibe/pattern (always invent fresh unused ones): `kovara`, `reluna`, `taviro`, `zuriko`, `sorava`, `melona`, `vokira`, `lariso`, `davena`, `novika`.
- Rules:
  - **File & folder slug (`slug`)**: strictly lowercase ASCII `[a-z0-9_]` without spaces or hyphens (single random pronounceable word like `kovara` or `reluna`). Example: `kovara.ttf`, `01_kovara_thumbnail_bg.png`, `02_kovara_thumbnail_1.png`, uploaded inside `<slug>.zip`.
  - **Display `font_name`**: Title Case matching the slug, e.g., `"Kovara"` or `"Reluna"`.

---

## 2. Step-by-Step 3-Sheet Non-Photo Blue Grid Generation

Do **NOT** ask AI image generation to draw 76 random letters on a blank white page (letters drift out of alignment, swap order, or clip edges). Always use the structured 3-sheet guide:

```bash
python3 scripts/make_grid.py --out-dir work/grids
```
*(Untuk gaya **Ornate / Victorian Swash / Display Penuh Sulur** dengan lekukan tipis & ekor spiral panjang, gunakan `--preset ornate` untuk kotak lebih lega `520×560` dan `turdsize=2` otomatis: `python3 scripts/make_grid.py --out-dir work/grids --preset ornate`.)*
This creates 3 template PNGs + `work/grids/grid_manifest.json` (standard `360x420` or ornate `520x560` tall cells with light-blue guides, generous headroom, `baseline_y`, `descender_y`, and labels placed safely in the outer top gutter):
- `sheet_1_upper.png`: Uppercase `A B C D E F G H I J K L M N O P Q R S T U V W X Y Z` (and 2 empty cells)
- `sheet_2_lower.png`: Lowercase `a b c d e f g h i j k l m n o p q r s t u v w x y z` (and 2 empty cells)
- `sheet_3_num_sym.png`: Digits & punctuation `0 1 2 3 4 5 6 7 8 9 . , ! ? - & : ' " / ( )`

### Generating Filled Sheets with Image Generation Tool
- **Mode 1 (`01_Wajib_Mirip`) / Mode 2 (`02_Referensi_Gaya`)**:
  - **Sheet 1 (`sheet_1_upper.png`)**: Attach BOTH **(1) blank `work/grids/sheet_1_upper.png`** AND **(2) the Drive reference image (`ref_image`)**, with prompt specifying Mode 1 (~85-95% match) or Mode 2 (70% DNA / 30% edits).
  - **Sheet 2 (`sheet_2_lower.png`) & Sheet 3 (`sheet_3_num_sym.png`)**: Attach **(1) blank template**, **(2) `work/filled_sheet_1.png` (passed QA)**, AND **(3) `ref_image`**.
- **Mode 3 (`AUTO MESIN` — Self-Generated Visual Reference First!)**:
  - **Step 2A (Before Sheet 1!)**: Generate **`work/mesin_ref.png`** — a clean **1–2 word specimen** (e.g. `"Font"`, `"Nirmala"`) rendered strictly in **pure black `#000000` on flat pure white `#FFFFFF` background** using your detailed visual concept prompt (or use a selected past `MESIN_*.png` + transformation spec). Visually analyze `work/mesin_ref.png` as if a user had uploaded it to `01_Wajib_Mirip`/`02_Referensi_Gaya`!
  - **Sheet 1 (`sheet_1_upper.png`)**: Attach **(1) blank `work/grids/sheet_1_upper.png`** AND **(2) `work/mesin_ref.png`** (or remixed `MESIN_*.png`) so uppercase letterforms faithfully embody your visual concept (~85–95% match for fresh concept, flexible % for remix).
  - **Sheet 2 & Sheet 3**: Attach **(1) blank template**, **(2) `work/filled_sheet_1.png`**, AND **(3) `work/mesin_ref.png`** so lowercase, digits, & symbols stay 100% unified!

Strict drawing constraints inside EVERY image-gen prompt:
1. Keep `#FFFFFF` pure background and light-blue box/baseline guides intact (do NOT darken the guide lines).
2. Render each exact character shown in that box in **pure solid black `#000000` vector-clean silhouettes** (zero gray drop shadows, zero gradients, zero texture noise inside letters).
3. **CRITICAL 4-SIDED SAFE ZONE (TOP, BOTTOM, LEFT, RIGHT)**: Draw glyphs comfortably scaled inside each cell (~68–76% of box width/height) centered horizontally on the blue **baseline**, leaving at least **15–24 px of clean white margin inside all 4 sides** of every blue frame — **ZERO ink may leak outside boxes into the white gutters!**
   - **Descenders (`f, g, j, p, q, y, z`)**: loops/tails must finish cleanly above/on the bottom `descender_y` dashed line — NEVER touching or sliced flat by the bottom box border!
   - **Ascenders & Capitals (`T, S, Q, A, W, M, b, d, h, k, l`)**: flourishes, swashes, and widest serifs/crossbars must NEVER touch top, left, or right box borders!
   - **Rule for Decorative / Rebel / Swash Styles (`--preset ornate`)**: Keep the **main flourishes/curls on Capitals (`A–Z`)**, descender loops (`g, j, y, z`), and right-side terminals (`e, r, t`), while keeping the core lowercase body clean so arbitrary typed words stay legible without crashing; NEVER draw detached floating lanterns/moons between unrelated letters.
4. Keep **consistent stroke weight, contrast ratio, x-height, and italic slant angle** across Sheet 1 (`A-Z`), Sheet 2 (`a-z`), and Sheet 3 (`0-9 & punctuation`) so lowercase `e, h` harmonize naturally with uppercase `T, A`.

### Mandatory Pre-Trace Visual QA on Generated Grids (4-Side Clip & Alignment Audit)
Before running `build_ttf.py`, visually inspect EVERY filled grid image (`filled_sheet_1.png`, `filled_sheet_2.png`, `filled_sheet_3.png`) carefully:
1. **Verify NO edge clipping or out-of-box drift on all 4 sides (`TOP`, `BOTTOM`, `LEFT`, `RIGHT`)**: verify every letter sits cleanly inside its blue frame with white buffer around all 4 edges, zero ink spilling into inter-cell gutters, and zero missing boxes (`A-Z`, `a-z`, `0-9`). Pay extra attention to `f, g, j, p, q, y`, capital `A, J, M, Q, S, T, W`.
2. Verify no duplicated letter (`N` twice instead of `M`/`N`) and clear distinction between `O` vs `0`, `I` vs `l` vs `1`.
3. Verify none of the blue guide lines became dark grey/black.

> [!IMPORTANT]
> `build_ttf.py` automatically enforces **3 strict grid gates** before building `.ttf`:
> - `[GRID-ERROR]` if any `A-Z/a-z/0-9` cell is empty OR ink leaks >=40px into the inter-box gutters!
> - `[CLIP-ERROR]` + `output/<slug>/<slug>_clip_audit.png` if any glyph touches or is cut by `TOP`, `BOTTOM`, `LEFT`, or `RIGHT` border!
> **NEVER bypass these errors with `--allow-clipped`!** Always fix/regenerate the offending sheet first so glyphs sit cleanly inside the grid. Print `[ok] Grid QA passed` in your final report to confirm to the user!

---

## 3. Vector Tracing & Deskewed Optical Contour Kerning (`build_ttf.py`)

Create `work/font_config.json`:
```json
{
  "font_name": "Wijaya",
  "slug": "wijaya",
  "manifest_path": "work/grids/grid_manifest.json",
  "filled_sheets": [
    "work/filled_sheet_1.png",
    "work/filled_sheet_2.png",
    "work/filled_sheet_3.png"
  ],
  "out_dir": "output/wijaya",
  "style": {
    "connection_mode": "swash_tuck",
    "slant_angle": "auto",
    "curve_mode": "smooth",
    "spacing_tightness": 0.95
  },
  "kern_overrides": {}
}
```
Run:
```bash
python3 scripts/build_ttf.py work/font_config.json
```

### How the Metric Lock & Optical Kerning Engine Works
Unlike naive bounding-box scaling/spacing (which causes floating baselines, inconsistent `x-height`, or wide gaps like `"T  he"` / `"V  e"`):
1. **Class-Based Metric Locking (`metric_lock` + `swash_safe`)**: Automatically snaps flat caps (`E,F,H,I,L,T,Z`), pointed/round caps (`A,C,G,O,S,V,W` with ±14u optical overshoot), lowercase x-height body (`a,c,e,m,n,o,r,s,u,v,w,x,z`), ascenders (`b,d,h,k,l`), and descender tops (`g,p,q,y`) onto clean typographic baselines. When `connection_mode: "swash_tuck"` or `--preset ornate` (`swash_safe`), letters with tall/deep decorative swashes preserve their full flourish scale instead of shrinking the main body (`pixel` mode shifts Y only; `connected_script` or `"allow_bounce": true` preserves organic bounce/joins).
2. **Stroke Weight Consistency Audit**: Scans median stem thickness across `A-Z` and `a-z` and prints `[warn] Stroke weight outliers` if any letter is noticeably thicker/thinner (`> ±24%`) so you can fix only outlier glyphs before packaging.
3. **Optical Sidebearings & Slant Deskew**: Adjusts left/right sidebearings from actual core contour inset (wider on straight walls `H/I`, tighter on open diagonals `V/A/T`) and transforms contour scanlines along slant angle `x - y * tan(theta)` before kerning.
4. **Core Optical Zone + Punctuation Kerning**: Measures weighted core visual gap (`24 .. 0.84 * xHeight`) for letters, digits, AND punctuation (`. , : ; ' " - ! ?`) while guarding full-height collision clearance.
5. **Post-Render Micro-Tuning (`kern_overrides`)**: Any subtle visual adjustment (`"Th": -24`, `"AV": 15`, `"To": -18`, etc.) adds directly on top of the optical baseline in `< 0.5s` per rebuild.

---

## 4. Specimen Rendering & Visual Kerning QA Loop (`render_specimen.py`)

### Step 4A: Generate Pure Specimen + Light-First Quote Showcase
1. Generate an atmospheric, well-lit background image `work/theme_bg.png` (`1920x1080`, 16:9 landscape, **NO text inside it**, clean open center canvas for strong text contrast) matching the font's personality:
   - **DEFAULT & PREFERRED: Light / Bright Theme (`--theme-mode light`)** -> warm cream paper, bright ivory linen, sunlit studio botanical, soft morning marble, golden bright parchment, clean pastel plaster with subtle corner accents (`fg_main` crisp dark ink `#18181B`).
   - **Optional Rich Dark Theme (`--theme-mode dark`)**: ONLY when the theme specifically demands dark mood, and **NEVER near-black, dim, or gloomy charcoal** (avoid `#0F141B`-style blackouts!). Keep rich medium-deep luminosity (e.g., vibrant deep emerald, warm sapphire slate, rich burgundy, forest teal) so textures and ornaments stay clearly visible!
2. **NO `"Handcrafted..."` / `"Crafted..."` / Generic Font-Style Taglines!**
   - Set `--subtitle` strictly to a **short, memorable aesthetic quote** (4–8 words matching the font's soul, e.g., `"Quiet moments shape the soul"`, `"Begin softly, shine deeply"`, `"Light always finds a way home"`, `"Bloom where you are planted"`).
3. Run:
```bash
python3 scripts/render_specimen.py output/wijaya/wijaya.ttf \
  --font-name "Wijaya" \
  --out-dir output/wijaya \
  --bg-image work/theme_bg.png \
  --hero-word "The Wijaya" \
  --subtitle "Every dawn writes a new story" \
  --theme-mode light
```
This outputs THREE PNGs (`01_` = main storefront display, `02_` = clean specimen, and `<slug>_qa_sheet.png` = internal baseline/x-height/weight proof automatically skipped by `pack_output.py`):
- `output/wijaya/01_wijaya_thumbnail_bg.png`: High-contrast themed showcase card (`wijaya` hero typography + sample words + clean frame) as **`01_`** storefront cover!
- `output/wijaya/02_wijaya_thumbnail_1.png`: Clean black-on-white typography & kerning test sheet (`The Quick Brown Fox`, `AVATAR Wave To Yo`, `Hamburgefontsiv`, `MINIMUM`, full `A-Z a-z 0-9 !?&`) rendered with **real HarfBuzz `kern` GPOS shaping**.
- `output/wijaya/wijaya_qa_sheet.png`: Internal visual proof sheet with green baseline, blue x-height, red cap-height guides + `HHHOOO HOH nnnooo non` rhythm & weight check.

### Step 4B: Mandatory Visual Inspection & Micro-Tuning Loop (Max 2 Iterations)
Open **`01_wijaya_thumbnail_bg.png`**, **`02_wijaya_thumbnail_1.png`**, and **`wijaya_qa_sheet.png`** using your image viewer tool and verify EVERY item below before uploading:
- **Zero Cropped / Flat-Cut Glyphs Check (TOP, BOTTOM, LEFT, RIGHT)**:
  - Inspect full glyph showcase (`A-Z a-z 0-9 !?&`) in `02_wijaya_thumbnail_1.png`: make sure descender loops/tails (`f, g, j, p, q, y, z`) are **completely rounded/pointed and intact — NEVER cut flat horizontally at the bottom**!
  - Make sure tall caps/ascenders (`A-Z, b, d, h, k, l`) are NOT clipped flat at the top, and wide swashes (`T, S, Q, W, f, y`) are NOT sliced off on left or right!
  - If ANY character looks clipped flat at bottom/top/left/right even after passing `build_ttf.py`, return to the grid image, scale/re-generate that sheet cleanly with wider cell padding, rebuild `.ttf`, and re-render before uploading!
- Check kerning visually on `"The"`, `"Quick"`, `"AVATAR"`, `"Wave"`, `"To"`, `"Yo"`, and the hero title:
  - Is `T` + `h` too far apart (`T   he`)? Add `"Th": -25` (or `-40`) to `kern_overrides`.
  - Is `A` + `V` or `T` + `o` colliding or cramped? Add `"AV": 20` or `"To": -15` etc.
  - Are holes inside `o, e, a, A, B, P, R` clean black-on-white without filled-in blobs?
  - In `01_wijaya_thumbnail_bg.png`, is the font super crisp and **high-contrast** against the background? (If dark text on dark bg or faint contrast, flip `--theme-mode dark|light` and re-run `render_specimen.py`).
- If you edit `kern_overrides`, re-run `build_ttf.py` + `render_specimen.py` and verify the updated PNGs before uploading.

---

## 5. Google Drive `TTF Maker` Workflow (3-Mode Priority, Balanced `AUTO MESIN`, & WIB Date)

When executing the automated Drive workflow inside `TTF Maker`:
1. **Ensure Root & Core Subfolders (Auto-Create If Missing, Never Duplicate)**:
   - Look for folder **`TTF Maker`** in Google Drive: **reuse** if it already exists, **create** it if missing (never duplicate).
   - Inside **`TTF Maker`**, ensure these subfolders exist (create ONLY missing ones):
     - `01_Wajib_Mirip` *(Priority #1 — faithful glyph recreation ~85–95%)*
     - `02_Referensi_Gaya` *(Priority #2 — 60–70% DNA + 30–40% original twist)*
     - `Hasil Font` *(WIB date folders `<Hari>, DD-MM-YYYY`)*
     - `Sudah Dieksekusi` *(archives processed reference images + `MESIN_` auto-run logs)*
     *(If legacy folder `Referensi Font` exists and contains images, treat it as part of Priority #2 after `01_Wajib_Mirip`.)*
2. **Input Branching (`01` -> `02` -> `AUTO MESIN` Always-On)**:
   - **Check `01_Wajib_Mirip` first**: Sort images `createdTime ASC` (FIFO). If any exist -> pick oldest 1 image (**Mode 1: Wajib Mirip**).
   - **Else check `02_Referensi_Gaya`** *(and legacy `Referensi Font` if non-empty)*: Sort images `createdTime ASC`. If any exist -> pick oldest 1 image (**Mode 2: Referensi Gaya 70/30**).
   - **Else (BOTH empty) -> `AUTO MESIN` (Never Stop Empty!)**:
     1. Query ONLY the **newest `15–25` files starting with `MESIN_`** inside `Sudah Dieksekusi` (`name contains 'MESIN_'`, sorted `createdTime desc`, limit `25` — **NEVER scan the entire Drive folder!**).
     2. Open and **visually inspect the `6–10` newest `MESIN_*.png` images** so you physically *see* the letterforms, contrast, stroke weight, and aesthetics already produced by the engine.
     3. Read category tags across 6 font categories (`Serif`, `SansSerif`, `Display`, `Handwritten`, `Formal`, `Brush`), block 1–2 recent categories (*anti-streak*), and pick the least-used category.
     4. Either design a visually contrasting new concept (**generate 1-word `#000000`-on-`#FFFFFF` `work/mesin_ref.png` first**, analyze it visually, and trace into grids), OR perform a *Guided Visual Remix* from a chosen past `MESIN_*.png` with flexible keep/modify percentages fitting the concept.
3. **Compute Today's Date Folder in WIB (`UTC+7`)**:
   - Format: **`<Hari>, DD-MM-YYYY`** (`Senin`, `Selasa`, `Rabu`, `Kamis`, `Jumat`, `Sabtu`, `Minggu`; e.g., `Kamis, 10-12-2026`).
   - Inside `TTF Maker / Hasil Font`, reuse `<Hari>, DD-MM-YYYY` if present, create only if missing.
4. **Create Comparison PNG, Pack `<slug>.zip` (`File Asli/` + `Thumbnail/`), Upload to Drive, Send in Chat & Archive**:
   - Generate the 1-frame side-by-side comparison PNG first:
     ```bash
     python3 scripts/make_comparison.py --ref <work/mesin_ref.png_or_ref_image> --result output/<slug>/02_<slug>_thumbnail_1.png output/<slug>/01_<slug>_thumbnail_bg.png --out work/comparison_<slug>.png
     ```
   - Package `output/<slug>` via **1 single static command**:
     ```bash
     python3 scripts/pack_output.py output/<slug>
     ```
     Creates `output/<slug>.zip` containing `File Asli/<slug>.ttf` (1 file) and `Thumbnail/` (`01_<slug>_thumbnail_bg.png`, `02_<slug>_thumbnail_1.png`) directly at zip root without extra wrapper folders.
   - Upload **`<slug>.zip`** into `TTF Maker / Hasil Font / <Hari>, DD-MM-YYYY/`.
   - **Send `<slug>.zip` AND display `work/comparison_<slug>.png` directly in chat!** Keep the chat message ultra-brief — **NO long explanation/summary**, simply say **`"Sudah beres."`** (plus `[ok] Grid QA passed` if needed).
   - **Archive & Update `_used_font_names.txt` in `Sudah Dieksekusi` (1 Combined Comparison PNG, NO per-font `.txt`!)**:
     - Mode 1 / 2: Move ONLY the processed reference image from `01_Wajib_Mirip` / `02_Referensi_Gaya` into `Sudah Dieksekusi` AND upload `work/comparison_<slug>.png` as **`COMPARE_<slug>.png`**.
     - Mode 3 (`AUTO MESIN`): Upload **`work/comparison_<slug>.png`** (combining Nano Banana reference + rendered font output side-by-side in 1 image!) directly into `Sudah Dieksekusi` renamed as **`MESIN_<Kategori>_<slug>.png`** (e.g., `MESIN_Handwritten_wijaya.png`). **Do NOT create separate per-font `.txt` logs**.
     - **Update Name Registry (`_used_font_names.txt`)**: Append the newly published font (`<slug> | <font_name> | <Kategori_or_Mode>`) to the single **`_used_font_names.txt`** file inside `Sudah Dieksekusi` so future runs NEVER pick a duplicate font name!

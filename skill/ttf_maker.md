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

## 1. Visual Style Analysis & Copyright-Safe 60–70% Variation Rule

Before generating a single glyph, carefully inspect the FIFO reference image from `Referensi Font` and classify it into a concrete font blueprint:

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

### B. 70% Similarity + 30% Specific Edits Blueprint (MANDATORY & ANTI-PLAGIARISM)
**NEVER trace the reference image directly or clone it 1:1.** Before calling any image generation tool, you MUST write an explicit 70/30 design plan (`work/style_blueprint.txt`) stating:
1. **What 70% DNA to KEEP from the attached reference image**: exact typeface genre, stroke contrast ratio, posture/slant angle, weight feel, and thematic mood.
2. **What 30% details to EDIT / REDESIGN away from the reference image**: concretely list what you are changing (e.g., convert rounded ball terminals into crisp chiseled spurs, widen counters on `a/e/s`, redesign `T/S/R/Q` swash flourishes, alter crossbar curve on `A/H/f/t`, adjust x-height proportion) so the generated font is genuinely original and copyright-safe.

### C. Aesthetic Naming Convention
Choose **1–2 aesthetic vocabulary words** mixing **Indonesian & foreign (Latin/French/Japanese/Nordic/Sanskrit/Arabic-inspired) elegance** that match the font's personality:
- Examples: `wijaya`, `nirmala`, `senja`, `aksara`, `kaldera`, `lumiere`, `solenne`, `velora`, `kintsugi`, `zafirah`, `nadira`, `mahika`, `seraphis`, `altair`, `kirana`, `palapa`, `sandhya`.
- Rules:
  - **File & folder slug (`slug`)**: strictly lowercase ASCII `[a-z0-9_]` without spaces or hyphens (prefer single word like `wijaya`, or `senja_kara`). Example: `wijaya.ttf`, `wijaya_thumbnail_1.png`, `wijaya_thumbnail_bg.png`, uploaded inside folder `<slug>/` -> `wijaya/`.
  - **Display `font_name`**: Title Case matching the slug, e.g., `"Wijaya"` or `"Senja Kara"`.

---

## 2. Step-by-Step 3-Sheet Non-Photo Blue Grid Generation

Do **NOT** ask AI image generation to draw 76 random letters on a blank white page (letters drift out of alignment, swap order, or clip edges). Always use the structured 3-sheet guide:

```bash
python3 scripts/make_grid.py --out-dir work/grids
```
This creates 3 template PNGs + `work/grids/grid_manifest.json` (`360x420` tall cells with light-blue guides, generous headroom, `baseline_y=0.65`, `descender_y=0.86`, and labels placed safely in the outer top gutter):
- `sheet_1_upper.png`: Uppercase `A B C D E F G H I J K L M N O P Q R S T U V W X Y Z` (and 2 empty cells)
- `sheet_2_lower.png`: Lowercase `a b c d e f g h i j k l m n o p q r s t u v w x y z` (and 2 empty cells)
- `sheet_3_num_sym.png`: Digits & punctuation `0 1 2 3 4 5 6 7 8 9 . , ! ? - & : ' " / ( )`

### Generating Filled Sheets with Image Generation Tool (MANDATORY MULTI-IMAGE INPUTS)
Always pass actual image attachments to your image generation / editing tool (never text-only guesses!):
- **Sheet 1 (`sheet_1_upper.png`)**: MUST attach BOTH **(1) blank `work/grids/sheet_1_upper.png`** AND **(2) the original Drive reference image (`ref_image`)**, with a prompt spelling out your concrete **70% similarities to preserve** + **30% structural edits to apply** from `work/style_blueprint.txt`.
- **Sheet 2 (`sheet_2_lower.png`) & Sheet 3 (`sheet_3_num_sym.png`)**: MUST attach **(1) blank `sheet_2_lower.png` / `sheet_3_num_sym.png`**, **(2) `work/filled_sheet_1.png` (passed QA)**, AND **(3) the original Drive reference image**, instructing the model to match `filled_sheet_1.png`'s exact stroke weight, contrast, slant, and 70/30 edited style across lowercase `a-z`, digits `0-9`, and symbols!

Strict drawing constraints inside EVERY image-gen prompt:
1. Keep `#FFFFFF` pure background and light-blue box/baseline guides intact (do NOT darken the guide lines).
2. Render each exact character shown in that box in **pure solid black `#000000` vector-clean silhouettes** (zero gray drop shadows, zero gradients, zero texture noise inside letters).
3. **CRITICAL 4-SIDED SAFE ZONE (TOP, BOTTOM, LEFT, RIGHT)**: Draw glyphs comfortably scaled inside each cell (~68–76% of box width/height) centered horizontally on the blue **baseline**, leaving at least **15–24 px of clean white margin inside all 4 sides** of every blue frame — **ZERO ink may leak outside boxes into the white gutters!**
   - **Descenders (`f, g, j, p, q, y, z`)**: loops/tails must finish cleanly above/on the bottom `descender_y` dashed line — NEVER touching or sliced flat by the bottom box border!
   - **Ascenders & Capitals (`T, S, Q, A, W, M, b, d, h, k, l`)**: flourishes, swashes, and widest serifs/crossbars must NEVER touch top, left, or right box borders!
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

### How the Optical Kerning Engine Solves the `"T  he"` & `"AV"` Problem
Unlike naive bounding-box spacing (which measures `T`'s wide rightmost swash tip against `h`'s leftmost x-coord and pushes `"he"` miles away -> `"T   he"`):
1. **Baseline Alignment & Slant Deskew**: Estimates true stroke slant angle across stems, then transforms `(x, y)` contour scanlines along the slant slope `x - y * tan(theta)` so italicized/calligraphic glyphs are compared accurately without false collision boxes!
2. **Core Optical Zone (`y = 20 .. 0.90 * xHeight`)**: Calculates horizontal distance between the right contour of Glyph 1 and left contour of Glyph 2 **purely inside the main body zone** — ignoring `T`'s upper swash roof! That naturally tucks `"h"` and `"e"` cleanly underneath `T`'s flourish!
3. **Full-Height Collision Guard**: Scans `0 .. Ascender` across vertical neighborhoods (`+/- 3` scanline bands) to guarantee tall stems/ascenders (`T` crossbar vs `h` stem) maintain a crisp minimum optical clearance (`hard_min_gap`) and NEVER crash into each other!
4. **Post-Render Micro-Tuning (`kern_overrides`)**: Any subtle visual adjustment (`"Th": -24`, `"AV": 15`, `"To": -18`, etc.) adds directly on top of the optical baseline in `< 0.5s` per rebuild.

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
This outputs TWO exact files:
- `output/wijaya/wijaya_thumbnail_1.png`: Clean black-on-white typography & kerning test sheet (`The Quick Brown Fox`, `AVATAR Wave To Yo`, `Hamburgefontsiv`, `MINIMUM`, full `A-Z a-z 0-9 !?&`) rendered with **real HarfBuzz `kern` GPOS shaping**.
- `output/wijaya/wijaya_thumbnail_bg.png`: High-contrast themed showcase card (`wijaya` hero typography + sample words + clean frame) ready to preview!

### Step 4B: Mandatory Visual Inspection & Micro-Tuning Loop (Max 2 Iterations)
Open **BOTH** `wijaya_thumbnail_1.png` and `wijaya_thumbnail_bg.png` using your image viewer tool and verify EVERY item below before uploading:
- **Zero Cropped / Flat-Cut Glyphs Check (TOP, BOTTOM, LEFT, RIGHT)**:
  - Inspect full glyph showcase (`A-Z a-z 0-9 !?&`) in `wijaya_thumbnail_1.png`: make sure descender loops/tails (`f, g, j, p, q, y, z`) are **completely rounded/pointed and intact — NEVER cut flat horizontally at the bottom**!
  - Make sure tall caps/ascenders (`A-Z, b, d, h, k, l`) are NOT clipped flat at the top, and wide swashes (`T, S, Q, W, f, y`) are NOT sliced off on left or right!
  - If ANY character looks clipped flat at bottom/top/left/right even after passing `build_ttf.py`, return to the grid image, scale/re-generate that sheet cleanly with wider cell padding, rebuild `.ttf`, and re-render before uploading!
- Check kerning visually on `"The"`, `"Quick"`, `"AVATAR"`, `"Wave"`, `"To"`, `"Yo"`, and the hero title:
  - Is `T` + `h` too far apart (`T   he`)? Add `"Th": -25` (or `-40`) to `kern_overrides`.
  - Is `A` + `V` or `T` + `o` colliding or cramped? Add `"AV": 20` or `"To": -15` etc.
  - Are holes inside `o, e, a, A, B, P, R` clean black-on-white without filled-in blobs?
  - In `wijaya_thumbnail_bg.png`, is the font super crisp and **high-contrast** against the background? (If dark text on dark bg or faint contrast, flip `--theme-mode dark|light` and re-run `render_specimen.py`).
- If you edit `kern_overrides`, re-run `build_ttf.py` + `render_specimen.py` and verify the updated PNGs before uploading.

---

## 5. Google Drive `TTF Maker` Workflow (WIB UTC+7 & FIFO)

When executing the automated Drive workflow inside `TTF Maker`:
1. **Ensure Root & Core Subfolders (Auto-Create If Missing, Never Duplicate)**:
   - Look for folder **`TTF Maker`** in Google Drive: **reuse** if it already exists, **create** it if missing (never create a duplicate).
   - Inside **`TTF Maker`**, check for each of these 3 subfolders and **create ONLY the missing ones** (do not recreate existing folders):
     - `Referensi Font`
     - `Hasil Font`
     - `Sudah Dieksekusi`
2. **FIFO Queue Selection**:
   - List image files inside `Referensi Font` sorted strictly by `createdTime ASC` (oldest file first = FIFO). Ignore non-image files.
   - If empty, stop politely and inform the user that `TTF Maker / Referensi Font` is ready (mentioning any folders auto-created) and currently has no queued images.
3. **Compute Today's Date Folder in WIB (`UTC+7`)**:
   - Format: **`<Hari>, DD-MM-YYYY`** (Indonesian weekday + comma + space + numeric zero-padded date).
   - Indonesian weekdays:
     - Monday = `Senin`, Tuesday = `Selasa`, Wednesday = `Rabu`, Thursday = `Kamis`, Friday = `Jumat`, Saturday = `Sabtu`, Sunday = `Minggu`.
   - Example: `Selasa, 09-12-2026`.
4. **Check / Create Target Date Folder in `Hasil Font`**:
   - Search inside `Hasil Font` for an existing folder matching `<Hari>, DD-MM-YYYY`.
   - **Reuse** it if it already exists; **create** it only if it does not exist.
5. **Create `<slug>.zip` (`File Asli/` + `Thumbnail/`) & Upload to WIB Date Folder**:
   - Package `output/<slug>` via **1 single static command**:
     ```bash
     python3 scripts/pack_output.py output/<slug>
     ```
     This creates `output/<slug>.zip` containing `File Asli/<slug>.ttf` and `Thumbnail/<slug>_thumbnail_1.png`, `<slug>_thumbnail_bg.png` **directly at the zip root** (NO extra wrapper folder when unzipped!).
   - Inside `TTF Maker / Hasil Font`, check current **WIB (`UTC+7`)** date folder named **`<Hari>, DD-MM-YYYY`** (e.g., `Rabu, 09-12-2026`). Reuse if present, create if missing.
   - Upload **`<slug>.zip`** directly into `TTF Maker / Hasil Font / <Hari>, DD-MM-YYYY/`.
6. **Archive Processed Reference & Deliver `.zip`**:
   - Move ONLY the 1 processed reference image from `Referensi Font` into `Sudah Dieksekusi`.
   - Send **`<slug>.zip`** directly in chat (plus inline preview & concise summary of 70/30 style variation, `[ok] Grid QA passed`, and Drive path).

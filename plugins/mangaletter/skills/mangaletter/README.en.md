# MangaLetter 0.1.0

[中文](README.md) · [Agent instructions](SKILL.md) · [MIT](LICENSE)

Add supplied dialogue to a single illustration or a series. A sighted agent marks important features and suggests negative space. The offline Python CLI measures glyphs, searches page layouts and composites transparent artwork at the original resolution. There is no OCR, translation, GUI, image generation, automatic upload or HueLoom dependency.

## Run a synthetic example

Use Python 3.10+, Pillow and fontTools from requirements.txt, and a licensed CJK font with vertical punctuation. Fonts are not bundled. Run from this directory. In a virtual environment with missing packages, use `python -m pip install -r requirements.txt`.

```sh
export MANGALETTER_FONT=/path/to/NotoSansSC-VF.ttf
out=outputs
manifest=$(python -B mangaletter.py demo "$MANGALETTER_FONT" "$out")
python -B mangaletter.py build "$manifest" "$out"
# Replace PAGE with the directory printed for bay0.
python -B mangaletter.py edit PAGE/project.json examples/move.json "$out"
python -B mangaletter.py replay PAGE/project.json "$out"
python -B -m unittest -v
```

On Windows use the [PowerShell example](README.md). The demo generates two original geometric lighthouse images and a UTF-8 manifest. Each successful page prints one JSON line with its ID and a unique output directory. Inspect final.png and phone.png (by default up to 390 pixels wide). Keep frames.png, letters.png, overlay.png and project.json for editing. Only accept directories reported as successful. Errors go to stderr with nonzero status. Other pages can succeed independently.

## Prepare your own pages

Use the generated manifest as a template. Paths resolve from the manifest. Supply fonts in fallback order (TTF/OTF or first TTC face), optional series and style, and a pages array. Each page needs a unique id, source, protect and ordered bubbles. Add sha256 for explicit image binding. Use upright static 8-bit RGB/RGBA PNG or RGB JPEG, preferably sRGB. ICC data is preserved without color conversion.

Mark faces, hands, distinctive details and existing balloons with protect rectangles [left, top, right, bottom] in original pixels, excluding right and bottom. Only use [] after inspection. Page flow is rtl or ltr. Successive tops must descend by at least margin (default 2.5% of width, minimum default 4px). Each bubble needs a stable id and exact single-paragraph text. Use prefer for a desired center, at for a fixed top-left point and tail for a tip toward the speaker. Null removes a tail. Cloud shapes cannot have tails.

Style fields cascade from series to page to bubble. Presets include dialog, whisper, dark, thought, burst, caption and hand. Override shape (round, box, cloud, burst, hand), fill, border, ink, alpha (0–255), wave (0–0.05), direction (vertical rtl or ltr, or horizontal), size, weight, bold, stroke, pad, gap and leading. Dimensions are integer pixels. Default size is about 3% of width. Use explicit font paths with permission. Missing glyphs fail. Check vertical forms, short upright numbers and rotated Latin words visually.

The top-level `"phone":{"width":390,"min_size":11.5}` sets the preview width and minimum scaled font size. The default requires at least 25px at 832px image width. No upscaling is assumed. Lower the threshold only with explicit consent. Older snapshots without phone settings use the same default.

For a freehand balloon use preset hand without a tail. Both vertical directions prefer one column for 2–6 non-whitespace characters, including punctuation. The page search reconsiders earlier positions before allowing additional short phrases to wrap. It keeps font size, spacing and protected regions intact. Explicit lines and saved projects retain their breaks. Horizontal and longer text keep their existing wrapping rules, though a fresh page layout may reposition them. Exhausting the search budget without a solution produces an error.

The search tries both forward and backward line fills and penalizes short orphan endings and breaks in common Chinese phrases. Set lines to an explicit array of token counts if needed. Use layout.cells in a project to inspect token boundaries. Punctuation constraints still apply.

## Revise or reuse

Edit a single bubble with a JSON patch such as `{"id":"b","style":{"size":30},"tail":null}`. Other bubbles stay locked. Replaying an older snapshot produces a new directory. Move a project by updating absolute source and font paths in a copy while retaining hashes and identical assets. Pin the rendering environment for exact reproduction. Snapshots contain private text and paths.

Run `python -B mangaletter.py sample sample.json` with source, fill, border, ink and glyph rectangles plus an agent-selected shape. See the [JSON examples](README.md). The first three regions yield median visible colors. Glyph height estimates size. Font identity and opacity remain unknown.

Use short dialogue. Grid points, gap centers and protection boundaries feed a bounded page search. It can miss solutions. Failed edge and contrast checks trigger another candidate within the original constraints. Edge density cannot recognize faces. Tail bounding boxes are conservative. The renderer checks ink contrast against the composite under text and rejects remaining transparency there. Common punctuation rules are partial. Complex shaping, emoji sequences and full CLREQ are outside this version. Review actual device readability and the final artwork before delivery.

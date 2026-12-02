# LEMMA-001 E0 — Bounded declarative scene recipes

Authority NONE. Phase #73. XPO-045 #72 passed 42/42 at
0f75a26cf3eaaa05a6284cb32a2a6eb33a094d49, merged into main
488d4aca972484cb65a7e88c3f9d99a43d40edbe.
Repository search found no lemma-named repo; Mission IV starts in XiPhiOmega.
PhiStream and other adapters remain separate until exact contracts are inspected.

The v1 recipe is data, not executable code. Exact object keys; reject unknown
schema, primitive, fields, invalid values, noncanonical bytes and duplicate JSON
keys. Canonical ASCII sorted-key compact JSON with terminal newline; SHA-256
receipt is consistency, not origin authentication. Source is an explicitly
synthetic byte matrix, 1–16 rows/columns, ordered row-major. Source ID separate
from scene ID. No external assets, URL, fonts, shaders, arbitrary commands,
historical glyphs, executable code or dynamic resource loading.

Canvas 1–512 pixels per dimension, opaque RGB palette of 1–32 lowercase hex
colors; background is a palette index. Ordered objects paint in list order.
Rectangles have integer top-left and positive width/height. Lines have integer
endpoints; both endpoints included, planned exact integer raster convention
to be specified in LEMMA-005. Grid maps a list of distinct zero-based source
indices into a rectangular row-major destination grid, each cell a filled
rectangle; color = source byte modulo palette length. Maps may omit symbols,
not repeat them within one grid. Different grid objects may reuse source data.
No glyph rendering yet. No blending, rotation, clipping or floating coordinates
in E0. Coordinates and all periodic translated endpoints must fit canvas.

Timeline: 1–3600 frames, reduced rational fps numerator <=120000,
denominator <=1000, rate 1–120 fps inclusive. For zero-based frame f,
time = f * fps_den / fps_num seconds exactly; phase q=(f+phase) mod period;
translate each object by (q*dx,q*dy). Period 1–4096, integer phase and
delta [-32,32]. This is a declared discrete frame clock, not native
XPO-032 integration or physical time. Validate full period endpoints even
if the selected frame window does not visit them. Pixel-work bound counts
canvas clear plus rectangle/grid areas and maximum axis line length + 1,
times frames <=64 Mi pixel operations; max 128 objects, 64 KiB canonical
recipe. This bounds planned primitive work, not measured renderer runtime.

Three accepted fixtures: XPO-040 synthetic row/column/window views,
exact periodic marker motion with fractional frame rate, XPO-037 canonical
AEGIS graph projected onto an integer grid. Twenty negative fixture cases;
independent JS validates parsed objects and canonical commitments, verifies
source-coordinate mappings and graph edges. Python strict raw-byte parser
additionally refuses duplicate JSON keys, oversized input and noncanonical
bytes; JS oracle is not a separate raw JSON parser. No binary codec, frame
interpreter, renderer, transport or media compression claim in LEMMA-001.
No historical authenticity claim. Future source-witness manifests must
preserve variants and uncertain glyphs independently from geometry.
No user images or private communications published.

Reproduce:
    python3 tests/test_lemma_recipe.py
    python3 scripts/lemma_recipe_lab.py > lemma-recipe.json
    node scripts/verify_lemma_recipe.mjs < lemma-recipe.json

Next LEMMA-002: bounded versioned binary encoding with exact roundtrip,
canonical varints/length checks, malformed/truncated/oversized refusal,
independent cross-runtime vectors, byte accounting. Preserve semantic contract;
LEMMA-003 interpreter, 004 temporal synchronization, 005 deterministic
rendering, 006 transport, 007 AEGIS recovery, 008 video export/benchmarks,
009 unified laboratory remain planned.

# LEMMA-003 E0 — Deterministic bounded frame interpreter

Authority NONE. Phase #77. LEMMA-002 #76 passed 44/44 at
6f4c845394a4cd804fbb7a66409cac84d73350fe, merged into main
a443c980383c851c55c80ab39987cbd1aece88c2. Prior contracts unchanged.

Interpret a validated v1 recipe, strict canonical JSON bytes, or canonical
LMR wire using the existing parsers. The zero-based requested frame must be
an exact integer within the declared timeline. No previous frame state,
wall clock, network, file lookup or external resource participates.
For each object q=(frame+phase) mod period; translate both endpoints of a
line or the origin of a rectangle/grid by q*(dx,dy).

The frame plan contains the recipe SHA-256, scene ID, frame index, canvas
dimensions, ordered phase records and ordered operations. The first operation
clears to the resolved RGB background. Rectangles and lines resolve palette
indices to opaque RGB strings. A grid expands to one filled rectangle per
destination cell in row-major order, with source ID, destination cell index,
original source index and byte value retained as provenance. Color = source
byte modulo palette length. Preserve object order and cell order; do not sort
or merge operations. Overlap is intentional; later paint takes precedence
when rasterization is implemented. Lines retain their directed endpoints;
raster convention belongs to LEMMA-005. No pixel buffer is produced.

Bound each plan to 1+128*256 operations, 8 MiB canonical bytes and the
unchanged LEMMA-001 per-frame work accounting (canvas clear plus rectangle
areas and max-axis line length plus one). No timing or memory benchmark.
The output size cap is an explicit additional interpreter refusal condition.
Frame hashes commit the frame index and recipe identity, so geometrically
identical frames at different indices need not have identical plan hashes.
Hashes are consistency receipts, not authentication.

Five existing LEMMA-002 scenes plus one moving overlap scene: 262 frames.
All frames evaluated through recipe, JSON and binary entry points with
exact equality; reverse-order access verifies stateless reconstruction.
Evidence retains every frame commitment/count/work receipt plus first and
last full plans (single-frame scene included once). Independent JS reconstructs
all plan commitments, sample operation lists and LMR wire commitments from
recipe data, without importing the Python interpreter. It is an independent
semantic oracle, not a second untrusted input parser; LEMMA-002 retains the
binary decoder verification. Four focused tests cover entry points, phase and
source mapping, overlap order, reverse line endpoints, mutation isolation,
invalid frames, malformed wire and tampered evidence. No historical glyphs,
arbitrary code, renderer, real-time synchronization or compression claim.

Reproduce:
    python3 tests/test_lemma_interpreter.py
    python3 scripts/lemma_interpreter_lab.py > lemma-interpreter.json
    node scripts/verify_lemma_interpreter.mjs < lemma-interpreter.json

Next LEMMA-004: exact rational frame clock, timestamp seeking, boundary
semantics, cross-domain phase synchronization with explicit clock contracts.
LEMMA-005 defines deterministic pixel rasterization; transport and recovery
remain LEMMA-006/007. Historical source remains synthetic.

# LEMMA-002 E0 — Canonical bounded binary scene codec

Authority NONE. Phase #75. LEMMA-001 #74 passed 43/43 at
172765bad4df99a3451e34ecc9c735385d7d7072 and merged into main
2b825c808b0438241af265596893c943475dfcb3. No previous semantics changed.

## Wire v1

All integers unsigned minimal LEB128 (0–131071, at most three bytes)
unless explicitly ZigZag. Signed delta d maps to 2d if nonnegative, else
-2d-1. All identifiers are a positive varint length (1–32) then ASCII
bytes, with unchanged LEMMA-001 identifier grammar. Envelope: bytes
4c 4d 52 01, unsigned body length, exactly that many body bytes; no trailer.
Max entire wire 65536 bytes. No checksum in this envelope; SHA-256 receipts
are external evidence, not authenticated transport or malicious input detection.

Body fields in exact order:
- Scene identifier; canvas width, height, background palette index;
  timeline frames, fps numerator, fps denominator.
- Source identifier; rows, columns; rows*columns raw source bytes.
  Source kind is implicitly synthetic and scene schema implicitly
  lemma-001-scene-v1, fixed by wire version.
- Palette count; exactly three RGB bytes per entry in order.
- Object count; objects in original paint order. For each: tag (0 rect,
  1 line, 2 grid), identifier, x, y. Rect fields width,height,color;
  line x2,y2,color; grid rows,cols,cell_w,cell_h, followed by rows*cols
  raw source index bytes. All then carry period,phase,ZigZag dx,ZigZag dy.

Decode bounds counts before reading or looping, refuses truncated/nonminimal
varints, unsupported tags or versions, trailing bytes, non-ASCII identifiers,
invalid geometry, semantic bounds and noncanonical re-encoding. Entire
decoded object must pass unchanged LEMMA-001 validator. Encoder validates
before writing. No arbitrary code or external resources. A syntactically
valid change may describe a different valid scene; wire format is not
integrity authentication.

Five valid roundtrips: three existing scenes, negative periodic motion,
and boundary fixture (512 canvas, 256 source bytes, index 255, period
4096 and rate 119999/1000). Twenty explicit malformed/semantic refusal
vectors, plus every proper prefix of periodic-motion wire. Independent JS
constructs wire and decodes it separately, checks canonical recipe and
wire hashes, byte counts and all refusal vectors. Parsed semantic checks
in JS apply to wire-derived objects; this is not a general raw JSON validator.
Byte accounting compares exact canonical JSON and binary scene recipes,
not pixel video, quality, codec performance or runtime compression.
No rendering or native transport integration yet; historical source remains
synthetic.

Reproduce:
    python3 tests/test_lemma_binary.py
    python3 scripts/lemma_binary_lab.py > lemma-binary.json
    node scripts/verify_lemma_binary.mjs < lemma-binary.json

Next LEMMA-003: deterministic interpreter producing bounded ordered primitive
operations from validated recipes at a specified frame, exact state and
cross-runtime verification. No rasterization until LEMMA-005.

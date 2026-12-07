# LEMMA-004 E0 — Exact rational frame seeking and coupled domains

Authority NONE. Phase #79. LEMMA-003 #78 passed 45/45 at
e8cb7a7929d6505ae2bb116be392daaab61cd102, merged into main
3d849327fdc9acee7700a0970d089ac0bf494a59. Prior recipe/wire/plan contracts unchanged.

Timestamp is a canonical reduced integer pair [numerator,denominator] in
seconds, abs(numerator)<=10^12, denominator 1–10^9; reject bools, floats,
noncanonical and malformed pairs. Frame duration D=fps_den/fps_num.
Frame f occupies [fD,(f+1)D). Seek selects floor(t/D) only if
0<=t<frame_count*D. Negative or endpoint/late valid times return explicit
OUT_OF_RANGE, with no frame, plan, interval or domain snapshot. No wrapping,
clamping, interpolation or nearest-frame policy. A successful selection calls
the unchanged interpreter, records its exact commitment and interval, and
distinguishes requested-time and frame-start domain observations.

The fixed sidecar experiment compiles XPO-032 affine domains: root rate 12
ticks per second; child relative rate 3/2 and offset -1/3 tick; stationary
root rate zero and offset -1/2. Compose continuous exact affine transforms
before one floor at sampling. Root exact 12t, child 18t-1/3, stationary -1/2.
Apply existing XPO-029 clocks to the resulting signed integer tick:
44t,37t,7t modulo 110 (t here is the sampled local tick, not seconds).
XPO-032 compilation is reused, but not its integer-global-tick snapshot or
CRT alignment solver. Traversal fields satisfy the existing compiler's
contract; no traversal address or physical timing is asserted. These domains
are fixed experimental sidecars, not new fields in the recipe or influences
on geometry. Shared timestamp seeking uses identical sidecar observations
across different frame rates; selected frame starts can differ.

Six unchanged LEMMA-003 fixtures, 262 frames, three exact samples per frame
(start, midpoint, 999/1000 of frame duration), plus negative and exact end
boundary per scene: 798 queries. Seven shared timestamps across six scenes
add 42 selections/refusals. Independent JS uses BigInt rational arithmetic
and independently composes domain functions, reconstructs interpreter plans
and all receipts. Four tests cover boundaries, cross-rate selection, negative
floor, composition, malformed times, and tampering. Hashes are consistency
receipts, not authentication. No native clock, scheduler, hardware sync,
network time, rendering, historical authenticity or video compression claim.

Reproduce:
    python3 tests/test_lemma_clock.py
    python3 scripts/lemma_clock_lab.py > lemma-clock.json
    node scripts/verify_lemma_clock.mjs < lemma-clock.json

Next LEMMA-005: deterministic RGB24 rasterization with explicit line tie
rules, paint order and exact pixel hashes across independent implementations.

# EMET Embodiment E5 — finite semantic continuity

Synthetic / authority NONE / status HELD. Additive reference; no existing Altermath execution, permissions or memory changed. [Adoption tracker](https://github.com/MichaelWave369/XiPhiOmega/issues/19).

## Native mechanism

Pinned [Altermath ABL R0](https://github.com/MichaelWave369/Altermath/blob/919f3ec1fedb0f447d8bbec56cf9bccb7a4eecc8/src/abl-belt.mjs) provides permission-gated FOLD, UNFOLD and reverse-bits. FOLD returns a ones-count and retains an in-process residual. UNFOLD reconstructs exact bits. Native receipt hashes commit to instruction metadata, not actual observed values. Inputs 10000000 and 00000001 have identical fold outputs and receipt heads; unfold outputs differ while their respective unfold receipt heads still match. This is a coverage limitation, not a cryptographic collision or a defect in the declared ABL R0 contract.

## Model

Finite input domain: all 256 eight-bit strings; three transformations; ten typed observations per input (length, ones count and eight zero-based position bits). 7680 claim records. Explicit source context, original bits and provenance label DECLARED or UNKNOWN are committed by SHA-256 relative to a caller-retained expected pin. Pin not authenticated independently and not proof of source truth. Fold view exposes only length and count, not residuals; all-zero or all-one summaries entail each position, mixed summaries do not. Reverse maps index i to length-1-i; exact unfold must equal the pinned input. Unknown ancestry/provenance remains unknown even when the typed observation is preserved. No output authorizes anything. Source bit strings are invented public fixture data only; never publish commitments to real low-entropy secrets.

Expected records: fold 528 preserved / 2032 information lost; reverse 2560 preserved; unfold 2560 preserved. These are exact finite combinatorial counts, not performance estimates. Nine adversarial controls: source rewrite, provenance promotion against pin, context change, wrong count/reconstruction/reversal, out-of-range bit, denied fold/unfold. Native ABL executes each of three programs for each input. Independent Python oracle enumerates entire equivalence classes and checks every claim receipt and pin; negative outcomes recorded from JS assertions.

The verifier knows the trusted original bits as a reference; it explicitly does not use those hidden bits to infer positions in the folded view. Claim preservation is relative to the declared observation and coordinate mapping, not general semantic equivalence, linguistic translation, consciousness or preservation of arbitrary meaning. Exact unfolding assumes retained native residual and explicit grants. No claim that the native receipt alone attests actual execution, no independent custody or production authority.

## Run

Node 20+, Python 3.10+, standard libraries:
```sh
git clone https://github.com/MichaelWave369/Altermath.git ../emet-altermath
git -C ../emet-altermath checkout --detach 919f3ec1fedb0f447d8bbec56cf9bccb7a4eecc8
EMET_ALTERMATH_ROOT="$(cd ../emet-altermath && pwd)" node tests/emet-semantic-conformance.mjs > semantic.json
python3 scripts/verify_emet_semantic.py < semantic.json
```
CI retains synthetic evidence. Next: bounded native interruption/fragmentation recovery preserving legitimate work, uncertainty and permission boundaries.

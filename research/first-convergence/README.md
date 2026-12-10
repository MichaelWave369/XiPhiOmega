# XiPhiOmega First Convergence — CPU reference

**Status:** local integrated research candidate. Nothing in this directory
confers external execution, integration, publication, or release authority.
This candidate builds on the separately reviewed First Reflection arithmetic;
it does not overwrite any historical XPO or INFINITUM experiments. All inputs
are small or synthetic. Preserve both original test fixtures and failures.

## What actually runs

| Rung | Running local reference | Not demonstrated |
|---|---|---|
| R0.1 First Reflection | Separately pinned local-radix arithmetic + exact long-division oracle | Historical Chudnovsky timing, general compression |
| R0.2 First Pocket | Nine-way addresses; deterministic sparse overlays; persistent in-memory snapshots; 81×81 XOR reconstruction from 161 bits; mutated interior refused | A live external pocket service |
| R0.3 First Formation | Exact Boolean parity counts and original-coordinate witnesses with LCA ownership, boundary tables and transactional width refusal | Arbitrary Boolean languages, weighted/rational inference, dynamic rebalancing |
| R0.4 First Gear | Typed local mirror gear and checked lossless fold, explicit bounds and invalid-base refusal | A deployed Altermath/ABL interpreter adapter |
| R0.5 First Mesh | Version-, source-, namespace- and route-bound summary envelope with stale, wrong-route and altered-payload refusal | Native NBGPocketMesh wire compatibility or authentication |
| R0.6 First Stream | File-backed application payload accounting; no-cache and byte-budgeted LRU; real eviction/re-read and hash checks | Production PhiStream hooks, real models, physical disk or GPU measurements |
| R0.7 First Discovery | Frozen bounded multiplier hypothesis search, unseen holdout and explicit abstention | Arbitrary structure discovery, active observation or learning in production ΦGenesis |
| R0.8 First Witness | Separate Python mathematical oracles; independent-implementation Node receipt verifier and mutation rejection | Third-party reviewer acceptance or Lean proofs; Lean was not available on this computer |
| R0.9 First Convergence | A single deterministic chain from observations through discovery and scoped verification to a typed transform, address, exact constraints, reconstruction and file-backed materialization | Deployment, interoperability certification, accelerator qualification |

R0.3 assigns a factor to the deepest common ancestor of its variables. It
counts boundary occurrences on strict descendants of the owner, then
recomputes summaries bottom-up along the union of updated variable paths.
Counts use integer arithmetic and witness picks are separately checked against
every represented input factor. Merge width is capped at ten, with no silent
approximation: rejected changes roll back the logical indices and keep cached
summaries at their original revision. Order of LCA-ancestral visits differs
from the original unpublished notebook: this frozen parity edit touches 43
nodes, not the reported 42 from that notebook. Its exact old topology and
constraint endpoints were not available. Do not present structural node
counts as a general time complexity bound.

The flat GF(2) oracle and full rebuild are comparison paths, not a claim
of superiority over optimized incremental solvers. Timings exclude witness
materialization and flat-oracle evaluation, and apply to the timed update
vs rebuilding this engine's entire tree. Warm-cache payload reduction applies
only to compatible repeated immutable reads; the implementation verifies
hashes for the allowlisted fixture and no physical I/O was instrumented.
Hash integrity is not authentication. For safe replay, run only your pinned
reviewed source and do not trust receipts as instructions.

## Run from the repository root

On Windows PowerShell:

    $env:PYTHONPATH = (Resolve-Path research/first-reflection).Path
    python research/first-convergence/run.py --pin ad03feb98e1200266fca9141f02b3c2b130483e5 --out evidence.json --timings timing.json
    node research/first-convergence/verify-receipt.mjs evidence.json
    python research/first-convergence/dashboard.py evidence.json dashboard.html

The runtime requires Python 3.10+ stdlib; the distinct receipt verifier needs
Node 20+. Outputs refuse overwrite. Open dashboard.html locally. Charts show
actual evidence, with a separate in-browser exact Pocket9 coordinate explorer.
Use fresh paths to replay; canonical evidence must match byte for byte, but
timings will vary. To roll back, discard the isolated patch or candidate
checkout; no database, host settings, remote refs or dependencies are changed.

## Continuation gates

Independent review should rerun from the pinned source, inspect complete
witnesses and width-refusal tests, and contrast with an optimized incremental
GF(2) baseline. Next, validate actual ABL and NBGPocketMesh adapter contracts
at pinned upstream revisions before claiming interoperability. Benchmark
larger LRU traces and physical I/O separately before connecting PhiStream.
Any cross-repository changes, production dispatch, installations, data transfer
beyond this receipt, or model/hardware qualification are separate decisions.

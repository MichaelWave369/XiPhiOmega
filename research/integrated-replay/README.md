# XiPhiOmega — First Convergence integrated offline replay

This is a portable, bounded research qualification, not a release or deployment. The Witness source reviewed for [draft PR #88](https://github.com/MichaelWave369/XiPhiOmega/pull/88) is pinned at `db705c44c21598ef7f6400dd7cf02b9d5bbb9be5`.

## Reproduce

Use the existing Python 3.14.0, Node 24.12.0, and PyTorch 2.10.0+cu128 environment. The run uses one CPU thread for the tensor work and does not initialize CUDA. It needs no network or model. There is no installer.

1. Verify SHA256SUMS. The six original capsules in `capsules/` are unchanged. The runner checks their external pins and internal manifests before copying an allowlist of source files into a fresh temporary directory.
2. Run `python -I -B replay.py fresh-receipt.json` from the extracted folder. The receipt path must not exist. Compare the receipt to `integrated-1.json` without line-ending conversion.
3. Run `node verify-chain.mjs` to check the included receipt and capsule hashes without executing any upstream code. It also tests four re-sealed mutations.

## What is actually connected

- The original Reflection oracle and the Pocket9/Formation CPU reference both replayed from pinned sources. The CPU reference's own integrated ledger matched exactly. It is a parallel validation branch, not an upstream input to the interpreter.
- The actual typed ΦMirror Gear generates a new decimal fixture. Altermath ABL reads that new fixture and emits the Interpreter receipt.
- Mesh consumes the freshly generated fixture and Interpreter receipt. The actual NBGPocketMesh E0 implementation runs; its routing decisions are simulated and do not authorize anything.
- Stream consumes the fresh Mesh receipt; the actual PhiStream reader reads local synthetic matrices. Fixture IDs are assigned by an adapter, not by a live Mesh. Measured reads are application payload bytes, not physical disk I/O or a speed claim.
- Discovery seeds new synthetic worlds from the fresh Stream receipt. This does not discover a property of PhiStream itself. The upstream ΦGenesis learner and the separate Node receipt witness run.
- The source-free finite Witness reads the fresh Discovery and Stream receipts and checks the smallest program certificates. It never imports the producer. It checks finite mathematical evidence, not formal-assistant or independent third-party acceptance.

All seven recorded steps passed in three fresh runs. Only fresh outputs feed downstream: archived outputs are used solely as exact comparison targets. The integrated receipt hash is `0887d3a487a0be179cfe86ab3b170a3f0b7ba673a111c3aa7042c70e2cb0bd05`. The fresh-run controls refused a changed capsule and a substituted receipt.

## Remaining gates

No production deployment, authenticated authority, remote dispatch, general compression claim, physical storage measurement, or hardware qualification is asserted. Nested Bubble Gear, Pocket/Formation and the external runtime links keep their historical scope: the local Pocket/Formation branch is verified, but is not yet the live routing and scheduling source. A future experiment may route a real Formation-derived request across these boundaries; do not infer it from this frozen suite.

# XiPhiOmega — Formation-driven request

One actual incrementally edited Formation snapshot drives a new request from a verified Boolean witness through a fixed Altermath ABL program, the real NBGPocketMesh E0 routing simulator and PhiStream's pinned local CPU file reader. It builds on the exact offline replay in [draft PR #89](https://github.com/MichaelWave369/XiPhiOmega/pull/89) at `e9a2be00350c8f4bd7de7296aaddeb68b53216bf`. The unchanged baseline archive is bundled.

## Reproduce offline

With Python 3.14.0, existing PyTorch 2.10.0+cu128, and Node 24.12.0:

```text
python -B formation-request.py
node verify-formation.mjs
```

Check SHA256SUMS first. Compare stdout from the Python runner to formation-1.json without the trailing line ending. The runner unpacks only fixed pinned sources into its private temporary workspace. There is no install or model load. The first preflight stopped without work because Python's `-I` excludes the user-site PyTorch on WaveLab. The successful runs kept the same source pins and used existing user-site PyTorch. No system change was made.

## Evidence

- Five fixed factors give bits 01010; a single replaceable factor pins the sixth bit. A separate exhaustive 64-assignment oracle checks the Formation count and witness. A Pocket9 coordinate and snapshot digest follow the request; E0 does not interpret the Pocket9 namespace.
- Actual ABL counts the witness bits. The simulated router selects the matching local matrix manifest and refuses the faster remote fixture. The actual PhiStream reader checks the selected packed matrix digest and computes on CPU. A separate scalar calculation checks the output.
- The factor change selected the odd pocket instead of the even pocket, changing output from [8, 18] to [31, 61] with the vector held fixed. Adding a contradictory factor produced no request and no read. Removing it restored the odd result. Restoring the original factor returned the original even result. Four matrix reads total; three full runs were byte-identical.
- A stale request or edit, re-sealed witness, over-width edit, revoked route, and contradictory Formation all failed closed. Node independently checked the receipts without starting any producer and refused five additional re-sealed changes.

The request digest is passed from the trusted local fixture context. It is not authentication. The transport is in-process/local, Mesh decisions and all data are synthetic, and no real dispatch, production authority, physical storage measurement or new PhiGenesis discovery is claimed for this experiment.

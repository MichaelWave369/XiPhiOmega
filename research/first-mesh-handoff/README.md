# XiPhiOmega — First Mesh Handoff

Offline research candidate. It runs the **actual pinned NBGPocketMesh E0 router**, whose route decisions themselves are deliberately simulated. It binds their digests to the results from an actual local Altermath ABL replay. No route receipt grants permission, and no packet goes to a live mesh or machine.

## Custody

- XiPhiOmega First Interpreter draft PR #84, head `07d454bd85611f9142d28eed3fded73c1c957f40`. The original deterministic input and receipt are reused unchanged.
- [NBGPocketMesh commit `7912d5b`](https://github.com/MichaelWave369/NBGPocketMesh/tree/7912d5bab40effb621906833f0ab83bad511018f), source plus fixtures and tests included with its MIT license. The runner hashes the exact bytes it loads.
- [Altermath commit `9506ff7`](https://github.com/MichaelWave369/Altermath/tree/9506ff78dec6e14b5006039b87cc34aba33d0bc9), same reviewed runtime as First Interpreter, with its MIT license.

## Reproduce

Use Node 24.12.0 for byte-for-byte replay. No install or external service is needed.

```text
node --test tests/router.test.mjs
node mesh-handoff.mjs
```

Confirm package members against SHA256SUMS before execution. The second command prints the one-line JSON receipt, stored without the trailing newline in the three replay files. TAP wall times need not match.

## Results and limits

- 1,000 routes chose the local fixture while excluding a faster remote and a revoked node. Reversing manifest order did not change the decision. A separately expressed expectation checked the selected path and each refusal reason; the harness recomputed the native hashes. The ordered ABL outputs matched the First Interpreter digest exactly.
- 15 refusal controls included stale or revoked manifests, budget failures, remote consent/privacy boundaries, repeated lineage, and altered receipts. One positive two-lineage fixture tested distinct synthetic lineage labels, not independent live sources. All 10 upstream tests passed. Three cold runs were byte-identical.
- The outer receipt binds route evidence to exact output digests; the native router hashes routing metadata, not payload. Digests are not operator authentication. The generated synthetic data remains local. Route latency and memory entries are scenario inputs, not measurements. No real remote transport, credentials, authorization, or physical resource admission was exercised.

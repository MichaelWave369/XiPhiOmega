# Operation Convergence — resumable handoff

Controlling scope and complete phase register: [dashboard](OPERATION_CONVERGENCE.md).
Master initiative: [#33](https://github.com/MichaelWave369/XiPhiOmega/issues/33).

## Current checkpoint

- Mission I, candidate XPO-027 E0, branch `research/xpo-027-genesis-laboratory`.
- Last verified merged baseline: `7a1e89b1437a057f40930c0233fdac605b25f0a1`.
- XPO-026 PR #32 merged from `fd799d6046d5eb3ea21dcb5c14e9e022a2e2e760`.
- Exact earlier XPO-019–026 heads/merges and their successful workflow counts:
  [baseline receipt](convergence/baseline.json).
- New candidate: LOCAL_VERIFIED. Ten integration tests pass after the descriptor
  correction; fresh generation and full evidence check pass. Prior 52 Python
  tests, 19 Node conformance suites and nine separate evidence oracles pass.
  Final published head, PR, CI and artifact receipt will be recorded on tracker #33
  and [phase issue #34](https://github.com/MichaelWave369/XiPhiOmega/issues/34).
  Do not infer CI or merge from this source snapshot.

## Reproduce

Python 3.10+; full existing tests also need Node 20+ and OpenSSL 3.

```sh
python3 tests/test_genesis_lab.py
python3 scripts/genesis_lab.py generate genesis-output
python3 scripts/genesis_lab.py check genesis-output
```

Existing output destinations are refused. Open `genesis-output/report.html` locally.
Do not alter the prior producers to make byte comparisons pass. XPO-020 retains
floating-point output: compare on compatible runtimes, and retain any divergence.

## Preserved failures and environment constraints

An initial broad Node test invocation omitted `EMET_MESH_ROOT` and failed at
`tests/emet-lineage-conformance.mjs` with `explicit pinned PocketMesh source required`.
This is an invocation/dependency failure, not a known source regression. Reproduce
with `.github/workflows/emet-lineage-e4.yml`, pinned mesh revision
`7912d5bab40effb621906833f0ab83bad511018f`, and the environment variable set.
Other cross-repository tests likewise require their workflow's exact pinned source.

The first XPO-027 integration run completed ten tests with one error: opening an
artifact directory raised `IsADirectoryError` before the intended regular-file
validation. The reader was corrected to validate the descriptor before wrapping
it as a buffered stream and to close it on every exit. The strict negative test
was retained for the corrected rerun.

Playwright's expected browser binary was absent; the system Chromium launcher
also pointed to a missing binary. Browser layout was not verified locally.
The generated report's inline filter was executed under Node's isolated VM with
a minimal DOM fixture: expected visible counts 6/1/1/8 and one selected filter
passed. This is a logic test, not a real browser or responsive-layout witness.

Terminal Git read operations work; a push dry-run failed with
`could not read Username for 'https://github.com'`. The connected GitHub writer
is available for publishing the identical source tree and scoped PR. Record the
actual published SHA rather than treating any local prepared SHA as published.
Do not merge without explicit human authorization.

## Architectural decisions and remaining work

- Reuse the eight existing producers and six existing separate oracles.
- Evidence check reruns every reference producer and all six oracles, including
  a private snapshot of XPO-023 as XPO-024's baseline.
- Bundles expose 420 experiment cases and 32 quadrature rows separately.
- Actual fixture-file read accounting is distinct from timing or GPU measurement.
- Keep generated JSON out of Git; CI uploads the complete offline report bundle.
- The two oracle-less protocols use reference replay and existing tests; no
  independent oracle or human reproduction is invented.
- Future integration is blocked on exact contracts and licensing. PhiGenesis's
  license is unresolved at its inspected revision. Pocket rotor work exists in
  PhiStream; PixelForge's actual repo is `parallax-pixelforge`.
- Every Mission II–V implementation remains planned. No new repository is required.

Next action: finish XPO-027 checks, publish a scoped PR and verify all CI at its
exact head. Then advance XPO-028 using the verified prerequisite, explicitly
identifying an unmerged branch dependency if human merging has not occurred.
Future mathematical questions include source definitions of lemma streams and
relativity loops; no formalism is attributed to a contributor without clarification.

Independent maintainer reproduction and production/release qualification have not
been performed. Authority NONE remains in force throughout this research milestone.

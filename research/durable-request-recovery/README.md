# XiPhiOmega — Durable Request Recovery

A continuation of the Revision-Fenced Request (PR #91) for **XiPhiOmega First Convergence**. It is not a continuation of the separate PhiMadaPrime hardware operation. The original revision-fence ZIP is included byte for byte. Its last recorded receipt (revision 5, policy epoch 3) supplies the frozen starting request for this fixture. The prior router is not run again here.

## Contract and evidence

- R1, **custody**: verify the prior archive and exact prior receipt, then stage the pinned PhiStream reader. Use only a synthetic 2×2 FP32 matrix and a CPU vector [2,3].
- R2, **claim**: SQLite rollback journal (DELETE), synchronous FULL, short transactions, stable ID and request digest, and a durable claim before effects. Revision, enabled status, and policy epoch are checked before claim and again under the writer transaction before the read.
- R3, **recovery**: the serial test parent waits for its own child's actual exit before interpreting CLAIMED as UNCERTAIN. Recovery never returns UNCERTAIN to PREPARED. Each retry is a new process; replay reads stored result bytes, not the matrix.
- R4, **independent check**: Node reconstructs the scalar output and compares exact state transitions, child exit codes, and digests. It never starts the producer. Five inconsistent receipt changes must be refused.

| Injected abrupt child exit | After reopening | Explicit next attempt |
|---|---|---|
| Claim written but transaction not committed | PREPARED | Runs once; later attempts replay the stored result |
| Claim committed before matrix read | CLAIMED → UNCERTAIN | Refuses rather than guessing |
| Matrix read and result update before result commit | CLAIMED → UNCERTAIN | Refuses despite an independent test-parent read witness |
| Result committed before success reply | RESULT | Replays [8,18] without another matrix read |

Three additional cases independently refuse stale revision, changed policy epoch, or disabled policy, without reading. For the first four cases, an attempted altered request digest is refused. The exit codes are observed by the test harness; the read witnesses come from fixture stdout received by the parent, not from the durable request database. A worker that dies may not provide a witness in a real run.

## Reproduce on the existing offline toolchain

Verify every file against SHA256SUMS. The reference environment is WaveLab Windows, Python 3.14.0 with existing CPU-capable PyTorch 2.10.0+cu128 (kept on CPU), SQLite 3.50.4 and Node 24.12.0. No installations or live model are required. Keep the normal Python user-site visible but leave PYTHONPATH unset.

Run `python -B recovery.py` three times. Compare the UTF-8 stdout line without CR/LF against recovery-1.json through recovery-3.json. Run `node verify-recovery.mjs` to verify the retained evidence without invoking the producer. `verified.json` records the result. All generated test DBs and staged readers live in fresh temporary directories; no parent or repository input is changed.

## Limits

This is one local serial supervisor observing its own disposable processes, not multi-supervisor recovery or a distributed lock. It tests process exit, not OS reboot, power loss, physical storage durability or tamper-resistant custody. It makes no exactly-once claim for effects outside SQLite. The transaction and local digest are not permission or authentication. The fixture's 16-byte reads measure application matrix payload, not physical disk I/O. No GPU, production permission, dispatch or repository merge. Human review owns publication of this candidate.

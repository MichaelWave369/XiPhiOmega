# XiPhiOmega — First Discovery Handoff

The exact PhiStream receipt seeds a deterministic **synthetic** operator-learning experiment. It does not tell us that PhiStream, the Mesh, or a real-world system implements any of the generated relations. The unchanged [PhiGenesis operator discovery source](https://github.com/MichaelWave369/PhiGenesis/blob/0ea4c24a3b0961fccf7d38cf2d8445e24df391bc/research/relational-universe-20261124/phi_operator_discovery.py) is included with its MIT license. The upstream Git blob is `1893ad48970cd4a9f6312784a8be6650776c89a8`. The XiPhiOmega dependency is the pinned PR #86 head `a566267f70080a9ae93b55f76d1601147fd0dd76`.

## Protocol and evidence

- 369 seeded environments, each with three named tokens acting on four opaque labels. Operators are sampled from the 24 bijections on four labels; draws can repeat. Only three transitions per token are queryable during training, so the fourth is hidden by construction.
- The native learner proposes each missing transition under the stated bijection assumption. Its native search synthesizes shortest programs over learned maps. A separately written scalar evaluator and distance calculation compare every target against the actual synthetic environment.
- The check verified 1,107 held-out transitions, 7,176 shortest programs and 14,760 additional sequence maps. In every world, a duplicate observed transition was refused by the learner; a duplicate placed only in the holdout was invisible to training and was detected by the external holdout gate. Counts describe bounded deterministic fixtures, not an empirical generalization estimate.
- Three fresh Python runs matched byte for byte; the standalone Node verifier independently reconstructed all worlds from the stream pin, checked every stored program and held-out value, and rejected an authority edit and two re-sealed content mutations. It is a separate implementation, not third-party reviewer approval.
- The upstream experiment was run unchanged as a separate baseline. Its 403,317 sequence maps and 369 planted holdout negatives are retained separately, not added to the new experiment's totals.
- No model was trained, no production or remote runtime was exercised, and no authority was granted. Hash equality binds the exact files, not an operator's identity.

## Reproduce offline

Use Python 3.14.0 and Node 24.12.0 or compatible runtimes. Verify SHA256SUMS before running. All commands are standard-library only.

```text
python -B phi_operator_discovery.py
python -B discovery-handoff.py
node verify-discovery.mjs
```

The second command emits a one-line receipt; compare stdout without the trailing line ending to replay-1.json. Node verifies that retained receipt independently.

# XiPhiOmega — Cold Evidence Recovery

Follow-on to **Competing Supervisors** (PR #93). The prior archive is pinned and preserved unchanged. This local SQLite fixture uses the prior revision/epoch but a separate additive effect (8+18=26) in the same SQLite database as its receipt. It does not rerun or extend the earlier matrix calculations.

## What the restarted process can know

A worker can commit **both** a synthetic local effect and its witness in one SQLite transaction, then fail before finalizing the request. A fresh process sees the exact effect, checks the witness against the original request and scope, and finalizes or replays the historic result. Two independently launched cold processes see one finalization and one replay. They do not run the effect function or receive the producer's PID, exit code or process handle. The original supervisor's abrupt exit is verified by the outer test harness only.

If a claim is present without that committed witness, the fresh process reports unresolved. It never declares the old owner dead and never starts work. This also holds when the test harness can see an actual synthetic file effect outside the DB. A missing witness or an internally re-sealed witness bound to another request refuses. An old complete witness survives later policy/revision drift as historical evidence; it grants no execution permission.

## Reproduce

Verify SHA256SUMS. Run `python -I -B cold-evidence.py` three times and compare the UTF-8 stdout row without the trailing line ending to cold-1.json through cold-3.json. Run `node verify-cold.mjs` to check without launching producers. WaveLab Windows, Python 3.14, SQLite 3.50.4 (DELETE rollback journal, synchronous FULL), Node 24. Existing standard libraries only. Dispose of test state in fresh temporary directories. It does not apply recovery to the previous archive or any live database.

## Boundaries

This demonstrates process-crash reconciliation under a trusted single SQLite file and trusted code. It is not proof of power-loss durability, external-effect recovery, sole ownership, authentication, or protection against an attacker with database write access. Hashes bind records but are not signatures. No network, accelerator, model, authority, production execution or repository merge.

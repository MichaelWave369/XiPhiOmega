# XiPhiOmega — Competing Supervisors

Local research follow-on to **Durable Request Recovery** in PR #92. The preceding archive is carried intact and pinned by its SHA-256. Its pre-claim case binds the revision and epoch passed into the new fixture. This slice isolates coordination: it reads 16 bytes from a synthetic 2×2 FP32 file and independently checks [8,18]. It does not run PhiStream again, use a model or invoke any accelerator.

## Contract and tested behavior

- Two separate processes can open the same SQLite request. Both signal readiness before either can advance. In four runs per receipt both are released to claim without waiting for an acknowledgment. A transactional claim chooses one winner. The winner is held while the loser observes CLAIMED and exits; the loser cannot perform the read. This does not imply simultaneous CPU execution.
- Retirement checks an exact child process handle held by the test parent, in addition to the stored opaque claim token and PID. While the owner is live, after the wrong process exits, or without an owned handle, retirement refuses. No PID-only, TTL or clock-based takeover.
- Two more cases force an owned child to exit before the read or after the read but before SQLite commits the result. In both cases recovery records UNCERTAIN after the matching exit witness. Never reopen an uncertain claim. A fresh process sees terminal status, never another effect.
- Revision and policy drift while the winner is paused are each refused after claim but before a matrix read. Altered request digests refuse even on historical replay.
- The evidence normalizes process identities and random tokens. The runtime actually checks separate PIDs and bound tokens. Node separately reconstructs the exact logical cases and scalar result, checks retained output bytes, and rejects six inconsistent evidence variants. It cannot authenticate real process observations from a JSON file.

## Reproduction

Verify SHA256SUMS and confirm the predecessor archive hash. Run `python -I -B supervisors.py` three times and compare the one-line UTF-8 outputs without a line ending. Then run `node verify-supervisors.mjs`. Reference environment: WaveLab Windows, SQLite 3.50.4 (rollback journal DELETE, synchronous FULL), Python 3.14, Node 24. No external packages needed. All worker files are in a fresh temporary directory. Termination on harness error only targets its own fixture children.

## Limits

Same host, same trusted harness, one request per fixture. If the harness itself disappears, a new supervisor cannot reconstruct a trusted process handle from the database. It must not run the request again just because the owner appears absent. No distributed recovery, durable owner-death attestation, power-loss guarantee, physical I/O measurement, service integration or production authority. This is not tamper-resistant against anyone who can write the database or fixture files. The prior pinned study and this candidate remain separate.

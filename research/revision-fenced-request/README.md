# XiPhiOmega — Revision-fenced Formation request

The bounded local coordinator marks a route ticket for one attempt. It acquires the same lock used for Formation edits, checks the issued ticket digest, current policy epoch, Formation revision and snapshot hash, then holds that lock through the real CPU matrix read and result. Route calculation itself stays outside the lock. The lock is process-local and evidence-only: it is not a production authorization service.

This package preserves the exact preceding Formation archive from [draft PR #90](https://github.com/MichaelWave369/XiPhiOmega/pull/90). The experiment uses its pinned Formation engine, Altermath interpreter, NBGPocketMesh E0 simulator, and PhiStream file reader. Matrix payloads are synthetic.

## Reproduce offline

With Python 3.14.0, existing PyTorch 2.10.0+cu128, and Node 24.12.0, verify SHA256SUMS and run:

```text
python -B revision-fence.py
node verify-fence.mjs
```

Run with normal user-site availability for the existing PyTorch. The experiment uses CPU only and stages exact source bytes into its own temporary directory. Compare the Python output to fence-1.json without the trailing line ending. Three fresh runs produced the same receipt SHA-256: `ac02023210026ed27498c72bb291e670ffea03b99996d6ab66697cec8610c87a`.

## Results

- **Edit wins:** a separate editor thread commits revision 2 after routing and before the reader resumes. The old ticket is refused before a single matrix read.
- **Read wins:** an admitted reader holds the mutation lock. The editor independently tries and fails to acquire it nonblocking. The event ledger shows the read completed against revision 2 before revision 3 committed.
- **No unwitting replay:** editing away and back to the original bits still invalidates the old ticket; revocation is not undone by re-enabling admission. A re-sealed route replacement is refused against the issued digest. Two threads contending for one ticket produce one read and one duplicate refusal.
- The two admitted effects are actual local reads and CPU calculations, with results [31, 61] and [8, 18]. A separate Node checker reconstructed their revision-bound request digests and refused four inconsistent receipts without launching the producer.

This is a finite concurrent test, not a general concurrency proof. It does not cover process restart, crash after consuming a ticket, external file races, or distributed execution. Counts are application-level matrix payload reads, not physical disk measurements. Mesh routes and policy epochs are local fixture inputs. No model, remote dispatch or production authority was involved.

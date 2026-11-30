# EMET Embodiment E6 — native journal fragmentation recovery

Synthetic / authority NONE / status HELD. Continues XPO-014/015 and Embodiment E3 without depending on its pending merge. Reference only; existing runtime and journal files are never changed by the recovery function.

## Contract

Explicit caller-retained manifest pin covers session, byte length, record count, expected authenticated head and SHA-256 of exact bytes. Fixed 128-byte fragments, maximum 16 KiB journal, 256 delivered fragments, 64 native records. Reorder and identical duplicate delivery permitted. Missing slots, conflicting duplicates, invalid index/encoding, byte digest mismatch or stale manifest pin refused without candidate. Complete bytes are written only to a new disposable scratch file, opened through PhiGenesis's actual authenticated disk journal with repairTail:false and expectedHead, then checked by the actual Cycle III v1 semantic replay. Native authentication, count, session binding and replay failures refuse. Scratch file is removed; matching results expose exact candidate bytes and local accounting for review, never admission or automatic retry.

Pinned native source: [PhiGenesis journal](https://github.com/MichaelWave369/PhiGenesis/blob/a58b4d25509d96c1c7a502cb82009def1f42a55a/runtime/journal-disk-v10-rc2.mjs) and [replay](https://github.com/MichaelWave369/PhiGenesis/blob/a58b4d25509d96c1c7a502cb82009def1f42a55a/runtime/cycle3/protocol.mjs). Source journal is generated through the real writer. A schema-conforming invented completed memory artifact precedes a second reservation; no actual worker ran. Three endpoints: reserved, interrupted after start, and explicitly abandoned. Expected accounting keeps the first operation measured and the second open or uncertain as appropriate.

31 designed cases: 9 recovery matches and 22 intentional refusals. Reordered/duplicate deliveries match exact original bytes, state and native accounting. Missing middle/suffix, conflicting slot, tamper and invalid index fail; additional cases exercise old manifest against current pin, wrong key/head/count/session, incomplete native tail and HMAC-valid invalid state transition. The Python oracle independently reconstructs positive bytes, checks the native HMAC chain, manifest pin and fixture accounting; negative outcomes are JS assertions, not independently re-executed by Python.

## Reproduce (Linux, Node 22+, Python 3.10+)

```sh
git clone https://github.com/MichaelWave369/PhiGenesis.git ../emet-genesis
git -C ../emet-genesis checkout --detach a58b4d25509d96c1c7a502cb82009def1f42a55a
EMET_GENESIS_ROOT="$(cd ../emet-genesis && pwd)" node tests/emet-recovery-conformance.mjs > recovery.json
python3 scripts/verify_emet_recovery.py < recovery.json
```

CI retains only synthetic fixture evidence. The public deterministic key is not a credential. Manifest custody is assumed, not independently provisioned. No proof of completeness beyond the retained pin; rollback of trust and evidence together remains out of scope. This is fragment reassembly, not reconciliation of divergent legitimate journals, data recovery from permanently lost bytes, memory consent enforcement, full session source validation or worker execution. No power-loss, concurrent filesystem or Windows native writer qualification. Recovered historic records cannot authorize present memory use or restore revoked consent. Next E7: governed forgetting and current consent using native memory lifecycle rules.

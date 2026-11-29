# Operation EMET: Embodiment E1 — cross-platform witness

Status: synthetic, authority NONE. Extends the immutable XPO-010–018 research baseline; no native adapters or production activation. Tracker [#19](https://github.com/MichaelWave369/XiPhiOmega/issues/19).

## Why this gate precedes adoption

[PhiMemory9 Living Memory v1](https://github.com/MichaelWave369/PhiMemory9/blob/d897308cb0af166bda9c897eac6ed03d8958577d/docs/LIVING_MEMORY_V1.md) uses native XPO-002 transport at XiPhiOmega 18c000897beedfb5a9759befcfd4e2330f61e227, before EMET. Its separate SQLite withdrawal/replay guard protects main-only rollback, not joint rollback. [PhiGenesis](https://github.com/MichaelWave369/PhiGenesis) documents authenticated sessions, attempted-work journaling and read-only native memory intake; its independent witness custody remains open. [PocketMesh E0](https://github.com/MichaelWave369/NBGPocketMesh/blob/main/docs/E0_PROTOCOL.md) has deterministic decision receipt replay but no authenticated manifests or proof of independence. These contracts have different meanings. Do not substitute a numerical conservation check for permission, a capsule hash for complete history, or a signed fixture for real trust.

## Reproduction contract

CI runs the unchanged XPO-018 lab on Linux and Windows with Node 20, Python 3.12 and available OpenSSL. Each runner runs existing lab integration tests, generates fresh evidence, checks artifact consistency and records runtime versions, platform, machine, Git HEAD and tracked-source cleanliness. A third job compares the two evidence directories. Seven phases require exact parsed JSON equality, including signatures and event identities. XPO-013 allows absolute 1e-10 differences only in named oscillator-derived fields, including position, velocity, energies and summary values; all other fields remain exact. Each artifact's original SHA-256 is preserved and reported separately. Byte differences from platform line endings or floating-point spelling do not silently become identical raw artifacts. Comparator negative controls cover structural, numeric, nonfinite, identity and signature changes.

This is hosted CI reproduction, not independent maintainer or personal Windows hardware reproduction. Environment metadata is self-reported, not signed attestation. No proof of equivalent semantics beyond the tested records. Compare requires the same recorded Git revision, clean tracked source and distinct Linux/Windows platforms; it is not protection against a malicious runner or forged bundles. Existing artifact indexes are consistency checks only. No dependencies added.

## Local witness

With Git, Node 20+, Python 3.10+ and OpenSSL 3 on PATH:
```sh
python scripts/emet_lab.py generate witness/emet-output
python scripts/emet_portability.py environment witness/environment.json
python scripts/emet_lab.py check witness/emet-output
```
Use a fresh destination. To compare an independently generated Linux and Windows witness at the same commit:
```sh
python scripts/emet_portability.py compare linux-witness windows-witness comparison.json
```
No overwrite of the comparison receipt. Existing XPO algorithms remain intact. Next gate: audit the actual PhiMemory9 native fixture and choose the smallest bounded completeness/receipt bridge; preserve consent, retention and HELD status. No real memory data or production keys.

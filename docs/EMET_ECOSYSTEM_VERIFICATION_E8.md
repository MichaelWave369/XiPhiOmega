# EMET Embodiment E8 — pinned ecosystem verification

Synthetic / HELD / authority NONE / release BLOCKED. Continues [adoption tracker #19](https://github.com/MichaelWave369/XiPhiOmega/issues/19). This is an integration of conformance execution, not a live integrated system or a single shared state machine.

## Fresh execution

A fixed Linux runner regenerates and checks the XPO-018 reference laboratory (213 heterogeneous records, **not** a new Linux/Windows comparison), executes the merged E2 memory and E3 coverage fixtures, regenerates E4/E5/E6 evidence and runs their existing Python oracles, then executes merged E7 and checks its exact minimized report. All commands must exit successfully; no candidate-supplied executable paths or verdicts. Source dependencies are pinned at their reviewed revisions; separate historical checkouts avoid silently upgrading the E3 and E6 contracts. No existing tests or upstream files changed.

| Dependency folder | Repository | Exact revision |
|---|---|---|
| memory | PhiMemory9 | `d6e5ab1bead458d9af37636d2e81782bf4314276` |
| genesis-e3 | PhiGenesis | `e5996fd680ad39f051f31659a20f8d546f1c0991` |
| genesis-e6 | PhiGenesis | `a58b4d25509d96c1c7a502cb82009def1f42a55a` |
| mesh-e3 | NBGPocketMesh | `0687f10970989194d4af554d9b189c7ce8a1ad15` |
| mesh-e4 | NBGPocketMesh | `7912d5bab40effb621906833f0ab83bad511018f` |
| altermath | Altermath | `919f3ec1fedb0f447d8bbec56cf9bccb7a4eecc8` |

Use the workflow checkout steps to provision these clean checkouts under dependencies/. Linux, Node 22+, Python 3.12 and OpenSSL 3. No production keys or personal databases. Execute:
```sh
python scripts/test_emet_ecosystem.py -v
python scripts/emet_ecosystem.py generate dependencies ecosystem.json
python scripts/emet_ecosystem.py check ecosystem.json "$(git rev-parse HEAD)"
```

## Advisory handoff

The fixed JSON envelope `xpo.emet.ecosystem.e8.v1` records the current XiPhiOmega revision, all six dependency pins, seven stage results, coverage scopes, typed aggregate observations and eight explicitly false qualification flags. No native raw records, packet IDs, memory contents, hashes of forgotten data, keys, database bytes, host paths or subprocess logs are exported. E7 is compared with its complete expected minimized schema, not merely its count. Outputs from the reference lab and native experiments remain transient to this runner; original stage workflows retain their own separate evidence artifacts. The advisory has no signature and can be recreated without running tests; validation establishes exact expected shape/revision only, not origin or execution. Trust CI evidence separately. No aggregate performance score.

Controls reject missing/duplicate stages, forged authority/status/release, loss concealment, altered pin, wrong revision, extra payload, integer substituted for Boolean and false erasure promotion. E7 projection controls reject missing cases, modified denial, extra identifier and false external-erasure claim. The check command requires canonical bytes and caller-supplied expected revision.

## Boundaries

Linux-only integrated rerun; E1 portability and E7 Windows evidence remain separate verified historical workflows. Git cleanliness checks are cooperative, not attestation or sandboxing; the trusted checkout/host and runtime are assumed. Commands are fixed, but this is not a hardened untrusted code runner. No independent administrator or maintainer reproduction, live runtime integration, physical erasure, external copy deletion, or operational permission. No direct cross-stage dataflow, automatic admission or execution. E9 should implement a strict PhiOS read-only consumer of this advisory format, preserve all blocked/unknown flags, and distinguish schema validation from verified execution.

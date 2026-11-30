# EMET Embodiment E4 — Independent lineage

Synthetic / authority NONE / status HELD. Additive to the completed XPO-010–018 laboratory; no routing, council consumer, memory, execution or production changes. Tracker [#19](https://github.com/MichaelWave369/XiPhiOmega/issues/19).

## Actual upstream distinction

Pinned PocketMesh [E0 router](https://github.com/MichaelWave369/NBGPocketMesh/blob/7912d5bab40effb621906833f0ab83bad511018f/src/router.mjs) chooses distinct declared lineage identifiers, not independently sourced observations. The [native Council golden fixture](https://github.com/MichaelWave369/NBGPocketMesh/blob/7912d5bab40effb621906833f0ab83bad511018f/tests/fixtures/council-e1-source-golden.json) contains three different role receipts sharing one E0 parent, declares source provenance unverified and independentEvidence false. E4 invokes the real router and verifies its actual route receipt; it also reads the actual Council golden fixture. Council roles are treated as abstentions, not factual corroboration. PocketMesh R14 work is not modified.

## Frozen model

Bounded DAG (72 nodes, 9 parents per node). Source nodes carry a declared acquisition identity, derived nodes name parents, unknown nodes explicitly mark absent provenance. Canonical graph pin is supplied separately to the reviewer; it detects graph substitution relative to that pin but does not prove completeness/authenticity of the graph. Each report names one participant, one expected claim, a source node and support/oppose/abstain position; max nine reports. Traverse every node (including unused nodes) to refuse missing parents and cycles. Aliases of the same declared acquisition collapse. Compute pairwise known acquisition overlap. For supporting reports with fully declared ancestry, enumerate all subsets and find the maximum count of pairwise-disjoint acquisition sets (at most 512 subsets). This is not connected-component counting: A and C can be disjoint even when B overlaps both. Unknown ancestry is excluded from the count, opposition and abstention are not support. The number is a property of the supplied graph, not a probability, truth score, or proof of causal independence. Separate acquisition labels can still conceal dependence. Reports are not authenticated by the graph pin. No result establishes independentEvidence or execution authority.

## Controls

Nine evidence cases: actual route with shared ancestry, three agreeing reports from one source, aliased acquisition, three declared disjoint roots, partial overlap, mixed unknown ancestry, all unknown, opposing and abstaining reports, actual Council common parent. Six refusal controls: cycle, missing parent, wrong claim, duplicate participant, graph rewrite against pin and duplicate node. JS checks graph/report ordering invariance; Python independently computes roots via iterative reachability and optimal disjoint support via combinations for positive evidence; refusal outcomes are recorded from JS only. No test claims independent factual confirmation.

## Reproduce

Node 20+, Python 3.10+, no packages. Clone PocketMesh and check out the reviewed commit:
```sh
git clone https://github.com/MichaelWave369/NBGPocketMesh.git ../emet-mesh
git -C ../emet-mesh checkout --detach 7912d5bab40effb621906833f0ab83bad511018f
EMET_MESH_ROOT="$(cd ../emet-mesh && pwd)" node tests/emet-lineage-conformance.mjs > lineage.json
python3 scripts/verify_emet_lineage.py < lineage.json
```
CI archives synthetic graph, reports, route receipt and results. No actual inference or data acquisition, no trust custody, external validation, native mutation or consent bypass. Next: semantic continuity, binding permitted transformations to claim identity and explicit loss/uncertainty.

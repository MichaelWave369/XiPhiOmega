# ΦInfinitum — Recursive Holographic Formation Machine

**INFINITUM-001 E0 / R0.1 — experimental candidate.** Separate research track inside
XiPhiOmega; no replacement of XPO or LEMMA contracts. Control: Michael's request
to integrate the recovered prototype. Base: main at
`3d849327fdc9acee7700a0970d089ac0bf494a59`. Release authority: none.

![Nine-engine logical architecture](infinitum/architecture.svg)

## Research question and provenance

Can a formation be decomposed into its nonlinearly coupled core and exactly
regenerable surrounding directions, with explicit evidence and bounded work?
Michael Wave's recursive pocket/blob/gear, Altermath and Keyhole concepts supply
the architectural motivation. A common-radical reduction was communicated by
Jeffrey A. Dewey through Michael; this implementation and the following formal
derivation are independent reconstructions. Attribution is not endorsement,
coauthorship, approval, licensing of private material, or a claim of mathematical
novelty. Private correspondence, artwork and reported external test logs are
not republished. No affiliation with other XiPhiOmega contributors is inferred.

Scope: explicitly represented quadratic Boolean equations; exact arithmetic,
counting and one verified constructive witness. This is a finite algorithmic
experiment, not a physical hologram or universal accelerator.

## Mathematical contract

Represent q_i(x) over F₂ as a constant, linear terms and distinct unordered
quadratic monomials x_a x_b with a < b. Squares are reduced to linear terms.
For each polynomial define the polar form

    B_i(x,z) = q_i(x+z)+q_i(x)+q_i(z)+q_i(0).

It is bilinear; each quadratic monomial contributes two symmetric off-diagonal
entries. Let R be the common kernel of all B_i, computed by stacked elimination,
and choose a deterministic complement U. Write x=u+z, uniquely, u∈U and z∈R.
On R, ℓ_i(z)=q_i(z)+q_i(0) is linear by the polar identity, so

    q(u+z) = q(u) + Lz.

Define d=dim R, r=rank L, k=n-d, and s=m-r. Let C have rows spanning the
left kernel of L. The residual condition Cq(u)=0 is equivalent to membership
of q(u) in im L by finite-dimensional linear algebra. For any such u,
solve Lz=q(u) (minus equals plus over F₂). Its fibers are cosets of ker L
with 2^(d-r) elements. Thus

    #solutions(original) = 2^(d-r) × #solutions(residual).

The implementation enumerates exactly 2^k complementary coordinates, tests
Cq(u), and reconstructs one witness by solving Lz=q(u). It rechecks the
witness against every original polynomial. It counts all compatible u;
the witness is not an exhaustive solution listing. Basis construction,
elimination and preprocessing are polynomial in explicitly represented input
size; exponential core enumeration remains. A common radical need not be
large. No claim of an irreducible or optimal nonlinear core is made.

### Worked case

    x₀x₁ + x₂ = 0
    x₀x₁ + x₀ + x₁ + 1 = 0

R = span(e₂,e₃); U = span(e₀,e₁). L has rows (1,0) and (0,0),
so d=2, r=1, k=2, s=1. Three of four core assignments satisfy the second
equation; x₂ is determined and x₃ free. Six total solutions, e.g. x₀=1,
x₁=x₂=x₃=0. Appending 56 unused coordinates gives n=60, d=58, r=1, k=2,
s=1 and exactly 3·2^57 = 432345564227567616 solutions while still checking
four core assignments. This is a deliberately favorable analytic control,
not a timing benchmark or a generic complexity reduction.

### Complexity boundary

A nonempty Boolean relation is affine iff closed under ternary XOR: translating
by an anchor yields a linear subspace. The empty relation is an inconsistent
affine constraint. A nonaffine relation admits a three-present, one-absent
affine plane, and intersecting via unrestricted affine equalities with that
plane produces a two-bit relation missing precisely one pair. Translations
of either bit permit any two-literal clause, including NAND and implication.
To encode a 3-SAT clause introduce three selector bits, impose their XOR=1,
pairwise NAND, and each selector ⇒ its corresponding literal. Exactly one
selector is active, iff some literal can be true. For a fixed finite relation
language, each gadget has constant size; arbitrary affine constraints plus
a single nonaffine relation are NP-hard and in NP for explicit instances.
All-affine instances reduce to linear algebra. This specialization agrees
with Schaefer's broader dichotomy; nonaffinity alone without unrestricted
affine surroundings is not sufficient. This construction does not resolve
P versus NP. The gadget is derived here, not yet an implemented test.

Reference: T. J. Schaefer, *The Complexity of Satisfiability Problems*, STOC
1978, DOI 10.1145/800133.804350.

### Other research contracts (candidate, not implemented)

- **Common observation core:** for finite-dimensional linear direction spaces
  R_i within a common ambient vector space, U*=Σ_i(R_i∩Σ_{j≠i}R_j).
  Any quotient rendering the spaces independent contains U*: each shared
  vector maps into both one quotient space and the sum of others. Conversely,
  write a vector in U* as a sum of constituent shared vectors; if Σr_i∈U*,
  subtract each constituent to obtain a zero-sum relation, placing each r_i
  in U*. The images therefore form a direct sum. Affine offsets are separate;
  U* is minimal for a fixed partition, not an optimal partition nor the
  quadratic radical R above. Three distinct lines span(a), span(b),
  span(a+b) are pairwise disjoint except for zero but collectively dependent.
- **Possibility:** query D∧F and D∧¬F independently. Outcomes (P₀,P₁) are
  empty (0,0), false only (1,0), true only (0,1), both (1,1).
  Unknown/refusal/timeouts are solver statuses distinct from truth outcomes.
- **Invariants:** for specified group action and invariant I, test I(Tx)=I(x).
  A projection P is idempotent iff P²=P; retain kernel/residual information
  for exact reconstruction, where possible. Invariant signatures do not
  establish identity. Factoring a transform as accumulation, signed weights,
  and reconstruction requires explicit coefficients and provenance; no claim
  about Jeffrey's particular private tensor operator.
- **Holonomy:** for an oriented loop of gear transformations, compare the
  ordered product T_γ to a specified identity or expected action. Reversible
  edge operations need not commute. Base address, state and authorization
  remain independent. A nonzero defect may be intentional.
- **Resonance:** a Chladni-style modal field on a square can be generated
  by cos(nx)cos(my)−cos(mx)cos(ny), independently of recursive address
  assignment. Store mode parameters; validate sampling and residual error.
  Resonance does not create memory, energy, security or unlimited resources.
- **Nonlocal context:** incompressible Navier–Stokes on R³ has
  −Δp=∂ᵢ∂ⱼ(uᵢuⱼ) with decaying pressure convention. A remote smooth radial
  swirl u=g(|w|)(w₂,−w₁,0) centered at Re₃ has zero local spatial velocity
  jet at the origin and exterior p=−M∂₃₃G, G=1/(4π|x−c|), M=∫u₁².
  Differentiation on-axis gives −∇²p(0)=(12M/(4πR⁵))diag(−1,−1,2).
  Rotate the entire swirl and its center to direction n; disjoint supports
  make the quadratic sources additive. Decompose any symmetric trace-free
  tensor T=Σt_j n_j n_jᵀ, choose b≥−min t_j and κ_j=(t_j+b)/3; then
  T=Σκ_j(3n_jn_jᵀ−I). This illustrates instantaneous nonlocal strain evolution,
  not sustained regeneration, finite-time blowup, a proof of global regularity,
  or a physical law of computational pockets. Independent reproduction of the
  pressure derivation and supplied symbolic tests is deferred. In software,
  retain explicit boundary/context inputs; do not treat local state as closed
  without a verified interface.

## Architecture and integration boundaries

| Engine | Proposed responsibility | E0 status / dependency |
|---|---|---|
| Φ01 Pocket | Lazy addressable formation, separate from identity | Planned; XPO-003 address contracts remain untouched |
| Φ02 Blob | Finite work admission and resource limits | E0 caps input and enumeration; no native runtime |
| Φ03 Gear | Typed inter-formation relationships and composition | Planned; relate to XPO-001/005, not an adapter |
| Φ04 Altermath | Explicit transformation and basis changes | E0 exact GF₂ complement/reduction; not native Altermath |
| Φ05 Resonance | Mode fields, boundary/context contributions | Planned; compare XPO-014 and classical controls |
| Φ06 Confluence | Radical and collective shared-core discovery | E0 common radical only; observation core distinct |
| Φ07 Invariants | Declare and verify preserved properties | E0 exact count and witness validity; other invariants planned |
| Φ08 Possibility | Four-state admissibility with solver status | Planned; refusal is already separate from zero count |
| Φ09 Veritas | Witnesses, independent checks, provenance | E0 original-equation check and separate Python oracle |
| JoyVein369 | Independent permission boundary | No live integration, authority or external execution |

The nine labels are a proposed organization, not a mathematical constraint.
Do not map ternary pocket addresses into Boolean vector coordinates implicitly.
XPO-003 already separates address/identity; XPO-005 handles historical replay;
XPO-006 handles synthetic authority; XPO-014 studies coupled oscillators;
XPO-038–042 exercise GF₂ graph codes and nested recovery; LEMMA-003
interprets bounded deterministic recipes. Reuse reviewed contracts after
mapping meanings, not by asserting native interoperation.

## Interface and controls

Run the reference executable without flags for the worked case.
`--batch` accepts ASCII lines: `n m` then, for each of m polynomials,
`constant linear_mask edge_count (i j)*`. Bits are numbered from zero;
edge pairs must be strictly lexicographically ordered, unique and i<j<n.
All fields are unsigned decimal integers. No arbitrary executable input.

Success emits seven whitespace-separated integers/markers per case:
`d r k s residual_count total_count witness`; witness is an original
variable bitmask, or `-` when no solutions exist. One rejected case
refuses the entire batch, exit 2, no partial stdout; it is not UNSAT.
Input limit 1 MiB, 4096 cases, n,m≤60, k≤20, aggregate 2^22 enumerated
core assignments. These are logical limits, not a real-time or memory
guarantee. Counts fit u64 because n≤60. No shared mutable state or network.

Data flow: explicit polynomial formation → stacked polar rows → R and U →
L and C → compatibility enumeration → linear witness reconstruction →
original-equation verification → result. The caller owns input, permissions
and interpretation; no execution of supplied data, no authorization grants.

## Acceptance register and next milestones

| ID | E0 acceptance criterion | Verification |
|---|---|---|
| INF-01 | Deterministic GF₂ elimination and common radical | Rust tests, independent Python enumeration |
| INF-02 | Count and rank agreement including empty/inconsistent systems | 128 exhaustive 3-bit polynomials; seeded families |
| INF-03 | Reconstructed witness in original solution set | Both Rust and independent Python |
| INF-04 | Valid large affine shell control | n=60 analytic count, four core states |
| INF-05 | Malformed input and excessive core refuse atomically | Negative CLI controls |
| INF-06 | Existing repository files preserved except README navigation | Git diff; regression and CI receipts |
| INF-07 | Attribution, exact assumptions, no unverified native integrations | Manual review |
| INF-08 | Independent review and retained counterexamples | Pending external reproduction |
| INF-09 | Full nine-engine machine | Deferred; requires separate milestones |

Reproduce from repo root on a recent stable Rust and Python 3.10+:

    rustc --edition=2021 --test src/infinitum.rs -o /tmp/infinitum-tests
    /tmp/infinitum-tests --test-threads=1
    python3 tests/test_infinitum_oracle.py

Python oracle uses direct polynomial evaluation, exhaustive solution membership
and exhaustive polar identities to determine d and r, not Rust elimination.
It checks six metrics and membership on 385 small systems, plus a 60-variable
analytic control and four atomic refusals. Rust's own tests cover 1,000
seeded systems and 128 exhaustive individual 3-variable polynomials as well
as specific controls. Datasets overlap and counts must not be pooled as a
single independent sample. External human replication remains pending.

Roadmap:
1. E0 exact common-radical core (this candidate).
2. E1 exact quadratic character-sum counting: 2^s Fourier terms with a
   polynomial-time quadratic Gauss-sum evaluator; compare 2^k enumeration.
   Retain exact integer divisibility and witness self-reduction as separate
   requirements. Jeffrey's referenced R6 implementation not inspected.
3. E2 recursively partition constraint systems; explicit shared variables,
   separators, context and conditional counts. Never multiply counts across
   dependent pockets. Benchmark against direct elimination/SAT and treewidth
   or separator-based methods; no speedup presupposed.
4. E3 verify common observation cores, affine obstructions and four-state
   possibilities; preserve proof/unknown status and reconstruction residual.
5. E4 explicit gear algebra and loop defects; test invariant projections,
   transformations, regeneration and boundary/context provenance.
6. E5 classical resonant fields, nonlocal numerical controls and independent
   adjudication. Physical PDE research remains separate from Boolean solving.
7. E6 evidence capsules, deterministic replay and independent verifier;
   native adapters only after reviewed interfaces and permissions.
8. E7 matched-budget benchmarks: input size, d/r/k/s, wall time, peak memory,
   preprocessing, enumeration, witness verification and negative controls.
9. E8 integrated bounded offline lab after prerequisite experiments pass.

Failure modes: ambiguous inputs, dense unsplittable cores, incompatible
constraints, incorrect rank, reconstruction bugs, unauthorized expansion.
Refuse malformed/excessive input, fail closed on verification disagreement,
retain negative evidence; do not substitute a heuristic for exact proof.
Time/memory thresholds and external integration APIs are not yet established.
No hardware, optical or quantum claims. No production release authorization.

## Verification and handoff

Local implementation receipt: [E0 checks](infinitum/e0-local-checks.txt).
Candidate is for independent mathematical and engineering review.
Changes confined to new experiment files and README navigation.
No previous contract is superseded; no approval or deployment inferred.

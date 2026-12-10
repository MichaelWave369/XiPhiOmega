# First Reflection R0.1 — exact radix windows

Local candidate for XiPhiOmega. Authority: review and bounded local implementation only. No
push, draft PR, integrations, release, or later rung. The supplied plan is research
input; neither attribution nor the use of these names establishes collaborator endorsement.

## Result of mathematical review

Let the base B be at least 2, m be a positive integer, and x be a nonnegative
real represented by the canonical floor-defined radix expansion. Use terminating
zeros, not alternate tails consisting entirely of the maximal digit. Positions
are signed: 0 is units, +1 is the first fractional digit. Leading absent places
are zeros. A finite prefix of an otherwise unknown number is not zero padded.

For L consecutive requested output digits ending at position q, put
X = floor(x B^q) and t = x B^q - X. Scaling by B^q shifts the block so that its
last digit is the units digit. The target is the relevant integer modulo B^L.

**Multiply.** The target is (mX + floor(mt)) mod B^L. The right-hand r source
digits identify the half-open cell [j/B^r, (j+1)/B^r) containing t. When
m divides B^r, every threshold k/m is a grid boundary, so the carry is
constant on each cell. Let W be the L+r digits starting at the requested
position. The output is floor(mW/B^r) mod B^L. The omitted leading prefix
contributes an exact multiple of B^L, so it cannot change the answer.

**Necessity.** If m does not divide B^r, 1/m is strictly inside a grid cell
(for m=1 there is no such case). Choose t immediately below and above that
threshold within the cell. The same source block and right halo produce
carries differing by one, so they have different output digits. This
works for every fixed r in decimal for m=3, not just for sampled r.
For m=4, r=1 fails and r=2 works. The exact carry threshold at .2500
belongs to the upper cell.

**Divide.** For a source y, write y B^q = Y + u with 0 <= u < 1. Then
floor((Y+u)/m) = floor(Y/m); the right tail never changes it. If W is the
L-digit source block plus its preceding r digits, Y = A B^(L+r) + W.
When m divides B^r, the discarded prefix contributes an integer
multiple of B^L after division, so the output is floor(W/m) mod B^L.
For necessity, consider two arbitrary scaled integers Y and Y+M,
where M = B^(L+r). They have the same retained left neighborhood.
If m does not divide M, their quotient differences take both
floor(M/m) and ceil(M/m), as Y varies over residues modulo m.
Two consecutive integers cannot both vanish modulo B^L. If m divides M
but not B^r, the fixed quotient difference M/m is not divisible by B^L.
Thus neither case allows a uniform left halo over arbitrary inputs.
At a particular leading boundary fewer digits may suffice because
the omitted prefix is already known; the theorem is about worst case.

Consequences: for ×4 in decimal use the target digit and two to its
right; the integer window formula is floor(W/25) mod 10. For ÷4 use
the target digit and two to its left; use floor(W/4) mod 10.
Base 12 gives halos [0,1,1,1] for m=[1,2,3,4]. In general the minimum
radius is the least r with m | B^r; it exists exactly when every prime
factor of m divides B. An integer multiplier with factors outside the
base is not thereby impossible to compute; only this *uniform* locality
guarantee fails. Rational multipliers, signed expansions, adaptive
radix choice, and Lean formalization are deferred.

## Formation and compression claims reviewed but not implemented

- LCA ownership and the fixed-hierarchy O(rh) affected-node bound follow
  from the union of endpoint-to-root paths (O(r(h+1)) if height may be
  zero). Replacement takes the union for both scopes. This is not a bound
  on bit complexity, indexing work, rebalancing, or solver wall time.
- Exact subtree summaries compose only with explicit factor ownership and
  correct shared variable assignments; the structural boundary is not a
  proof of minimal sufficient state.
- XOR square reconstruction has N row plus N column bits minus one gauge
  freedom, exactly 2N-1 for this family. A single interior flip with fixed
  boundary leaves that family when N > 1. No arbitrary-interior compression
  or unbounded computation follows.

## Reproduce from this directory

    python mirror_cli.py 3.14159265 4 1 6 --prefix
    python mirror_cli.py 0.2500 4 0 1
    python mirror_cli.py 0.33 3 1 1
    python verify_oracle.py
    python benchmark.py

The example outputs 566370, 1, and a refusal respectively. Python 3.10+
standard library only. The seed is frozen; the rational long-division oracle
does not use the local-window formula. Both were written in this work; a
separate reviewer can rerun them, but independent reviewer acceptance has
not occurred. Case digests are deterministic; elapsed times are not.

Benchmark phase cost (tape validation or exact integer product) is separate
from query cost. It compares against a precomputed transformed digit string
and cached-width exact integer extraction, not a deliberately redundant source
generator. Python tape input is resident; no claim of physical I/O reduction,
asymptotic unit-cost big-int arithmetic, GMP/MPFR performance, patent novelty,
or reproduction of the historical Chudnovsky run. The independently written
tests exercise new frozen cases, not the unavailable historical random inputs.

## Candidate contract

- FR-01: minimal finite halo and rejection: phimirror.halo; negative certificates.
- FR-02: exact signed-position (nonnegative value) forward/inverse blocks:
  phimirror.block; rational long division and exhaustive decimal windows.
- FR-03: leading, terminating and unknown-prefix boundaries: Tape; guard checks
  and exact source corpus.
- FR-04: fair measurable comparison: benchmark.py and separate timing receipt.
- FR-05: preserve upstream history: additive files only under
  research/first-reflection; no edits or pushes. Drop the isolated checkout to
  roll back. No broader XPO or hardware qualification is claimed.

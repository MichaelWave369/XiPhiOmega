"""Separate exhaustive Boolean oracle for INFINITUM-001 E0.
No use of Rust elimination or reconstruction internals.
"""
from itertools import combinations
from pathlib import Path
import random
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def encode(n, qs):
    words = [n, len(qs)]
    for c, l, edges in qs:
        words += [c, l, len(edges)]
        for i, j in edges:
            words += [i, j]
    return " ".join(map(str, words))


def evaluate(q, x):
    c, l, edges = q
    terms = [c] + [1 for i in range(l.bit_length()) if (l & x) >> i & 1]
    terms += [((x >> i) & 1) * ((x >> j) & 1) for i, j in edges]
    return sum(terms) % 2


def reference(n, qs):
    domain = range(2**n)
    values = [tuple(evaluate(q, x) for q in qs) for x in domain]
    solutions = {x for x in domain if not any(values[x])}
    radical = [z for z in domain if all(
        all(a ^ b ^ c ^ d == 0 for a, b, c, d in
            zip(values[x ^ z], values[x], values[z], values[0]))
        for x in domain)]
    images = {tuple(a ^ b for a, b in zip(values[z], values[0]))
              for z in radical}
    d = len(radical).bit_length() - 1
    r = len(images).bit_length() - 1
    assert len(radical) == 2**d and len(images) == 2**r
    return d, r, n-d, len(qs)-r, len(solutions)//2**(d-r), len(solutions), solutions


def corpus():
    edges = list(combinations(range(3), 2))
    for bits in range(128):
        yield 3, [(bits & 1, (bits >> 1) & 7,
                   [p for i, p in enumerate(edges) if bits >> (4+i) & 1])]
    rng = random.Random(369)
    for index in range(256):
        n = index % 7
        pairs = list(combinations(range(n), 2))
        yield n, [(rng.randrange(2), rng.randrange(2**n),
                   [pair for pair in pairs if rng.randrange(2)])
                  for _ in range(index % 6)]
    yield 4, [(0, 4, [(0, 1)]), (1, 3, [(0, 1)])]


def run(binary):
    cases = list(corpus())
    payload = "\n".join(encode(n, q) for n, q in cases) + "\n"
    result = subprocess.run([binary, "--batch"], input=payload, text=True,
                            capture_output=True, check=True, timeout=60)
    lines = result.stdout.splitlines()
    assert len(lines) == len(cases)
    for i, ((n, qs), line) in enumerate(zip(cases, lines)):
        *counts, witness = line.split()
        *expected, members = reference(n, qs)
        assert list(map(int, counts)) == expected, (i, counts, expected)
        assert (witness == "-" and not members) or (
            witness != "-" and int(witness) in members), (i, witness)
    example = cases[-1][1]
    large = subprocess.run([binary, "--batch"], input=encode(60, example)+"\n",
                           text=True, capture_output=True, check=True, timeout=10)
    fields = large.stdout.split()
    assert list(map(int, fields[:6])) == [58, 1, 2, 1, 3, 3 * 2**57]
    assert all(evaluate(q, int(fields[6])) == 0 for q in example)
    # Invalid cases and a 22-variable full-rank polar form must refuse, not say UNSAT.
    refusals = ["61 0", "2 1 0 0 2 0 1 0 1", "0 0 1",
                encode(22, [(0, 0, [(i, i+1) for i in range(0, 22, 2)])])]
    for bad in refusals:
        result = subprocess.run([binary, "--batch"], input="0 0\n"+bad+"\n",
                                text=True, capture_output=True, timeout=10)
        assert result.returncode == 2 and not result.stdout and "REFUSED" in result.stderr
    print(f"Independent exhaustive oracle: {len(cases)} cases; six exact metrics and witness membership")
    print("Large-shell analytic check: 60 variables, 2 core dimensions, 3 * 2^57 solutions")
    print(f"Atomic batch refusal controls: {len(refusals)}")


if __name__ == "__main__":
    if len(sys.argv) == 2:
        run(sys.argv[1])
    elif len(sys.argv) == 1:
        with tempfile.TemporaryDirectory() as tmp:
            binary = str(Path(tmp) / ("infinitum.exe" if sys.platform == "win32" else "infinitum"))
            subprocess.run(["rustc", "--edition=2021", "-O", str(ROOT / "src/infinitum.rs"), "-o", binary], check=True)
            run(binary)
    else:
        raise SystemExit("usage: test_infinitum_oracle.py [binary]")

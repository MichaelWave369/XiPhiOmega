"""Independent Python reference for XPO-011. Verify Node JSON on stdin."""
import json
import sys
from itertools import combinations

N = 22
BUDGET = 693
SEEDS = (369, 636, 963)
KINDS = ("impulse", "block", "binary")
GRAPHS = {"ring": {1}, "local4": {1, 2}, "stride4": {1, 5},
          "complete": set(range(1, 12))}
EXPECTED_EDGES = {"ring": 22, "local4": 44, "stride4": 44, "complete": 231}


def draws(seed):
    while True:
        seed = (1664525 * seed + 1013904223) % (2 ** 32)
        yield seed


def permute(items, stream):
    result = list(items)
    for k in range(len(result), 1, -1):
        j = next(stream) % k
        result[k - 1], result[j] = result[j], result[k - 1]
    return result


def initial(kind, seed):
    if kind == "impulse":
        return [22000 * (i == seed % N) for i in range(N)]
    if kind == "block":
        occupied = {(seed + j) % N for j in range(11)}
    else:
        occupied = set(permute(range(N), draws(seed))[:11])
    return [2000 * (i in occupied) for i in range(N)]


def run(graph, kind, seed):
    allowed = GRAPHS[graph]
    edges = [(a, b) for a, b in combinations(range(N), 2)
             if min(b - a, N - (b - a)) in allowed]
    assert len(edges) == EXPECTED_EDGES[graph]
    start = initial(kind, seed)
    x = start.copy()
    # Equivalent score via sum of squares and fixed mean.
    score = lambda: sum(v * v for v in x) - N * 1000 ** 2
    checkpoints = [score()]
    stream = draws(seed + 10000)
    changed = 0
    count = 0
    while count < BUDGET:
        for a, b in permute(edges, stream):
            if count == BUDGET:
                break
            before = score()
            high, low = (a, b) if x[a] >= x[b] else (b, a)
            moved = (x[high] - x[low]) // 2
            x[high] -= moved
            x[low] += moved
            count += 1
            changed += bool(moved)
            assert sum(x) == 22000 and min(x) >= 0 and score() <= before
            if count % 231 == 0:
                checkpoints.append(score())
    return dict(graph=graph, kind=kind, seed=seed, edges=len(edges),
                budget=BUDGET, changed=changed, initial=start,
                final=x, checkpoints=checkpoints)


def main():
    data = json.load(sys.stdin)
    assert data["schema"] == "xpo.011.gates.e0"
    assert data["synthetic"] is True and data["authority"] == "NONE"
    expected = [run(g, k, s) for g in GRAPHS for k in KINDS for s in SEEDS]
    assert data["rows"] == expected, "reference mismatch"
    print(f"Python oracle: {len(expected)} cases, {len(expected)*BUDGET} updates verified")


if __name__ == "__main__":
    main()

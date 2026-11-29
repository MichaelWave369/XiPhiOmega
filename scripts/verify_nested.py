"""Independent arithmetic and policy replay for XPO-012 E0."""
import json
import sys

N = 27
GROUPS = [{"id": f"D{i}", "lo": 9*i, "hi": 9*i+9, "level": 1} for i in range(3)]
GROUPS += [{"id": f"P{i}", "lo": 3*i, "hi": 3*i+3, "level": 2} for i in range(9)]
POLICIES = ("closed", "local", "open")
SEEDS = (369, 636, 963)


def aggregate(x):
    return [sum(x[g["lo"]:g["hi"]]) for g in GROUPS]


def events(seed):
    result = [{"from": a, "to": b, "amount": k} for a,b,k in
              [(0,1,9),(0,3,9),(0,9,9),(0,27,1),(0,1,2701),(1,1,1)]]
    def draw(k):
        nonlocal seed
        seed = (1664525 * seed + 1013904223) % (2**32)
        return seed % k
    for _ in range(369):
        result.append({"from": draw(N), "to": draw(N), "amount": 1+draw(18)})
    return result


def apply(x, e, policy):
    a,b,k = (e[key] for key in ("from","to","amount"))
    if not (0 <= a < N and 0 <= b < N and a != b and 0 < k <= x[a]):
        return x.copy(), dict(accepted=False, reason="invalid", flux=[0]*12)
    blocked = (policy == "closed" and a//3 != b//3) or (policy == "local" and a//9 != b//9)
    if blocked:
        return x.copy(), dict(accepted=False, reason="boundary", flux=[0]*12)
    before = aggregate(x)
    y = [v + k*((i==b)-(i==a)) for i,v in enumerate(x)]
    after = aggregate(y)
    assert min(y) >= 0 and sum(y) == 2700
    return y, dict(accepted=True, reason="ok", flux=[j-i for i,j in zip(before,after)])


def main():
    data = json.load(sys.stdin)
    assert data["schema"] == "xpo.012.nested.e0" and data["synthetic"] is True and data["authority"] == "NONE"
    assert data["groups"] == GROUPS
    rows = data["rows"]
    assert [(r["seed"],r["policy"]) for r in rows] == [(s,p) for s in SEEDS for p in POLICIES]
    for r in rows:
        assert r["initial"] == [100]*N and r["events"] == events(r["seed"])
        x = r["initial"].copy()
        receipts = []
        for e in r["events"]:
            x, receipt = apply(x,e,r["policy"])
            receipts.append(receipt)
        assert r["receipts"] == receipts
        assert r["final"] == x and r["aggregates"] == aggregate(x)
        assert r["netFlux"] == [sum(t["flux"][i] for t in receipts) for i in range(12)]
        assert r["netFlux"] == [v-u for u,v in zip(aggregate(r["initial"]),aggregate(x))]
    c = data["collision"]
    a = [100]*N
    b = a.copy()
    b[0],b[1] = 91,109
    assert c["a"] == a and c["b"] == b and c["aggregates"] == aggregate(a) == aggregate(b)
    assert c["probe"] == {"from":0,"to":1,"amount":95}
    assert c["accepted"] == [apply(x,c["probe"],"open")[1]["accepted"] for x in (a,b)] == [True,False]
    print("Python oracle: 9 trials, 3375 attempts, 1 causal collision verified")


if __name__ == "__main__":
    main()

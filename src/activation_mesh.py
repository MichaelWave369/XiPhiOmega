"""XPO-019: finite rotating activation masks, no runtime authority."""
import random

SIDE = 12
SIZE = SIDE * SIDE
BUDGET = SIZE // 2
POLICIES = ("static", "rotating", "complement", "random")

def mask(phase):
    if type(phase) is not int or not 0 <= phase < 4:
        raise ValueError("phase must be an integer in [0, 3]")
    return frozenset(r * SIDE + c for r in range(SIDE)
                     for c in range(SIDE)
                     if (c - r // 3 - phase) % 4 in (0, 3))

def schedule(policy, steps, seed=369):
    if policy not in POLICIES or type(steps) is not int or not 1 <= steps <= 4096:
        raise ValueError("invalid policy or step count")
    rng = random.Random(seed)
    for t in range(steps):
        if policy == "random":
            yield frozenset(rng.sample(range(SIZE), BUDGET))
        else:
            yield mask({"static": 0, "rotating": t % 4,
                        "complement": 2 * (t % 2)}[policy])

def demand(workload, t):
    if workload == "forward":
        return mask(t % 4)
    if workload == "reverse":
        return mask((-t) % 4)
    if workload == "fixed":
        return mask(0)
    if workload == "uniform":
        return frozenset(range(SIZE))
    raise ValueError("unknown workload")

def measure(policy, workload, steps=36, seed=369):
    visited = set()
    hits = requested = loads = 0
    counts = [0] * SIZE
    previous = frozenset()
    for t, active in enumerate(schedule(policy, steps, seed)):
        target = demand(workload, t)
        hits += len(active & target)
        requested += len(target)
        loads += len(active - previous)
        visited.update(active)
        for i in active:
            counts[i] += 1
        previous = active
    return dict(policy=policy, workload=workload, steps=steps, seed=seed,
                active_slot_steps=steps * BUDGET, covered=len(visited),
                hits=hits, requested=requested, slot_loads=loads,
                min_visits=min(counts), max_visits=max(counts))

def experiment():
    return [measure(p, w, seed=s) for s in (369, 2026, 19)
            for w in ("forward", "reverse", "fixed", "uniform")
            for p in POLICIES]

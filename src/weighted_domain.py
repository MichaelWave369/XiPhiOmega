"""XPO-020 E0: bounded cone quadrature and synthetic pocket priorities."""
import math
import random
from src.activation_mesh import SIDE, SIZE, mask

SELECTION = 36
POLICIES = ("uniform", "inward", "outward", "gaussian", "nested", "adaptive")
WORKLOADS = ("uniform", "inner", "outer", "local", "moving", "shift")
RADII = tuple(math.hypot(i // SIDE - 5.5, i % SIDE - 5.5) /
              math.hypot(5.5, 5.5) for i in range(SIZE))

def _parameters(a, k):
    if (type(a) not in (int, float) or type(k) not in (int, float)
            or not 0 < a <= 6 or not -6 <= k <= 6):
        raise ValueError("require 0 < a <= 6 and -6 <= k <= 6")

def cone_exact(a, k):
    """Integral of exp(k*r/a) on a half cone; k=a recovers exp(r)."""
    _parameters(a, k)
    if abs(k) < 0.5:
        term = 1.0
        terms = []
        for n in range(24):
            terms.append(term / ((n + 2) * (n + 3)))
            term *= k / (n + 1)
        factor = math.fsum(terms)
    else:
        factor = ((k - 2) * math.exp(k) + k + 2) / k**3
    return math.pi * a**3 * factor

def cone_midpoint(a, k, n=2048):
    _parameters(a, k)
    if type(n) is not int or not 1 <= n <= 65536:
        raise ValueError("invalid quadrature resolution")
    return math.pi * a**3 / n * math.fsum(
        u * (1 - u) * math.exp(k * u)
        for u in ((j + 0.5) / n for j in range(n)))

def _local(i, row, col):
    return math.exp(-((i // SIDE - row)**2 + (i % SIDE - col)**2) / 8)

def demand(workload, t):
    if workload == "uniform":
        return (1.0,) * SIZE
    if workload == "inner":
        return tuple(math.exp(-3 * r) for r in RADII)
    if workload == "outer":
        return tuple(math.exp(3 * r) for r in RADII)
    if workload == "local":
        return tuple(_local(i, 2, 8) for i in range(SIZE))
    if workload == "moving":
        return tuple(_local(i, 2 + (t // 3) % 8, 8 - (t // 3) % 6)
                     for i in range(SIZE))
    if workload == "shift":
        return demand("inner" if t < 18 else "outer", t)
    raise ValueError("unknown workload")

def select(policy, t, rng, history=None):
    if policy not in POLICIES or type(t) is not int or not 0 <= t < 4096:
        raise ValueError("invalid policy or step")
    eligible = sorted(mask(t % 4))
    if policy == "uniform":
        return frozenset(rng.sample(eligible, SELECTION))
    if policy == "adaptive" and history is not None:
        if len(history) != SIZE or any(not math.isfinite(x) or x < 0 for x in history):
            raise ValueError("invalid demand history")
    def score(i):
        if policy == "inward":
            return math.exp(-3 * RADII[i])
        if policy == "outward":
            return math.exp(3 * RADII[i])
        if policy == "gaussian":
            return _local(i, 2, 8)
        if policy == "nested":
            return (3 - int(3 * RADII[i])) + _local(i, 8, 3) / 2
        return 1.0 if history is None else history[i]
    return frozenset(sorted(eligible, key=lambda i: (-score(i), (i - 37*t) % SIZE))[:SELECTION])

def measure(policy, workload, seed=369, steps=36):
    if type(steps) is not int or not 1 <= steps <= 4096:
        raise ValueError("invalid step count")
    rng = random.Random(seed)
    previous = frozenset()
    history = None
    visited = set()
    served = requested = eligible_mass = 0.0
    loads = 0
    for t in range(steps):
        active = select(policy, t, rng, history)
        target = demand(workload, t)
        served += math.fsum(target[i] for i in sorted(active))
        requested += math.fsum(target)
        eligible_mass += math.fsum(target[i] for i in sorted(mask(t % 4)))
        loads += len(active - previous)
        visited.update(active)
        previous = active
        # Full synthetic demand revealed AFTER scheduling, not an inference claim.
        history = target
    return dict(policy=policy, workload=workload, seed=seed, steps=steps,
                active_slot_steps=SELECTION*steps, coverage=len(visited),
                slot_loads=loads, served_mass=served, requested_mass=requested,
                eligible_mass=eligible_mass, capture=served/requested,
                eligible_capture=served/eligible_mass)

def experiment():
    cone = []
    for a in (0.1, 1.0, 3.0, 6.0):
        for k in (-6, -3, -0.001, 0, 0.001, 3, 6, a):
            exact = cone_exact(a, k)
            approx = cone_midpoint(a, k)
            cone.append(dict(a=a, k=k, exact=exact, midpoint=approx,
                             relative_error=abs(approx/exact - 1)))
    cases = [measure(p, w, seed=s) for s in (369, 2026, 19)
             for w in WORKLOADS for p in POLICIES]
    return dict(schema="xpo-020-e0", cone=cone, cases=cases)

"""XPO-021: exact integer exchange on rotating, differentiated pockets."""
import hashlib
import json
import random
from src.activation_mesh import SIDE, SIZE, mask
from src.weighted_domain import select, SELECTION

POLICIES = ("uniform", "inward", "outward", "gaussian", "nested")
TOPOLOGIES = ("local", "reflection")
STEPS = 36
EDGE_BUDGET = 18
CAP = 9

def initial(seed):
    rng = random.Random(seed)
    return tuple(rng.randrange(37) for _ in range(SIZE))

def pairs(active, topology):
    """Disjoint matching of selected pockets. No wraparound for local."""
    if topology not in TOPOLOGIES or len(active) != SELECTION:
        raise ValueError("invalid topology or selection size")
    if any(type(i) is not int or not 0 <= i < SIZE for i in active):
        raise ValueError("invalid pocket")
    free = set(active)
    result = []
    for i in sorted(active):
        if i not in free:
            continue
        if topology == "reflection":
            candidates = [SIZE-1-i]
        else:
            r,c = divmod(i, SIDE)
            candidates = sorted(j for j in free if j != i and
                                abs(j//SIDE-r)+abs(j%SIDE-c)==1)
        for j in candidates:
            if j != i and j in free:
                result.append((i,j))
                free.remove(i)
                free.remove(j)
                break
    return tuple(result)

def exchange(state, edges):
    """Simultaneous disjoint pair diffusion; integer equal/opposite deltas."""
    if len(state) != SIZE or any(type(x) is not int or not 0 <= x <= 10**6 for x in state):
        raise ValueError("invalid state")
    if len(edges) > EDGE_BUDGET:
        raise ValueError("edge budget exceeded")
    used = set()
    out = list(state)
    receipts = []
    for i,j in edges:
        if (type(i) is not int or type(j) is not int or not 0 <= i < j < SIZE
                or i in used or j in used):
            raise ValueError("invalid or overlapping edge")
        used.update((i,j))
        diff = state[i]-state[j]
        q = min(CAP, abs(diff)//2) * (1 if diff >= 0 else -1)
        out[i] -= q
        out[j] += q
        receipts.append([i,j,q])
    return tuple(out), receipts

def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",",":"),
                                     allow_nan=False).encode()).hexdigest()

def run(policy, topology, seed):
    if policy not in POLICIES or topology not in TOPOLOGIES:
        raise ValueError("unknown policy or topology")
    state = initial(seed)
    start = state
    rng = random.Random(seed)
    history = []
    previous = digest(list(start))
    for t in range(STEPS):
        active = select(policy,t,rng)
        edges = pairs(active,topology)
        state, receipts = exchange(state,edges)
        entry = dict(step=t, selected=sorted(active), transfers=receipts,
                     state=list(state), previous=previous)
        previous = digest(entry)
        history.append(dict(entry, digest=previous))
    return dict(policy=policy, topology=topology, seed=seed, initial=list(start),
                history=history, tip=previous, total=sum(state),
                energy_before=sum(x*x for x in start),
                energy_after=sum(x*x for x in state),
                used_edges=sum(len(x["transfers"]) for x in history),
                moved=sum(abs(q) for x in history for i,j,q in x["transfers"]),
                eligible_slot_steps=72*STEPS, selected_slot_steps=SELECTION*STEPS,
                edge_budget=EDGE_BUDGET*STEPS)

def experiment():
    return dict(schema="xpo-021-e0", cases=[run(p,g,s) for s in (369,2026,19)
                for g in TOPOLOGIES for p in POLICIES])

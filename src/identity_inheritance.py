"""XPO-022 E0: bounded identity differentiation; no execution authority."""
import random
from src.reciprocal_mesh import initial, digest
from src.weighted_domain import select

POLICIES = ("uniform", "inward", "outward")
SEEDS = (369, 2026, 19)
STEPS = 36
SPLITS = 3
MAX_DEPTH = 6
ROLES = tuple(range(6))

def root_id(i):
    return f"r{i:03d}"

def roots(seed):
    return {root_id(i): dict(id=root_id(i), parent=None, balance=x,
                            roles=list(ROLES))
            for i,x in enumerate(initial(seed))}

def split(frontier, identity):
    """Pure transition on live identities; parent record retained in receipt."""
    if identity not in frontier or identity.count("/") >= MAX_DEPTH:
        raise ValueError("unknown, retired or depth-limited identity")
    parent = frontier[identity]
    a,b = identity+"/0",identity+"/1"
    if a in frontier or b in frontier:
        raise ValueError("identity collision")
    half = parent["balance"]//2
    children = [
        dict(id=a,parent=identity,balance=half,roles=parent["roles"][::2]),
        dict(id=b,parent=identity,balance=parent["balance"]-half,
             roles=parent["roles"][1::2])]
    result = dict(frontier)
    del result[identity]
    result.update((x["id"],x) for x in children)
    return result,dict(parent=parent,children=children)

def run(policy,seed):
    if policy not in POLICIES or seed not in SEEDS:
        raise ValueError("unsupported case")
    frontier=roots(seed)
    start=list(frontier.values())
    tip=digest(start)
    history=[]
    rng=random.Random(seed)
    for t in range(STEPS):
        selected=sorted(select(policy,t,rng))
        events=[]
        for i in selected[:SPLITS]:
            prefix=root_id(i)
            leaves=[x for x in frontier if x.split("/")[0]==prefix
                    and x.count("/")<MAX_DEPTH]
            if not leaves:
                raise ValueError("depth budget exhausted")
            identity=min(leaves,key=lambda x:(x.count("/"),x))
            frontier,receipt=split(frontier,identity)
            events.append(receipt)
        record=dict(step=t,selected=selected,splits=events,previous=tip)
        tip=digest(record)
        history.append(dict(record,digest=tip))
    return dict(policy=policy,seed=seed,initial=start,history=history,tip=tip,
                frontier=[frontier[k] for k in sorted(frontier)],
                total_balance=sum(x["balance"] for x in frontier.values()),
                total_roles=sum(len(x["roles"]) for x in frontier.values()))

def experiment():
    return dict(schema="xpo-022-e0",cases=[run(p,s) for s in SEEDS for p in POLICIES])

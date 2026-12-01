"""XPO-023: nested, rotating, conservative differentiation."""
import random
from src.identity_inheritance import roots, split, root_id
from src.reciprocal_mesh import pairs, digest, CAP
from src.weighted_domain import select

BOUNDARIES = ("tile", "region", "open")
TOPOLOGIES = ("local", "reflection")
SEEDS = (369, 2026, 19)

def groups(i):
    r,c=divmod(i,12)
    return (f"region:{r//6}:{c//6}", f"tile:{r//3}:{c//3}", root_id(i))

def allowed(i,j,policy):
    if policy not in BOUNDARIES:
        raise ValueError("unknown boundary")
    a,b=groups(i),groups(j)
    return policy=="open" or a[0 if policy=="region" else 1]==b[0 if policy=="region" else 1]

def aggregates(frontier):
    result={"global":0}
    for identity,leaf in frontier.items():
        i=int(identity[1:4])
        x=leaf["balance"]
        result["global"]+=x
        for g in groups(i):
            result[g]=result.get(g,0)+x
    return result

def leaf_for(frontier,i):
    prefix=root_id(i)
    return min((k for k in frontier if k.split("/")[0]==prefix),
               key=lambda k:(k.count("/"),k))

def transition(frontier, selected, topology, policy):
    """Exchange selected representatives, then split three selected roots."""
    if policy not in BOUNDARIES:
        raise ValueError("unknown boundary")
    before=aggregates(frontier)
    state=dict(frontier)
    flux=dict.fromkeys(before,0)
    receipts=[]
    for i,j in pairs(frozenset(selected),topology):
        a,b=leaf_for(state,i),leaf_for(state,j)
        x,y=state[a]["balance"],state[b]["balance"]
        d=x-y
        q=min(CAP,abs(d)//2)*(1 if d>=0 else -1)
        admitted=allowed(i,j,policy)
        if admitted:
            state[a]=dict(state[a],balance=x-q)
            state[b]=dict(state[b],balance=y+q)
            for g in groups(i): flux[g]-=q
            for g in groups(j): flux[g]+=q
        receipts.append(dict(a=a,b=b,admitted=admitted,q=q if admitted else 0))
    splits=[]
    for i in sorted(selected)[:3]:
        name=leaf_for(state,i)
        state,receipt=split(state,name)
        splits.append(receipt)
    after=aggregates(state)
    if any(after[g]-before[g]!=flux[g] for g in before):
        raise ValueError("boundary accounting mismatch")
    return state,dict(transfers=receipts,splits=splits,flux=flux,aggregates=after)

def run(topology,policy,seed):
    if topology not in TOPOLOGIES or policy not in BOUNDARIES or seed not in SEEDS:
        raise ValueError("unsupported case")
    state=roots(seed)
    initial=list(state.values())
    tip=digest(initial)
    rng=random.Random(seed)
    history=[]
    for t in range(36):
        active=sorted(select("uniform",t,rng))
        state,event=transition(state,active,topology,policy)
        record=dict(event,step=t,selected=active,previous=tip)
        tip=digest(record)
        history.append(dict(record,digest=tip))
    return dict(topology=topology,policy=policy,seed=seed,initial=initial,
                history=history,tip=tip,frontier=[state[k] for k in sorted(state)],
                attempted=sum(len(e["transfers"]) for e in history),
                admitted=sum(r["admitted"] for e in history for r in e["transfers"]),
                moved=sum(abs(r["q"]) for e in history for r in e["transfers"]))

def experiment():
    return dict(schema="xpo-023-e0",cases=[run(g,p,s) for s in SEEDS
                for g in TOPOLOGIES for p in BOUNDARIES])

"""XPO-043: discrete latent graph search with matched objective-call budgets."""
from itertools import combinations
from hashlib import sha256
from src.aegis_graph import graph,fixtures,require
from src.aegis_partitions import scenarios,cut_edges,distances,assess,RECEIVERS
from src.aegis_distributed import placement,encode

PAIRS=list(combinations(range(18),2))
BACKBONE={tuple(sorted((i,(i+1)%18))) for i in range(18)}
BASE={tuple(e) for e in fixtures()["circulant_plus3"]["edges"]}
FREE=[e for e in PAIRS if e not in BACKBONE]
OWNERS=placement()
TRAIN=("healthy","ring_a_loss","column_loss","three_core_loss","isolate_ring_a")
HOLDOUT=("core_loss","ring_b_loss","isolate_ring_b","isolate_both_rings","split_columns","mixed_loss_partition","all_nodes_lost")
METHODS=("latent","direct","random")
SEEDS=(369,19,2026)
BUDGET=33
COS=(2,1,-1,-2,-1,1)

def features(e):
    u,v=e;d=(v-u)%6
    return (COS[d],COS[(2*d)%6],COS[(3*d)%6],
            int(u//6==v//6),int(u//6!=v//6 and u%6==v%6),
            int(u<6)+int(v<6))

def decode(z):
    require(type(z) is list and len(z)==6 and all(type(v) is int and -8<=v<=8 for v in z),"latent bound")
    def key(e):
        return (-4*int(e in BASE)-sum(w*f for w,f in zip(z,features(e))),e)
    return graph(18,BACKBONE|set(sorted(FREE,key=key)[:21]))

def objective(g,names):
    success=available=hops=0
    for name,failed,groups in scenarios():
        if name not in names:continue
        cut=cut_edges(g,groups)
        for receiver in RECEIVERS:
            d=distances(g,receiver,failed,cut)
            reachable=[d[v] for v in OWNERS if d[v] is not None]
            success+=len(reachable)>=22
            available+=len(reachable)
            hops+=4*sum(reachable)
    return [success,available,-hops]

class RNG:
    def __init__(self,seed):self.x=seed
    def take(self,n):
        self.x=(1664525*self.x+1013904223)%2**32
        return self.x%n

def swap(g,rng):
    current={tuple(e) for e in g["edges"]}
    removable=sorted(current-BACKBONE)
    additions=[e for e in FREE if e not in current]
    return graph(18,(current-{removable[rng.take(len(removable))]})|{additions[rng.take(len(additions))]})

def search(method,seed):
    require(method in METHODS and type(seed) is int and seed in SEEDS,"search configuration")
    rng=RNG(seed)
    initial=decode([0]*6)
    best=initial;best_score=objective(best,TRAIN);z=[0]*6
    trace=[dict(graph=initial,score=best_score,accepted=True,latent=z[:] if method=="latent" else None)]
    for _ in range(BUDGET-1):
        proposal=None
        if method=="latent":
            proposal=z[:];j=rng.take(6);delta=1+rng.take(4);sign=1 if rng.take(2) else -1
            proposal[j]=max(-8,min(8,proposal[j]+sign*delta))
            candidate=decode(proposal)
        else:
            candidate=swap(best if method=="direct" else initial,rng)
            # Random proposals are multi-swap perturbations of the fixed baseline.
            if method=="random":
                for _ in range(3):candidate=swap(candidate,rng)
        score=objective(candidate,TRAIN);accepted=score>best_score
        trace.append(dict(graph=candidate,score=score,accepted=accepted,latent=proposal))
        if accepted:
            best,best_score=candidate,score
            if proposal is not None:z=proposal
    return dict(method=method,seed=seed,trace=trace,best=best,train=best_score,
                heldout=objective(best,HOLDOUT),latent=z if method=="latent" else None)

def witness(g):
    payload=bytes(range(84))+bytes(4);pin=sha256(payload).hexdigest();shards=encode(payload,"rs")
    rows=[]
    for name,failed,groups in scenarios():
        for receiver in RECEIVERS:
            a=assess(g,"rs",shards,pin,receiver,failed,cut_edges(g,groups),OWNERS)
            rows.append(dict(scenario=name,receiver=receiver,status=a["result"]["status"],
                             rank=a["result"]["rank"],available=a["available_payload_bytes"]//4,
                             byte_hops=a["payload_byte_hops"]))
    return rows

def experiment():
    baselines=[dict(name=n,graph=g,train=objective(g,TRAIN),heldout=objective(g,HOLDOUT),witness=witness(g))
               for n,g in fixtures().items()]
    runs=[]
    for method in METHODS:
        for seed in SEEDS:
            r=search(method,seed);r["witness"]=witness(r["best"]);runs.append(r)
    return dict(schema="xpo-043-e0",authority="NONE",synthetic=True,
                evaluation_budget=BUDGET,train_scenarios=list(TRAIN),heldout_scenarios=list(HOLDOUT),
                owners=OWNERS,baselines=baselines,runs=runs)

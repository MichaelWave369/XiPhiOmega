"""XPO-025 E0: finite byte-budget cache simulator; no model execution."""
import random
from src.activation_mesh import mask, SIZE

POLICIES=("lru","fifo","recent-prefetch","phase-prefetch")
WORKLOADS=("forward","reverse","random","shift")
SEEDS=(369,2026,19)
CAPACITIES=(48,96)
TRANSFER=36
STEPS=36
MIB=2**20

def size(i):
    return 1+i%3

def trace(workload,seed):
    if workload not in WORKLOADS or seed not in SEEDS:
        raise ValueError("unsupported trace")
    rng=random.Random(seed)
    result=[]
    for t in range(STEPS):
        if workload=="random":
            req=rng.sample(range(SIZE),36)
        else:
            phase=t%4 if workload=="forward" or (workload=="shift" and t<18) else (-t)%4
            req=sorted(mask(phase))[:36]
        result.append(req)
    return result

def simulate(requests,policy,capacity,transfer=TRANSFER):
    if (policy not in POLICIES or type(capacity) is not int or not 3<=capacity<=432
            or type(transfer) is not int or not 0<=transfer<=432 or not 1<=len(requests)<=STEPS):
        raise ValueError("invalid budget or policy")
    if any(len(row)!=36 or any(type(i) is not int or not 0<=i<SIZE for i in row)
           or len(set(row))!=36 for row in requests):
        raise ValueError("invalid request row")
    cache=[]
    pending=set()
    freq=[0]*SIZE
    rows=[]
    stats=dict(hits=0,demand_loads=0,deferred=0,prefetch_loads=0,
               prefetch_used=0,prefetch_wasted=0,demand_mib=0,prefetch_mib=0)
    for t,req in enumerate(requests):
        remaining=transfer
        ops=[]
        def load(i,kind):
            nonlocal remaining
            n=size(i)
            if n>remaining or n>capacity:
                return False
            evicted=[]
            while sum(size(x) for x in cache)+n>capacity:
                victim=cache.pop(0)
                evicted.append(victim)
                if victim in pending:
                    pending.remove(victim)
                    stats["prefetch_wasted"]+=1
            cache.append(i)
            remaining-=n
            stats[kind+"_loads"]+=1
            stats[kind+"_mib"]+=n
            if kind=="prefetch":
                pending.add(i)
            ops.append(dict(kind=kind,id=i,evicted=evicted))
            return True
        for i in req:
            if i in cache:
                stats["hits"]+=1
                if i in pending:
                    pending.remove(i)
                    stats["prefetch_used"]+=1
                if policy!="fifo":
                    cache.remove(i)
                    cache.append(i)
                ops.append(dict(kind="hit",id=i,evicted=[]))
            elif not load(i,"demand"):
                stats["deferred"]+=1
                ops.append(dict(kind="deferred",id=i,evicted=[]))
            freq[i]+=1
        if policy.endswith("prefetch") and t+1<len(requests):
            pool=(mask((t+1)%4) if policy=="phase-prefetch" else range(SIZE))
            # Only observed demand and the public phase clock are used.
            candidates=sorted((i for i in pool if i not in cache),
                              key=lambda i:(-freq[i],i))
            for i in candidates:
                if i not in cache and size(i)<=remaining:
                    load(i,"prefetch")
        rows.append(dict(step=t,requests=list(req),ops=ops,cache=list(cache),
                         remaining_mib=remaining))
    stats["prefetch_pending"]=len(pending)
    stats["requested"]=sum(len(x) for x in requests)
    stats["served"]=stats["hits"]+stats["demand_loads"]
    stats["total_mib"]=stats["demand_mib"]+stats["prefetch_mib"]
    return dict(policy=policy,capacity_mib=capacity,transfer_mib=transfer,rows=rows,stats=stats)

def experiment():
    return dict(schema="xpo-025-e0",unit_bytes=MIB,cases=[
        dict(simulate(trace(w,s),p,c),workload=w,seed=s)
        for s in SEEDS for w in WORKLOADS for c in CAPACITIES for p in POLICIES])

"""Independent accounting and receipt replay; no producer imports."""
import json
import random
import sys

def require(ok,msg):
    if not ok:
        raise ValueError(msg)

def weight(i):
    return 1+i%3

def verify(data):
    require(data["schema"]=="xpo-025-e0" and data["unit_bytes"]==1048576,"schema")
    expected={(s,w,c,p) for s in (369,2026,19) for w in ("forward","reverse","random","shift")
              for c in (48,96) for p in ("lru","fifo","recent-prefetch","phase-prefetch")}
    cases=data["cases"]
    require(len(cases)==96 and {(c["seed"],c["workload"],c["capacity_mib"],c["policy"])
                               for c in cases}==expected,"cases")
    for case in cases:
        policy=case["policy"]
        capacity=case["capacity_mib"]
        require(case["transfer_mib"]==36 and len(case["rows"])==36,"budget")
        order=[]
        pending=set()
        rng=random.Random(case["seed"])
        counts=dict(hits=0,demand_loads=0,deferred=0,prefetch_loads=0,
                    prefetch_used=0,prefetch_wasted=0,demand_mib=0,prefetch_mib=0)
        frequency=[0]*144
        for t,row in enumerate(case["rows"]):
            w=case["workload"]
            phase=t if w=="forward" or (w=="shift" and t<18) else -t
            req=(rng.sample(range(144),36) if w=="random" else
                 [i for i in range(144) if (i%12-i//12//3-phase)%4 in (0,3)][:36])
            require(row["step"]==t and row["requests"]==req,"trace")
            used=0
            ops=row["ops"]
            require(len(ops)>=36,"missing requests")
            require([op["id"] for op in ops[:36]]==req,"request order")
            for k,op in enumerate(ops):
                i=op["id"]
                require(type(i) is int and 0<=i<144,"id")
                kind=op["kind"]
                if k<36:
                    expected_kind=("hit" if i in order else
                                   "demand" if used+weight(i)<=36 else "deferred")
                    require(kind==expected_kind,"request outcome")
                    frequency[i]+=1
                else:
                    require(kind=="prefetch" and policy.endswith("prefetch") and t<35
                            and i not in order,"prefetch")
                    if policy=="phase-prefetch":
                        require((i%12-i//12//3-t-1)%4 in (0,3),"phase prediction")
                if kind=="hit":
                    counts["hits"]+=1
                    if i in pending:
                        pending.remove(i)
                        counts["prefetch_used"]+=1
                    if policy!="fifo":
                        order.remove(i)
                        order.append(i)
                    require(op["evicted"]==[],"hit eviction")
                elif kind=="deferred":
                    counts["deferred"]+=1
                    require(op["evicted"]==[],"deferred eviction")
                else:
                    require(i not in order and used+weight(i)<=36,"transfer")
                    evicted=[]
                    total=sum(map(weight,order))
                    while total+weight(i)>capacity:
                        victim=order.pop(0)
                        total-=weight(victim)
                        evicted.append(victim)
                        if victim in pending:
                            pending.remove(victim)
                            counts["prefetch_wasted"]+=1
                    require(op["evicted"]==evicted,"eviction")
                    order.append(i)
                    used+=weight(i)
                    counts[kind+"_loads"]+=1
                    counts[kind+"_mib"]+=weight(i)
                    if kind=="prefetch": pending.add(i)
                require(len(order)==len(set(order)) and sum(map(weight,order))<=capacity,"capacity")
            require(row["cache"]==order and row["remaining_mib"]==36-used,"endpoint")
        counts["prefetch_pending"]=len(pending)
        counts["requested"]=1296
        counts["served"]=counts["hits"]+counts["demand_loads"]
        counts["total_mib"]=counts["demand_mib"]+counts["prefetch_mib"]
        require(counts["served"]+counts["deferred"]==1296,"requests")
        require(counts["prefetch_loads"]==counts["prefetch_used"]+counts["prefetch_wasted"]+
                counts["prefetch_pending"],"prefetch accounting")
        require(case["stats"]==counts,"summary")
    return len(cases)

if __name__=="__main__":
    print("verified",verify(json.load(sys.stdin)),"cases")

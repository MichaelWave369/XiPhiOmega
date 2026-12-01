"""Independent dense reference and exact cache receipt replay."""
import json
import sys

def require(ok,msg):
    if not ok: raise ValueError(msg)

def verify(data):
    require(data["schema"]=="xpo-026-e0" and data["block_bytes"]==32 and
            data["dimension"]==48,"schema")
    require(data["canonical_periods"]==[dict(k=k,period=20736)
            for k in (1,37,-37,73,-73)],"periods")
    for k in (1,37,-37,73,-73):
        require(len({(t*k)%20736 for t in range(20736)})==20736,"cycle coverage")
    strides={"sequential":(1,)*3,"plus37":(37,)*3,"minus37":(-37,)*3,
             "plus73":(73,)*3,"minus73":(-73,)*3,"shift":(37,-73,1)}
    expected={(s,w,p,c) for s in (369,19) for w in strides
              for p in ("lru","adaptive") for c in (12,72)}
    cases=data["cases"]
    require(len(cases)==48 and {(x["seed"],x["workload"],x["policy"],x["capacity_blocks"])
                                for x in cases}==expected,"cases")
    for case in cases:
        s,w,p,c=(case[k] for k in ("seed","workload","policy","capacity_blocks"))
        order=[]
        pending=set()
        stats=dict(hits=0,demand_reads=0,prefetch_reads=0,useful_prefetch=0,
                   wasted_prefetch=0,peak_payload_bytes=0)
        require(len(case["passes"])==3,"passes")
        for j,row in enumerate(case["passes"]):
            expected_output=[sum((((s+17*r+31*k+3*r*k)%63)-31)*
                                  (((s+11*k+7*j)%19)-9) for k in range(48))
                             for r in range(48)]
            require(row["pass_index"]==j and row["output"]==expected_output,"dense output")
            ops=[]
            def access(i,pre=False):
                victim=None
                if i in order:
                    require(not pre,"duplicate prefetch")
                    order.remove(i)
                    stats["hits"]+=1
                    if i in pending:
                        pending.remove(i)
                        stats["useful_prefetch"]+=1
                    kind="hit"
                else:
                    if len(order)==c:
                        victim=order.pop(0)
                        if victim in pending:
                            pending.remove(victim)
                            stats["wasted_prefetch"]+=1
                    kind="prefetch" if pre else "demand"
                    stats[kind+"_reads"]+=1
                    if pre: pending.add(i)
                order.append(i)
                stats["peak_payload_bytes"]=max(stats["peak_payload_bytes"],32*len(order))
                ops.append(dict(kind=kind,id=i,evicted=victim))
            observed=[]
            count=0
            for t in range(144):
                i=(t*strides[w][j])%144
                access(i)
                observed.append(i)
                if p=="adaptive" and 2<=t<143 and count<36:
                    a,b,z=observed[-3:]
                    if (b-a)%144==(z-b)%144:
                        prediction=(2*z-b)%144
                        if prediction not in order:
                            access(prediction,True)
                            count+=1
            require(len(set(observed))==144,"block coverage")
            require(row["ops"]==ops and row["prefetches"]==count,"receipt replay")
        stats["pending_prefetch"]=len(pending)
        stats["read_bytes"]=32*(stats["demand_reads"]+stats["prefetch_reads"])
        require(stats["hits"]+stats["demand_reads"]==432,"demand accounting")
        require(stats["prefetch_reads"]==stats["useful_prefetch"]+stats["wasted_prefetch"]+
                stats["pending_prefetch"],"prefetch accounting")
        require(case["stats"]==stats,"summary")
    return len(cases)

if __name__=="__main__":
    print("verified",verify(json.load(sys.stdin)),"cases")

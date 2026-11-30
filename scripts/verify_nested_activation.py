"""Independent replay using coordinate buckets and full before/after totals."""
import hashlib
import json
import random
import sys

def require(ok,msg):
    if not ok:
        raise ValueError(msg)

def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),
                                     allow_nan=False).encode()).hexdigest()

def index(name):
    return int(name[1:4])

def totals(state):
    out={"global":sum(x["balance"] for x in state.values())}
    for size,label in ((6,"region"),(3,"tile")):
        for r in range(12//size):
            for c in range(12//size):
                out[f"{label}:{r}:{c}"]=sum(x["balance"] for name,x in state.items()
                   if index(name)//12//size==r and index(name)%12//size==c)
    for i in range(144):
        out[f"r{i:03d}"]=sum(x["balance"] for name,x in state.items() if index(name)==i)
    return out

def representative(state,i):
    return sorted((len(k.split("/")),k) for k in state if index(k)==i)[0][1]

def verify(data):
    require(data["schema"]=="xpo-023-e0","schema")
    expected={(g,p,s) for g in ("local","reflection")
              for p in ("tile","region","open") for s in (369,2026,19)}
    require(len(data["cases"])==18 and
            {(c["topology"],c["policy"],c["seed"]) for c in data["cases"]}==expected,"cases")
    for case in data["cases"]:
        rng=random.Random(case["seed"])
        start=[dict(id=f"r{i:03d}",parent=None,balance=rng.randrange(37),
                    roles=list(range(6))) for i in range(144)]
        require(start==case["initial"],"initial")
        rng=random.Random(case["seed"])
        state={x["id"]:x for x in start}
        seen=set(state)
        tip=digest(start)
        attempted=admitted=moved=0
        require(len(case["history"])==36,"steps")
        for t,event in enumerate(case["history"]):
            require(event["step"]==t and event["previous"]==tip,"order")
            eligible=[i for i in range(144) if (i%12-i//12//3-t)%4 in (0,3)]
            active=sorted(rng.sample(eligible,36))
            require(event["selected"]==active,"selection")
            before=totals(state)
            free=set(active)
            edges=[]
            for i in active:
                if i not in free: continue
                choices=[j for j in sorted(free) if i!=j and
                    (i+j==143 if case["topology"]=="reflection"
                     else abs(i//12-j//12)+abs(i%12-j%12)==1)]
                if choices:
                    j=choices[0]
                    free.difference_update((i,j))
                    edges.append((i,j))
            require(len(event["transfers"])==len(edges)<=18,"matching budget")
            for (i,j),receipt in zip(edges,event["transfers"]):
                a,b=representative(state,i),representative(state,j)
                size={"tile":3,"region":6,"open":12}[case["policy"]]
                permit=(i//12//size,i%12//size)==(j//12//size,j%12//size)
                d=state[a]["balance"]-state[b]["balance"]
                q=(min(abs(d)//2,9) if d>=0 else -min(abs(d)//2,9)) if permit else 0
                require(receipt==dict(a=a,b=b,admitted=permit,q=q)
                        and type(receipt["q"]) is int and type(receipt["admitted"]) is bool,"transfer")
                state[a]=dict(state[a],balance=state[a]["balance"]-q)
                state[b]=dict(state[b],balance=state[b]["balance"]+q)
                attempted+=1
                admitted+=permit
                moved+=abs(q)
            after_exchange=totals(state)
            require(after_exchange["global"]==before["global"],"global conservation")
            if case["policy"]!="open":
                label=case["policy"]+":"
                require(all(after_exchange[k]==v for k,v in before.items() if k.startswith(label)),
                        "closed boundary")
            require(len(event["splits"])==3,"splits")
            for i,receipt in zip(active[:3],event["splits"]):
                name=representative(state,i)
                p=state.pop(name)
                require(receipt["parent"]==p and len(name.split("/"))<=6,"parent")
                children=[dict(id=name+"/"+str(bit),parent=name,
                               balance=(p["balance"]+bit)//2,roles=p["roles"][bit::2])
                          for bit in (0,1)]
                require(receipt["children"]==children,"children")
                for child in children:
                    require(child["id"] not in seen,"identity reuse")
                    state[child["id"]]=child
                    seen.add(child["id"])
            after=totals(state)
            require(after==after_exchange,"split conservation")
            require(event["aggregates"]==after and
                    event["flux"]=={k:after[k]-before[k] for k in before},"flux")
            require(all(x["balance"]>=0 for x in state.values()),"nonnegative")
            tip=digest({k:v for k,v in event.items() if k!="digest"})
            require(event["digest"]==tip,"digest")
        require(len(state)==252 and len(seen)==360,"identities")
        for i in range(144):
            require(sorted(role for name,x in state.items() if index(name)==i
                           for role in x["roles"])==list(range(6)),"roles")
        require(case["frontier"]==[state[k] for k in sorted(state)] and
                case["tip"]==tip and case["attempted"]==attempted and
                case["admitted"]==admitted and case["moved"]==moved,"summary")
    return len(data["cases"])

if __name__=="__main__":
    print("verified",verify(json.load(sys.stdin)),"cases")

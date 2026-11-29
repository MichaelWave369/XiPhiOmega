"""Independent graph and journal replay oracle for XPO-014."""
import json
import sys
from itertools import combinations

LOCAL = [(a,b) for a,b in combinations(range(9),2) if a//3==b//3]
BRIDGES = [(0,8),(2,3),(5,6)]
FULL = LOCAL+BRIDGES
SEEDS = (369,636,963)
POLICIES = ("intact","partition","reconnect")


def requests(seed):
    def draw(k):
        nonlocal seed
        seed=(1664525*seed+1013904223) % (2**32)
        return (seed//65536)%k
    for _ in range(3):
        batch=[(2,3,3),(0,1,6),(5,6,3),(8,0,3),(0,9,1),(1,1,1),(0,1,901)]
        for _ in range(123):
            a,b=FULL[draw(len(FULL))]
            if draw(2):
                a,b=b,a
            batch.append((a,b,1+draw(3)))
        yield batch


def groups(edges):
    remaining=set(range(9))
    result=[]
    while remaining:
        cluster={min(remaining)}
        while True:
            enlarged=cluster | {b for a,b in edges if a in cluster} | {a for a,b in edges if b in cluster}
            if enlarged==cluster:
                break
            cluster=enlarged
        result.append(sorted(cluster))
        remaining-=cluster
    return result


def domains(x):
    return [sum(x[i:i+3]) for i in range(0,9,3)]


def run(seed,policy):
    x=[100]*9
    history=[]
    checkpoints=[]
    for epoch,batch in enumerate(requests(seed)):
        cut=(epoch==1 and policy!="intact") or (epoch==2 and policy=="partition")
        edges=LOCAL if cut else FULL
        links={frozenset(e) for e in edges}
        before=domains(x)
        for i,(a,b,k) in enumerate(batch):
            if not (0<=a<9 and 0<=b<9 and a!=b and 0<k<=x[a]):
                reason="invalid"
            elif frozenset((a,b)) not in links:
                reason="link-down"
            else:
                reason="ok"
                x=[v+k*((j==b)-(j==a)) for j,v in enumerate(x)]
            assert sum(x)==900 and min(x)>=0
            if cut:
                assert domains(x)==before
            history.append(dict(seq=len(history),epoch=epoch,index=i,**{"from":a,"to":b,"amount":k},reason=reason))
        checkpoints.append(dict(epoch=epoch,components=groups(edges),state=x.copy(),domains=domains(x),historyLength=len(history)))
    return dict(seed=seed,policy=policy,history=history,checkpoints=checkpoints)


def main():
    d=json.load(sys.stdin)
    assert d["schema"]=="xpo.014.shevirah.e0" and d["synthetic"] is True and d["authority"]=="NONE"
    assert d["initial"]==[100]*9 and d["local"]==[list(e) for e in LOCAL] and d["bridges"]==[list(e) for e in BRIDGES]
    expected=[run(s,p) for s in SEEDS for p in POLICIES]
    assert d["rows"]==expected
    for i in range(0,9,3):
        a,b,c=expected[i:i+3]
        assert a["checkpoints"][0]==b["checkpoints"][0]==c["checkpoints"][0]
        assert b["history"][:260]==c["history"][:260]
        assert b["checkpoints"][1]==c["checkpoints"][1]
        assert len(b["checkpoints"][2]["components"])==3
        assert len(c["checkpoints"][2]["components"])==1
    c=d["corruption"]
    assert c["seed"]==369
    endpoint=expected[2]["checkpoints"][-1]["state"]
    assert c["expected"]==endpoint
    damaged=endpoint.copy()
    donor=next(i for i,v in enumerate(damaged) if v>0)
    damaged[donor]-=1
    damaged[(donor+1)%9]+=1
    assert c["damaged"]==damaged and sum(damaged)==sum(endpoint) and damaged!=endpoint
    assert c["detectedByEndpointComparison"] is True
    print("Python oracle: 9 trials, 3510 requests, 27 topology checkpoints and corruption fixture verified")


if __name__=="__main__":
    main()

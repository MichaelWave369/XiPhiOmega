"""Independent verifier of XPO-015 reconciliation fixtures."""
import json
import sys

ORIGIN = [100]*9
SEEDS = (369,636,963)
NAMES = ("ordered","reordered","duplicate-delivery","split-delivery","fork","gap",
         "boundary","overspend","wrong-id","recovery")
FIELDS = {"domain","seq","id","from","to","amount"}


def canonical_journals(seed):
    def draw(k):
        nonlocal seed
        seed=(1664525*seed+1013904223) % (2**32)
        return (seed//65536)%k
    result=[]
    for domain in range(3):
        events=[]
        for seq in range(36):
            a=draw(3)
            b=(a+1+draw(2))%3
            events.append(dict(domain=domain,seq=seq,id=f"{domain}:{seq}",
                               **{"from":domain*3+a,"to":domain*3+b},amount=1+draw(3)))
        result.append(events)
    return result


def verify(delivery):
    def reject(reason):
        return dict(accepted=False,reason=reason,state=None,receipts=[])
    if len(delivery)>12 or any(len(j)>128 for j in delivery):
        return reject("envelope")
    ledger={}
    for journal in delivery:
        for e in journal:
            if set(e)!=FIELDS or any(type(e[k]) is not int for k in ("domain","seq","from","to","amount")):
                return reject("event")
            d,s,a,b,k=(e[k] for k in ("domain","seq","from","to","amount"))
            if not (0<=d<3 and 0<=s<128 and e["id"]==f"{d}:{s}" and
                    a//3==b//3==d and a!=b and 1<=k<=900):
                return reject("event")
            key=(d,s)
            if key in ledger and ledger[key]!=e:
                return reject("conflict")
            ledger[key]=e
    x=ORIGIN.copy()
    receipts=[]
    for domain in range(3):
        seqs=sorted(s for d,s in ledger if d==domain)
        for index,seq in enumerate(seqs):
            if seq!=index:
                return reject("gap")
            e=ledger[domain,seq]
            a,b,k=(e[t] for t in ("from","to","amount"))
            if x[a]<k:
                return reject("balance")
            x=[v+k*((i==b)-(i==a)) for i,v in enumerate(x)]
            receipts.append(e)
    assert sum(x)==900 and min(x)>=0
    assert all(sum(x[i:i+3])==300 for i in range(0,9,3))
    return dict(accepted=True,reason="ok",state=x,receipts=receipts)


def variants(j):
    def edit(index, **changes):
        return [[dict(e,**changes) if i==index else e for i,e in enumerate(j[0])],j[1],j[2]]
    return [
        j,
        [list(reversed(a)) for a in reversed(j)],
        j+[j[0]],
        list(reversed([part for a in j for part in (a[:18],a[18:])])),
        j+[[dict(j[0][4],amount=j[0][4]["amount"]+1)]],
        [[e for e in j[0] if e["seq"]!=4],j[1],j[2]],
        edit(0,to=3),
        edit(0,amount=900),
        edit(0,id="wrong"),
    ]


def main():
    d=json.load(sys.stdin)
    assert d["schema"]=="xpo.015.tikkun.e0" and d["synthetic"] is True and d["authority"]=="NONE"
    assert d["origin"]==ORIGIN
    assert [(r["seed"],r["name"]) for r in d["rows"]]==[(s,n) for s in SEEDS for n in NAMES]
    for i,seed in enumerate(SEEDS):
        j=canonical_journals(seed)
        canonical=verify(j)
        assert canonical["accepted"] and len(canonical["receipts"])==108
        for row,delivery,reason in zip(d["rows"][i*10:i*10+9],variants(j),
                                       ["ok"]*4+["conflict","gap","event","balance","event"]):
            assert row["delivery"]==delivery
            expected=verify(delivery)
            assert expected["reason"]==reason and row["out"]==expected
            if expected["accepted"]:
                assert expected==canonical
            else:
                assert expected["state"] is None and not expected["receipts"]
        row=d["rows"][i*10+9]
        x=canonical["state"]
        damaged=x.copy()
        damaged[0]-=1
        damaged[1]+=1
        assert row["damaged"]==damaged and sum(damaged)==900 and damaged!=x
        assert row["reset"]==ORIGIN and row["restored"]==x and row["out"]==canonical
    print("Python oracle: 30 cases; 15 successful reconciliations/recoveries and 15 refusals verified")


if __name__=="__main__":
    main()

"""Independent bounded lineage replay, without importing source implementation."""
import hashlib
import json
import random
import sys

def check(ok,message):
    if not ok:
        raise ValueError(message)

def hash_record(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":"),
                                     allow_nan=False).encode()).hexdigest()

def verify(data):
    check(data["schema"]=="xpo-022-e0","schema")
    cases=data["cases"]
    expected={(p,s) for p in ("uniform","inward","outward") for s in (369,2026,19)}
    check(len(cases)==9 and {(c["policy"],c["seed"]) for c in cases}==expected,"cases")
    for case in cases:
        rng=random.Random(case["seed"])
        initial=[{"id":f"r{i:03d}","parent":None,"balance":rng.randrange(37),
                  "roles":[0,1,2,3,4,5]} for i in range(144)]
        check(case["initial"]==initial,"initial")
        live={x["id"]:x for x in initial}
        seen=set(live)
        tip=hash_record(initial)
        check(len(case["history"])==36,"step count")
        for t,record in enumerate(case["history"]):
            check(record["step"]==t and record["previous"]==tip,"history order")
            selected=record["selected"]
            check(len(selected)==36 and selected==sorted(set(selected)),"selection count")
            check(all(type(i) is int and 0<=i<144 and
                      (i%12-(i//12)//3-t)%4 in (0,3) for i in selected),"eligibility")
            check(len(record["splits"])==3,"split budget")
            for i,receipt in zip(selected[:3],record["splits"]):
                root=f"r{i:03d}"
                candidates=sorted((len(k.split("/")),k) for k in live
                                  if k.split("/")[0]==root and len(k.split("/"))<=6)
                check(bool(candidates),"depth budget")
                identity=candidates[0][1]
                p=live.pop(identity)
                check(receipt["parent"]==p,"parent")
                children=receipt["children"]
                check(len(children)==2,"child count")
                for bit,child in enumerate(children):
                    expected_id=identity+"/"+str(bit)
                    wanted={"id":expected_id,"parent":identity,
                            "balance":(p["balance"]+bit)//2,
                            "roles":[role for index,role in enumerate(p["roles"])
                                     if index%2==bit]}
                    check(child==wanted and expected_id not in seen,"child identity or inheritance")
                    check(type(child["balance"]) is int and
                          all(type(role) is int for role in child["roles"]),"integer types")
                    live[expected_id]=child
                    seen.add(expected_id)
                check(sum(x["balance"] for x in children)==p["balance"],"balance")
                check(sorted(role for x in children for role in x["roles"])==p["roles"],"roles")
            tip=hash_record({k:v for k,v in record.items() if k!="digest"})
            check(record["digest"]==tip,"digest")
        check(len(live)==252 and len(seen)==360,"identity accounting")
        check(case["frontier"]==[live[k] for k in sorted(live)] and case["tip"]==tip,"endpoint")
        total=sum(x["balance"] for x in live.values())
        roles=sum(len(x["roles"]) for x in live.values())
        check(total==sum(x["balance"] for x in initial)==case["total_balance"],"total balance")
        check(roles==864==case["total_roles"],"total roles")
        for i in range(144):
            descendants=[x for k,x in live.items() if k.split("/")[0]==f"r{i:03d}"]
            check(sum(x["balance"] for x in descendants)==initial[i]["balance"],"root balance")
            check(sorted(role for x in descendants for role in x["roles"])==list(range(6)),
                  "root role partition")
    return len(cases)

if __name__=="__main__":
    print("verified",verify(json.load(sys.stdin)),"cases")

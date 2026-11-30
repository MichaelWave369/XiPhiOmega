"""Independent receipt replay: does not import exchange or scheduler.
Checks mask eligibility, reconstructed matching, exact deltas and history.
Does not certify policy selection/ranking or external authenticity.
"""
import hashlib
import json
import sys

def require(condition, message):
    if not condition:
        raise ValueError(message)

def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",",":"),
                                     allow_nan=False).encode()).hexdigest()

def verify(data):
    require(data["schema"]=="xpo-021-e0","schema")
    expected={(p,g,s) for p in ("uniform","inward","outward","gaussian","nested")
              for g in ("local","reflection") for s in (369,2026,19)}
    cases=data["cases"]
    require(len(cases)==len(expected),"case count")
    require({(c["policy"],c["topology"],c["seed"]) for c in cases}==expected,"case IDs")
    for case in cases:
        state=case["initial"][:]
        require(len(state)==144 and all(type(x) is int and 0<=x<=36 for x in state),"initial")
        total=sum(state)
        energy=sum(x*x for x in state)
        require(case["energy_before"]==energy,"initial energy")
        previous=digest(state)
        require(len(case["history"])==36,"steps")
        moved=used_edges=0
        for t,event in enumerate(case["history"]):
            require(event["step"]==t and event["previous"]==previous,"history order")
            active=event["selected"]
            require(len(active)==36 and active==sorted(set(active)),"selection budget")
            require(all(type(i) is int and 0<=i<144 and
                        (i%12-(i//12)//3-t)%4 in (0,3) for i in active),"eligibility")
            # Independently reconstruct greedy matching with ordered candidate scan.
            remaining=set(active)
            wanted=[]
            for i in active:
                if i not in remaining:
                    continue
                valid=[j for j in sorted(remaining) if j!=i and
                       (j==143-i if case["topology"]=="reflection" else
                        abs(i//12-j//12)+abs(i%12-j%12)==1)]
                if valid:
                    j=valid[0]
                    wanted.append([i,j])
                    remaining.difference_update((i,j))
            transfers=event["transfers"]
            require(len(transfers)<=18 and [v[:2] for v in transfers]==wanted,"matching")
            for i,j,q in transfers:
                d=state[i]-state[j]
                require(type(q) is int and abs(q)==min(9,abs(d)//2)
                        and q*d>=0,"transfer rule")
                state[i]-=q
                state[j]+=q
                moved+=abs(q)
            used_edges+=len(transfers)
            next_energy=sum(x*x for x in state)
            require(min(state)>=0 and sum(state)==total and next_energy<=energy,"invariants")
            require(state==event["state"],"replay")
            energy=next_energy
            payload={k:v for k,v in event.items() if k!="digest"}
            previous=digest(payload)
            require(event["digest"]==previous,"event digest")
        require(case["tip"]==previous and case["total"]==total and
                case["energy_after"]==energy and case["moved"]==moved and
                case["used_edges"]==used_edges and case["edge_budget"]==648 and
                case["eligible_slot_steps"]==2592 and case["selected_slot_steps"]==1296,
                "summary")
    return len(cases)

if __name__ == "__main__":
    print("verified",verify(json.load(sys.stdin)),"cases")

"""Evidence oracle using independently replayed XPO-023 baselines.
Does not import the XPO-024 producer or resume implementation.
"""
import hashlib
import json
import sys

def require(ok,msg):
    if not ok:
        raise ValueError(msg)

def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),
                                     allow_nan=False).encode()).hexdigest()

def verify(data,baseline):
    from scripts.verify_nested_activation import verify as verify_baseline
    require(verify_baseline(baseline)==18,"baseline")
    require(data["schema"]=="xpo-024-e0","schema")
    base={(c["topology"],c["policy"],c["seed"]):c for c in baseline["cases"]}
    expected={(g,p,s,t) for g,p in (("local","tile"),("local","region"),("reflection","open"))
              for s in (369,2026,19) for t in (0,1,9,18,27,35,36)}
    seen=set()
    require(len(data["cases"])==63,"count")
    for case in data["cases"]:
        cfg=case["config"]
        key=(cfg["topology"],cfg["policy"],cfg["seed"])
        step=case["step"]
        require(type(step) is int and (*key,step) in expected-seen,"case identity")
        seen.add((*key,step))
        b=base[key]
        # Reconstruct live frontier from independently verified baseline receipts.
        live={x["id"]:x.copy() for x in b["initial"]}
        for event in b["history"][:step]:
            for transfer in event["transfers"]:
                a,z,q=transfer["a"],transfer["b"],transfer["q"]
                live[a]=dict(live[a],balance=live[a]["balance"]-q)
                live[z]=dict(live[z],balance=live[z]["balance"]+q)
            for receipt in event["splits"]:
                del live[receipt["parent"]["id"]]
                live.update((x["id"],x.copy()) for x in receipt["children"])
        tip=b["history"][step-1]["digest"] if step else digest(b["initial"])
        snap=dict(schema="xpo-024-checkpoint",config=cfg,step=step,tip=tip,
                  history=b["history"][:step],frontier=[live[k] for k in sorted(live)])
        require(case["checkpoint"]==snap,"checkpoint replay")
        require(case["pin"]==dict(config=cfg,step=step,tip=tip,checkpoint_digest=digest(snap)),"pin")
        require(case["baseline_tip"]==case["resumed_tip"]==b["tip"] and
                case["endpoint_digest"]==digest(b["frontier"]) and
                case["suffix_steps"]==36-step,"continuation summary")
    require(seen==expected,"missing cases")
    return len(seen)

if __name__=="__main__":
    from pathlib import Path
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    with open(sys.argv[1],encoding="utf-8") as f:
        baseline=json.load(f)
    print("verified",verify(json.load(sys.stdin),baseline),"cases")

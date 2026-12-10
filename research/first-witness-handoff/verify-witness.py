"""XiPhiOmega bounded certificate checker. Uses data only; never runs the producer."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
STREAM = "7a936b44ffa7853d859106c7cab6c67d63d051d28a747934b905245a88454714"
DISCOVERY = "3cdb81cb3fb9308b1177a1319f74154372a7e9da1ccc9377b37c87f916fc8f8c"
SOURCE = "aa0b139fec5f8bc4ec562b0bd1b0e512f6fce75a4a61967d2e23a9bdb207097c"
GENESIS = "0ea4c24a3b0961fccf7d38cf2d8445e24df391bc"
XI = "2a6a86f44f7993d904b040c301b468db91cef951"
I = (0,1,2,3)
T = "abc"

def require(ok, why):
    if not ok:
        raise ValueError(why)

def sha(data):
    return sha256(data).hexdigest()

def encode(data):
    return json.dumps(data, sort_keys=True, separators=(",",":"), allow_nan=False).encode()

def strict_pairs(pairs):
    d = dict(pairs)
    require(len(d)==len(pairs), "duplicate key")
    return d

def parse(data):
    return json.loads(data, object_pairs_hook=strict_pairs)

def pinned(name, digest, cap):
    with (ROOT/name).open("rb") as f:
        data = f.read(cap+1)
    require(len(data)<=cap and sha(data)==digest, "external pin or size")
    obj = parse(data)
    return obj

def unrank(n):
    values = list(I)
    out=[]
    for weight in (6,2,1,1):
        q,n = divmod(n,weight)
        out.append(values.pop(q))
    return tuple(out)

def fixture(idx):
    h = sha256(b"XPO/first-discovery/v1\x00"+bytes.fromhex(STREAM)+idx.to_bytes(2,"big")).digest()
    picks = [unrank((h[i]*256+h[i+1])%24) for i in (0,2,4,6)]
    return dict(zip(T,picks[:3])), picks[3]

def check_word(world, word):
    state=list(I)
    for token in word:
        table = world[token]
        for i in I:
            state[i] = table[state[i]]
    return tuple(state)

def check_row(i, row):
    world, order = fixture(i)
    require(type(row["id"]) is int and row["id"]==i and row["order"]==list(order), "world/order")
    want = [[t,s,world[t][s]] for t in T for s in order[:3]]
    require(row["observations"]==want, "restricted training transcript")
    h = order[-1]
    require(row["holdout"]==[world[t][h] for t in T], "holdout result")
    require(row["holdout_counterfactual_a"]==world["a"][order[0]]!=world["a"][h], "negative holdout control")
    rows = row["programs"]
    require(type(rows) is list and 1<=len(rows)<=24, "certificate size")
    distance={}
    for target, word in rows:
        require(type(target) is list and len(target)==4 and all(type(n) is int for n in target)
                and sorted(target)==list(I), "invalid target")
        target = tuple(target)
        require(target not in distance, "duplicate target")
        require(type(word) is str and len(word)<=23 and all(t in T for t in word), "word format")
        require(check_word(world,word)==target, "path does not reach target")
        distance[target] = len(word)
    require(distance.get(I)==0, "identity distance")
    for p,d in distance.items():
        for t in T:
            w = world[t]
            nxt = (w[p[0]],w[p[1]],w[p[2]],w[p[3]])
            require(nxt in distance,"missing reachable successor")
            require(distance[nxt]<=d+1,"edge lower-bound inequality")
    return len(distance)

def verify(report):
    require(report["schema"]=="xpo.first-discovery-handoff.v1" and report["authority"]=="none","scope or authority")
    require((report["genesis_commit"],report["genesis_pin"],report["stream_sha256"])==(GENESIS,SOURCE,STREAM),"lineage")
    records=report["evidence"]
    require(report["worlds"]==len(records)==369,"coverage")
    require(sha(encode(records))==report["ordered_evidence_sha256"],"ordered evidence digest")
    sizes=Counter(check_row(i,r) for i,r in enumerate(records))
    require({str(k):v for k,v in sizes.items()}==report["group_sizes"],"coverage by state-space size")
    total=sum(k*v for k,v in sizes.items())
    counts=report["counts"]
    for key, expected in [("shortest_programs_verified",total),("training_queries",369*9),("heldout_transitions_verified",369*3)]:
        require(counts[key]==expected,"claim count mismatch")
    return total

def refused(label, call, why, labels):
    try:
        call()
    except ValueError as e:
        require(str(e)==why, label+": wrong refusal: "+str(e))
        labels.append(label)
    else:
        raise RuntimeError(label+": accepted")

def main():
    stream=pinned("stream-replay.json",STREAM,8192)
    require(stream["schema"]=="xpo.first-stream-handoff.v1" and stream["authority"]=="none" and stream["device"]=="cpu","stream scope")
    report=pinned("discovery-replay.json",DISCOVERY,262144)
    require(report["stream_fixture_sha256"]==stream["fixture_sha256"],"stream fixture continuity")
    total=verify(report)
    controls=[]
    refused("external-pin",lambda:pinned("stream-replay.json","0"*64,8192),"external pin or size",controls)
    refused("input-size",lambda:pinned("stream-replay.json",STREAM,32),"external pin or size",controls)
    refused("duplicate-json-key",lambda:parse(b'{"x":1,"x":2}'),"duplicate key",controls)
    def check_mut(mut):
        altered=parse(encode(report))
        mut(altered)
        # Inner digest can be truthfully recomputed; it must not defeat semantic verification.
        altered["ordered_evidence_sha256"]=sha(encode(altered["evidence"]))
        return verify(altered)
    r=next(i for i,x in enumerate(report["evidence"]) if len(x["programs"])==24)
    def drop_target(a):
        a["evidence"][r]["programs"].pop()
    def wrong_holdout(a):
        h=a["evidence"][r]["holdout"]
        h[0]=(h[0]+1)%4
    def wrong_word(a):
        p=a["evidence"][r]["programs"][0]
        nonidentity=next(k for k,v in fixture(r)[0].items() if v!=I)
        p[1]=nonidentity
    def long_word(a):
        p=a["evidence"][r]["programs"][1]
        p[1]+="a"*12
    cases=[
      ("authority",lambda a:a.update(authority="execute"),"scope or authority"),
      ("lineage",lambda a:a.update(genesis_pin="0"*64),"lineage"),
      ("coverage",lambda a:a["evidence"].pop(),"coverage"),
      ("dropped-target",drop_target,"missing reachable successor"),
      ("holdout",wrong_holdout,"holdout result"),
      ("false-path",wrong_word,"path does not reach target"),
      ("nonminimal-path",long_word,"edge lower-bound inequality"),
      ("forged-count",lambda a:a["counts"].update(shortest_programs_verified=0),"claim count mismatch"),
    ]
    for label,mut,why in cases:
        refused(label,lambda:check_mut(mut),why,controls)
    print(encode({"schema":"xpo.first-witness.v1","authority":"none","xi_discovery_head":XI,
       "stream_sha256":STREAM,"discovery_sha256":DISCOVERY,"worlds":369,"heldout_transitions":1107,
       "shortest_programs":total,"closed_edges_checked":3*total,"negative_controls":controls,
       "producer_code_executed":False,"formal_proof_assistant_used":False}).decode())

if __name__=="__main__":
    main()

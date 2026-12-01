"""XPO-030: bounded five-channel state values, not authenticated principals."""
import hashlib
import json
import re
from src.coupled_phase import state as coupled
from src.modular_traversal import decimal

LABEL = re.compile(r"[a-z][a-z0-9_-]{0,31}")
TIP = re.compile(r"[0-9a-f]{64}")
SCHEMA = "xpo-030-observation-v1"

def require(ok):
    if not ok:
        raise ValueError("invalid bounded state")

def label(x):
    return type(x) is str and LABEL.fullmatch(x) is not None

def canonical(x):
    return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False)

def digest(x):
    return hashlib.sha256(canonical(x).encode("ascii")).hexdigest()

def payload(memory,relations,lineage):
    require(type(memory) is dict and len(memory)<=64)
    require(all(label(k) and type(v) is int and -2147483648<=v<=2147483647
                for k,v in memory.items()))
    require(type(relations) is list and len(relations)<=64)
    edges=[]
    for e in relations:
        require(type(e) is list and len(e)==2 and all(label(x) for x in e))
        a,b=e
        require(a!=b)
        edges.append(tuple(sorted((a,b))))
    require(len(set(edges))==len(edges))
    require(type(lineage) is dict and set(lineage)=={"count","tip"})
    decimal(lineage["count"])
    require(type(lineage["tip"]) is str and TIP.fullmatch(lineage["tip"]) is not None)
    return dict(memory=dict(memory),relationships=[list(e) for e in sorted(edges)],
                evidence_lineage=dict(lineage))

def observe(depth,origin,operator,tick,memory,relations,lineage):
    c=coupled(depth,origin,operator,tick)
    content=dict(address=dict(depth=depth,index=c["position"]["address"]),
                 phase=c["normalized_phase"],**payload(memory,relations,lineage))
    return dict(schema=SCHEMA,traversal=c,content=content,commitment=digest(content))

def validate(record):
    require(type(record) is dict and set(record)=={"schema","traversal","content","commitment"})
    try:
        t=record["traversal"]["position"]
        c=record["content"]
        expected=observe(t["depth"],t["origin"],t["operator"],t["tick"],
                         c["memory"],c["relationships"],c["evidence_lineage"])
        require(canonical(record)==canonical(expected))
    except (KeyError,TypeError,AttributeError,OverflowError,RecursionError) as exc:
        raise ValueError("malformed state") from exc
    return expected

def compare(a,b):
    x,y=validate(a)["content"],validate(b)["content"]
    changed=[k for k in ("address","phase","memory","relationships","evidence_lineage")
             if x[k]!=y[k]]
    return dict(address_equal="address" not in changed,
                address_phase_equal=not any(k in changed for k in ("address","phase")),
                complete_state_equal=not changed,changed=changed)

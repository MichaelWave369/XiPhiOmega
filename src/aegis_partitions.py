"""XPO-041: explicit static routing and correlated shard availability."""
from collections import deque
from hashlib import sha256
from src.aegis_graph import fixtures, adjacency, require
from src.aegis_distributed import SCHEMES, B, N, placement, encode, recover, views

RECEIVERS=(0,6,12)
# Physical node IDs, common placement and partition groups across all graphs.
def scenarios():
    return [
        ("healthy",[],[]),
        ("core_loss",list(range(6)),[]),
        ("ring_a_loss",list(range(6,12)),[]),
        ("ring_b_loss",list(range(12,18)),[]),
        ("column_loss",[0,6,12],[]),
        ("three_core_loss",[0,1,2],[]),
        ("isolate_ring_a",[],[list(range(6,12))]),
        ("isolate_ring_b",[],[list(range(12,18))]),
        ("isolate_both_rings",[],[list(range(6,12)),list(range(12,18))]),
        ("split_columns",[],[[v for v in range(18) if v%6<3]]),
        ("mixed_loss_partition",[0,1,2],[list(range(6,12))]),
        ("all_nodes_lost",list(range(18)),[]),
    ]

def cut_edges(g,groups):
    membership=[0]*18
    for i,group in enumerate(groups,1):
        for v in group:membership[v]=i
    return [i for i,(u,v) in enumerate(g["edges"]) if membership[u]!=membership[v]]

def distances(g,receiver,failed,cut):
    require(type(receiver) is int and 0<=receiver<18,"receiver")
    require(type(failed) is list and all(type(v) is int and 0<=v<18 for v in failed)
            and failed==sorted(set(failed)),"failed nodes")
    require(type(cut) is list and all(type(v) is int and 0<=v<len(g["edges"]) for v in cut)
            and cut==sorted(set(cut)),"cut edges")
    d=[None]*18
    if receiver in failed:return d
    a=adjacency(g,removed_vertices=failed,removed_edges=cut)
    d[receiver]=0;q=deque([receiver])
    while q:
        u=q.popleft()
        for v in a[u]:
            if d[v] is None:d[v]=d[u]+1;q.append(v)
    return d

def assess(g,scheme,shards,pin,receiver,failed,cut,owners):
    d=distances(g,receiver,failed,cut)
    destroyed=[i for i,v in enumerate(owners) if v in failed]
    isolated=[i for i,v in enumerate(owners) if v not in failed and d[v] is None]
    reachable=[i for i,v in enumerate(owners) if d[v] is not None]
    require(len(destroyed)+len(isolated)+len(reachable)==N,"slot partition")
    if receiver in failed:
        result=dict(status="RECEIVER_OFFLINE",rank=None,data_hex=None)
    else:
        result=recover([s if i in reachable else None for i,s in enumerate(shards)],scheme,pin)
    return dict(distances=d,destroyed=destroyed,isolated=isolated,reachable=reachable,
                available_payload_bytes=len(reachable)*B,
                remote_payload_bytes=sum(B for i in reachable if d[owners[i]]>0),
                payload_byte_hops=sum(B*d[owners[i]] for i in reachable),
                result=result,views=views(bytes.fromhex(result["data_hex"])) if result["data_hex"] is not None else None)

def experiment():
    payload=bytes(range(84))+bytes(4);pin=sha256(payload).hexdigest()
    owners=placement();graphs=fixtures();cases=[]
    for name,g in graphs.items():
        for scenario,failed,groups in scenarios():
            cut=cut_edges(g,groups)
            for receiver in RECEIVERS:
                for scheme in SCHEMES:
                    row=assess(g,scheme,encode(payload,scheme),pin,receiver,failed,cut,owners)
                    # Healing restores only cut links; failed nodes remain absent.
                    healed=assess(g,scheme,encode(payload,scheme),pin,receiver,failed,[],owners)
                    cases.append(dict(topology=name,scenario=scenario,failed_nodes=failed,
                                      cut_edges=cut,receiver=receiver,scheme=scheme,
                                      before=row,after_healing=healed))
    return dict(schema="xpo-041-e0",authority="NONE",synthetic=True,
                owners=owners,retained_pin=pin,graphs=graphs,cases=cases)

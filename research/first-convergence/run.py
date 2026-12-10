"""Run R0.2–R0.9 gates in order, preserving a deterministic evidence chain."""
import argparse
from fractions import Fraction
from functools import reduce
from itertools import product
from operator import xor,or_
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
import json, random
from formation import Engine,Factor
from pocket import Address, Snapshot, fold
from bridge import FileCache,Gear,accept,canonical,digest,discover,emit,witness_rule
from phimirror import Tape

def need(ok,what):
    if not ok:raise AssertionError(what)

def refused(f):
    try:f()
    except ValueError:return
    raise AssertionError("unexpected admission")

def applies(f,w):
    return reduce(xor,(w[i] for i in f.scope),0)==f.bit

def gaussian(n,fs):
    """Flat packed GF(2) elimination, not the formation hierarchy."""
    pivots={}
    for f in fs.values():
        row=reduce(or_,(1<<i for i in f.scope),0)
        rhs=f.bit
        while row:
            lead=row.bit_length()-1
            if lead not in pivots:
                pivots[lead]=(row,rhs);break
            a,b=pivots[lead];row^=a;rhs^=b
        else:
            if rhs:return 0
    return 1<<(n-len(pivots))

def witness_check(e):
    w=e.witness()
    need((w is None)==(e.count()==0),"witness existence")
    if w is not None:
        need(len(w)==e.n and all(applies(f,w) for f in e.factors.values()),"witness against original factors")
    return digest(bytes(w)) if w is not None else None

class Ledger:
    def __init__(self):self.rows=[]
    def record(self,phase,body):
        row={"phase":phase,"prev":self.rows[-1]["sha256"] if self.rows else "0"*64,"data":body}
        self.rows.append({**row,"sha256":digest(canonical(row))})
    def check(self):
        prev="0"*64
        for row in self.rows:
            need(row["prev"]==prev,"chain link")
            prev=digest(canonical({k:v for k,v in row.items() if k!="sha256"}))
            need(prev==row["sha256"],"chain digest")
        return prev

def run(pin,bench):
    L=Ledger(); rng=random.Random(369)
    snap=Snapshot("first-pocket")
    a=Address.from_ordinal(18,9**18-9)
    need(a.ordinal()==9**18-9 and snap.count()==0,"sparse roundtrip")
    b=snap.updated(a,1-snap.get(a),0)
    need(b.count()==1 and snap.count()==0 and b.get(a)!=snap.get(a),"snapshot isolation")
    refused(lambda:Address("123","other"))
    refused(lambda:b.updated(a,0,0))
    for depth in range(19):
        for _ in range(16):
            i=rng.randrange(9**depth)
            need(Address.from_ordinal(depth,i).ordinal()==i,"address roundtrip")
    rows=[rng.randrange(2) for _ in range(81)]
    cols=[rng.randrange(2) for _ in range(81)]
    square=tuple(tuple(i^j for j in cols) for i in rows)
    border=fold(square)
    need(all(border.cell(i,j)==rows[i]^cols[j] for i,j in product(range(81),repeat=2)),"square oracle")
    bad=[list(r) for r in square];bad[5][13]^=1
    refused(lambda:fold(tuple(tuple(r) for r in bad)))
    L.record("R0.2",{"logical_leaves":str(9**18),"allocated_overrides":1,"tested_addresses":304,"square_cells":6561,"stored_boundary_bits":161,"interior_flip_refused":True})
    count=0
    for n in range(1,9):
        e=Engine(n,{})
        for k in range(18):
            key=str(k%5)
            scope=tuple(sorted(rng.sample(range(n),rng.randint(1,min(n,4)))))
            fact=None if key in e.factors and k%5==0 else Factor(scope,rng.randrange(2))
            e.edit(key,fact,e.revision)
            oracle=sum(all(applies(f,x) for f in e.factors.values()) for x in product((0,1),repeat=n))
            need(oracle==e.count(),"tiny exhaustive parity")
            witness_check(e);count+=1
    small=Engine(4,{},2)
    refused(lambda:small.edit("too-wide",Factor((0,1,2),0),0))
    need(small.count()==16 and small.revision==0 and not small.factors and not any(small.border.values()),"transactional width refusal")
    n=20736
    fs={str(i):Factor((i,i+1),0) for i in range(n-1)}
    fs["ring"]=Factor((0,n-1),0)
    t=perf_counter(); e=Engine(n,fs); bench["ring_initialization_ms"]=(perf_counter()-t)*1000
    measurements=[]
    op=[("initial",None,None,2),("insert parity","parity",Factor((99,7357,18099),0),1),
        ("insert contradiction","different",Factor((111,20202),1),0),
        ("replace contradiction","different",Factor((111,20202),0),1),
        ("remove equality","different",None,1),("remove parity","parity",None,2)]
    for label,key,f,q in op:
        if key:
            t=perf_counter();e.edit(key,f,e.revision);elapsed=(perf_counter()-t)*1000
            measurements.append({"operation":label,"incremental_ms":elapsed})
        need(e.count()==gaussian(n,e.factors)==q,"large exact count")
        if key:
            t=perf_counter(); full=Engine(n,e.factors); measurements[-1]["full_recompute_ms"]=(perf_counter()-t)*1000
            need(full.count()==q,"full-rebuild comparison")
            del full
        L.record("R0.3",{"operation":label,"coordinates":n,"nodes":e.last_nodes,"width":e.last_width,
                         "count":q,"witness_digest":witness_check(e),"tiny_comparisons":count})
    bench["edit_samples"]=measurements
    refused(lambda:e.edit("ring",None,0))
    gear=Gear(10,4); tape=Tape.literal("0.314159265",finite=False)
    trial=gear.execute(tape,1,6,"times")
    need(trial=="256637","typed gear arithmetic")
    refused(lambda:gear.execute(Tape.literal("0.1",12),1,3,"times"))
    L.record("R0.4",{"gear":"bounded multiply","result":trial,"mismatched_base_refused":True,"authority":"none"})
    packet=emit(a,border,0,pin);_,recovered=accept(packet,0,pin,a)
    need(recovered==border,"mesh roundtrip")
    refused(lambda:accept(packet,1,pin,a));refused(lambda:accept(packet,0,"f"*40,a))
    refused(lambda:accept(packet,0,pin,Address("1")));refused(lambda:accept(packet+b" ",0,pin,a))
    L.record("R0.5",{"packet_sha256":digest(packet),"boundary_bits":161,"stale_wrong_source_route_and_noncanonical_refused":True})
    with TemporaryDirectory(prefix="xpo-stream-") as d:
        p=Path(d)/"fixture"; p.write_bytes(packet)
        key=digest(packet); registry={key:(p,len(packet))}
        cold=FileCache(registry,0); shared=FileCache(registry,len(packet))
        for _ in range(4):
            need(cold.get(key)==shared.get(key)==packet,"file backed parity")
        refused(lambda:shared.get("unlisted"))
        p2=Path(d)/"other";p2.write_bytes(b"second-object")
        key2=digest(b"second-object")
        eviction=FileCache({**registry,key2:(p2,13)},len(packet))
        for k in (key,key2,key):eviction.get(k)
        need(eviction.read_bytes==2*len(packet)+13 and eviction.resident==len(packet),"actual eviction and re-read")
        p2.write_bytes(b"forged-bytes!")
        refused(lambda:FileCache({key2:(p2,13)},0).get(key2))
        L.record("R0.6",{"independent_payload_bytes":cold.read_bytes,"shared_payload_bytes":shared.read_bytes,
                          "resident_bytes":shared.resident,"eviction_trace_payload_bytes":eviction.read_bytes,
                          "classification":"application bytes; not physical I/O"})
    train=((1,7,57),(2,11,72),(3,19,63))
    held=((5,23,86),(7,29,96))
    label,m=discover(train,held)
    need((label,m)==("CANDIDATE",4),"bounded discovery")
    need(discover(((0,1,0),),held)[0]=="INSUFFICIENT_EVIDENCE","abstention")
    need(discover(((1,7,999),),held)[0]=="NO_SUPPORTED_RELATION","out of family")
    need(discover(train,((5,23,85),))[0]=="HOLDOUT_CONTRADICTION","wrong holdout")
    L.record("R0.7",{"hypotheses":12,"train":len(train),"held_out":len(held),"candidate":m,"negative_controls":3})
    receipt=witness_rule(m,train,held)
    refused(lambda:witness_rule(5,train,held))
    need(receipt["radius"]==2,"exact halo")
    L.record("R0.8",receipt)
    # One causally linked, bounded end-to-end slice.
    g=Gear(receipt["base"],receipt["m"])
    digits=g.execute(tape,1,6,"times")
    need(digits==str((Fraction(314159265,10**9)*4*10**6).__floor__()%10**6).zfill(6),"end-to-end digit oracle")
    loc=Address.from_ordinal(4,int(digits)%9**4)
    n0=7
    k0=Engine(n0,{str(i):Factor((i,i+1),0) for i in range(n0-1)})
    k0.edit("digit-parity",Factor((0,3,6),int(digits[-1])%2),0)
    need(k0.count()==gaussian(n0,k0.factors)==1,"integrated parity count")
    witness=witness_check(k0)
    msg=emit(loc,fold(((0,1),(1,0))),k0.revision,pin)
    with TemporaryDirectory(prefix="xpo-converge-") as d:
        p=Path(d)/"summary";p.write_bytes(msg);key=digest(msg)
        cache=FileCache({key:(p,len(msg))},len(msg))
        received=cache.get(key);cache.get(key)
        need(accept(received,k0.revision,pin,loc)[0]==loc,"integrated route")
        L.record("R0.9",{"source_pin":pin,"verified_rule":receipt,"route":loc.path,"digit_window":digits,"exact_count":1,
                         "witness_sha256":witness,"payload_bytes":cache.read_bytes,"packet_sha256":key,"authority":"none"})
    head=L.check()
    need(head==L.rows[-1]["sha256"],"verified ledger")
    return {"schema":"xpo.first-convergence.reference.v1","classification":"bounded local CPU reference","events":L.rows,"head":head}

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--pin",required=True);p.add_argument("--out",required=True,type=Path);p.add_argument("--timings",required=True,type=Path);a=p.parse_args()
    data={};result=run(a.pin,data)
    with a.out.open("xb") as f:f.write(canonical(result)+b"\n")
    with a.timings.open("xb") as f:f.write(canonical(data)+b"\n")
    print(result["head"])

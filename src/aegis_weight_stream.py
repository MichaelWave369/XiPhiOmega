"""XPO-044: protected file-backed CPU weight streaming; no partial output."""
from collections import OrderedDict
from hashlib import sha256
from pathlib import Path
import struct
import tempfile
from src.aegis_graph import require
from src import aegis_distributed as rs
from src import aegis_nested as nested
from src import weight_streaming as weights

STRIPES=72
PAYLOAD=64
CAPACITY=12
SCHEMES=("rs","nested")
SCENARIOS=("healthy","single_erasure","domain_erasure","unrecoverable","corrupt","alternate")
WORKLOADS=("sequential","plus37","shift")

def geometry(scheme):
    require(scheme in SCHEMES,"scheme")
    return (39,4,88) if scheme=="rs" else (104,1,84)

def padded(raw,scheme):
    return raw+bytes(geometry(scheme)[2]-PAYLOAD)

def encode(raw,scheme):
    p=padded(raw,scheme)
    return b"".join(rs.encode(p,"rs")) if scheme=="rs" else bytes(nested.encode(p,"nested"))

def erasures(scheme,scenario,i):
    n,_,_=geometry(scheme)
    if scenario=="single_erasure":return {i%n}
    if i==5 and scenario=="domain_erasure":return set(range(17 if scheme=="rs" else 13))
    if i==5 and scenario=="unrecoverable":return set(range(18)) if scheme=="rs" else {0,1,13,14}
    return set()

def prepare(source,destination,scheme,scenario):
    require(scenario in SCENARIOS,"scenario")
    raw=Path(source).read_bytes()
    require(len(raw)==STRIPES*PAYLOAD,"source length")
    pins=[]
    with open(destination,"wb") as f:
        for i in range(STRIPES):
            stripe=raw[i*PAYLOAD:(i+1)*PAYLOAD]
            pins.append(sha256(padded(stripe,scheme)).hexdigest())
            if i==5 and scenario=="alternate":
                stripe=bytes([stripe[0]^1])+stripe[1:]
            encoded=bytearray(encode(stripe,scheme))
            if i==5 and scenario=="corrupt":encoded[0]^=1
            f.write(encoded)
    return dict(source_sha256=sha256(raw).hexdigest(),
                encoded_sha256=sha256(Path(destination).read_bytes()).hexdigest(),
                pins=pins)

def decode(observed,scheme,pin):
    result=rs.recover(observed,"rs",pin) if scheme=="rs" else nested.recover(
        [None if s is None else s[0] for s in observed],"nested",pin)
    if result["status"]!="RECOVERED":return result["status"],None
    p=bytes.fromhex(result["data_hex"])
    require(len(p)==geometry(scheme)[2] and p[PAYLOAD:]==bytes(len(p)-PAYLOAD),"stripe padding")
    return "RECOVERED",p[:PAYLOAD]

def run(path,scheme,scenario,pins,seed,workload):
    n,b,_=geometry(scheme)
    require(scenario in SCENARIOS and seed in weights.SEEDS and workload in WORKLOADS,"configuration")
    require(type(pins) is list and len(pins)==STRIPES and all(type(p) is str and len(p)==64
            and all(c in "0123456789abcdef" for c in p) for p in pins),"retained stripe pins")
    cache=OrderedDict()
    stats=dict(hits=0,misses=0,read_bytes=0,read_calls=0,peak_payload_bytes=0,completed_tiles=0)
    outputs=[];receipts=[];failure=None
    with open(path,"rb",buffering=0) as f:
        require(f.seek(0,2)==STRIPES*n*b,"encoded file length")
        for p in range(weights.PASSES):
            x=weights.vector(seed,p);y=[0]*weights.DIM
            for t in range(weights.BLOCKS):
                tile=weights.address(0,weights.stride(workload,p),t,weights.BLOCKS)
                stripe=tile//2
                if stripe in cache:
                    stats["hits"]+=1
                    cache.move_to_end(stripe)
                else:
                    stats["misses"]+=1
                    missing=erasures(scheme,scenario,stripe)
                    observed=[]
                    for slot in range(n):
                        if slot in missing:observed.append(None);continue
                        f.seek((stripe*n+slot)*b)
                        data=f.read(b)
                        require(len(data)==b,"short encoded read")
                        observed.append(data);stats["read_bytes"]+=b;stats["read_calls"]+=1
                    status,raw=decode(observed,scheme,pins[stripe])
                    receipts.append(dict(pass_index=p,tile=tile,stripe=stripe,
                                         erased=sorted(missing),status=status))
                    if raw is None:
                        failure=dict(pass_index=p,tile=tile,stripe=stripe,status=status)
                        break
                    if len(cache)==CAPACITY:cache.popitem(last=False)
                    cache[stripe]=raw
                    stats["peak_payload_bytes"]=max(stats["peak_payload_bytes"],len(cache)*PAYLOAD)
                raw=cache[stripe][(tile%2)*32:(tile%2+1)*32]
                values=struct.unpack("<16h",raw)
                br,bc=divmod(tile,12)
                for r in range(4):
                    y[br*4+r]+=sum(values[4*r+c]*x[bc*4+c] for c in range(4))
                stats["completed_tiles"]+=1
            if failure is not None:break
            outputs.append(y)
    return dict(status="REFUSED" if failure is not None else "COMPLETE",
                failure=failure,outputs=None if failure is not None else outputs,
                stats=stats,receipts=receipts)

def experiment():
    cases=[]
    with tempfile.TemporaryDirectory() as folder:
        source=Path(folder)/"weights.bin";destination=Path(folder)/"protected.bin"
        for seed in weights.SEEDS:
            weights.write_weights(source,seed)
            for scheme in SCHEMES:
                for scenario in SCENARIOS:
                    manifest=prepare(source,destination,scheme,scenario)
                    for workload in WORKLOADS:
                        result=run(destination,scheme,scenario,manifest["pins"],seed,workload)
                        cases.append(dict(seed=seed,scheme=scheme,scenario=scenario,workload=workload,
                                          manifest=manifest,result=result))
    return dict(schema="xpo-044-e0",authority="NONE",synthetic=True,
                stripe_payload_bytes=PAYLOAD,stripes=STRIPES,capacity_stripes=CAPACITY,cases=cases)

"""XPO-040: bounded classical shard placement and known-erasure recovery."""
from hashlib import sha256
from itertools import combinations
from src.aegis_cycle_code import CycleCode
from src.aegis_graph import require

K,N,B=22,39,4
SCHEMES=("cycle","xor","replication","rs")
# GF(256), primitive polynomial x^8+x^4+x^3+x^2+1 (0x11d).
EXP=[0]*510
LOG=[0]*256
x=1
for i in range(255):
    EXP[i]=x;LOG[x]=i
    x<<=1
    if x&256:x^=0x11d
for i in range(255,510):EXP[i]=EXP[i-255]

def mul(a,b):return EXP[LOG[a]+LOG[b]] if a and b else 0
def inv(a):
    require(a!=0,"zero inverse")
    return EXP[255-LOG[a]]

def matrices():
    c=CycleCode()
    eye=[[int(i==j) for j in range(K)] for i in range(K)]
    cycle=[[int(b>>i&1) for b in c.basis] for i in range(N)]
    xor=eye+[[int(j%17==i) for j in range(K)] for i in range(17)]
    replication=eye+eye[:17]
    rs=eye[:]
    for a in range(K+1,N+1):
        row=[]
        for j in range(1,K+1):
            numerator=denominator=1
            for h in range(1,K+1):
                if j!=h:
                    numerator=mul(numerator,a^h)
                    denominator=mul(denominator,j^h)
            row.append(mul(numerator,inv(denominator)))
        rs.append(row)
    return dict(cycle=cycle,xor=xor,replication=replication,rs=rs)

MATRICES=matrices()

def placement():
    # Edge-index slots assigned to one incident endpoint; balance by current load.
    loads=[0]*18;owners=[]
    for u,v in CycleCode().edges:
        owner=min((u,v),key=lambda i:(loads[i],i))
        owners.append(owner);loads[owner]+=1
    return owners

def encode(data,scheme):
    require(type(data) is bytes and len(data)==K*B and scheme in SCHEMES,"payload/scheme")
    rows=MATRICES[scheme];result=[]
    for row in rows:
        block=bytearray(B)
        for j,a in enumerate(row):
            for b in range(B):block[b]^=mul(a,data[j*B+b])
        result.append(bytes(block))
    return result

def recover(observed,scheme,pin):
    require(scheme in SCHEMES and type(observed) is list and len(observed)==N
            and all(s is None or type(s) is bytes and len(s)==B for s in observed),"shard input")
    require(type(pin) is str and len(pin)==64 and all(c in "0123456789abcdef" for c in pin),"retained pin")
    rows=[list(a)+list(s) for a,s in zip(MATRICES[scheme],observed) if s is not None]
    pivot=0
    for col in range(K):
        found=next((i for i in range(pivot,len(rows)) if rows[i][col]),None)
        if found is None:continue
        rows[pivot],rows[found]=rows[found],rows[pivot]
        factor=inv(rows[pivot][col])
        rows[pivot]=[mul(v,factor) for v in rows[pivot]]
        for i,r in enumerate(rows):
            if i!=pivot and r[col]:
                factor=r[col]
                rows[i]=[v^mul(factor,w) for v,w in zip(r,rows[pivot])]
        pivot+=1
    inconsistent=any(not any(r[:K]) and any(r[K:]) for r in rows)
    status="INCONSISTENT" if inconsistent else "AMBIGUOUS" if pivot<K else "RECOVERED"
    data=None
    if status=="RECOVERED":
        candidate=bytes(v for r in rows[:K] for v in r[K:])
        if sha256(candidate).hexdigest()==pin:data=candidate.hex()
        else:status="PIN_MISMATCH"
    return dict(status=status,rank=pivot,data_hex=data)

def views(data):
    require(type(data) is bytes and len(data)==88 and data[84:]==bytes(4),"symbol fixture padding")
    # Modern synthetic views, not a historical letter extraction.
    return dict(row_major=list(data[:84]),
                column_major=[data[r*12+c] for c in range(12) for r in range(7)],
                window=[data[r*12+c] for r in range(1,5) for c in range(4,7)])

def experiment():
    payload=bytes(range(84))+bytes(4)
    pin=sha256(payload).hexdigest()
    owners=placement();cases=[];controls=[];encoded={}
    failures=[()]+[(v,) for v in range(18)]+list(combinations(range(18),2))
    for scheme in SCHEMES:
        shards=encode(payload,scheme)
        encoded[scheme]=[s.hex() for s in shards]
        for failed in failures:
            erased=[i for i,v in enumerate(owners) if v in failed]
            observed=[None if i in erased else s for i,s in enumerate(shards)]
            result=recover(observed,scheme,pin)
            cases.append(dict(scheme=scheme,failed_nodes=list(failed),erased_slots=erased,
                              read_bytes=(N-len(erased))*B,result=result,
                              views=views(bytes.fromhex(result["data_hex"])) if result["data_hex"] is not None else None))
        for name,observed in [("all_erased",[None]*N),
            ("alternate_valid_payload",encode(bytes([255])+payload[1:],scheme))]:
            controls.append(dict(scheme=scheme,name=name,result=recover(observed,scheme,pin)))
    return dict(schema="xpo-040-e0",authority="NONE",synthetic=True,shape=[7,12],
                data_shards=K,total_shards=N,shard_bytes=B,owners=owners,
                payload_hex=payload.hex(),retained_pin=pin,encoded=encoded,
                cases=cases,controls=controls)

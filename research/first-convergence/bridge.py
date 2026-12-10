"""Pure local adapters; not a claim of compatibility with deployed upstream APIs."""
from collections import OrderedDict
from dataclasses import dataclass
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
from pocket import Address, Boundary, SPACE
from phimirror import Tape, block, halo

def canonical(data):
    return json.dumps(data,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode()

def digest(blob):return sha256(blob).hexdigest()

def samples_ok(seq):
    if type(seq) is not tuple or not 1<=len(seq)<=64:raise ValueError("observation budget")
    if any(type(s) is not tuple or len(s)!=3 or any(type(x) is not int or not 0<=x<=1_000_000 for x in s) or s[1]==0 for s in seq):
        raise ValueError("malformed observation")

def discover(train,holdout):
    """Observation (n,d,z) means floor(100*m*n/d)==z. Search m=1..12 only."""
    samples_ok(train);samples_ok(holdout)
    if {Fraction(n,d) for n,d,_ in train}&{Fraction(n,d) for n,d,_ in holdout}:
        raise ValueError("overlapping observation sets")
    survivors=[m for m in range(1,13) if all(100*m*n//d==z for n,d,z in train)]
    if not survivors:return "NO_SUPPORTED_RELATION",None
    if len(survivors)>1:return "INSUFFICIENT_EVIDENCE",None
    m=survivors[0]
    if not all(100*m*n//d==z for n,d,z in holdout):return "HOLDOUT_CONTRADICTION",None
    return "CANDIDATE",m

def witness_rule(m,train,holdout,b=10):
    """Separate rational verifier: requires one uniquely supported training rule."""
    samples_ok(train);samples_ok(holdout)
    if type(m) is not int or not 1<=m<=12:
        raise ValueError("unsupported hypothesis")
    if {Fraction(n,d) for n,d,_ in train}&{Fraction(n,d) for n,d,_ in holdout}:
        raise ValueError("overlapping observation sets")
    def agrees(k,rows):
        return all(Fraction(z)<=Fraction(100*n,d)*k<Fraction(z+1) for n,d,z in rows)
    if [k for k in range(1,13) if agrees(k,train)]!=[m] or not agrees(m,holdout):
        raise ValueError("unverified or underdetermined hypothesis")
    r=halo(b,m)
    return {"kind":"checked-multiplier","m":m,"base":b,"radius":r,
            "observations_sha256":digest(canonical([train,holdout])),"authority":"none"}

@dataclass(frozen=True)
class Gear:
    base:int
    m:int
    def __post_init__(self):halo(self.base,self.m)
    def execute(self,tape,start,length,direction):
        if not isinstance(tape,Tape) or tape.base!=self.base:raise ValueError("gear/base mismatch")
        return block(tape,self.m,start,length,direction)

def emit(a,b,revision,source):
    if not isinstance(a,Address) or not isinstance(b,Boundary) or type(revision) is not int or not 0<=revision<=1_000_000:
        raise ValueError("invalid summary")
    if type(source) is not str or len(source)!=40 or any(c not in "0123456789abcdef" for c in source):
        raise ValueError("source pin required")
    packet={"schema":"xpo.first-convergence.mesh.v1","namespace":SPACE,"path":a.path,"revision":revision,
            "source":source,"top":list(b.top),"left":list(b.left),"authority":"none"}
    return canonical({"payload":packet,"sha256":digest(canonical(packet))})

def accept(blob,revision,source,expected_address):
    if type(blob) is not bytes or len(blob)>4096 or not isinstance(expected_address,Address):
        raise ValueError("invalid envelope budget")
    try:
        x=json.loads(blob)
        p=x["payload"]
        a=Address(p["path"],p["namespace"])
        b=Boundary(tuple(p["top"]),tuple(p["left"]))
        if a!=expected_address or type(p["revision"]) is not int or p["revision"]!=revision:
            raise ValueError("wrong route or stale revision")
        if emit(a,b,revision,source)!=blob:
            raise ValueError("unexpected fields, source or integrity")
        return a,b
    except (TypeError,KeyError,RecursionError) as e:raise ValueError("malformed envelope") from e

class FileCache:
    """Read known immutable fixture objects; measured bytes are application payload, not disk activity."""
    def __init__(self,objects,budget):
        if type(budget) is not int or not 0<=budget<=1<<20 or len(objects)>32:raise ValueError("cache budget")
        self.objects=dict(objects);self.budget=budget
        self.read_bytes=self.resident=0;self.lru=OrderedDict()
    def get(self,key):
        if key in self.lru:
            self.lru.move_to_end(key)
            return self.lru[key]
        if key not in self.objects:raise ValueError("not an authorized fixture object")
        p,n=self.objects[key]
        if type(n) is not int or not 1<=n<=65536:raise ValueError("object budget")
        p=Path(p)
        if p.is_symlink() or not p.is_file():raise ValueError("object unavailable")
        with p.open("rb") as file:
            data=file.read(n+1)
        self.read_bytes+=len(data)
        if len(data)!=n or digest(data)!=key:raise ValueError("object size or digest mismatch")
        if n<=self.budget:
            while self.resident+n>self.budget:
                _,old=self.lru.popitem(last=False);self.resident-=len(old)
            self.lru[key]=data;self.resident+=n
        return data

"""XPO-026: real binary block reads and exact CPU matrix-vector computation."""
import io
import math
import struct
import tempfile
from collections import OrderedDict
from pathlib import Path

SIDE=12
TILE=4
DIM=SIDE*TILE
BLOCKS=SIDE*SIDE
BLOCK_BYTES=32
CANONICAL=20736
OPERATORS=(1,37,-37,73,-73)
WORKLOADS=("sequential","plus37","minus37","plus73","minus73","shift")
POLICIES=("lru","adaptive")
CAPACITIES=(12,72)
SEEDS=(369,19)
PASSES=3
PREFETCH_LIMIT=36

def address(start,k,t,n=CANONICAL):
    if any(type(x) is not int for x in (start,k,t,n)) or n<=0 or not 0<=start<n or t<0:
        raise ValueError("invalid traversal")
    return (start+k*t)%n

def period(k,n=CANONICAL):
    if type(k) is not int or type(n) is not int or n<=0:
        raise ValueError("invalid cycle")
    return n//math.gcd(k,n)

def weight(seed,r,c):
    return ((seed+17*r+31*c+3*r*c)%63)-31

def vector(seed,p):
    return tuple(((seed+11*j+7*p)%19)-9 for j in range(DIM))

def write_weights(path,seed):
    with open(path,"wb") as f:
        for i in range(BLOCKS):
            br,bc=divmod(i,SIDE)
            f.write(struct.pack("<16h",*(weight(seed,br*TILE+r,bc*TILE+c)
                    for r in range(TILE) for c in range(TILE))))

def dense(seed,p):
    x=vector(seed,p)
    return [sum(weight(seed,r,c)*x[c] for c in range(DIM)) for r in range(DIM)]

def stride(workload,p):
    if workload=="shift":
        return (37,-73,1)[p]
    return {"sequential":1,"plus37":37,"minus37":-37,
            "plus73":73,"minus73":-73}[workload]

class BlockCache:
    def __init__(self,source,capacity):
        self.source=source
        self.capacity=capacity
        self.blocks=OrderedDict()
        self.pending=set()
        self.stats=dict(hits=0,demand_reads=0,prefetch_reads=0,
                        useful_prefetch=0,wasted_prefetch=0,peak_payload_bytes=0)

    def access(self,i,prefetch=False):
        if i in self.blocks:
            if prefetch:
                raise ValueError("redundant prefetch")
            self.stats["hits"]+=1
            if i in self.pending:
                self.pending.remove(i)
                self.stats["useful_prefetch"]+=1
            self.blocks.move_to_end(i)
            return self.blocks[i],dict(kind="hit",id=i,evicted=None)
        victim=None
        if len(self.blocks)==self.capacity:
            victim,_=self.blocks.popitem(last=False)
            if victim in self.pending:
                self.pending.remove(victim)
                self.stats["wasted_prefetch"]+=1
        self.source.seek(i*BLOCK_BYTES)
        raw=self.source.read(BLOCK_BYTES)
        if len(raw)!=BLOCK_BYTES:
            raise ValueError("truncated weight block")
        self.blocks[i]=raw
        kind="prefetch" if prefetch else "demand"
        self.stats[kind+"_reads"]+=1
        if prefetch: self.pending.add(i)
        self.stats["peak_payload_bytes"]=max(self.stats["peak_payload_bytes"],
                                               len(self.blocks)*BLOCK_BYTES)
        return raw,dict(kind=kind,id=i,evicted=victim)

def run(path,seed,workload,policy,capacity):
    if (seed not in SEEDS or workload not in WORKLOADS or policy not in POLICIES
            or type(capacity) is not int or not 1<=capacity<=BLOCKS):
        raise ValueError("invalid configuration")
    records=[]
    with open(path,"rb",buffering=0) as f:
        f.seek(0,2)
        if f.tell()!=BLOCKS*BLOCK_BYTES:
            raise ValueError("invalid weight file length")
        cache=BlockCache(f,capacity)
        for p in range(PASSES):
            x=vector(seed,p)
            y=[0]*DIM
            previous=None
            last_delta=None
            prefetches=0
            ops=[]
            for t in range(BLOCKS):
                i=address(0,stride(workload,p),t,BLOCKS)
                raw,event=cache.access(i)
                ops.append(event)
                values=struct.unpack("<16h",raw)
                br,bc=divmod(i,SIDE)
                for r in range(TILE):
                    y[br*TILE+r]+=sum(values[r*TILE+c]*x[bc*TILE+c] for c in range(TILE))
                # Only the observed address stream informs the predictor.
                delta=None if previous is None else (i-previous)%BLOCKS
                if (policy=="adaptive" and t+1<BLOCKS and delta is not None
                        and delta==last_delta and prefetches<PREFETCH_LIMIT):
                    guess=(i+delta)%BLOCKS
                    if guess not in cache.blocks:
                        _,event=cache.access(guess,True)
                        ops.append(event)
                        prefetches+=1
                previous,last_delta=i,delta
            records.append(dict(pass_index=p,output=y,ops=ops,prefetches=prefetches))
    stats=dict(cache.stats,pending_prefetch=len(cache.pending))
    stats["read_bytes"]=(stats["demand_reads"]+stats["prefetch_reads"])*BLOCK_BYTES
    return dict(seed=seed,workload=workload,policy=policy,capacity_blocks=capacity,
                passes=records,stats=stats)

def experiment():
    cases=[]
    with tempfile.TemporaryDirectory() as folder:
        path=Path(folder)/"weights.bin"
        for seed in SEEDS:
            write_weights(path,seed)
            for w in WORKLOADS:
                for c in CAPACITIES:
                    for p in POLICIES:
                        result=run(path,seed,w,p,c)
                        if any(row["output"]!=dense(seed,row["pass_index"])
                               for row in result["passes"]):
                            raise ValueError("dense parity mismatch")
                        cases.append(result)
    return dict(schema="xpo-026-e0",block_bytes=BLOCK_BYTES,dimension=DIM,
                canonical_periods=[dict(k=k,period=period(k)) for k in OPERATORS],
                cases=cases)

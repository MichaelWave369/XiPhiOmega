"""Sparse nine-way map, and exact XOR-square residual contract."""
from dataclasses import dataclass
from hashlib import sha256

SPACE="xpo.first-convergence.pocket9.v1"
MAX_DEPTH=18

@dataclass(frozen=True)
class Address:
    path: str
    namespace: str=SPACE
    def __post_init__(self):
        if self.namespace!=SPACE or type(self.path) is not str or len(self.path)>MAX_DEPTH or any(c not in "012345678" for c in self.path):
            raise ValueError("not a Pocket9 address")
    @classmethod
    def from_ordinal(cls,depth,index):
        if type(depth) is not int or not 0<=depth<=MAX_DEPTH or type(index) is not int or not 0<=index<9**depth:
            raise ValueError("ordinal outside exact address space")
        s=""
        for _ in range(depth):index,d=divmod(index,9);s=str(d)+s
        return cls(s)
    def ordinal(self):return int(self.path or "0",9)

class Snapshot:
    def __init__(self,seed):
        if type(seed) is not str or not 1<=len(seed)<=64 or not seed.isascii():raise ValueError("invalid seed")
        self.seed=seed;self.revision=0;self._rows={}
    def get(self,a):
        if not isinstance(a,Address):raise ValueError("address required")
        return self._rows.get(a.path,sha256(f"{SPACE}:{self.seed}:{a.path}".encode()).digest()[0]&1)
    def updated(self,a,bit,expected):
        if not isinstance(a,Address) or type(bit) is not int or bit not in (0,1) or type(expected) is not int or expected!=self.revision:
            raise ValueError("invalid or stale snapshot update")
        if len(self._rows)>=4096 and a.path not in self._rows:raise ValueError("sparse budget")
        out=Snapshot(self.seed);out.revision=self.revision+1;out._rows={**self._rows,a.path:bit}
        return out
    def count(self):return len(self._rows)

@dataclass(frozen=True)
class Boundary:
    top: tuple
    left: tuple  # Excludes top-left, stored exactly once.
    def __post_init__(self):
        if (type(self.top) is not tuple or type(self.left) is not tuple or not 1<=len(self.top)<=128
            or len(self.top)!=1+len(self.left)
            or any(type(v) is not int or v not in (0,1) for v in self.top+self.left)):
            raise ValueError("invalid XOR square boundary")
    def cell(self,i,j):
        if type(i) is not int or type(j) is not int or not 0<=i<len(self.top) or not 0<=j<len(self.top):
            raise ValueError("position exceeds square")
        return self.top[j] if i==0 else self.left[i-1]^self.top[j]^self.top[0]

def fold(grid):
    if type(grid) is not tuple or not 1<=len(grid)<=128 or any(type(r) is not tuple or len(r)!=len(grid) for r in grid):
        raise ValueError("invalid square")
    b=Boundary(grid[0],tuple(r[0] for r in grid[1:]))
    if any(type(x) is not int or x!=b.cell(i,j) for i,r in enumerate(grid) for j,x in enumerate(r)):
        raise ValueError("interior needs residual; lossless fold refused")
    return b

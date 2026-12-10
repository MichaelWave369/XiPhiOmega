"""Exact Boolean parity factors on a fixed balanced interval tree."""
from collections import Counter
from dataclasses import dataclass
from itertools import product

@dataclass(frozen=True)
class Factor:
    scope: tuple
    bit: int

def validate(f,n):
    if (not isinstance(f,Factor) or type(f.scope) is not tuple or not 1<=len(f.scope)<=8
        or any(type(x) is not int or not 0<=x<n for x in f.scope)
        or tuple(sorted(set(f.scope)))!=f.scope or type(f.bit) is not int or f.bit not in (0,1)):
        raise ValueError("invalid parity factor")

class Engine:
    def __init__(self,n,factors,cap=10):
        if type(n) is not int or not 1<=n<=20736 or type(cap) is not int or not 1<=cap<=10:
            raise ValueError("invalid coordinate or width budget")
        self.n,self.cap=n,cap
        self.paths=[None]*n
        self.nodes={}
        self.owned={}
        self.border={}
        self.factors={}
        self.cache={}
        self.revision=0
        def build(lo,hi,i,anc):
            anc=anc+(i,)
            kids=(2*i,2*i+1) if hi-lo>1 else ()
            self.nodes[i]=(lo,kids)
            if kids:
                mid=(lo+hi)//2
                build(lo,mid,kids[0],anc);build(mid,hi,kids[1],anc)
            else:self.paths[lo]=anc
            self.owned[i]={};self.border[i]=Counter()
        build(0,n,1,())
        if type(factors) is not dict or len(factors)>32768: raise ValueError("factor budget")
        for key,f in factors.items():
            self._key(key);validate(f,n);self._index(key,f,1);self.factors[key]=f
        self._refresh(self.nodes)
    @staticmethod
    def _key(key):
        if type(key) is not str or not 1<=len(key)<=80: raise ValueError("invalid factor ID")
    def _index(self,key,f,step):
        paths=[self.paths[x] for x in f.scope]
        owner=next(seq[0] for seq in reversed(list(zip(*paths))) if len(set(seq))==1)
        if step==1:self.owned[owner][key]=f
        else:del self.owned[owner][key]
        changed=set()
        for x,path in zip(f.scope,paths):
            changed.update(path)
            for i in path[path.index(owner)+1:]:
                boundary=self.border[i];boundary[x]+=step
                if not boundary[x]:del boundary[x]
        return changed
    def _refresh(self,changed):
        staged={}
        for i in sorted(changed,reverse=True):
            lo,kids=self.nodes[i]
            child=[staged[j] if j in staged else self.cache[j] for j in kids]
            boundary=tuple(sorted(self.border[i]))
            factors=tuple(self.owned[i].values())
            bag=set(boundary)
            if not kids:bag.add(lo)
            for b,*_ in child:bag.update(b)
            for f in factors:bag.update(f.scope)
            if len(bag)>self.cap:raise ValueError("merge width exceeded; edit refused")
            bag=tuple(sorted(bag));pos={x:j for j,x in enumerate(bag)}
            outer=tuple(pos[x] for x in boundary)
            sub=[tuple(pos[x] for x in e[0]) for e in child]
            predicates=[(tuple(pos[x] for x in f.scope),f.bit) for f in factors]
            count={};first={}
            for values in product((0,1),repeat=len(bag)):
                if any(sum(values[j] for j in idx)%2!=parity for idx,parity in predicates):continue
                amount=1
                for e,idx in zip(child,sub):
                    amount*=e[1].get(tuple(values[j] for j in idx),0)
                    if not amount:break
                if amount:
                    key=tuple(values[j] for j in outer)
                    count[key]=count.get(key,0)+amount
                    first.setdefault(key,values)
            staged[i]=(boundary,count,bag,first)
        self.cache.update(staged)
        self.last_nodes=len(staged)
        self.last_width=max((len(e[2]) for e in staged.values()),default=0)
    def edit(self,key,new,expected):
        self._key(key)
        if type(expected) is not int or expected!=self.revision:raise ValueError("stale revision")
        old=self.factors.get(key)
        if new is None and old is None:raise ValueError("missing factor")
        if new is not None:
            validate(new,self.n)
            if old is None and len(self.factors)>=32768:raise ValueError("factor budget")
        changed=set()
        if old is not None:changed.update(self._index(key,old,-1))
        if new is not None:changed.update(self._index(key,new,1))
        try:self._refresh(changed)
        except ValueError:
            if new is not None:self._index(key,new,-1)
            if old is not None:self._index(key,old,1)
            raise
        if new is None:del self.factors[key]
        else:self.factors[key]=new
        self.revision+=1
    def count(self):return self.cache[1][1].get((),0)
    def witness(self):
        if not self.count():return None
        result=[None]*self.n
        def descend(i,key):
            _,_,bag,chosen=self.cache[i]
            values=dict(zip(bag,chosen[key]))
            lo,kids=self.nodes[i]
            if not kids:result[lo]=values[lo]
            for j in kids:descend(j,tuple(values[x] for x in self.cache[j][0]))
        descend(1,())
        return result

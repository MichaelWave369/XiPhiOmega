"""XPO-038: classical binary cycle code in the unchanged XPO-037 edge order."""
from collections import deque
import hashlib
from itertools import combinations
import json
from src.aegis_graph import fixtures,adjacency,require


def bits(mask,width):return ''.join(str((mask>>i)&1) for i in range(width))


def parse_bits(value,width):
    require(type(value) is str and len(value)==width and set(value)<=set('01'),'canonical fixed-width binary word')
    return sum((c=='1')<<i for i,c in enumerate(value))


def rank(rows,width):
    require(type(width) is int and 1<=width<=276 and type(rows) is list and len(rows)<=276,'matrix bound')
    require(all(type(r) is int and 0<=r<1<<width for r in rows),'binary row bound')
    work=rows[:];pivot=0
    for column in range(width):
        found=next((i for i in range(pivot,len(work)) if work[i]>>column&1),None)
        if found is None:continue
        work[pivot],work[found]=work[found],work[pivot]
        for i in range(len(work)):
            if i!=pivot and work[i]>>column&1:work[i]^=work[pivot]
        pivot+=1
    return pivot


class CycleCode:
    def __init__(self):
        self.graph=fixtures()['aegis'];self.n=18;self.length=39
        self.edges=self.graph['edges'];self.edge_index={tuple(e):i for i,e in enumerate(self.edges)}
        self.rows=[sum(1<<i for i,e in enumerate(self.edges) if v in e) for v in range(self.n)]
        a=adjacency(self.graph);parent=[None]*self.n;parent[0]=0;parent_edge=[None]*self.n;q=deque([0])
        while q:
            u=q.popleft()
            for v in a[u]:
                if parent[v] is None:parent[v]=u;parent_edge[v]=self.edge_index[tuple(sorted((u,v)))];q.append(v)
        self.tree=sorted(parent_edge[1:]);self.chords=[i for i in range(self.length) if i not in self.tree]
        self.basis=[]
        for edge in self.chords:
            u,v=self.edges[edge];mask=1<<edge
            # XOR root paths; their common prefix cancels over GF(2).
            for start in (u,v):
                while start!=0:mask^=1<<parent_edge[start];start=parent[start]
            self.basis.append(mask)
        self.incidence_rank=rank(self.rows,self.length);self.dimension=len(self.chords)
        require(self.incidence_rank==17 and self.dimension==22 and rank(self.basis,self.length)==22,'canonical cycle dimension')
        require(all(self.syndrome(bits(b,self.length))=='0'*self.n for b in self.basis),'cycle basis parity')

    def syndrome(self,word):
        mask=parse_bits(word,self.length)
        return ''.join(str((row&mask).bit_count()%2) for row in self.rows)

    def encode(self,message):
        value=parse_bits(message,self.dimension);word=0
        for i,b in enumerate(self.basis):
            if value>>i&1:word^=b
        return bits(word,self.length)

    def decode_message(self,word):
        parse_bits(word,self.length);require(self.syndrome(word)=='0'*self.n,'word is outside cycle code')
        return ''.join(word[i] for i in self.chords)


def evidence():
    c=CycleCode();messages=['0'*22,'1'*22]+[bits(1<<i,22) for i in range(22)]+[bits(((i*2654435761)^369)%(1<<22),22) for i in range(128)]
    encodings=[dict(message=m,word=c.encode(m),decoded_message=c.decode_message(c.encode(m))) for m in messages]
    def errors(weight):
        result=[]
        for edges in combinations(range(39),weight):
            word=bits(sum(1<<i for i in edges),39);syndrome=c.syndrome(word)
            result.append(dict(edges=list(edges),word=word,syndrome=syndrome,detected=syndrome!='0'*18))
        return result
    cycles=[]
    for name,pairs in [('central_triangle',[(0,1),(0,2),(1,2)]),('peripheral_six_cycle',[(6+i,6+(i+1)%6) for i in range(6)])]:
        indices=sorted(c.edge_index[tuple(sorted(e))] for e in pairs);word=bits(sum(1<<i for i in indices),39)
        cycles.append(dict(name=name,edges=indices,word=word,syndrome=c.syndrome(word),undetected=c.syndrome(word)=='0'*18))
    return dict(schema='xpo-038-e0',authority='NONE',synthetic=True,quantum_code=False,
                graph=c.graph,graph_sha256=hashlib.sha256(json.dumps(c.graph,sort_keys=True,separators=(',',':')).encode()).hexdigest(),
                length=39,incidence=[bits(row,39) for row in c.rows],rank=c.incidence_rank,dimension=c.dimension,
                tree_edges=c.tree,chord_edges=c.chords,basis=[bits(b,39) for b in c.basis],
                encodings=encodings,single_errors=errors(1),double_errors=errors(2),undetectable_cycles=cycles,
                minimum_distance=dict(value=3,lower_bound='All weight-one/two errors have nonzero syndrome',upper_bound='Weight-three central triangle has zero syndrome'),
                guaranteed_detection_through_weight=2,guaranteed_unique_correction_through_weight=1,
                correction_implemented=False,semantics='Character i corresponds to edge i; message character j selects fundamental cycle for sorted chord j')

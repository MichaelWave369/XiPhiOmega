"""XPO-037: bounded simple undirected graphs and exact classical connectivity."""
from collections import deque
from fractions import Fraction
from itertools import combinations


def require(ok,reason):
    if not ok:raise ValueError(reason)


def graph(n,edges):
    edges=sorted({tuple(sorted(e)) for e in edges})
    result=dict(schema='xpo-037-graph-v1',vertices=n,edges=[list(e) for e in edges])
    validate(result);return result


def validate(g):
    require(type(g) is dict and set(g)=={'schema','vertices','edges'} and g['schema']=='xpo-037-graph-v1','graph schema')
    n=g['vertices'];require(type(n) is int and 2<=n<=24,'vertex bound')
    edges=g['edges'];require(type(edges) is list and len(edges)<=n*(n-1)//2,'edge bound')
    previous=None
    for e in edges:
        require(type(e) is list and len(e)==2 and all(type(x) is int for x in e),'edge type')
        require(0<=e[0]<e[1]<n and (previous is None or previous<e),'canonical unique edges')
        previous=e
    return n


def fixtures():
    core=list(combinations(range(6),2))
    rings=[(base+i,base+(i+1)%6) for base in (6,12) for i in range(6)]
    spokes=[(i,base+i) for base in (6,12) for i in range(6)]
    circulant=[(i,(i+d)%18) for i in range(18) for d in (1,2)]+[(i,i+9) for i in (0,3,6)]
    torus=[(6*r+c,6*r+(c+1)%6) for r in range(3) for c in range(6)]
    torus += [(6*r+c,6*((r+1)%3)+c) for r in range(3) for c in range(6)]
    return {'aegis':graph(18,core+rings+spokes),'circulant_plus3':graph(18,circulant),
            'torus_plus3':graph(18,torus+[(0,7),(2,9),(4,11)])}


def adjacency(g,removed_vertices=(),removed_edges=()):
    n=validate(g);removed=set(removed_vertices);missing=set(removed_edges);a=[[] for _ in range(n)]
    for i,(u,v) in enumerate(g['edges']):
        if i not in missing and u not in removed and v not in removed:a[u].append(v);a[v].append(u)
    return [sorted(row) for row in a]


def components(g,removed_vertices=(),removed_edges=()):
    a=adjacency(g,removed_vertices,removed_edges);unseen=set(range(len(a)))-set(removed_vertices);result=[]
    while unseen:
        start=min(unseen);seen={start};q=deque([start]);unseen.remove(start)
        while q:
            for v in a[q.popleft()]:
                if v in unseen:unseen.remove(v);seen.add(v);q.append(v)
        result.append(sorted(seen))
    return result


def shortest_paths(g):
    a=adjacency(g);n=len(a);distances=[];paths=[]
    for start in range(n):
        distance=[None]*n;parent=[None]*n;distance[start]=0;q=deque([start])
        while q:
            u=q.popleft()
            for v in a[u]:
                if distance[v] is None:distance[v]=distance[u]+1;parent[v]=u;q.append(v)
        row=[]
        for v in range(n):
            if distance[v] is None:row.append(None);continue
            path=[v]
            while path[-1]!=start:path.append(parent[path[-1]])
            row.append(list(reversed(path)))
        distances.append(distance);paths.append(row)
    return distances,paths


def maxflow(capacity,s,t):
    """Integral Edmonds-Karp; residual reachability supplies the cut witness."""
    residual=[r[:] for r in capacity];n=len(capacity);flow=0
    while True:
        parent=[None]*n;parent[s]=s;q=deque([s])
        while q and parent[t] is None:
            u=q.popleft()
            for v,c in enumerate(residual[u]):
                if c and parent[v] is None:parent[v]=u;q.append(v)
        if parent[t] is None:break
        amount=10**6;v=t
        while v!=s:amount=min(amount,residual[parent[v]][v]);v=parent[v]
        v=t
        while v!=s:
            u=parent[v];residual[u][v]-=amount;residual[v][u]+=amount;v=u
        flow+=amount
    seen={s};q=deque([s])
    while q:
        for v,c in enumerate(residual[q.popleft()]):
            if c and v not in seen:seen.add(v);q.append(v)
    return flow,seen


def edge_connectivity(g):
    n=validate(g)
    if len(components(g))>1:return dict(value=0,cut=[])
    capacity=[[0]*n for _ in range(n)]
    for u,v in g['edges']:capacity[u][v]=capacity[v][u]=1
    best=None
    # Every nontrivial undirected cut separates root zero from some vertex.
    for t in range(1,n):
        flow,seen=maxflow(capacity,0,t)
        cut=[i for i,(u,v) in enumerate(g['edges']) if (u in seen)!=(v in seen)]
        require(len(cut)==flow,'edge max-flow/cut mismatch')
        if best is None or flow<best['value']:best=dict(value=flow,cut=cut)
    return best


def vertex_connectivity(g):
    n=validate(g)
    if len(components(g))>1:return dict(value=0,cut=[])
    if len(g['edges'])==n*(n-1)//2:return dict(value=n-1,cut=list(range(1,n)))
    edges={tuple(e) for e in g['edges']};best=None;infinity=n+1
    for s,t in combinations(range(n),2):
        if (s,t) in edges:continue
        capacity=[[0]*(2*n) for _ in range(2*n)]
        for v in range(n):capacity[2*v][2*v+1]=infinity if v in (s,t) else 1
        for u,v in edges:capacity[2*u+1][2*v]=capacity[2*v+1][2*u]=infinity
        flow,seen=maxflow(capacity,2*s+1,2*t)
        cut=[v for v in range(n) if v not in (s,t) and 2*v in seen and 2*v+1 not in seen]
        require(flow==len(cut),'vertex max-flow/cut mismatch')
        if best is None or flow<best['value']:best=dict(value=flow,cut=cut)
    return best


def analyze(g):
    n=validate(g);a=adjacency(g);parts=components(g);connected=len(parts)==1
    distances,paths=shortest_paths(g)
    average=Fraction(sum(sum(row) for row in distances),n*(n-1)) if connected else None
    return dict(connected=connected,components=parts,edge_count=len(g['edges']),degrees=[len(r) for r in a],
                distances=distances,shortest_paths=paths,diameter=max(map(max,distances)) if connected else None,
                mean_distance=None if average is None else dict(numerator=average.numerator,denominator=average.denominator),
                articulation_points=[v for v in range(n) if len(components(g,[v]))>len(parts)],
                bridges=[i for i in range(len(g['edges'])) if len(components(g,removed_edges=[i]))>len(parts)],
                vertex_connectivity=vertex_connectivity(g),edge_connectivity=edge_connectivity(g))


def evidence():
    rows=[dict(name=name,graph=g,metrics=analyze(g)) for name,g in fixtures().items()]
    return dict(schema='xpo-037-e0',authority='NONE',synthetic=True,cases=rows,
                budget=dict(vertices=18,undirected_unweighted_edges=39),
                scope='Exact graph-theoretic resource match; physical wiring cost, latency and failure probabilities are not matched',
                optimality_claim=False,quantum_code=False)

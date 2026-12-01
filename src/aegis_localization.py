"""XPO-039: conditional classical correction; no error-count or integrity oracle."""
from collections import deque
from itertools import combinations
from src.aegis_graph import adjacency,require
from src.aegis_cycle_code import CycleCode,bits,parse_bits,evidence as code_evidence


class FaultLocalizer:
    def __init__(self):
        self.code=CycleCode()
        self.columns={bits((1<<u)|(1<<v),18):i for i,(u,v) in enumerate(self.code.edges)}

    def localize(self,word,assume_at_most_one=False):
        require(type(assume_at_most_one) is bool,'explicit Boolean error-count assumption')
        value=parse_bits(word,39);syndrome=self.code.syndrome(word);candidate=self.columns.get(syndrome)
        status='NO_DETECTED_ERROR' if syndrome=='0'*18 else 'UNSUPPORTED_SYNDROME' if candidate is None else 'CANDIDATE_ONLY'
        corrected=None
        if candidate is not None and assume_at_most_one:
            corrected=bits(value^(1<<candidate),39);require(self.code.syndrome(corrected)=='0'*18,'conditional correction parity')
            status='CORRECTED_UNDER_ASSUMPTION'
        return dict(schema='xpo-039-localization-v1',syndrome=syndrome,status=status,candidate_edge=candidate,
                    corrected_word=corrected,assume_at_most_one=assume_at_most_one,no_error_proven=False,
                    assurance='Correction requires an externally justified at-most-one-error premise; zero syndrome is not authentication')

    def recover_erasures(self,observed):
        require(type(observed) is str and len(observed)==39 and set(observed)<=set('01?'),'39 canonical known/erased coordinates')
        erased=[i for i,c in enumerate(observed) if c=='?'];m=len(erased);known=observed.replace('?','0')
        syndrome=self.code.syndrome(known)
        equations=[sum(((row>>e)&1)<<j for j,e in enumerate(erased)) | (int(syndrome[v])<<m)
                   for v,row in enumerate(self.code.rows)]
        pivot=0;pivots={}
        for column in range(m):
            found=next((r for r in range(pivot,18) if equations[r]>>column&1),None)
            if found is None:continue
            equations[pivot],equations[found]=equations[found],equations[pivot]
            for r in range(18):
                if r!=pivot and equations[r]>>column&1:equations[r]^=equations[pivot]
            pivots[column]=pivot;pivot+=1
        inconsistent=any(row&((1<<m)-1)==0 and row>>m&1 for row in equations)
        status='INCONSISTENT' if inconsistent else 'AMBIGUOUS' if pivot<m else 'RECOVERED_UNDER_ERASURE_ASSUMPTION'
        word=None
        if status=='RECOVERED_UNDER_ERASURE_ASSUMPTION':
            output=list(observed)
            for column,e in enumerate(erased):output[e]=str(equations[pivots[column]]>>m&1)
            word=''.join(output);require(self.code.syndrome(word)=='0'*18,'recovered erasure parity')
        return dict(schema='xpo-039-erasure-v1',status=status,erased_edges=erased,rank=pivot,
                    nullspace_dimension=m-pivot,recovered_word=word,
                    assurance='Unique recovery assumes every unerased coordinate is correct; parity does not authenticate that premise')


def flip(word,edges):return bits(parse_bits(word,39)^sum(1<<e for e in edges),39)


def alternate_path(code,edge):
    u,v=code.edges[edge];a=adjacency(code.graph,removed_edges=[edge]);parent={u:None};q=deque([u])
    while q and v not in parent:
        x=q.popleft()
        for y in a[x]:
            if y not in parent:parent[y]=x;q.append(y)
    require(v in parent,'alternate path requires nonbridge');path=[]
    while v!=u:
        p=parent[v];path.append(code.edge_index[tuple(sorted((p,v)))]);v=p
    return sorted(path)


def evidence():
    localizer=FaultLocalizer();c=localizer.code;message=bits(369,22);base=c.encode(message)
    def error_case(edges):
        received=flip(base,edges);default=localizer.localize(received);conditional=localizer.localize(received,True)
        return dict(edges=list(edges),received=received,default=default,conditional=conditional,
                    truth_restored=conditional['corrected_word']==base,
                    wrong_zero_syndrome_correction=conditional['corrected_word'] is not None and conditional['corrected_word']!=base)
    singles=[error_case([i]) for i in range(39)]
    doubles=[error_case(edges) for edges in combinations(range(39),2)]
    alternatives=[dict(candidate_edge=i,**error_case(alternate_path(c,i))) for i in range(39)]
    erasures=[]
    def erasure_case(name,erased,errors=()):
        observed=list(flip(base,errors))
        for i in erased:observed[i]='?'
        observed=''.join(observed);result=localizer.recover_erasures(observed)
        erasures.append(dict(name=name,erased_edges=list(erased),unerased_errors=list(errors),observed=observed,
                             result=result,truth_restored=result['recovered_word']==base))
    for i in range(39):erasure_case('one_erasure',[i])
    for pair in combinations(range(39),2):erasure_case('two_erasures',pair)
    erasure_case('none',[]);erasure_case('spanning_tree',c.tree)
    for cycle in code_evidence()['undetectable_cycles']:erasure_case(cycle['name'],cycle['edges'])
    erasure_case('all_edges',list(range(39)))
    erasure_case('inconsistent_without_erasure',[],[0]);erasure_case('inconsistent_outside_erasure',[0],[1])
    erasure_case('tree_with_unerased_error',c.tree,[c.chords[0]])
    cycles=[dict(name=x['name'],**error_case(x['edges'])) for x in code_evidence()['undetectable_cycles']]
    return dict(schema='xpo-039-e0',authority='NONE',synthetic=True,quantum_code=False,graph=c.graph,
                base_message=message,base_word=base,single_errors=singles,double_errors=doubles,
                single_syndrome_alternatives=alternatives,undetectable_cycles=cycles,erasures=erasures,
                double_error_miscorrections=sum(x['wrong_zero_syndrome_correction'] for x in doubles),
                double_error_refusals=sum(x['conditional']['status']=='UNSUPPORTED_SYNDROME' for x in doubles),
                guarantee_domain='At most one unknown error for correction; correct unerased coordinates for unique erasure reconstruction',
                syndrome_authentication=False)

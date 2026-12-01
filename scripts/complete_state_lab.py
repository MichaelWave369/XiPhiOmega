import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.complete_state import observe,compare
from src.coupled_phase import coupled_period
from src.modular_traversal import period

def experiment():
    cases=[]
    for depth in (1,2,4,8,64):
        for op in ("1","37","-37","73","-73","36","72","0"):
            p=period(depth,op)
            t=coupled_period(depth,op)
            m={"alpha":9,"beta":3}
            r=[["alpha","beta"]]
            e={"count":"0","tip":"0"*64}
            a=observe(depth,"0",op,"0",m,r,e)
            variants=[
                ("address_return",p,m,r,e),
                ("joint_return",t,m,r,e),
                ("memory_changed",t,dict(m,alpha=10),r,e),
                ("relationships_changed",t,m,[["alpha","gamma"]],e),
                ("lineage_changed",t,m,r,{"count":"1","tip":"1"*64}),
                ("all_changed",t,dict(m,alpha=10),[],{"count":"1","tip":"1"*64}),
                ("negative_return",-t,m,r,e)]
            for name,tick,mem,rel,lin in variants:
                b=observe(depth,"0",op,str(tick),mem,rel,lin)
                cases.append(dict(name=name,baseline=a,observed=b,result=compare(a,b)))
    return dict(schema="xpo-030-e0",cases=cases)

if __name__=="__main__":
    print(json.dumps(experiment(),sort_keys=True,separators=(",",":"),allow_nan=False))

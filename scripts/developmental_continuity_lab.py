import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.developmental_continuity import build,replay,digest
from src.coupled_phase import coupled_period

def experiment():
    cases=[]
    for depth in (1,4,8,64):
        for operator in ("1","37","-37","73","-73","36","72","0"):
            config=dict(depth=depth,origin="0",operator=operator)
            p=str(coupled_period(depth,operator))
            plans={
                "lineage_only":[dict(kind="advance",delta=p)],
                "development":[dict(kind="add",delta=p,key="alpha",amount=3),
                               dict(kind="link",delta=p,edge=["alpha","gamma"])],
                "payload_reversal":[dict(kind="add",delta=p,key="alpha",amount=3),
                                    dict(kind="link",delta=p,edge=["alpha","gamma"]),
                                    dict(kind="add",delta=p,key="alpha",amount=-3),
                                    dict(kind="unlink",delta=p,edge=["alpha","gamma"])],
                "intermediate":[dict(kind="advance",delta="1"),
                                dict(kind="advance",delta=str(int(p)-1))]
            }
            for name,commands in plans.items():
                journal=build(config,commands)
                pin=digest(journal)
                final=replay(journal,pin)
                cases.append(dict(name=name,journal=journal,pin=pin,final=final))
    return dict(schema="xpo-031-e0",cases=cases)

if __name__=="__main__":
    print(json.dumps(experiment(),sort_keys=True,separators=(",",":"),allow_nan=False))

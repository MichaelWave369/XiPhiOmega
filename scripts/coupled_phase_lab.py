import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.coupled_phase import state, clocks, coupled_period
from src.modular_traversal import atlas_size

OPERATORS=("1","37","-37","73","-73","36","72","0","-110")
DEPTHS=(1,2,3,4,5,6,7,8,16,32,64)

def experiment():
    samples=[]
    for depth in DEPTHS:
        origin=str(atlas_size(depth)-1)
        for op in OPERATORS:
            p=coupled_period(depth,op)
            for t in (0,1,-1,p-1,p,-p,10**255,-10**255):
                samples.append(state(depth,origin,op,str(t)))
    return dict(schema="xpo-029-e0",phase_cycle=[clocks(str(t)) for t in range(110)],
                samples=samples,
                canonical_first_return=str(coupled_period(4,"37")))

if __name__=="__main__":
    print(json.dumps(experiment(),sort_keys=True,separators=(",",":"),allow_nan=False))

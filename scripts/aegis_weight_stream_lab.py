import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.aegis_weight_stream import experiment
if __name__=="__main__":
    print(json.dumps(experiment(),sort_keys=True,separators=(",",":"),allow_nan=False))

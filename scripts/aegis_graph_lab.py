"""Generate exact graph evidence without third-party packages."""
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.aegis_graph import evidence
if __name__=='__main__':print(json.dumps(evidence(),sort_keys=True,separators=(',',':'),allow_nan=False))

"""Emit deterministic JSON to stdout from repository root."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.activation_mesh import experiment

if __name__ == "__main__":
    print(json.dumps({"schema": "xpo-019-e0", "cases": experiment()},
                     sort_keys=True, indent=2))

"""Emit XPO-020 evidence JSON, no external dependencies."""
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.weighted_domain import experiment

if __name__ == "__main__":
    print(json.dumps(experiment(), indent=2, sort_keys=True, allow_nan=False))

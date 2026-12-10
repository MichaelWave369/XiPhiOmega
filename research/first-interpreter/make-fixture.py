"""Emit bounded synthetic decimal windows from the existing XiPhiOmega Gear."""
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
root = Path(sys.argv[1]).resolve(strict=True)
sys.path[:0] = [str(root / "research" / name) for name in ("first-convergence", "first-reflection")]
from bridge import Gear
from phimirror import Tape

g = Gear(10, 4)
cases = []
for i in range(1000):
    value = (i * 7919) % 1000000
    direction = "times" if i % 2 else "divide"
    tape = Tape.literal(f"0.{value:06d}")
    digits = g.execute(tape, 1, 6, direction)
    expected = (value * 4 if direction == "times" else value // 4) % 1000000
    if digits != f"{expected:06d}":
        raise ValueError("independent scaled-integer oracle disagreement")
    cases.append({"id": i, "digits": digits})
print(json.dumps({"schema": "xpo.abl.decimal-windows.v1", "cases": cases}, separators=(",", ":")))

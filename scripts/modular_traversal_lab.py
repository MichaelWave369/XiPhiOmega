"""XPO-028 deterministic corpus and bounded exhaustive canonical walk witnesses."""
import hashlib
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.genesis_lab import canonical
from src.modular_traversal import OPERATORS, MAX_DEPTH, MAX_INDEX_DIGITS, MAX_OPERATOR, position


def canonical_walk(operator):
    size = 20736
    address = count = 0
    visited = bytearray((size + 7) // 8)
    digest = hashlib.sha256()
    while True:
        byte, bit = divmod(address, 8)
        if visited[byte] & (1 << bit):
            raise ValueError("premature duplicate")
        visited[byte] |= 1 << bit
        digest.update(f"{address:06d}\n".encode("ascii"))
        count += 1
        address = (address + operator) % size
        if address == 0:
            break
        if count >= size:
            raise ValueError("canonical walk limit")
    return dict(operator=str(operator), visited=count, first_return=str(count),
                trace_sha256=digest.hexdigest(), coverage_bitmap_bytes=len(visited))


def experiment():
    huge = 10**200 + 369
    return dict(schema="xpo-028-e0",
                limits=dict(max_depth=MAX_DEPTH, max_index_digits=MAX_INDEX_DIGITS,
                            max_operator=str(MAX_OPERATOR)),
                cases=[position(depth, "0", str(operator), "0")
                       for depth in range(1, 65) for operator in OPERATORS],
                canonical_walks=[canonical_walk(operator) for operator in OPERATORS],
                large_indices=[position(64, "19", str(operator), str(tick))
                               for operator in OPERATORS for tick in (huge, -huge)])


if __name__ == "__main__":
    sys.stdout.buffer.write(canonical(experiment()))

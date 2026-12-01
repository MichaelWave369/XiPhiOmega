"""Bounded fixed-operation Python receiver for Node/Python XPO-028 conformance."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.genesis_lab import canonical, strict_json
from src.modular_traversal import position

MAX_REQUEST_BYTES = 65536
MAX_REQUESTS = 128


def receive(raw):
    if not 0 < len(raw) <= MAX_REQUEST_BYTES:
        raise ValueError("request byte limit")
    requests = strict_json(raw)
    if type(requests) is not list or not 1 <= len(requests) <= MAX_REQUESTS:
        raise ValueError("request count limit")
    results = []
    for request in requests:
        if type(request) is not dict or set(request) != {"depth", "origin", "operator", "tick"}:
            raise ValueError("request shape")
        results.append(position(**request))
    return canonical(results)


if __name__ == "__main__":
    try:
        sys.stdout.buffer.write(receive(sys.stdin.buffer.read(MAX_REQUEST_BYTES + 1)))
    except ValueError as error:
        sys.exit("Traversal refused: " + str(error))

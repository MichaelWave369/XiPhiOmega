"""XPO-028 bounded decimal-string adapter over XPO-026 traversal arithmetic."""
import re
from .weight_streaming import address as _address, period as _period

SCHEMA = "xpo-028-position-v1"
MAX_DEPTH = 64
MAX_INDEX_DIGITS = 256
MAX_OPERATOR = 2**31 - 1
OPERATORS = (1, 37, -37, 73, -73, 36, 72)


def _require(ok):
    if not ok:
        raise ValueError("invalid bounded traversal")


def atlas_size(depth):
    _require(type(depth) is int and 1 <= depth <= MAX_DEPTH)
    return 12**depth


def decimal(value, signed=False):
    _require(type(value) is str and 1 <= len(value) <= MAX_INDEX_DIGITS + int(signed))
    pattern = r"0|[1-9][0-9]*|-[1-9][0-9]*" if signed else r"0|[1-9][0-9]*"
    _require(re.fullmatch(pattern, value) is not None)
    _require(len(value.lstrip("-")) <= MAX_INDEX_DIGITS)
    return int(value)


def _operator(value):
    number = decimal(value, signed=True)
    _require(abs(number) <= MAX_OPERATOR)
    return number


def period(depth, operator):
    return _period(_operator(operator), atlas_size(depth))


def position(depth, origin, operator, tick):
    size = atlas_size(depth)
    start, step, time = decimal(origin), _operator(operator), decimal(tick, signed=True)
    _require(start < size)
    cycle = _period(step, size)
    # Legacy helper accepts nonnegative indices. Reduction by the exact period
    # supports signed indices without changing its displacement semantics.
    address = _address(start, step, time % cycle, size)
    displacement = (address - start) % size
    return dict(schema=SCHEMA, depth=depth, cardinality=str(size), origin=origin,
                operator=operator, tick=tick, address=str(address),
                modular_displacement=str(displacement), period=str(cycle))

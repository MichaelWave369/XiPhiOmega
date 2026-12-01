"""XPO-033: actual fixture reads, matched caps, causal prediction and full work."""
from math import gcd
import struct
from src.coupled_phase import clocks
from src.weight_streaming import (BlockCache, address, write_weights, dense, vector,
    BLOCKS, BLOCK_BYTES, DIM, SIDE, TILE, PASSES, PREFETCH_LIMIT, CAPACITIES, SEEDS)

POLICIES = ("lru", "fifo", "stride", "phase")
WORKLOADS = ("sequential", "plus37", "minus37", "plus73", "minus73",
             "restricted36", "restricted72", "shift", "phase_track", "phase_break", "anti_stride")
READ_LIMIT = BLOCKS + PREFETCH_LIMIT


def public_operator(pass_index):
    return (1, 37, -37, 73, -73)[clocks(str(pass_index))["structural"] // 22]


def completion(operator):
    # Complete every coset for restricted operators; never skip a required tile.
    count = gcd(operator, BLOCKS)
    return [address(start, operator, tick, BLOCKS)
            for start in range(count) for tick in range(BLOCKS // count)]


def requests(workload, pass_index):
    if workload not in WORKLOADS or type(pass_index) is not int or not 0 <= pass_index < PASSES:
        raise ValueError("invalid workload/pass")
    if workload == "anti_stride":
        return [3 * ((5 * group + 7 * pass_index) % 48) + offset
                for group in range(48) for offset in range(3)]
    if workload == "shift":
        operator = (37, -73, 1)[pass_index]
    elif workload.startswith("phase_"):
        operator = public_operator(pass_index) * (-1 if workload == "phase_break" else 1)
    else:
        operator = dict(sequential=1, plus37=37, minus37=-37, plus73=73,
                        minus73=-73, restricted36=36, restricted72=72)[workload]
    return completion(operator)


def predict(policy, observed, pass_index):
    if policy == "phase":
        return (observed[-1] + public_operator(pass_index)) % BLOCKS
    if policy == "stride" and len(observed) >= 3:
        a, b, c = observed[-3:]
        if (b - a) % BLOCKS == (c - b) % BLOCKS:
            return (2 * c - b) % BLOCKS
    return None


class Meter:
    def __init__(self, source):
        self.source, self.reads, self.bytes = source, 0, 0

    def seek(self, *args):
        return self.source.seek(*args)

    def read(self, length):
        raw = self.source.read(length)
        self.reads += 1
        self.bytes += len(raw)
        return raw


class Cache(BlockCache):
    def __init__(self, source, capacity, policy):
        super().__init__(source, capacity)
        self.policy = policy

    def access(self, index, prefetch=False):
        if self.policy == "fifo" and index in self.blocks:
            if prefetch:
                raise ValueError("redundant prefetch")
            self.stats["hits"] += 1
            if index in self.pending:
                self.pending.remove(index)
                self.stats["useful_prefetch"] += 1
            return self.blocks[index], dict(kind="hit", id=index, evicted=None)
        return super().access(index, prefetch)


def run(path, seed, workload, policy, capacity):
    if seed not in SEEDS or workload not in WORKLOADS or policy not in POLICIES or capacity not in CAPACITIES or type(capacity) is not int:
        raise ValueError("unsupported case")
    records, prediction_count, correct_count = [], 0, 0
    with open(path, "rb", buffering=0) as source:
        source.seek(0, 2)
        if source.tell() != BLOCKS * BLOCK_BYTES:
            raise ValueError("weight fixture length")
        meter = Meter(source)
        cache = Cache(meter, capacity, policy)
        for pass_index in range(PASSES):
            order = requests(workload, pass_index)
            if len(order) != BLOCKS or len(set(order)) != BLOCKS:
                raise ValueError("incomplete numerical work")
            observed, ops, predictions, prefetches = [], [], [], 0
            before = meter.reads
            x, output = vector(seed, pass_index), [0] * DIM
            for offset, index in enumerate(order):
                raw, event = cache.access(index)
                ops.append(event)
                values = struct.unpack("<16h", raw)
                br, bc = divmod(index, SIDE)
                for r in range(TILE):
                    output[br * TILE + r] += sum(values[r * TILE + c] * x[bc * TILE + c] for c in range(TILE))
                observed.append(index)
                guess = predict(policy, observed, pass_index) if offset < BLOCKS - 1 else None
                if guess is not None:
                    # Prediction selection above sees no future demand. Correctness
                    # is scored retrospectively and never informs cache decisions.
                    loaded = False
                    remaining = BLOCKS - offset - 1
                    if (guess not in cache.blocks and prefetches < PREFETCH_LIMIT and
                            meter.reads - before + 1 + remaining <= READ_LIMIT):
                        _, event = cache.access(guess, True)
                        ops.append(event)
                        prefetches += 1
                        loaded = True
                    correct = guess == order[offset + 1]
                    prediction_count += 1
                    correct_count += int(correct)
                    predictions.append(dict(after=offset, id=guess, correct=correct, loaded=loaded))
            reads = meter.reads - before
            if reads > READ_LIMIT:
                raise ValueError("shared read budget")
            records.append(dict(pass_index=pass_index, order=order, output=output,
                                ops=ops, predictions=predictions, prefetches=prefetches,
                                read_calls=reads, read_bytes=reads * BLOCK_BYTES))
        stats = dict(cache.stats, pending_prefetch=len(cache.pending),
                     read_calls=meter.reads, read_bytes=meter.bytes,
                     predictions=prediction_count, next_correct=correct_count,
                     prediction_accuracy=None if prediction_count == 0 else
                     dict(numerator=correct_count, denominator=prediction_count))
    return dict(seed=seed, workload=workload, policy=policy, capacity_blocks=capacity,
                read_limit_per_pass=READ_LIMIT, prefetch_limit_per_pass=PREFETCH_LIMIT,
                passes=records, stats=stats,
                numerical_parity=all(row["output"] == dense(seed, row["pass_index"]) for row in records))

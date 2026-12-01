"""Deterministic residency evidence; optional wall times go to a separate file."""
import argparse
import platform
import sys
import tempfile
import time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.operator_residency import (run, write_weights, SEEDS, WORKLOADS, CAPACITIES,
                                   POLICIES, BLOCK_BYTES, DIM, READ_LIMIT)
from src.complete_state import canonical


def experiment(timings=None):
    cases = []
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "weights.bin"
        for seed in SEEDS:
            write_weights(path, seed)
            for workload in WORKLOADS:
                for capacity in CAPACITIES:
                    for policy in POLICIES:
                        start = time.perf_counter_ns() if timings is not None else None
                        result = run(path, seed, workload, policy, capacity)
                        if timings is not None:
                            timings.append(dict(seed=seed, workload=workload, policy=policy,
                                                capacity_blocks=capacity,
                                                elapsed_ns=str(time.perf_counter_ns() - start)))
                        if not result["numerical_parity"]:
                            raise ValueError("dense numerical parity")
                        cases.append(result)
    return dict(schema="xpo-033-e0", block_bytes=BLOCK_BYTES, dimension=DIM,
                matched_read_limit_per_pass=READ_LIMIT, cases=cases)


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timings",type=Path)
    args=parser.parse_args()
    if args.timings and args.timings.exists():
        parser.error("timing destination already exists")
    measurements=[] if args.timings else None
    evidence=experiment(measurements)
    if args.timings:
        timing=dict(schema="xpo-033-wall-time-v1",python=platform.python_version(),
                    platform=platform.platform(),clock="perf_counter_ns",rows=measurements,
                    scope="File open, cache, CPU matrix computation and receipt construction; fixture writing excluded",
                    fixture_initialization_bytes=9216,physical_disk_or_gpu_measurement=False,
                    limitations="Single observations, tiny fixtures, OS page cache uncontrolled; no performance superiority claim")
        with args.timings.open("x",encoding="ascii") as stream:
            stream.write(canonical(timing)+"\n")
    print(canonical(evidence))

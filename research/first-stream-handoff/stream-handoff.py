"""Offline research: use pinned PhiStream to read synthetic pockets, never models."""
from collections import OrderedDict
from dataclasses import replace
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import sys
import tempfile

assert not sys.flags.optimize, "Run without -O"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
MESH = "258eb59d5909ddadcbdf74edb7485adfceb31c782bc31580d8688b623ca47caa".lower()
PINS = {
    "pocketrotor_file_source.py": "a0b5dce309b6226fcdb514d8c385b0ab762891817579235a1c1ebbfa66f6a607",
    "safeweights.py": "f382f5e123c3ad3f6cfe6262fbcecdc58f193b3acba3bc21e39de71a31eb28cb",
    "pocketrotor_staging.py": "bae6b641de54e75921156d73bd19fa14f2c99034ce8830249065e11779dbfbf7",
}

def digest(raw):
    return sha256(raw).hexdigest()

def canonical(o):
    return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False).encode()

def read_pinned(p, pin, max_bytes):
    with p.open("rb") as f:
        b = f.read(max_bytes + 1)
    if len(b) > max_bytes or digest(b) != pin:
        raise ValueError("pinned input or budget mismatch")
    return b

for name, pin in PINS.items():
    read_pinned(ROOT / "phistream" / name, pin, 32768)

import torch
from phistream.pocketrotor_file_source import FilePocketSource, MatrixPocket

torch.set_num_threads(1)
torch.set_num_interop_threads(1)
torch.set_default_device("cpu")
N = 16
ROWS, COLS = 4, 8
BYTES = ROWS * COLS * 4
matrices = [
    [[(i * 17 + j * 7 + k * 3) % 23 - 11 for k in range(COLS)] for j in range(ROWS)]
    for i in range(N)
]
payloads = [struct.pack("<32f", *(x for row in m for x in row)) for m in matrices]

def safe_fixture():
    h = canonical({"pockets": {"dtype": "F32", "shape": [N, ROWS, COLS], "data_offsets": [0, N * BYTES]}})
    h += b" " * (-len(h) % 8)
    return struct.pack("<Q", len(h)) + h + b"".join(payloads)

def evidence(raw):
    if digest(raw) != MESH:
        raise ValueError("Mesh replay pin mismatch")
    m = json.loads(raw)
    if m["schema"] != "xpo.first-mesh-handoff.v1" or m["authority"] != "NONE" or m["router_origin"] != "SIMULATED":
        raise ValueError("unexpected Mesh scope")
    rows = m["handoffs"]
    assert len(rows) == 1000 and [r["id"] for r in rows] == list(range(1000))
    assert digest(canonical(rows)) == m["bound_handoffs_sha256"]
    return rows

def traces(rows):
    def selection(r):
        return int(r["router_receipt_sha256"][:8], 16) % N
    ordered = [(r, selection(r)) for r in rows]
    hot = [(r, p % 4 if r["id"] % 5 else p) for r, p in ordered]
    return {"digest_spread": ordered, "hot_four": hot, "clustered": sorted(ordered,key=lambda pair: pair[1])}

def reference_misses(seq, cap):
    newest = []
    misses = 0
    for p in seq:
        if p in newest:
            newest.remove(p)
        else:
            misses += 1
        newest = ([p] + newest)[:cap]
    return misses

def run_schedule(src, schedule, cap):
    cache = OrderedDict()
    requests = len(schedule)
    fetched = 0
    high = 0
    results = []
    for row, index in schedule:
        if index in cache:
            cache.move_to_end(index)
            m = cache[index]
        else:
            m = src.read_matrix(MatrixPocket("pockets", (ROWS,COLS), "F32", digest(payloads[index]), index))
            assert m.device.type == "cpu"
            fetched += 1
            if cap:
                if len(cache) == cap:
                    cache.popitem(last=False)
                cache[index] = m
                high = max(high, len(cache))
        vals = [int(c,16)-8 for c in row["verified_output_sha256"][:COLS]]
        v = torch.tensor(vals,dtype=torch.float32,device="cpu")
        result = (m @ v).tolist()
        expected = [sum(a*b for a,b in zip(rr, vals)) for rr in matrices[index]]
        assert result == expected, (row["id"], index, result, expected)
        results.append([row["id"],index,expected])
    assert reference_misses([i for _,i in schedule], cap) == fetched
    return dict(cached_pockets=cap,inferences=requests,read_calls=fetched,cache_hits=requests-fetched,
                application_payload_bytes=fetched*BYTES,cache_tensor_payload_high_water=high*BYTES,
                output_sha256=digest(canonical(sorted(results))))

def expect(label, fn, typ, needle, ledger):
    try:
        fn()
    except typ as e:
        assert needle in str(e),(label,e)
        ledger.append(label)
    else:
        raise AssertionError("expected refusal: "+label)

def main():
    raw = read_pinned(ROOT/"mesh-replay.json",MESH,262144)
    rows = evidence(raw)
    refusals = []
    expect("mesh-pin",lambda:evidence(raw[:-1]+b" "),ValueError,"pin mismatch",refusals)
    data = safe_fixture()
    with tempfile.TemporaryDirectory(prefix="xpo-pockets-", dir=ROOT) as tmp:
        p = Path(tmp)/"synthetic.safetensors"
        p.write_bytes(data)
        src = FilePocketSource(p,max_matrix_bytes=BYTES)
        table = {}
        for name,schedule in traces(rows).items():
            runs=[run_schedule(src,schedule,c) for c in (0,4,16)]
            assert len({s["output_sha256"] for s in runs}) == 1
            assert digest(p.read_bytes()) == digest(data)
            table[name]=runs
        good=MatrixPocket("pockets",(ROWS,COLS),"F32",digest(payloads[1]),1)
        expect("wrong-expert",lambda:src.read_matrix(replace(good,expert=N)),ValueError,"slice",refusals)
        expect("wrong-shape",lambda:src.read_matrix(replace(good,shape=(2,16))),ValueError,"slice",refusals)
        expect("wrong-digest",lambda:src.read_matrix(replace(good,sha256_hex="0"*64)),ValueError,"SHA256",refusals)
        expect("matrix-byte-budget",lambda:FilePocketSource(p,max_matrix_bytes=BYTES-1).read_matrix(good),MemoryError,"budget",refusals)
        bad=bytearray(data)
        bad[len(data)-N*BYTES+BYTES]^=1
        p.write_bytes(bad)
        expect("same-size-payload-mutation",lambda:src.read_matrix(good),ValueError,"SHA256",refusals)
        p.write_bytes(data[:-1])
        expect("truncated-fixture",lambda:src.read_matrix(good),ValueError,"size",refusals)
    assert not torch.cuda.is_initialized()
    print(canonical(dict(schema="xpo.first-stream-handoff.v1", authority="none",
        phi_commit="3dbffe98092bb17843c6ed3d4ff6b129c71a7436", xi_commit="78072635a1de2cbef5c53520635b04d8e2ffdf32",
        mesh_sha256=MESH, source_pins=PINS, torch=str(torch.__version__), python=sys.version.split()[0],
        device="cpu", fixture_sha256=digest(data), fixture_tensor_payload_bytes=N*BYTES,
        measured_physical_storage=False, verified_outputs=9000, schedules=table, refusal_checks=refusals)).decode())

if __name__=="__main__":
    main()

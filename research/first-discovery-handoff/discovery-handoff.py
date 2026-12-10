"""Read-only operator-learning qualification. No external runtime, authority, or dispatch."""
from collections import Counter
from hashlib import sha256
from itertools import permutations, product
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
STREAM = "7a936b44ffa7853d859106c7cab6c67d63d051d28a747934b905245a88454714"
SOURCE = "aa0b139fec5f8bc4ec562b0bd1b0e512f6fce75a4a61967d2e23a9bdb207097c"
GENESIS = "0ea4c24a3b0961fccf7d38cf2d8445e24df391bc"
XPO = "a566267f70080a9ae93b55f76d1601147fd0dd76"
TOKENS = "abc"
STATES = range(4)
IDENTITY = tuple(STATES)
PERMS = list(permutations(STATES))
WORLDS = 369

def digest(b):
    return sha256(b).hexdigest()

def canon(o):
    return json.dumps(o, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()

def read_checked(name, expected, limit):
    with (ROOT / name).open("rb") as f:
        b = f.read(limit+1)
    if len(b) > limit or digest(b) != expected:
        raise ValueError("pin or input budget mismatch")
    return b

def verify_stream(raw):
    if digest(raw) != STREAM:
        raise ValueError("stream pin mismatch")
    s = json.loads(raw)
    if (s["schema"],s["authority"],s["device"],s["verified_outputs"]) != ("xpo.first-stream-handoff.v1","none","cpu",9000):
        raise ValueError("unexpected source scope")
    return s

def module():
    raw = read_checked("phi_operator_discovery.py",SOURCE,8192)
    ctx = {"__name__":"pinned_phigenesis"}
    exec(compile(raw,"phi_operator_discovery.py","exec"),ctx)
    assert ctx["TOKENS"] == tuple(TOKENS) and ctx["N"] == 4
    return ctx

def run_env(world, word, start):
    loc = start
    for token in word:
        loc = world[token][loc]
    return loc

def transfer(world, train, discover):
    reads = []
    def observation(t, i):
        if t not in TOKENS or i not in train[:3]:
            raise AssertionError("held-out or invalid query")
        reads.append((t,i))
        return world[t][i]
    guess = discover(observation, train)
    assert reads == list(product(TOKENS, train[:3]))
    return guess,reads

def independently_verify(world, programs):
    # Discover minimum word lengths by growing sets with prepended operators.
    known = {IDENTITY: 0}
    wave = {IDENTITY}
    for d in range(1,25):
        nxt = {tuple(x[y] for y in perm) for x in wave for perm in world.values()} - set(known)
        if not nxt:
            break
        known.update((p,d) for p in nxt)
        wave = nxt
    else:
        raise AssertionError("finite permutation bound exceeded")
    assert known.keys() == programs.keys()
    for target,word in programs.items():
        assert len(word) == known[target]
        assert tuple(run_env(world,word,i) for i in STATES) == target

def expect_value_error(fn, text):
    try:
        fn()
    except ValueError as e:
        assert text in str(e)
    else:
        raise AssertionError("expected refusal")

def main():
    if sys.flags.optimize: raise RuntimeError("assertions required")
    raw = read_checked("stream-replay.json",STREAM,8192)
    stream = verify_stream(raw)
    expect_value_error(lambda: verify_stream(raw+b" "), "stream pin")
    g = module()
    d, synth = g["discover"], g["synthesize"]
    counts = Counter(stream_pin_refused=1)
    closure = Counter()
    records=[]
    words=tuple(w for n in range(4) for w in product(TOKENS,repeat=n))
    seed = bytes.fromhex(STREAM)
    for n in range(WORLDS):
        key = sha256(b"XPO/first-discovery/v1\0"+seed+n.to_bytes(2,"big")).digest()
        world = {t:PERMS[int.from_bytes(key[2*i:2*i+2],"big")%24] for i,t in enumerate(TOKENS)}
        order = PERMS[int.from_bytes(key[6:8],"big")%24]
        guess, reads = transfer(world,order,d)
        counts["training_queries"] += len(reads)
        for t in TOKENS:
            assert guess[t][order[3]] == world[t][order[3]]
            counts["heldout_transitions_verified"]+=1
        programs=synth(guess)
        independently_verify(world,programs)
        counts["shortest_programs_verified"]+=len(programs)
        closure[len(programs)]+=1
        for word in words:
            pred=IDENTITY
            for t in word:
                pred=g["compose"](pred,guess[t])
            actual=tuple(run_env(world,word,i) for i in STATES)
            assert pred==actual
            counts["sequence_maps_verified"]+=1
        # Same training transcript, changed held-out value: native learner cannot tell.
        surprise=list(world["a"]); surprise[order[3]]=surprise[order[0]]
        contradicted={**world,"a":tuple(surprise)}
        stranger, seen = transfer(contradicted,order,d)
        assert seen==reads and stranger==guess
        assert stranger["a"][order[3]]!=contradicted["a"][order[3]]
        counts["holdout_only_conflicts_refused"]+=1
        # Corruption within training violates bijection and must be rejected by upstream.
        duplicate=list(world["a"]); duplicate[order[1]]=duplicate[order[0]]
        corrupt={**world,"a":tuple(duplicate)}
        expect_value_error(lambda: transfer(corrupt,order,d), "bijection")
        counts["training_conflicts_refused"]+=1
        records.append({"id":n,"order":order,
           "observations":[[t,i,world[t][i]] for t,i in reads],
           "holdout":[world[t][order[3]] for t in TOKENS],
           "programs":[[target,''.join(programs[target])] for target in sorted(programs)],
           "holdout_counterfactual_a":surprise[order[3]]})
    print(canon({"schema":"xpo.first-discovery-handoff.v1","authority":"none","worlds":WORLDS,
      "genesis_commit":GENESIS,"genesis_pin":SOURCE,"xi_commit":XPO,
      "stream_sha256":STREAM,"stream_fixture_sha256":stream["fixture_sha256"],"counts":counts,
      "group_sizes":closure,"ordered_evidence_sha256":digest(canon(records)),"evidence":records}).decode())

if __name__ == "__main__":
    main()

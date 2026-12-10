"""Benchmark one canonical source, not repeated generation of the same number."""
import json, platform, random, statistics, time
from phimirror import Tape, block

def trial(f, positions):
    t=time.perf_counter_ns()
    vals=[f(p,n) for p,n in positions]
    return (time.perf_counter_ns()-t)/1e6, vals

def estimate(vals): return round(statistics.median(vals),6)

def main():
    results=[]
    rng=random.Random(369)
    for digits in (512,4096):
        raw="".join(str(rng.randrange(10)) for _ in range(digits))
        asks=[(rng.randrange(1,digits-31),rng.choice((1,8,32))) for _ in range(512)]
        m=4
        expected=None
        ts={k:[] for k in ("tape_setup","bigint_parse","cached_product_setup","local","cached_string","bigint_extract")}
        literal="0."+raw
        pow10={n:10**n for n in {digits-(p+L-1) for p,L in asks}|{L for _,L in asks}}
        for rep in range(7):
            t=time.perf_counter_ns(); source=Tape.literal(literal); ts["tape_setup"].append((time.perf_counter_ns()-t)/1e6)
            t=time.perf_counter_ns(); parsed=int(raw); ts["bigint_parse"].append((time.perf_counter_ns()-t)/1e6)
            t=time.perf_counter_ns(); whole=parsed*m; cached=str(whole).zfill(digits+1); ts["cached_product_setup"].append((time.perf_counter_ns()-t)/1e6)
            fs=[("local",lambda p,L:block(source,m,p,L)),
                ("cached_string",lambda p,L:cached[p:p+L]),
                ("bigint_extract",lambda p,L:str((whole//pow10[digits-(p+L-1)])%pow10[L]).zfill(L))]
            for k,f in fs[rep%3:]+fs[:rep%3]:
                ms, results_ = trial(f, asks)
                ts[k].append(ms)
                if expected is None: expected=results_
                assert results_==expected
        results.append({"digits":digits,"queries":len(asks),"repetitions":7,
                        "median_ms":{k:estimate(v) for k,v in ts.items()},
                        "raw_samples_ms":{k:[round(x,6) for x in v] for k,v in ts.items()},
                        "observed_window_digits":sum(L+2 for _,L in asks),
                        "output_digits":sum(L for _,L in asks),
                        "cached_product_chars":len(cached),"canonical_tape_chars":len(source.digits)})
    print(json.dumps({"schema":"xpo.first-reflection.benchmark.v1","platform":platform.system(),
           "python":platform.python_version(),"workload":"fixed resident finite decimal digit tape; times four only",
           "excluded":["source generation","bigint power-cache precomputation","process memory and physical I/O","startup overhead",
                       "GMP/MPFR results","pi-specific generation","historical runtime reproduction"],
           "results":results},indent=2))
if __name__=="__main__": main()

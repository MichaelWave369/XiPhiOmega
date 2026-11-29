"""Cross-platform EMET evidence comparison, not an external attestation."""
import argparse
import json
import math
import platform
from pathlib import Path
import subprocess
import sys
from emet_lab import check, PHASES, dump

# Only oscillator-derived values may differ numerically. Structural fields,
# discrete data, hashes/signatures and sample times must match exactly.
FLOAT_FIELDS={"q","v","energy","total","maxDrift","maxShare"}
TOL=1e-10

def compare(a,b,path=(),numeric=False):
    if numeric and type(a) in (int,float) and type(b) in (int,float):
        if not (math.isfinite(a) and math.isfinite(b) and abs(a-b)<=TOL):
            raise ValueError(f"numeric mismatch at {path}")
        return
    if type(a) is not type(b):
        raise ValueError(f"type mismatch at {path}")
    if isinstance(a,dict):
        if a.keys()!=b.keys():
            raise ValueError(f"key mismatch at {path}")
        for k in a:
            compare(a[k],b[k],path+(k,),numeric)
    elif isinstance(a,list):
        if len(a)!=len(b):
            raise ValueError(f"length mismatch at {path}")
        for i,(x,y) in enumerate(zip(a,b)):
            compare(x,y,path+(i,),numeric)
    elif a!=b:
        raise ValueError(f"value mismatch at {path}")

def oscillator(a,b,path=()):
    if isinstance(a,dict) and isinstance(b,dict):
        if a.keys()!=b.keys():
            raise ValueError(f"key mismatch at {path}")
        for k in a:
            if k in FLOAT_FIELDS:
                compare(a[k],b[k],path+(k,),True)
            else:
                oscillator(a[k],b[k],path+(k,))
    elif isinstance(a,list) and isinstance(b,list):
        if len(a)!=len(b):
            raise ValueError(f"length mismatch at {path}")
        for i,(x,y) in enumerate(zip(a,b)):
            oscillator(x,y,path+(i,))
    else:
        compare(a,b,path)

def command(*args):
    return subprocess.run(args,check=True,capture_output=True,text=True,timeout=30).stdout.strip()

def environment():
    return dict(schema="xpo.embodiment.environment.v1",platform=platform.system(),
                machine=platform.machine(),python=sys.version.split()[0],
                node=command("node","--version"),openssl=command("openssl","version"),
                revision=command("git","rev-parse","HEAD"),
                clean_source=not bool(command("git","status","--porcelain","--untracked-files=no")))

def compare_runs(left,right):
    x,y=check(left/"emet-output"),check(right/"emet-output")
    a=json.loads((left/"environment.json").read_bytes())
    b=json.loads((right/"environment.json").read_bytes())
    for e in (a,b):
        if e["schema"]!="xpo.embodiment.environment.v1" or e["clean_source"] is not True:
            raise ValueError("invalid environment or dirty tracked source")
    if a["revision"]!=b["revision"] or {a["platform"],b["platform"]}!={"Linux","Windows"}:
        raise ValueError("expected Linux/Windows on same commit")
    rows=[]
    for p in PHASES:
        code=p[0]
        va=json.loads((left/"emet-output"/(code+".json")).read_bytes())
        vb=json.loads((right/"emet-output"/(code+".json")).read_bytes())
        if code=="XPO-013":
            oscillator(va,vb)
        else:
            compare(va,vb)
        ea=next(e for e in x["entries"] if e["id"]==code)
        eb=next(e for e in y["entries"] if e["id"]==code)
        rows.append(dict(id=code,comparison="numeric tolerance 1e-10" if code=="XPO-013" else "exact parsed JSON",
                         raw_sha256_match=ea["sha256"]==eb["sha256"],
                         left_sha256=ea["sha256"],right_sha256=eb["sha256"],cases=ea["cases"]))
    return dict(schema="xpo.embodiment.cross-platform.v1",synthetic=True,authority="NONE",
                left=a,right=b,rows=rows,total_cases=x["total_cases"],
                limitation="CI reproduction; not independent maintainer execution, hardware qualification or authenticated attestation")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="operation",required=True)
    e=sub.add_parser("environment")
    e.add_argument("output",type=Path)
    c=sub.add_parser("compare")
    c.add_argument("left",type=Path)
    c.add_argument("right",type=Path)
    c.add_argument("output",type=Path)
    args=p.parse_args()
    value=environment() if args.operation=="environment" else compare_runs(args.left,args.right)
    with args.output.open("xb") as f:
        f.write(dump(value))
    print("EMET embodiment:",args.operation,"passed")

if __name__=="__main__":
    main()

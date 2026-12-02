"""XPO-045: bounded offline evidence orchestration; not a unified runtime."""
import argparse
from pathlib import Path
import shutil
import sys
import tempfile
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.genesis_lab import canonical, strict_json, read_regular, sha, require
from scripts.recurrence_lab import run_script
from scripts.aegis_report import summarize, render

MAX_ARTIFACT=12*1024*1024
MAX_TOTAL=64*1024*1024
MAX_INDEX=65536
MAX_REPORT=4*1024*1024
PHASES=(
 (37,"aegis_graph","exact graph mathematics",{"cases":3}),
 (38,"aegis_cycle_code","classical code mathematics",{"encodings":152,"single_errors":39,"double_errors":741,"undetectable_cycles":2}),
 (39,"aegis_localization","synthetic error and erasure witnesses",{"single_errors":39,"double_errors":741,"single_syndrome_alternatives":39,"undetectable_cycles":2,"erasures":788}),
 (40,"aegis_distributed","synthetic shard placement and recovery",{"cases":688,"controls":8}),
 (41,"aegis_partitions","static simulated transport and actual decoding",{"cases":432}),
 (42,"aegis_nested","synthetic logical recovery domains",{"cases":492,"controls":4}),
 (43,"aegis_topology","discrete search and simulated transport",{"baselines":3,"runs":9}),
 (44,"aegis_weight_stream","actual application file reads and CPU arithmetic; simulated erasures",{"cases":72}),
)
NAMES={f"XPO-{n:03d}.json" for n,*_ in PHASES}|{"index.json","summary.json","report.html"}

def paths(module):
    return f"scripts/{module}_lab.py",f"scripts/verify_{module}.mjs",f"tests/test_{module}.py"

def sources():
    names={"scripts/aegis_lab.py","scripts/aegis_report.py","scripts/genesis_lab.py",
           "scripts/recurrence_lab.py","src/weight_streaming.py","templates/aegis-report.html",
           "tests/test_aegis_lab.py","tests/aegis-report-controls.mjs",
           ".github/workflows/aegis-laboratory-e0.yml","docs/XPO-045.md"}
    for n,module,_,_ in PHASES:
        names.update(paths(module));names.add("src/"+module+".py")
        names.add(f"docs/XPO-{n:03d}.md")
    return [dict(path=p,sha256=sha(read_regular(ROOT/p,MAX_ARTIFACT))) for p in sorted(names)]

def parse_artifacts(raws):
    data={}
    for n,_,_,counts in PHASES:
        name=f"XPO-{n:03d}.json";raw=raws[name];v=strict_json(raw)
        require(type(v) is dict and v.get("schema")==f"xpo-{n:03d}-e0" and v.get("authority")=="NONE" and v.get("synthetic") is True,name+": schema")
        for k,count in counts.items():
            require(type(v.get(k)) is list and len(v[k])==count,name+": count "+k)
        require(canonical(v)==raw,name+": canonical bytes")
        data[n]=v
    return data

def index_for(raws,data):
    entries=[]
    for n,module,kind,counts in PHASES:
        artifact=f"XPO-{n:03d}.json";producer,oracle,test=paths(module)
        entries.append(dict(id=f"XPO-{n:03d}",artifact=artifact,schema=data[n]["schema"],
                            bytes=len(raws[artifact]),sha256=sha(raws[artifact]),case_counts=counts,
                            evidence_class=kind,producer=producer,oracle=oracle,test=test,
                            oracle_result="PASS",test_result="PASS",reference_replay="MATCHED"))
    return dict(schema="xpo-045-lab-v1",authority="NONE",synthetic=True,status="LOCAL_VERIFIED",
                scope="Eight separate executable protocols; offline orchestration and inspection only",
                entries=entries,sources=sources(),report_controls="PASS",browser_layout_verified=False,
                independent_maintainer_reproduction=False,live_network=False,trained_model=False,
                historical_transcription=False,native_clock_execution=False,
                limits=dict(artifact_bytes=MAX_ARTIFACT,total_bytes=MAX_TOTAL,index_bytes=MAX_INDEX,
                            report_bytes=MAX_REPORT,child_timeout_seconds=240),
                integrity="Canonical source and artifact consistency plus reference replay and separate oracles; not authenticated attestation")

def derived(raws,data):
    index=index_for(raws,data);summary=canonical(summarize(data,index));report=render(summary)
    require(len(summary)<=MAX_REPORT and len(report)<=MAX_REPORT,"report byte limit")
    return {"index.json":canonical(index),"summary.json":summary,"report.html":report}

def snapshot(directory):
    directory=Path(directory)
    require(directory.is_dir() and not directory.is_symlink(),"regular bundle directory")
    require({p.name for p in directory.iterdir()}==NAMES,"missing or extra artifact")
    raws={};total=0
    for name in sorted(NAMES):
        limit=MAX_INDEX if name=="index.json" else MAX_REPORT if name in ("summary.json","report.html") else MAX_ARTIFACT
        raw=read_regular(directory/name,limit);total+=len(raw)
        require(total<=MAX_TOTAL,"bundle byte limit");raws[name]=raw
    return raws

def consistency(raws):
    try:
        data=parse_artifacts(raws)
        for name,raw in derived(raws,data).items():
            require(raws[name]==raw,name+": derived/source mismatch")
        return data
    except (KeyError,TypeError,AttributeError,IndexError,RecursionError) as error:
        raise ValueError("malformed AEGIS bundle") from error

def produce(module):
    return canonical(strict_json(run_script(paths(module)[0],limit=MAX_ARTIFACT)))

def verify_all(raws):
    # First all separate oracles; reject fabricated evidence before costly reproduction.
    for n,module,_,_ in PHASES:
        run_script(paths(module)[1],raws[f"XPO-{n:03d}.json"],limit=65536)
    for n,module,_,_ in PHASES:
        run_script(paths(module)[2],limit=65536)
        require(produce(module)==raws[f"XPO-{n:03d}.json"],f"XPO-{n:03d}: reference replay mismatch")
    run_script("tests/aegis-report-controls.mjs",raws["report.html"],limit=4096)

def check(directory):
    raws=snapshot(directory);consistency(raws);verify_all(raws)
    return strict_json(raws["index.json"])

def generate(destination):
    destination=Path(destination)
    require(not destination.exists() and not destination.is_symlink(),"destination already exists")
    destination.parent.mkdir(parents=True,exist_ok=True)
    staging=Path(tempfile.mkdtemp(prefix=".aegis-",dir=destination.parent))
    try:
        raws={}
        for n,module,_,_ in PHASES:
            raws[f"XPO-{n:03d}.json"]=produce(module)
            require(sum(map(len,raws.values()))<=MAX_TOTAL,"bundle byte limit")
        data=parse_artifacts(raws);raws.update(derived(raws,data))
        for name,raw in raws.items():(staging/name).write_bytes(raw)
        consistency(snapshot(staging));verify_all(raws)
        require(not destination.exists() and not destination.is_symlink(),"destination already exists")
        staging.rename(destination)
        return strict_json(raws["index.json"])
    finally:
        if staging.exists():shutil.rmtree(staging)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("generate","check"));p.add_argument("directory",type=Path)
    a=p.parse_args()
    try:
        index=generate(a.directory) if a.operation=="generate" else check(a.directory)
    except (ValueError,OSError) as e:p.exit(1,"AEGIS laboratory refused: "+str(e)+"\n")
    print("AEGIS: eight protocols, focused tests, independent oracles, exact replay and report controls passed; authority NONE")

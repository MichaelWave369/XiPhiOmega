"""EMET E8: pinned offline fixture orchestration and minimized advisory envelope.

Not an attestation, permission, live integration, or independent custody proof.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PINS = {
    "memory": "d6e5ab1bead458d9af37636d2e81782bf4314276",
    "genesis-e3": "e5996fd680ad39f051f31659a20f8d546f1c0991",
    "genesis-e6": "a58b4d25509d96c1c7a502cb82009def1f42a55a",
    "mesh-e3": "0687f10970989194d4af554d9b189c7ce8a1ad15",
    "mesh-e4": "7912d5bab40effb621906833f0ab83bad511018f",
    "altermath": "919f3ec1fedb0f447d8bbec56cf9bccb7a4eecc8",
}
SCHEMA = "xpo.emet.ecosystem.e8.v1"
# These are fixed claims of coverage, not caller-controlled commands or verdicts.
STAGES = [
    ["E1", "reference-lab", "single-host regeneration", {"reference_records":213}],
    ["E2", "memory-witness", "native fixture", {"fixture_passed":True}],
    ["E3", "execution-coverage", "native fixture", {"fixture_passed":True}],
    ["E4", "declared-lineage", "native fixture and Python oracle", {"records":9,"refusals":6}],
    ["E5", "semantic-continuity", "native fixture and Python oracle",
     {"preserved":5648,"information_lost":2032,"refusals":9}],
    ["E6", "fragment-recovery", "native fixture and Python oracle", {"matched":9,"refusals":22}],
    ["E7", "governed-forgetting", "native fixture, minimized report", {"scenarios":10}],
]
LIMITS = {
    "execution_authorized":False,
    "independent_custody_established":False,
    "independent_observation_established":False,
    "physical_erasure_verified":False,
    "external_copy_erasure_verified":False,
    "live_integration_verified":False,
    "personal_hardware_verified":False,
    "cross_platform_rerun_in_this_report":False,
}
FORGET_CASES = {
    **{n: ["historical_receipt_valid","current_replay_denied","restart_denied"]
       for n in ("withdrawal","packet-expiry","consent-expiry","policy-change","sender-revocation","receiver-revocation")},
    "transitive-forget":["local_logical_scrub","historical_receipts_valid","current_replays_denied",
                         "unrelated_receipt_preserved","native_source_alias_denied","external_coverage_unknown"],
    "forget-restart":["local_logical_scrub","current_replays_denied","external_coverage_unknown"],
    "joint-rollback-counterexample":["native_old_receipt_reused","current_witness_refused"],
    "main-only-restore":["guard_rescrubbed","current_replays_denied","unrelated_receipt_preserved"],
}
def require(ok, message):
    if not ok:
        raise ValueError(message)

def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")

def same(a,b):
    return canonical(a)==canonical(b)

def command(args,*,cwd=ROOT,extra=None,raw=None):
    env=dict(os.environ)
    env.pop("NODE_OPTIONS",None)
    env.pop("PYTHONOPTIMIZE",None)
    env.pop("PYTHONPATH",None)
    env["PYTHONDONTWRITEBYTECODE"]="1"
    env.update(extra or {})
    p=subprocess.run(args,cwd=cwd,env=env,input=raw,capture_output=True,timeout=240)
    # Do not forward arbitrary native fixture output into the advisory or log.
    require(p.returncode==0,"fixture command failed: "+Path(args[0]).name+" / "+str(args[1:2]))
    return p.stdout

def revision(path):
    return command(["git","rev-parse","HEAD"],cwd=path).decode().strip()

def check_checkout(path,pin):
    require(path.is_dir() and revision(path)==pin,"dependency revision mismatch")
    require(not command(["git","status","--porcelain","--untracked-files=all"],cwd=path).strip(),"dependency checkout not clean")

def check_forgetting(raw):
    expected=dict(schema="phimemory9.emet.governed-forgetting.e7.v1",synthetic=True,authority="NONE",status="HELD",
        cases=[dict(case=n,checks={k:True for k in keys}) for n,keys in FORGET_CASES.items()],
        physical_erasure_verified=False,external_copy_erasure_verified=False,independent_custody_established=False)
    require(same(json.loads(raw),expected),"forgetting summary mismatch or unexpected fields")

def report(rev):
    require(type(rev) is str and len(rev)==40 and all(c in "0123456789abcdef" for c in rev),"invalid revision")
    return dict(schema=SCHEMA,synthetic=True,authority="NONE",status="HELD",release="BLOCKED",
                source_revision=rev,dependency_revisions=dict(PINS),
                stages=[dict(id=i,name=n,coverage=c,observations=v,result="FIXTURE_PASSED") for i,n,c,v in STAGES],
                limitations=dict(LIMITS),integrity="self-reported execution summary; not authenticated attestation")

def validate(value,expected_revision):
    require(same(value,report(expected_revision)),"unexpected, incomplete or promoted advisory")
    return True

def generate(deps):
    require(__debug__ and platform.system()=="Linux","Linux, non-optimized Python required")
    roots={name:(deps/name).resolve() for name in PINS}
    for name,path in roots.items():
        check_checkout(path,PINS[name])
    rev=revision(ROOT)
    require(not command(["git","status","--porcelain","--untracked-files=no"]).strip(),"tracked source dirty")
    py=sys.executable
    with tempfile.TemporaryDirectory(prefix="emet-e8-") as tmp:
        out=Path(tmp)/"lab"
        command([py,"scripts/emet_lab.py","generate",str(out)])
        command([py,"scripts/emet_lab.py","check",str(out)])
        index=json.loads((out/"index.json").read_bytes())
        require(index["total_cases"]==213 and index["authority"]=="NONE","reference lab summary")
        mem=roots["memory"]
        me={"PYTHONPATH":str(mem/"src")}
        command([py,"-m","unittest","discover","-s","tests","-p","test_emet_witness.py","-v"],cwd=mem,extra=me)
        command(["node","--test","tests/emet/execution-coverage.test.mjs"],cwd=roots["genesis-e3"],
                extra={"EMET_MESH_ROOT":str(roots["mesh-e3"])})
        for producer,oracle,var,dep in [
            ("emet-lineage-conformance.mjs","verify_emet_lineage.py","EMET_MESH_ROOT","mesh-e4"),
            ("emet-semantic-conformance.mjs","verify_emet_semantic.py","EMET_ALTERMATH_ROOT","altermath"),
            ("emet-recovery-conformance.mjs","verify_emet_recovery.py","EMET_GENESIS_ROOT","genesis-e6"),
        ]:
            raw=command(["node","tests/"+producer],extra={var:str(roots[dep])})
            command([py,"scripts/"+oracle],raw=raw)
        forgetting=command([py,"tests/test_emet_governed_forgetting.py","--evidence"],cwd=mem,extra=me)
        check_forgetting(forgetting)
    for name,path in roots.items():
        check_checkout(path,PINS[name])
    require(revision(ROOT)==rev and not command(["git","status","--porcelain","--untracked-files=no"]).strip(),"tracked source changed")
    value=report(rev)
    validate(value,rev)
    return value

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="operation",required=True)
    g=sub.add_parser("generate")
    g.add_argument("dependencies",type=Path)
    g.add_argument("output",type=Path)
    v=sub.add_parser("check")
    v.add_argument("report",type=Path)
    v.add_argument("expected_revision")
    a=p.parse_args()
    if a.operation=="generate":
        require(not a.output.exists(),"output exists")
        result=generate(a.dependencies)
        with a.output.open("xb") as f:
            f.write(canonical(result)+b"\n")
        print("E8: seven stage fixtures passed; HELD/NONE advisory written")
    else:
        raw=a.report.read_bytes()
        require(len(raw)<=16384,"report bound")
        value=json.loads(raw)
        require(raw==canonical(value)+b"\n","noncanonical advisory")
        validate(value,a.expected_revision)
        print("E8: advisory shape and expected revision matched; no execution attestation")

if __name__=="__main__":
    main()

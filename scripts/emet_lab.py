"""Operation EMET offline laboratory. Python 3.10+, Node 20+, OpenSSL 3."""
import argparse
import hashlib
import html
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
# Fixed allowlist; no commands or paths are taken from evidence.
PHASES=(
 ("XPO-010","Reciprocal dynamics","tests/emet-conformance.mjs",None,"xpo.010.emet.e0","cases",9),
 ("XPO-011","231 Gates","tests/gates-conformance.mjs","scripts/verify_gates.py","xpo.011.gates.e0","rows",36),
 ("XPO-012","Nested domains","tests/nested-conformance.mjs","scripts/verify_nested.py","xpo.012.nested.e0","rows",9),
 ("XPO-013","Resonance","tests/resonance-conformance.mjs","scripts/verify_resonance.py","xpo.013.resonance.e0","rows",9),
 ("XPO-014","Shevirah / Fragmentation","tests/shevirah-conformance.mjs","scripts/verify_shevirah.py","xpo.014.shevirah.e0","rows",9),
 ("XPO-015","Tikkun / Restoration","tests/tikkun-conformance.mjs","scripts/verify_tikkun.py","xpo.015.tikkun.e0","rows",30),
 ("XPO-016","EMET / Provenance","tests/emet-provenance-conformance.mjs","scripts/verify_emet_provenance.py","xpo.016.emet.e0","rows",51),
 ("XPO-017","Interoperability","scripts/emet_roundtrip.py",None,"xpo.017.interop.e0","rows",60),
)

def require(ok,reason):
    if not ok:
        raise ValueError(reason)

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def dump(data):
    return (json.dumps(data,sort_keys=True,indent=2,ensure_ascii=True)+"\n").encode()

def execute(path,raw=None):
    cmd=["node" if path.endswith(".mjs") else sys.executable,str(ROOT/path)]
    return subprocess.run(cmd,input=raw,capture_output=True,check=True,cwd=ROOT,timeout=180).stdout

def metadata(phase,raw):
    code,title,producer,oracle,schema,key,count=phase
    data=json.loads(raw)
    require(data["schema"]==schema and data["synthetic"] is True and data["authority"]=="NONE",code+" metadata")
    require(isinstance(data[key],list) and len(data[key])==count,code+" case count")
    verification="separate Python oracle" if oracle else ("embedded Python/OpenSSL return verification" if code=="XPO-017" else "JavaScript assertions only")
    return dict(id=code,title=title,schema=schema,cases=count,artifact=code+".json",
                sha256=sha(raw),bytes=len(raw),verification=verification)

def index_for(directory):
    entries=[metadata(p,(directory/(p[0]+".json")).read_bytes()) for p in PHASES]
    return dict(schema="xpo.018.lab.e0",synthetic=True,authority="NONE",entries=entries,
                total_cases=sum(e["cases"] for e in entries),
                integrity="SHA-256 consistency only; not an authenticated attestation")

def report(index):
    escape=html.escape
    sections=[]
    for e in index["entries"]:
        sections.append(f'<details><summary>{escape(e["id"])} · {escape(e["title"])} · {e["cases"]} cases</summary>'
                        f'<p>{escape(e["verification"])}</p><p><a href="{e["artifact"]}">Raw JSON evidence</a></p>'
                        f'<p>SHA-256: <code>{e["sha256"]}</code></p></details>')
    return ('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
            '<title>Operation EMET | Evidence laboratory</title><style>'
            'body{max-width:850px;margin:3rem auto;padding:0 1rem;background:#10151d;color:#e4e9ef;font:16px/1.6 system-ui}'
            'h1{color:#e7bc76}a{color:#8fcaff}details{border:1px solid #405063;border-radius:8px;padding:1rem;margin:.6rem 0}'
            'summary{cursor:pointer;font-weight:600}code{overflow-wrap:anywhere}p{margin:.6rem 0}</style>'
            '<h1>אמת · Operation EMET</h1><p>Offline evidence laboratory · synthetic / authority NONE</p>'
            f'<h2>{index["total_cases"]} case records across eight reference experiments</h2>'
            '<p>Includes positive and intentional refusal cases; heterogeneous record counts are not a performance score.</p>'
            +''.join(sections)+
            '<p><a href="index.json">Evidence index</a></p><p>Hashes detect mismatch against this index, not malicious replacement of both index and evidence. '
            'No native integrations, physical validation, production authority or external attestation.</p></html>\n').encode("utf-8")

def generate(destination):
    require(not destination.exists(),"destination already exists")
    destination.parent.mkdir(parents=True,exist_ok=True)
    staging=Path(tempfile.mkdtemp(prefix=".emet-",dir=destination.parent))
    try:
        for p in PHASES:
            code,_,producer,oracle,*_=p
            raw=execute(producer)
            metadata(p,raw)
            if oracle:
                execute(oracle,raw)
            (staging/(code+".json")).write_bytes(raw)
        index=index_for(staging)
        (staging/"index.json").write_bytes(dump(index))
        (staging/"report.html").write_bytes(report(index))
        check(staging)
        staging.rename(destination)
    finally:
        if staging.exists():
            shutil.rmtree(staging)

def check(directory):
    expected={p[0]+".json" for p in PHASES}|{"index.json","report.html"}
    require({p.name for p in directory.iterdir()}==expected,"unexpected or missing artifacts")
    require(all((directory/name).is_file() and not (directory/name).is_symlink() for name in expected),"not regular artifacts")
    index=index_for(directory)
    require((directory/"index.json").read_bytes()==dump(index),"index or evidence mismatch")
    require((directory/"report.html").read_bytes()==report(index),"report mismatch")
    return index

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("generate","check"))
    p.add_argument("directory",type=Path)
    args=p.parse_args()
    if args.operation=="generate":
        generate(args.directory)
    index=check(args.directory)
    print(f'EMET: {len(index["entries"])} experiments, {index["total_cases"]} case records; artifact consistency verified')

if __name__=="__main__":
    main()

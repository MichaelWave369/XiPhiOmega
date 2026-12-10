"""XiPhiOmega integrated replay. Runs only six exact, locally supplied capsules."""
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
C = {"cpu":["XiPhiOmega-First-Convergence-CPU-Reference.zip","3ebca480db8797b7615dfb8ebf4b9b841b91a79f5c7eaae468fc31d9e42f997d",["research/first-reflection/phimirror.py","research/first-reflection/verify_oracle.py","research/first-convergence/bridge.py","research/first-convergence/pocket.py","research/first-convergence/formation.py","research/first-convergence/run.py","research/first-convergence/verify-receipt.mjs"]],"interpreter":["XiPhiOmega-First-Interpreter.zip","3bd26fc29b50ebd80eff34cad3da08d0c2f26244e0288c2f18cd8beefaecffed",["adapter.mjs","make-fixture.py","src/abl-belt.mjs","altered-abl.mjs"]],"mesh":["XiPhiOmega-First-Mesh-Handoff.zip","21ee9c5374d63930580cb3979c82356dc8f1b841b68ca6fa437e0fc98fac10ff",["mesh-handoff.mjs","src/router.mjs"]],"stream":["XiPhiOmega-First-Stream-Handoff.zip","2bbe9fc0f4cd84d480cc735ad7b7a3941b4969fb23b1ea140aefc90b5015ef37",["stream-handoff.py","phistream/pocketrotor_file_source.py","phistream/pocketrotor_staging.py","phistream/safeweights.py"]],"discovery":["XiPhiOmega-First-Discovery-Handoff.zip","686db912d3b93b45275b0d23541b5c8fd890b977f505a718c990e2b94345e4a2",["discovery-handoff.py","phi_operator_discovery.py","verify-discovery.mjs"]],"witness":["XiPhiOmega-First-Witness-Handoff.zip","a99fa9eb9ff9fb75f0a9ea5b2374e589197d2299a45e5b9bfff085fc8c33571b",["verify-witness.py"]]}
BASE = "ad03feb98e1200266fca9141f02b3c2b130483e5"
HEAD = "db705c44c21598ef7f6400dd7cf02b9d5bbb9be5"
ORACLE = "ea783885363d10048c9e6b23a7d645e06f435dfa88880ddbe6f488eeff309493"
CPU_HEAD = "d1a403e7d5cfb412f3e10511cab3ed72853744f8b8e14e70d500024a5d4e430d"
MAX_CAPSULE = 1048576
MAX_STDOUT = 524288

def require(ok, msg):
    if not ok:
        raise ValueError(msg)

def sha(b):
    return sha256(b).hexdigest()

def canon(x):
    return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()

def read_capped(p, limit):
    with p.open("rb") as f:
        b=f.read(limit+1)
    require(len(b)<=limit,"byte limit")
    return b

def checked_zip(raw, pin):
    require(len(raw)<=MAX_CAPSULE and sha(raw)==pin,"archive pin mismatch")
    with ZipFile(BytesIO(raw)) as z:
        ii=z.infolist()
        require(1<=len(ii)<=32 and sum(x.file_size for x in ii)<=2*MAX_CAPSULE,"archive budget")
        names=[x.filename for x in ii]
        require(len(set(names))==len(names) and "SHA256SUMS" in names,"archive index")
        for item in ii:
            name=item.filename
            parts=PurePosixPath(name).parts
            require(re.fullmatch(r"[A-Za-z0-9._/-]{1,160}",name) and not name.startswith("/")
                    and parts and "/".join(parts)==name and all(p not in (".","..") for p in parts)
                    and stat.S_IFMT(item.external_attr>>16) in (0,stat.S_IFREG),
                    "unsafe archive member")
        manifest={}
        for line in z.read("SHA256SUMS").decode("ascii").splitlines():
            digest,name=line.split(None,1)
            require(name not in manifest and re.fullmatch(r"[0-9a-f]{64}",digest),"manifest shape")
            manifest[name]=digest
        require(set(manifest)==set(names)-{"SHA256SUMS"},"manifest coverage")
        out={name:z.read(name) for name in manifest}
        require(all(sha(b)==manifest[name] for name,b in out.items()),"member digest mismatch")
        return out

def stage(root, name, members):
    p=root/name; p.mkdir()
    for item in C[name][2]:
        dst=p/item
        dst.parent.mkdir(parents=True,exist_ok=True)
        with dst.open("xb") as f:f.write(members[item])
    return p

def run(args, cwd, timeout=45, extra=None):
    env=dict(os.environ)
    for key in ("PYTHONPATH","PYTHONHOME","PYTHONSTARTUP","PYTHONOPTIMIZE","NODE_OPTIONS","NODE_PATH"):
        env.pop(key,None)
    env.update({"PYTHONDONTWRITEBYTECODE":"1","PYTHONUTF8":"1","CUDA_VISIBLE_DEVICES":"-1","OMP_NUM_THREADS":"1","MKL_NUM_THREADS":"1",
                "OPENBLAS_NUM_THREADS":"1"})
    env.update(extra or {})
    p=subprocess.run([str(x) for x in args],cwd=cwd,env=env,
                     stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout,check=False)
    if p.returncode:
        raise RuntimeError("fixed stage failed: "+str(args[1])+": "+p.stderr.decode("utf-8","replace")[-2000:])
    require(len(p.stdout)<=MAX_STDOUT,"stage output budget")
    return p.stdout.rstrip(b"\r\n")

def exact(label, data, expected):
    require(data==expected,label+" handoff mismatch")
    return sha(data)

def assert_refusal(fn, message):
    try:
        fn()
    except ValueError as e:
        require(str(e)==message,"unexpected refusal")
    else:
        raise ValueError("bad evidence passed")

def main(out=None):
    require(not sys.flags.optimize,"do not disable assertions")
    archives={}
    raw={}
    for key,(name,pin,_) in C.items():
        raw[key]=read_capped(ROOT/"capsules"/name,MAX_CAPSULE)
        archives[key]=checked_zip(raw[key],pin)
    # Controls without running producer code on modified input.
    assert_refusal(lambda:checked_zip(raw["cpu"]+b" ",C["cpu"][1]),"archive pin mismatch")
    assert_refusal(lambda:exact("substituted-stage",archives["discovery"]["replay-1.json"],archives["stream"]["replay-1.json"]),"substituted-stage handoff mismatch")
    python=sys.executable
    node=shutil.which("node")
    require(node is not None,"Node not installed")
    require(sys.version_info[:3]==(3,14,0),"expected Python 3.14.0")
    require(run([node,"--version"],ROOT)==b"v24.12.0","expected Node 24.12.0")
    stages=[]
    with TemporaryDirectory(prefix="xi-offline-replay-") as tmp:
        tree=Path(tmp)
        d={key:stage(tree,key,value) for key,value in archives.items()}
        reflection=d["cpu"]/"research/first-reflection"
        local=d["cpu"]/"research/first-convergence"
        ro=json.loads(run([python,"-B","verify_oracle.py"],reflection))
        require(ro["digest_of_ordered_cases"]==ORACLE,"radix oracle drift")
        stages.append({"stage":"reflection","ordered_cases_sha256":ORACLE,"counts":ro["counts"]})
        coord=d["cpu"]/"cpu-replay.json"
        head=run([python,"-B",local/"run.py","--pin",BASE,"--out",coord,"--timings",d["cpu"]/"timings.json"],d["cpu"],extra={"PYTHONPATH":str(reflection)})
        require(head.decode()==CPU_HEAD,"CPU chain head drift")
        cpu_sum=exact("CPU",read_capped(coord,MAX_STDOUT),archives["cpu"]["evidence/evidence.json"])
        node_cpu=run([node,local/"verify-receipt.mjs",coord],d["cpu"])
        stages.append({"stage":"pocket-formation-cpu-reference","sha256":cpu_sum,"chain_head":CPU_HEAD,"verifier_sha256":sha(node_cpu)})
        fixture=run([python,"-B","make-fixture.py",d["cpu"]],d["interpreter"])
        exact("decimal fixture",fixture,archives["interpreter"]["fixture.json"])
        (d["interpreter"]/"fixture.json").write_bytes(fixture)
        receipt=run([node,"adapter.mjs","src/abl-belt.mjs","fixture.json","altered-abl.mjs"],d["interpreter"])
        key=exact("Interpreter",receipt,archives["interpreter"]["replay-1.json"])
        stages.append({"stage":"interpreter","sha256":key,"input_sha256":sha(fixture),"windows":json.loads(receipt)["verified_windows"]})
        m=d["mesh"]/"interpreter"; m.mkdir()
        (m/"abl-belt.mjs").write_bytes(archives["interpreter"]["src/abl-belt.mjs"])
        (m/"fixture.json").write_bytes(fixture);(m/"replay-1.json").write_bytes(receipt)
        mesh=run([node,"mesh-handoff.mjs"],d["mesh"])
        key=exact("Mesh",mesh,archives["mesh"]["replay-1.json"])
        stages.append({"stage":"mesh","sha256":key,"input_sha256":sha(receipt),"synthetic_routes":json.loads(mesh)["verified_routes"]})
        (d["stream"]/"mesh-replay.json").write_bytes(mesh)
        stream=run([python,"-B","stream-handoff.py"],d["stream"])
        key=exact("Stream",stream,archives["stream"]["replay-1.json"])
        stages.append({"stage":"stream","sha256":key,"input_sha256":sha(mesh),"cpu_outputs":json.loads(stream)["verified_outputs"]})
        (d["discovery"]/"stream-replay.json").write_bytes(stream)
        discovery=run([python,"-B","discovery-handoff.py"],d["discovery"])
        key=exact("Discovery",discovery,archives["discovery"]["replay-1.json"])
        (d["discovery"]/"replay-1.json").write_bytes(discovery)
        native_witness=run([node,"verify-discovery.mjs"],d["discovery"])
        exact("Node witness",native_witness,archives["discovery"]["witness.json"])
        stages.append({"stage":"discovery","sha256":key,"input_sha256":sha(stream),"worlds":json.loads(discovery)["worlds"]})
        (d["witness"]/"stream-replay.json").write_bytes(stream)
        (d["witness"]/"discovery-replay.json").write_bytes(discovery)
        proof=run([python,"-I","-B","verify-witness.py"],d["witness"])
        key=exact("Witness",proof,archives["witness"]["witness-1.json"])
        stages.append({"stage":"source-free-witness","sha256":key,"input_sha256":sha(discovery),
                       "shortest_programs":json.loads(proof)["shortest_programs"]})
    for k,(name,pin,_) in C.items():
        require(sha(read_capped(ROOT/"capsules"/name,MAX_CAPSULE))==pin,"capsule custody drift")
    report=canon({"schema":"xpo.integrated-replay.v1","authority":"none","repository_witness_head":HEAD,
          "capsules":[[k,C[k][1]] for k in C],"stages":stages,"chain_sha256":sha(canon(stages)),
          "failed_closed_controls":["altered-capsule","substituted-receipt"],
          "live_integration":False,"physical_storage_measured":False})
    if out is not None:
        with Path(out).open("xb") as f:f.write(report)
    print(report.decode())

if __name__=="__main__":
    require(len(sys.argv) in (1,2),"usage: python replay.py [new-receipt-path]")
    main(sys.argv[1] if len(sys.argv)==2 else None)

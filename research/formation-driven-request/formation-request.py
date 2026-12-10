from hashlib import sha256
from io import BytesIO
from itertools import product
import json, os, shutil, struct, subprocess, sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parent
PARENT="48804dd151d0a40df768d9547da8c81411bb9323add74424f2419384a849055e"
REPLAY="eb5c0ca2db74f01ded76c3b37ad37c0dbef73f7424841cc5839bfa2dcd8f98a4"
HEAD="e9a2be00350c8f4bd7de7296aaddeb68b53216bf"
FROZEN="xpo.formation-driven-request.v1"

def need(ok, msg):
    if not ok: raise ValueError(msg)
def sha(b): return sha256(b).hexdigest()
def canon(x): return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def hx(x): return sha(canon(x))

def baseline():
    with (ROOT/"baseline.zip").open("rb") as f: b=f.read(1048577)
    need(len(b)<=1048576 and sha(b)==PARENT,"parent archive pin mismatch")
    with ZipFile(BytesIO(b)) as z:
        replay=z.read("replay.py")
        need(sha(replay)==REPLAY,"replay helper pin mismatch")
        ctx={"__name__":"pinned_baseline","__file__":str(ROOT/"replay.py")}
        exec(compile(replay,"pinned_reference_replay.py","exec"),ctx)
        capsules={}
        for k in ("cpu","interpreter","mesh","stream"):
            name,pin,_=ctx["C"][k]
            capsules[k]=ctx["checked_zip"](z.read("capsules/"+name),pin)
    return capsules

def execute(temp):
    inputs=baseline()
    names={
        "formation.py":("cpu","research/first-convergence/formation.py"),
        "pocket.py":("cpu","research/first-convergence/pocket.py"),
        "abl-belt.mjs":("interpreter","src/abl-belt.mjs"),
        "router.mjs":("mesh","src/router.mjs")
    }
    for n in ("pocketrotor_file_source.py","pocketrotor_staging.py","safeweights.py"):
        p="phistream/"+n
        names[p]=("stream",p)
    (temp/"phistream").mkdir()
    (temp/"phistream/__init__.py").write_bytes(b"")
    for dst,(origin,src) in names.items():(temp/dst).write_bytes(inputs[origin][src])
    (temp/"route-request.mjs").write_bytes((ROOT/"route-request.mjs").read_bytes())
    sys.dont_write_bytecode=True
    os.environ["CUDA_VISIBLE_DEVICES"]="-1"
    sys.path.insert(0,str(temp))
    from formation import Engine, Factor
    from pocket import Address
    from phistream.pocketrotor_file_source import FilePocketSource, MatrixPocket
    import torch
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    torch.set_default_device("cpu")
    need(str(torch.__version__)=="2.10.0+cu128","pinned Torch runtime")
    node=shutil.which("node")
    need(node is not None,"Node missing")
    node_env=dict(os.environ)
    for key in ("NODE_OPTIONS","NODE_PATH"):node_env.pop(key,None)
    ver=subprocess.run([node,"--version"],env=node_env,check=True,capture_output=True,timeout=10)
    need(ver.stdout.strip()==b"v24.12.0","pinned Node runtime")
    fixed=(0,1,0,1,0)
    engine=Engine(6,{f"anchor-{i}":Factor((i,),v) for i,v in enumerate(fixed)},cap=2)
    engine.edit("gate",Factor((5,),0),0)
    matrices=(((1,2),(3,4)),((5,7),(11,13)))
    payloads=[struct.pack("<4f",*sum(m,())) for m in matrices]
    header=canon({"matrix":{"dtype":"F32","shape":[2,2,2],"data_offsets":[0,32]}})
    header+=b" "*(-len(header)%8)
    shard=struct.pack("<Q",len(header))+header+b"".join(payloads)
    file=temp/"matrices.safetensors";file.write_bytes(shard)
    source=FilePocketSource(file,max_matrix_bytes=16)
    reads=0
    steps=[]
    checks=[]
    path=temp/"request.json"
    def refused(label,func,why):
        try:func()
        except ValueError as e:need(why in str(e),"unexpected rejection "+label)
        else:raise AssertionError(label+" accepted")
        checks.append(label)
    def formation():
        f=[[k,list(v.scope),v.bit] for k,v in sorted(engine.factors.items())]
        witnesses=[list(bit) for bit in product((0,1),repeat=6)
                   if all(sum(bit[i] for i in scope)%2==p for _,scope,p in f)]
        w=engine.witness()
        need(engine.count()==len(witnesses) and (w in witnesses or w is None and not witnesses),"independent formation oracle")
        return f,w,witnesses
    def request():
        f,w,solutions=formation()
        need(len(solutions)==1 and w is not None,"nonunique formation")
        bits="".join(map(str,w))
        a=Address.from_ordinal(3,int(bits,2))
        p={"schema":"xpo.formation-request.v1","authority":"none","revision":engine.revision,
           "snapshot_sha256":hx({"factors":f,"witness":w,"revision":engine.revision}),
           "bits":bits,"pocket9":a.path}
        return {"request":p,"sha256":hx(p)}
    def plan(env, rev, expected, mode="normal"):
        path.write_bytes(canon(env))
        p=subprocess.run([node,str(temp/"route-request.mjs"),str(path),str(rev),expected,mode],
              cwd=temp,env=node_env,capture_output=True,timeout=15)
        if p.returncode:raise ValueError(p.stderr.decode("utf-8","replace").strip())
        need(len(p.stdout)<8192,"route receipt limit")
        v=json.loads(p.stdout)
        r=v["route"]
        body={key:val for key,val in r.items() if key!="receiptSha256"}
        need(v["request_sha256"]==expected and v["authority"]=="none" and r["authority"]=="NONE"
             and hx(body)==r["receiptSha256"] and r["origin"]=="SIMULATED" and r["task"]["id"].endswith(expected[:12]),
             "route binding")
        return v
    def materialize(phase):
        nonlocal reads
        env=request()
        p=env["request"]
        out=plan(env,engine.revision,env["sha256"])
        w=[int(b) for b in p["bits"]]
        parity=sum(w)%2
        name=("matrix-even","matrix-odd")[parity]
        need(out["ones"]==sum(w) and out["selected"]==name
             and out["route"]["decision"]=="ROUTE","independent route oracle")
        r=source.read_matrix(MatrixPocket("matrix",(2,2),"F32",sha(payloads[parity]),parity))
        reads+=1
        y=r @ torch.tensor([2,3],device="cpu",dtype=torch.float32)
        need(y.device.type=="cpu" and y.tolist()==[2*a+3*b for a,b in matrices[parity]],"independent scalar oracle")
        steps.append({"phase":phase,"request":env,"route_evidence":out,"matrix_sha256":sha(payloads[parity]),
                      "output":[int(x) for x in y.tolist()],"updated_nodes":engine.last_nodes,"solutions":1})
        return env
    first=materialize("initial")
    engine.edit("gate",Factor((5,),1),engine.revision)
    second=materialize("one-factor-edit")
    need(steps[0]["request"]["request"]["bits"][:-1]==steps[1]["request"]["request"]["bits"][:-1]
         and steps[0]["output"]!=steps[1]["output"],"causal counterfactual")
    refused("stale-request",lambda:plan(first,engine.revision,first["sha256"]),"stale revision")
    refused("stale-edit",lambda:engine.edit("gate",Factor((5,),0),1),"stale revision")
    bad={**second["request"],"bits":"000000"}
    refused("resealed-witness",lambda:plan({"request":bad,"sha256":hx(bad)},engine.revision,second["sha256"]),"custody mismatch")
    refused("width-rollback",lambda:engine.edit("too-wide",Factor((0,2,5),0),engine.revision),"merge width")
    need(request()==second,"width rollback changed state")
    revoked=plan(second,engine.revision,second["sha256"],"revoked")
    need(revoked["route"]["decision"]=="REFUSE" and revoked["selected"] is None,"revoked route")
    checks.append("revoked-route-no-read")
    engine.edit("conflict",Factor((5,),0),engine.revision)
    refused("contradiction-no-request",request,"nonunique formation")
    need(reads==2 and engine.count()==0,"contradiction reached worker")
    steps.append({"phase":"contradiction","revision":engine.revision,"solutions":0,"request":None,"output":None})
    engine.edit("conflict",None,engine.revision)
    materialize("remove-conflict")
    engine.edit("gate",Factor((5,),0),engine.revision)
    materialize("restore-original-factor")
    need(steps[0]["output"]==steps[-1]["output"] and steps[1]["output"]==steps[-2]["output"],"restore parity")
    need(sha(file.read_bytes())==sha(shard) and not torch.cuda.is_initialized(),"custody or device")
    return {"schema":FROZEN,"authority":"none","integrated_parent_sha256":PARENT,"xi_integrated_head":HEAD,
            "steps":steps,"steps_sha256":hx(steps),"refusal_controls":checks,"matrix_reads":reads,
            "read_payload_bytes":reads*16,"shard_sha256":sha(shard),
            "live_route":False,"physical_storage_measured":False}

if __name__=="__main__":
    need(sys.version_info[:3]==(3,14,0) and not sys.flags.optimize,"pinned Python runtime")
    with TemporaryDirectory(prefix="xpo-formation-") as d: print(canon(execute(Path(d))).decode())

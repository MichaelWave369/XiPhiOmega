"""Two controlled thread schedules around a real pinned local matrix read."""
from io import BytesIO
import json, os, shutil, struct, subprocess, sys
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread, Event, Barrier
from zipfile import ZipFile
from fence import Fence, canonical, hx, need
from hashlib import sha256

ROOT=Path(__file__).resolve().parent
PARENT="926d260413397de8d4b296b57946e616299fbba88b4497553b16c03784bed2db"
CODE="aa319246e1d3506717f5548b6c5759b15a1496da13ccfe55598d9504d7aeb65a"
ROUTE="ffbdc75bab2844fc61a318ccf1eb9590ff416932c2c9c5c73e3543251397900a"
HEAD="0a7c823f7edf5f6d81ff95a179b48e380ef674fe"
def sha(x):return sha256(x).hexdigest()

def custody(d):
    with (ROOT/"prior-formation.zip").open("rb") as f: b=f.read(1048577)
    need(len(b)<=1048576 and sha(b)==PARENT,"parent archive pin")
    with ZipFile(BytesIO(b)) as z:
        source=z.read("formation-request.py"); route=z.read("route-request.mjs")
        need(sha(source)==CODE and sha(route)==ROUTE,"producer pins")
        (d/"baseline.zip").write_bytes(z.read("baseline.zip"))
    ctx={"__name__":"prior_formation","__file__":str(d/"prior.py")}
    exec(compile(source,"prior_formation.py","exec"),ctx)
    files=ctx["baseline"]()
    (d/"route-request.mjs").write_bytes(route)
    for p,k,n in [("formation.py","cpu","research/first-convergence/formation.py"),
                   ("pocket.py","cpu","research/first-convergence/pocket.py"),
                   ("abl-belt.mjs","interpreter","src/abl-belt.mjs"),
                   ("router.mjs","mesh","src/router.mjs")]:
        (d/p).write_bytes(files[k][n])
    (d/"phistream").mkdir()
    (d/"phistream/__init__.py").write_bytes(b"")
    for n in ("pocketrotor_file_source.py","pocketrotor_staging.py","safeweights.py"):
        p="phistream/"+n;(d/p).write_bytes(files["stream"][p])

def verify(d):
    custody(d)
    sys.dont_write_bytecode=True
    os.environ["CUDA_VISIBLE_DEVICES"]="-1"
    sys.path.insert(0,str(d))
    from formation import Engine, Factor
    from pocket import Address
    from phistream.pocketrotor_file_source import FilePocketSource, MatrixPocket
    import torch
    need(str(torch.__version__)=="2.10.0+cu128","pinned Torch")
    torch.set_num_threads(1);torch.set_num_interop_threads(1);torch.set_default_device("cpu")
    node=shutil.which("node")
    env={k:v for k,v in os.environ.items() if k not in ("NODE_PATH","NODE_OPTIONS")}
    need(node is not None and subprocess.run([node,"--version"],env=env,capture_output=True,
         timeout=10,check=True).stdout.strip()==b"v24.12.0","pinned Node")
    initial={f"anchor-{i}":Factor((i,),v) for i,v in enumerate((0,1,0,1,0))}
    e=Engine(6,initial,2);e.edit("gate",Factor((5,),0),0)

    def snapshot(e):
        a=e.witness(); need(e.count()==1 and a is not None,"nonunique snapshot")
        factors=[[key,list(f.scope),f.bit] for key,f in sorted(e.factors.items())]
        need(all(sum(a[i] for i in inds)%2==v for _,inds,v in factors),"witness validity")
        bits="".join(map(str,a))
        p={"schema":"xpo.formation-request.v1","authority":"none","revision":e.revision,
           "bits":bits,"snapshot_sha256":hx({"factors":factors,"witness":a,"revision":e.revision}),
           "pocket9":Address.from_ordinal(3,int(bits,2)).path}
        return {"request":p,"sha256":hx(p)}
    def route(q):
        with TemporaryDirectory(prefix="route-",dir=d) as temp:
            f=Path(temp)/"req.json";f.write_bytes(canonical(q))
            p=subprocess.run([node,str(d/"route-request.mjs"),str(f),str(q["request"]["revision"]),q["sha256"],"normal"],
                             env=env,cwd=d,capture_output=True,timeout=12,check=True)
            need(len(p.stdout)<=8192,"receipt budget")
            return json.loads(p.stdout)
    m=((1,2,3,4),(5,7,11,13)); parts=[struct.pack("<4f",*a) for a in m]
    header=canonical({"packed":{"dtype":"F32","shape":[2,2,2],"data_offsets":[0,32]}})
    header+=b" "*(-len(header)%8)
    f=d/"fixture.safetensors"; blob=struct.pack("<Q",len(header))+header+b"".join(parts);f.write_bytes(blob)
    reader=FilePocketSource(f,max_matrix_bytes=16)
    physical_calls=[]
    def actual(name):
        i={"matrix-even":0,"matrix-odd":1}[name]
        physical_calls.append(name)
        x=reader.read_matrix(MatrixPocket("packed",(2,2),"F32",sha(parts[i]),i))
        y=(x @ torch.tensor([2,3],device="cpu",dtype=torch.float32)).tolist()
        v=m[i];need(y==[v[0]*2+v[1]*3,v[2]*2+v[3]*3],"scalar output")
        return [int(x) for x in y]
    c=Fence(e,snapshot,route,actual)
    blocked=[]
    def refusal(label,task,why):
        n=len(physical_calls)
        try:task()
        except ValueError as err:need(str(err)==why,"wrong refusal "+label+": "+str(err))
        else:raise AssertionError(label)
        need(len(physical_calls)==n,"refused read had effect")
        blocked.append([label,why,n])
    def wait(x):need(x.wait(8),"barrier timeout")
    def start(fn):
        errors=[]
        def run():
            try:fn()
            except BaseException as e:errors.append(e)
        t=Thread(target=run,daemon=True);t.start();return (t,errors)
    def join(pair):
        t,errors=pair;t.join(12)
        need(not t.is_alive(),"thread timeout")
        if errors:raise errors[0]

    # Real route, then pause its read until a concurrent editor has committed.
    old=c.prepare()
    arrived,release=Event(),Event()
    def delayed_read():
        arrived.set();wait(release)
        refusal("edit-before-read",lambda:c.read(old),"stale-revision")
    job=start(delayed_read);wait(arrived)
    def commit_new():
        c.edit("gate",Factor((5,),1));release.set()
    editor=start(commit_new);join(editor);join(job)
    need(len(physical_calls)==0,"stale plan read a matrix")

    # Admission wins this time. A separate thread observes the actual lock is held.
    ticket=c.prepare()
    inside,writer_tried,free=Event(),Event(),Event()
    def hook():inside.set();wait(writer_tried);wait(free)
    worker=start(lambda:c.read(ticket,hook));wait(inside)
    def writer():
        acquired=c.lock.acquire(blocking=False)
        if acquired:c.lock.release()
        need(not acquired,"read reservation did not hold the mutation lock")
        writer_tried.set()
        c.edit("gate",Factor((5,),0))
    editor=start(writer);wait(writer_tried);free.set();join(worker);join(editor)
    need(c.events[-2:]==[["read-completed",ticket["id"],2],["edit-committed",3]],"linearization order")
    need(c.reads[-1]["output"]==[31,61],"admitted read result")

    aba=c.prepare(); before=c.snapshot()["request"]["bits"]
    c.edit("gate",Factor((5,),1));c.edit("gate",Factor((5,),0))
    need(c.snapshot()["request"]["bits"]==before,"ABA fixture")
    refusal("edit-away-and-back",lambda:c.read(aba),"stale-revision")
    doomed=c.prepare();c.set_enabled(False)
    refusal("revoked-after-route",lambda:c.read(doomed),"policy-changed")
    c.set_enabled(True)
    refusal("revocation-not-resurrected",lambda:c.read(doomed),"policy-changed")
    now=c.prepare();altered=json.loads(canonical(now));altered["route"]["selected"]="matrix-odd"
    changed=altered["route"]["route"];changed["selected"]["nodes"]=["matrix-odd"]
    changed["receiptSha256"]=hx({k:v for k,v in changed.items() if k!="receiptSha256"})
    refusal("resealed-selection",lambda:c.read(altered),"ticket-custody")

    # Contention on a single ticket has one completed effect, independent of thread winner.
    barrier=Barrier(2,timeout=8)
    labels=[]
    def contender():
        barrier.wait()
        try:c.read(now);labels.append("read")
        except ValueError as e:need(str(e)=="duplicate","unexpected contention state");labels.append("duplicate")
    x=start(contender);y=start(contender);join(x);join(y)
    need(sorted(labels)==["duplicate","read"],"duplicate effect")
    need(physical_calls==["matrix-odd","matrix-even"] and len(c.reads)==2 and c.reads[-1]["output"]==[8,18],"actual calls")
    need(sha(f.read_bytes())==sha(blob) and not torch.cuda.is_initialized(),"fixture custody or backend")
    return {"schema":"xpo.formation-revision-fence.v1","authority":"none","xi_formation_head":HEAD,
        "parent_sha256":PARENT,"receipts":c.reads,"read_payload_bytes":32,"matrix_read_calls":physical_calls,
        "events":c.events,"blocked":blocked,"contender_outcomes":sorted(labels),
        "edit_lock_witnessed":True,"live_route":False,"persistent_exactly_once":False}

if __name__=="__main__":
    need(sys.version_info[:3]==(3,14,0) and not sys.flags.optimize,"pinned Python")
    with TemporaryDirectory(prefix="xpo-revision-fence-") as d:
        print(canonical(verify(Path(d))).decode())

"""Synthetic single-host crash recovery on a pinned, real PhiStream CPU read."""
from contextlib import closing
import hashlib
import importlib.util
import io
import json
import os
import re
from pathlib import Path
import sqlite3
import struct
import subprocess
import sys
import tempfile
import zipfile

HERE=Path(__file__).resolve().parent
PARENT="2e05f1bbeefc5051aea460960801a7171d01d1f290805cf31aa663bab5b25841"
RECEIPT="ac02023210026ed27498c72bb291e670ffea03b99996d6ab66697cec8610c87a"
def need(ok, reason):
    if not ok:
        raise RuntimeError(reason)
def encode(x):
    return json.dumps(x, sort_keys=True, separators=(",",":"), allow_nan=False).encode()
def sha(x):
    return hashlib.sha256(x).hexdigest()
def emit(**x):
    print(encode(x).decode(), flush=True)

def materialize(stage):
    with (HERE/"revision-fence.zip").open("rb") as f:
        archive=f.read(600001)
    need(len(archive)<=600000 and sha(archive)==PARENT,"parent archive mismatch")
    names=("fence.py","revision-fence.py","prior-formation.zip","fence-1.json")
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        for n in names:
            (stage/n).write_bytes(z.read(n))
    receipt=(stage/"fence-1.json").read_bytes()
    need(sha(receipt)==RECEIPT,"prior receipt mismatch")
    spec=importlib.util.spec_from_file_location("prior",stage/"revision-fence.py")
    sys.path.insert(0,str(stage))
    prior=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(prior)
    prior.custody(stage)
    return json.loads(receipt)["receipts"][-1]

def open_db(path):
    db=sqlite3.connect(path, timeout=2, isolation_level=None)
    need(db.execute("PRAGMA journal_mode=DELETE").fetchone()==("delete",),"journal mode")
    db.execute("PRAGMA synchronous=FULL")
    need(db.execute("PRAGMA synchronous").fetchone()==(2,),"sync mode")
    return db

def init(db, historic):
    db.executescript("""
    BEGIN IMMEDIATE;
    CREATE TABLE control(id INTEGER PRIMARY KEY CHECK(id=1), revision INTEGER NOT NULL,
        epoch INTEGER NOT NULL, enabled INTEGER NOT NULL CHECK(enabled IN(0,1)));
    
    CREATE TABLE requests(id TEXT PRIMARY KEY, digest TEXT NOT NULL, request BLOB NOT NULL,
        state TEXT NOT NULL CHECK(state IN('PREPARED','CLAIMED','RESULT','UNCERTAIN','REFUSED')),
        result BLOB, result_hash TEXT,
        CHECK((state='RESULT')=(result IS NOT NULL AND result_hash IS NOT NULL)));
    CREATE TABLE trail(seq INTEGER PRIMARY KEY, id TEXT NOT NULL, state TEXT NOT NULL);
    COMMIT;
    """)
    need(historic["revision"]==5 and historic["policy_epoch"]==3
         and historic["selected"]=="matrix-even","prior scope")
    db.execute("INSERT INTO control VALUES(1,5,3,1)")

def record(db, key, state, output=None):
    raw=None if output is None else encode(output)
    h=None if raw is None else sha(raw)
    db.execute("UPDATE requests SET state=?,result=?,result_hash=? WHERE id=?",
               (state,raw,h,key))
    need(db.execute("SELECT changes()").fetchone()==(1,),"request missing")
    db.execute("INSERT INTO trail(id,state) VALUES(?,?)",(key,state))

def prepare(db, request):
    raw=encode(request)
    db.execute("BEGIN IMMEDIATE")
    db.execute("INSERT INTO requests VALUES(?,?,?,'PREPARED',NULL,NULL)",
               (request["id"],sha(raw),raw))
    db.execute("INSERT INTO trail(id,state) VALUES(?,'PREPARED')",(request["id"],))
    db.commit()

def witness(db):
    return db.execute("SELECT revision,epoch,enabled FROM control WHERE id=1").fetchone()

def actual_matrix(stage):
    # FilePocketSource is staged from the previously pinned XiPhiOmega archive.
    os.environ["CUDA_VISIBLE_DEVICES"]="-1"
    sys.path.insert(0,str(stage))
    from phistream.pocketrotor_file_source import FilePocketSource, MatrixPocket
    import torch
    need(str(torch.__version__)=="2.10.0+cu128","torch pin")
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    torch.set_default_device("cpu")
    m=struct.pack("<4f",1,2,3,4)
    header=encode({"packed":{"dtype":"F32","shape":[1,2,2],"data_offsets":[0,16]}})
    header+=b" "*(-len(header)%8)
    blob=struct.pack("<Q",len(header))+header+m
    f=stage/"synthetic.safetensors"
    with f.open("xb") as out:
        out.write(blob)
    reader=FilePocketSource(f,max_matrix_bytes=16)
    mat=reader.read_matrix(MatrixPocket("packed",(2,2),"F32",sha(m),0))
    y=(mat @ torch.tensor([2,3],device="cpu",dtype=torch.float32)).tolist()
    need(y==[8.0,18.0] and not torch.cuda.is_initialized(),"matrix result")
    need(sha(f.read_bytes())==sha(blob),"matrix fixture changed")
    return [int(x) for x in y]

def worker(stage, key, presented_digest, mode):
    with closing(open_db(stage/"run.db")) as db:
        db.execute("BEGIN IMMEDIATE")
        row=db.execute("SELECT digest,request,state,result,result_hash FROM requests WHERE id=?",(key,)).fetchone()
        need(row is not None,"unknown ID")
        digest,raw,state,result,result_hash=row
        need(sha(raw)==digest,"stored request corrupt")
        req=json.loads(raw)
        need(req["id"]==key and req["authority"]=="none"
             and req["selected"]=="matrix-even" and req["payload_bytes"]==16,"request shape")
        if presented_digest!=digest:
            emit(status="digest-mismatch")
            return
        if state=="RESULT":
            need(result_hash==sha(result),"stored result corrupt")
            emit(status="replayed", result=json.loads(result), result_sha256=result_hash)
            return
        if state!="PREPARED":
            emit(status=state.lower())
            return
        expected=(req["revision"],req["epoch"],1)
        if witness(db)!=expected:
            record(db,key,"REFUSED")
            db.commit()
            emit(status="stale-or-revoked")
            return
        record(db,key,"CLAIMED")
        if mode=="before-claim-commit":
            os._exit(81)
        db.commit()
        if mode=="after-claim":
            os._exit(82)
        db.execute("BEGIN IMMEDIATE")
        need(db.execute("SELECT state FROM requests WHERE id=?",(key,)).fetchone()==("CLAIMED",),"claim lost")
        if witness(db)!=expected:
            record(db,key,"REFUSED")
            db.commit()
            emit(status="changed-after-claim")
            return
        y=actual_matrix(stage)
        emit(witness="fixture-read-completed", output=y, payload_bytes=16)
        record(db,key,"RESULT",y)
        if mode=="before-result-commit":
            os._exit(83)
        db.commit()
        if mode=="after-result-commit":
            os._exit(84)
        emit(status="finished", result=y, result_sha256=sha(encode(y)))

def inspect(stage, key):
    with closing(open_db(stage/"run.db")) as db:
        state,raw,result_hash=db.execute("SELECT state,result,result_hash FROM requests WHERE id=?",(key,)).fetchone()
        need(db.execute("PRAGMA integrity_check").fetchone()==("ok",),"database integrity")
        return [state, None if raw is None else sha(raw), result_hash]

def recover_after_owned_exit(stage,key,process):
    need(process.poll() is not None,"owned child still running")
    with closing(open_db(stage/"run.db")) as db:
        db.execute("BEGIN IMMEDIATE")
        state=db.execute("SELECT state FROM requests WHERE id=?",(key,)).fetchone()[0]
        if state=="CLAIMED":
            record(db,key,"UNCERTAIN")
        db.commit()

def run_case(root, name, fault, control=None):
    stage=root/name
    stage.mkdir()
    historic=materialize(stage)
    key="request-"+name
    req={"id":key,"authority":"none","revision":historic["revision"],"epoch":historic["policy_epoch"],
         "candidate":historic["request_sha256"],"parent_receipt_sha256":RECEIPT,
         "selected":historic["selected"],"payload_bytes":16}
    with closing(open_db(stage/"run.db")) as db:
        init(db,historic)
        prepare(db,req)
        if control:
            db.execute(control)
    digest=sha(encode(req))
    env={k:v for k,v in os.environ.items() if k.upper() not in ("PYTHONPATH","PYTHONSTARTUP","PYTHONOPTIMIZE")}
    env["CUDA_VISIBLE_DEVICES"]="-1"
    def run(mode="normal", presented=digest, code=0):
        with subprocess.Popen([sys.executable,"-B",str(Path(__file__).resolve()),"--worker",
             str(stage),key,presented,mode],cwd=stage,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE) as proc:
            try:
                stdout,stderr=proc.communicate(timeout=30)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.communicate()
                raise
        warning=None
        if stderr:
            lines=stderr.decode("utf-8").splitlines()
            need(len(lines)==2 and bool(re.fullmatch(
                r".*functional_tensor\.py:\d+: UserWarning: Failed to initialize NumPy: No module named 'numpy' \(Triggered internally at .*tensor_numpy\.cpp:\d+\.\)",
                lines[0])) and lines[1].strip().startswith("cpu = _conversion_method_template("),
                "unexpected child stderr: "+repr(stderr[:2500]))
            warning="torch-optional-numpy-unavailable"
        need(proc.returncode==code and len(stdout)<=4096,
             "controlled child failed: "+repr((proc.returncode,stderr[:2500])))
        exit_codes_observed.append(proc.returncode)
        warning_codes.append(warning)
        return proc,[json.loads(line) for line in stdout.splitlines()]
    views=[inspect(stage,key)]
    outcomes=[]
    exit_codes_observed=[]
    warning_codes=[]
    if control:
        _,o=run()
        outcomes.append(o)
        views.append(inspect(stage,key))
    else:
        exit_codes={"before-claim-commit":81,"after-claim":82,"before-result-commit":83,"after-result-commit":84}
        process,o=run(fault,code=exit_codes[fault])
        outcomes.append(o)
        views.append(inspect(stage,key))
        recover_after_owned_exit(stage,key,process)
        views.append(inspect(stage,key))
        _,o=run()
        outcomes.append(o)
        views.append(inspect(stage,key))
        _,o=run(presented=sha(encode(dict(req,selected="matrix-odd"))))
        outcomes.append(o)
        _,o=run()
        outcomes.append(o)
        views.append(inspect(stage,key))
    with closing(open_db(stage/"run.db")) as db:
        trail=[r[0] for r in db.execute("SELECT state FROM trail ORDER BY seq")]
        final=list(witness(db))
    return {"case":name,"fault":fault,"request":req,"request_sha256":digest,"views":views,
            "children":outcomes,"observed_exit_codes":exit_codes_observed,"warning_codes":warning_codes,"trail":trail,"control":final}

def main():
    with tempfile.TemporaryDirectory(prefix="xpo-recovery-") as tmp:
        root=Path(tmp)
        cases=[
            run_case(root,"preclaim","before-claim-commit"),
            run_case(root,"claimed","after-claim"),
            run_case(root,"postread","before-result-commit"),
            run_case(root,"committed","after-result-commit"),
            run_case(root,"stale","none","UPDATE control SET revision=revision+2 WHERE id=1"),
            run_case(root,"revoked","none","UPDATE control SET epoch=epoch+2 WHERE id=1"),
            run_case(root,"disabled","none","UPDATE control SET enabled=0 WHERE id=1"),
        ]
    emit(schema="xpo.durable-request-recovery.v1", authority="none", parent_zip_sha256=PARENT,
         prior_receipt_sha256=RECEIPT, sqlite_version=sqlite3.sqlite_version, journal_mode="DELETE",
         synchronous="FULL", scope="serial-owned-child-local-filesystem", cases=cases)
if __name__=="__main__":
    need(sys.version_info[:3]==(3,14,0),"pinned Python")
    if len(sys.argv)==6 and sys.argv[1]=="--worker":
        worker(Path(sys.argv[2]),*sys.argv[3:])
    else:
        need(sys.argv[1:]==[],"usage")
        main()
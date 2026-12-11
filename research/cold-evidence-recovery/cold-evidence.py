"""Offline local SQLite research. A new process reconciles evidence, not authority."""
from contextlib import closing
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import io,json,os,sqlite3,subprocess,sys,zipfile

HERE=Path(__file__).resolve().parent
PARENT="3a4018109d485980375c20eb52a5202ec5c814505beb50eb474dec9d62ea407c"
PREV="87aad01ec359a21a7b2cbc627fb1325d8627069bc68592469f5d9622c647c3ef"
def encode(o):return json.dumps(o,sort_keys=True,separators=(",",":"),allow_nan=False)
def sha(b):return sha256(b).hexdigest()
def dig(o):return sha(encode(o).encode())
def need(ok,reason):
    if not ok: raise RuntimeError(reason)
def emit(**o):print(encode(o),flush=True)
def db(root):
    c=sqlite3.connect(root/"journal.db",timeout=4,isolation_level=None)
    c.execute("PRAGMA foreign_keys=ON")
    c.execute("PRAGMA synchronous=FULL")
    need(c.execute("PRAGMA journal_mode").fetchone()==("delete",) and
         c.execute("PRAGMA synchronous").fetchone()==(2,),"journal settings")
    return c
def initialize(root,req):
    root.mkdir()
    with closing(db(root)) as c:
        c.executescript("""
        BEGIN IMMEDIATE;
        CREATE TABLE scope(id INTEGER PRIMARY KEY CHECK(id=1),revision INTEGER NOT NULL,epoch INTEGER NOT NULL);
        INSERT INTO scope VALUES(1,5,3);
        CREATE TABLE req(id TEXT PRIMARY KEY, body TEXT NOT NULL,digest TEXT NOT NULL,
            status TEXT NOT NULL CHECK(status IN('PREPARED','CLAIMED','RESULT')), result TEXT,
            CHECK((status='RESULT')=(result IS NOT NULL)));
        CREATE TABLE effects(id TEXT PRIMARY KEY REFERENCES req(id),value INTEGER NOT NULL);
        CREATE TABLE witness(id TEXT PRIMARY KEY REFERENCES effects(id), body TEXT NOT NULL, digest TEXT NOT NULL);
        CREATE TABLE event(seq INTEGER PRIMARY KEY,label TEXT NOT NULL);
        COMMIT;
        """)
        c.execute("BEGIN IMMEDIATE")
        c.execute("INSERT INTO req VALUES(?,?,?,'PREPARED',NULL)",(req["id"],encode(req),dig(req)))
        log(c,"PREPARED"); c.commit()
def log(c,s):c.execute("INSERT INTO event(label) VALUES(?)",(s,))
def read_req(c):
    row=c.execute("SELECT id,body,digest,status,result FROM req").fetchall()
    need(len(row)==1,"fixture bound")
    key,raw,d,status,result=row[0]; req=json.loads(raw)
    need(raw==encode(req) and dig(req)==d and req["id"]==key,"stored request integrity")
    return req,d,status,result
def proof(req,d,value):
    return dict(schema="xpo.same-db-effect-witness.v1",kind="sqlite-effect",authority="none",
                id=req["id"],request_sha256=d,revision=req["revision"],epoch=req["epoch"],
                value=value)
def producer(root,mode):
    with closing(db(root)) as c:
        c.execute("BEGIN IMMEDIATE")
        req,d,status,_=read_req(c)
        need(status=="PREPARED","duplicate scope")
        need(c.execute("SELECT revision,epoch FROM scope").fetchone()==(req["revision"],req["epoch"]),"stale")
        c.execute("UPDATE req SET status='CLAIMED'")
        log(c,"CLAIMED");c.commit()
        if mode=="no-effect":os._exit(71)
        if mode=="external":
            need(req["effect"]=="outside-db-fixture","wrong lane")
            with (root/"outside-effect.txt").open("xb") as f:
                f.write(b"synthetic external effect\n");f.flush();os.fsync(f.fileno())
            os._exit(74)
        need(req["effect"]=="same-db-add","wrong lane")
        c.execute("BEGIN IMMEDIATE")
        req,d,status,_=read_req(c)
        need(status=="CLAIMED" and
             c.execute("SELECT revision,epoch FROM scope").fetchone()==(req["revision"],req["epoch"]),"stale after claim")
        value=req["left"]+req["right"]
        w=proof(req,d,value)
        c.execute("INSERT INTO effects VALUES(?,?)",(req["id"],value))
        c.execute("INSERT INTO witness VALUES(?,?,?)",(req["id"],encode(w),dig(w)))
        log(c,"EFFECT_AND_WITNESS")
        if mode=="precommit":os._exit(72)
        need(mode=="postcommit","unknown cut")
        c.commit();os._exit(73)

def cold(root,presented):
    # Always scoped to reconciliation; there is no call to producer here.
    with closing(db(root)) as c:
        c.execute("BEGIN IMMEDIATE")
        req,d,status,saved=read_req(c)
        def refuse(label):
            c.rollback();emit(status=label,authority="none")
        if presented!=d:return refuse("request-mismatch")
        if status=="PREPARED":return refuse("not-claimed")
        e=c.execute("SELECT value FROM effects WHERE id=?",(req["id"],)).fetchone()
        w=c.execute("SELECT body,digest FROM witness WHERE id=?",(req["id"],)).fetchone()
        if e is None and w is None and status=="CLAIMED":return refuse("unresolved-no-commit-witness")
        if e is None or w is None or req["effect"]!="same-db-add":return refuse("inconsistent-evidence")
        value,=e
        expected=proof(req,d,value)
        if w!=(encode(expected),dig(expected)) or value!=req["left"]+req["right"]:
            return refuse("inconsistent-evidence")
        if status=="RESULT":
            if saved!=w[0]:return refuse("inconsistent-evidence")
            c.rollback();emit(status="replayed",witness=expected);return
        c.execute("UPDATE req SET status='RESULT',result=? WHERE id=? AND status='CLAIMED'",(w[0],req["id"]))
        need(c.execute("SELECT changes()").fetchone()==(1,),"state did not advance exactly once")
        log(c,"FINALIZED")
        c.commit();emit(status="finalized",witness=expected)

def inspect(root):
    with closing(db(root)) as c:
        need(c.execute("PRAGMA integrity_check").fetchone()==("ok",),"sqlite integrity")
        req,d,state,result=read_req(c)
        return dict(state=state,effects=c.execute("SELECT count(*) FROM effects").fetchone()[0],
                    witnesses=c.execute("SELECT count(*) FROM witness").fetchone()[0],
                    final_scope=list(c.execute("SELECT revision,epoch FROM scope").fetchone()),
                    trail=[row[0] for row in c.execute("SELECT label FROM event ORDER BY seq")])
def start(root,verb,tail):
    return subprocess.Popen([sys.executable,"-I","-B",str(Path(__file__).resolve()),verb,str(root),tail],
                            cwd=root,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
def done(proc,code):
    try:s,e=proc.communicate(timeout=12)
    except subprocess.TimeoutExpired:
        proc.kill();proc.communicate();raise
    need(proc.returncode==code and not e and len(s)<=4096,
         "child failed: "+repr((proc.returncode,e[:1800])))
    return json.loads(s) if s else None
def run_case(home,name,mode,revision,epoch,transform=None,race=False):
    root=home/name
    req=dict(id=name,authority="none",effect="outside-db-fixture" if mode=="external" else "same-db-add",
             revision=revision,epoch=epoch,left=8,right=18)
    initialize(root,req)
    code={"no-effect":71,"precommit":72,"postcommit":73,"external":74}.get(mode)
    if code is not None:
        need(done(start(root,"--fixture-owner",mode),code) is None,"owner produced an unexpected receipt")
    if transform:
        with closing(db(root)) as c:
            if transform=="drift":c.execute("UPDATE scope SET revision=7, epoch=4")
            if transform=="missing":c.execute("DELETE FROM witness")
            if transform=="foreign":
                body,d=c.execute("SELECT body,digest FROM witness").fetchone()
                w=json.loads(body);w["request_sha256"]="0"*64
                c.execute("UPDATE witness SET body=?,digest=?",(encode(w),dig(w)))
    before=inspect(root)
    # Cold processes get only (DB location, request digest); no handle, PID, or exit code.
    if race:
        a,b=(start(root,"--fixture-cold",dig(req)) for _ in range(2))
        got=sorted([done(a,0),done(b,0)],key=lambda q:q["status"])
    else:
        got=[done(start(root,"--fixture-cold",dig(req)),0)]
    after=inspect(root)
    repeat=done(start(root,"--fixture-cold",dig(req)),0)
    wrong=done(start(root,"--fixture-cold",dig(dict(req,epoch=99))),0)
    need(inspect(root)==after,"repeat or wrong request changed the journal")
    outside=(root/"outside-effect.txt").exists()  # harness-only negative control
    return dict(case=name,request=req,owner_exit=code,before=before,after=after,cold=got,
                repeated=repeat,altered=wrong,outside_marker_witnessed=outside)
def main():
    with (HERE/"competing-supervisors.zip").open("rb") as f:b=f.read(650001)
    need(len(b)<=650000 and sha(b)==PARENT,"parent archive pin")
    with zipfile.ZipFile(io.BytesIO(b)) as z:old=z.read("supervisors-1.json")
    need(sha(old)==PREV,"predecessor receipt pin")
    prior=json.loads(old)["request"]
    r,p=prior["revision"],prior["epoch"]
    need((r,p)==(5,3),"predecessor scope")
    with TemporaryDirectory(prefix="xpo-cold-proof-") as tmp:
        home=Path(tmp)
        cases=[run_case(home,n,m,r,p,t,x) for n,m,t,x in [
            ("prepared","none",None,False),
            ("claimed-only","no-effect",None,False),
            ("rollback","precommit",None,False),
            ("committed","postcommit",None,True),
            ("historical-after-drift","postcommit","drift",False),
            ("outer-effect","external",None,False),
            ("missing-witness","postcommit","missing",False),
            ("foreign-resealed-witness","postcommit","foreign",False)
        ]]
    emit(schema="xpo.cold-evidence-recovery.v1",authority="none",parent_sha256=PARENT,
         parent_receipt_sha256=PREV,sqlite=sqlite3.sqlite_version,cases=cases)
if __name__=="__main__":
    if len(sys.argv)==4 and sys.argv[1]=="--fixture-owner":producer(Path(sys.argv[2]),sys.argv[3])
    elif len(sys.argv)==4 and sys.argv[1]=="--fixture-cold":cold(Path(sys.argv[2]),sys.argv[3])
    else:need(sys.argv[1:]==[],"fixture arguments");main()

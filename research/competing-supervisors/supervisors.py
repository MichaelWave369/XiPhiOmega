"""Local research fixture: two independent Python processes, one SQLite request."""
from contextlib import closing
from hashlib import sha256
from pathlib import Path
from queue import Queue, Empty
from secrets import token_hex
from tempfile import TemporaryDirectory
from threading import Thread
import io,json,os,sqlite3,struct,subprocess,sys,zipfile

HERE=Path(__file__).resolve().parent
PRIOR="1cc7c32ee828c5166432bf4c4bbc6979ff5e612079d9580cfa95d920158c4904"
PREVIOUS="2381562ceec0e425b7536e478542a198c757eeef3273eddb65966d1c952e77ff"
def enc(o):return json.dumps(o,sort_keys=True,separators=(",",":"),allow_nan=False)
def sha(b):return sha256(b).hexdigest()
def digest(o):return sha(enc(o).encode())
def need(ok,msg):
    if not ok: raise RuntimeError(msg)
def emit(**o):print(enc(o),flush=True)
def open_db(root):
    c=sqlite3.connect(root/"fixture.db",timeout=4,isolation_level=None)
    c.execute("PRAGMA synchronous=FULL")
    need(c.execute("PRAGMA journal_mode").fetchone()==("delete",),"journal")
    need(c.execute("PRAGMA synchronous").fetchone()==(2,),"sync")
    return c
def readrow(c):
    return c.execute("SELECT status,owner,pid,result,result_hash FROM req WHERE id=1").fetchone()
def state(root):
    with closing(open_db(root)) as c:
        need(c.execute("PRAGMA integrity_check").fetchone()==("ok",),"integrity")
        s,o,p,r,h=readrow(c)
        need((o is None)==(p is None),"owner binding")
        if s=="RESULT":need(h==sha(r.encode()),"result integrity")
        else:need(r is None and h is None,"unexpected result")
        return s
def move(c,label):
    c.execute("INSERT INTO log(status) VALUES(?)",(label,))
def initialize(root, req):
    root.mkdir()
    (root/"matrix.f32").write_bytes(struct.pack("<4f",1,2,3,4))
    with closing(open_db(root)) as c:
        c.executescript("""
        CREATE TABLE ctrl(id INTEGER PRIMARY KEY CHECK(id=1),rev INTEGER NOT NULL,epoch INTEGER NOT NULL);
        INSERT INTO ctrl VALUES(1,5,3);
        CREATE TABLE req(id INTEGER PRIMARY KEY CHECK(id=1), digest TEXT NOT NULL, status TEXT NOT NULL
          CHECK(status IN('PREPARED','CLAIMED','RESULT','UNCERTAIN','REFUSED')),
          owner TEXT,pid INTEGER,result TEXT,result_hash TEXT,
          CHECK((status='PREPARED')=(owner IS NULL AND pid IS NULL)),
          CHECK((status='RESULT')=(result IS NOT NULL AND result_hash IS NOT NULL)));
        CREATE TABLE log(seq INTEGER PRIMARY KEY,status TEXT NOT NULL);
        """)
        c.execute("BEGIN IMMEDIATE")
        c.execute("INSERT INTO req VALUES(1,?,'PREPARED',NULL,NULL,NULL,NULL)",(digest(req),))
        move(c,"PREPARED"); c.commit()
def read_fixture(root, req):
    with (root/"matrix.f32").open("rb") as f:
        data=f.read(16)
    need(len(data)==16 and sha(data)==req["matrix_sha256"],"fixture integrity")
    a,b,c,d=struct.unpack("<4f",data)
    return [int(2*a+3*b),int(2*c+3*d)]
def child(root):
    first=json.loads(sys.stdin.readline(4096))
    req,t=first["request"],first["owner"]
    pid=os.getpid()
    need(len(t)==32,"opaque owner")
    emit(event="ready")
    need(sys.stdin.readline(32)=="claim\n","claim command")
    with closing(open_db(root)) as c:
        c.execute("BEGIN IMMEDIATE")
        s,o,p,r,h=readrow(c)
        if c.execute("SELECT digest FROM req WHERE id=1").fetchone()!=(digest(req),):
            c.rollback(); emit(event="digest-refused"); return
        if s=="RESULT":
            need(sha(r.encode())==h,"replay integrity")
            c.rollback(); emit(event="replay",output=json.loads(r),sha256=h); return
        if s!="PREPARED":
            c.rollback(); emit(event=s.lower()); return
        need(c.execute("SELECT rev,epoch FROM ctrl WHERE id=1").fetchone()==(req["revision"],req["epoch"]),
             "preclaim scope")
        c.execute("UPDATE req SET status='CLAIMED',owner=?,pid=? WHERE id=1",(t,pid))
        move(c,"CLAIMED"); c.commit()
        emit(event="admitted")
        mode=sys.stdin.readline(40).strip()
        if mode=="exit-before-read":os._exit(81)
        need(mode in {"finish","exit-after-read"},"effect command")
        c.execute("BEGIN IMMEDIATE")
        need(readrow(c)[:3]==("CLAIMED",t,pid),"fence changed")
        if c.execute("SELECT rev,epoch FROM ctrl WHERE id=1").fetchone()!=(req["revision"],req["epoch"]):
            c.execute("UPDATE req SET status='REFUSED' WHERE id=1")
            move(c,"REFUSED"); c.commit(); emit(event="scope-refused"); return
        y=read_fixture(root,req)
        emit(event="read",output=y,bytes=16)
        c.execute("UPDATE req SET status='RESULT',result=?,result_hash=? WHERE id=1",(enc(y),digest(y)))
        move(c,"RESULT")
        if mode=="exit-after-read":os._exit(82)
        c.commit(); emit(event="result",output=y,sha256=digest(y))

class Owned:
    def __init__(self,root,req):
        self.token=token_hex(16)
        self.proc=subprocess.Popen([sys.executable,"-I","-B",str(Path(__file__).resolve()),"--fixture-child",str(root)],
             cwd=root,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,encoding="utf-8")
        self.q=Queue()
        self.reader=Thread(target=self.pump,daemon=True);self.reader.start()
        self.send(enc({"request":req,"owner":self.token}))

    def pump(self):
        try:
            for ln in self.proc.stdout:
                need(len(ln)<=4096,"oversize child receipt")
                self.q.put(json.loads(ln))
        except BaseException as e:self.q.put(e)
        finally:self.q.put(None)
    def send(self,line):
        self.proc.stdin.write(line+"\n");self.proc.stdin.flush()
    def get(self):
        try: o=self.q.get(timeout=8)
        except Empty: raise RuntimeError("child receipt deadline")
        if isinstance(o,BaseException):raise o
        return o
    def wait(self,code):
        rc=self.proc.wait(timeout=8)
        need(rc==code and not self.proc.stderr.read(4096),"child exit or stderr")
        need(self.get() is None,"missing receipt exhaustion")
        return rc
    def close(self):
        if self.proc.poll() is None:
            self.proc.kill();self.proc.wait(timeout=8)
        self.reader.join(8)
        for f in (self.proc.stdin,self.proc.stdout,self.proc.stderr):f.close()

def retire(root, observed):
    """Harness only. Uses a still-held, owned child handle, not a caller PID or TTL."""
    if observed is None:return "missing-owned-handle"
    if observed.proc.poll() is None:return "owner-still-live"
    with closing(open_db(root)) as c:
        c.execute("BEGIN IMMEDIATE")
        if readrow(c)[:3]!=("CLAIMED",observed.token,observed.proc.pid):
            c.rollback();return "not-owner-of-claim"
        c.execute("UPDATE req SET status='UNCERTAIN' WHERE id=1")
        move(c,"UNCERTAIN");c.commit();return "uncertain"

def run_case(root,req,name,mode,overlap,scope=None):
    initialize(root,req)
    children=[]
    def start(r=req):
        obj=Owned(root,r);children.append(obj)
        need(obj.get()=={"event":"ready"},"ready witness");return obj
    try:
        a,b=start(),start()
        a.send("claim")
        if overlap:b.send("claim")
        ea=a.get()
        if not overlap:
            need(ea=={"event":"admitted"},"controlled ordering")
            b.send("claim")
        eb=b.get()
        events=sorted([ea["event"],eb["event"]])
        need(events==["admitted","claimed"],"multiple or missing claims")
        owner,other=(a,b) if ea["event"]=="admitted" else (b,a)
        need(owner.proc.pid!=other.proc.pid,"same process")
        exits=[other.wait(0)]
        views=[state(root)]
        denials=[retire(root,None),retire(root,other),retire(root,owner)]
        if scope:
            with closing(open_db(root)) as c:c.execute(scope)
        owner.send(mode)
        owner_events=[]
        while (event:=owner.get()) is not None:owner_events.append(event)
        code={"exit-before-read":81,"exit-after-read":82}.get(mode,0)
        rc=owner.proc.wait(timeout=8)
        need(rc==code and not owner.proc.stderr.read(4096),"owner exit witness")
        exits.append(rc)
        views.append(state(root))
        if code:
            denials.append(retire(root,None))
            views.append(state(root))
            observed=retire(root,owner)
        else:observed="not-needed"
        views.append(state(root))
        cold=start();cold.send("claim"); cold_event=cold.get();exits.append(cold.wait(0))
        bad=start(dict(req,epoch=99));bad.send("claim"); bad_event=bad.get();exits.append(bad.wait(0))
        views.append(state(root))
        with closing(open_db(root)) as c:
            trail=[a[0] for a in c.execute("SELECT status FROM log ORDER BY seq")]
            scope_final=list(c.execute("SELECT rev,epoch FROM ctrl WHERE id=1").fetchone())
        return dict(case=name,barriers=["both-ready","claim-commands-issued","effect-held"],
                 events=events,distinct_processes=True,states=views,denials=denials,
                 owner_events=owner_events,exits=exits,retirement=observed,cold=cold_event,
                 altered=bad_event,trail=trail,final_scope=scope_final)
    finally:
        for obj in children:obj.close()

def main():
    with (HERE/"durable-recovery.zip").open("rb") as f:b=f.read(600001)
    need(len(b)<=600000 and sha(b)==PRIOR,"parent pin")
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        retained=z.read("recovery-1.json")
        need(sha(retained)==PREVIOUS,"historical receipt pin")
        prior=json.loads(retained)
    base=prior["cases"][0]["request"]
    req=dict(schema="xpo.competing-supervisors.fixture.v1",authority="none",
             revision=base["revision"],epoch=base["epoch"],selected=base["selected"],
             previous_receipt_sha256=PREVIOUS,matrix_sha256=sha(struct.pack("<4f",1,2,3,4)))
    with TemporaryDirectory(prefix="xpo-competing-") as temp:
        root=Path(temp)
        cases=[run_case(root/n,req,n,"finish",True) for n in ("race-1","race-2","race-3","race-4")]
        cases += [
            run_case(root/"before",req,"crash-before","exit-before-read",False),
            run_case(root/"after",req,"crash-after","exit-after-read",False),
            run_case(root/"rev",req,"revision-drift","finish",False,"UPDATE ctrl SET rev=7 WHERE id=1"),
            run_case(root/"epoch",req,"policy-drift","finish",False,"UPDATE ctrl SET epoch=4 WHERE id=1"),
        ]
    emit(schema="xpo.competing-supervisors.v1",authority="none",parent_archive_sha256=PRIOR,
         sqlite=sqlite3.sqlite_version,request=req,request_sha256=digest(req),
         mode="single-host-rollback-journal-full-sync",cases=cases)
if __name__=="__main__":
    if len(sys.argv)==3 and sys.argv[1]=="--fixture-child":
        child(Path(sys.argv[2]))
    else:
        need(sys.argv[1:]==[],"fixture arguments");main()

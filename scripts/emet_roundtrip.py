"""XPO-017: Python producer/return verifier, Node receiver subprocess."""
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
ORIGIN=[100]*9
SEEDS=(369,636,963)
RETURN_PUB="ca93ac1705187071d67b83c7ff0efe8108e8ec4530575d7726879333dbdabe7c"


def enc(x):
    return json.dumps(x,separators=(",",":"),ensure_ascii=False).encode()


def sha(b):
    return hashlib.sha256(b).hexdigest()


def sign(root,d,value):
    key=root/"test-key.der"
    key.write_bytes(bytes.fromhex("302e020100300506032b657004220420")+bytes([d+1])*32)
    data=root/"sign.bin"
    data.write_bytes(enc(value))
    try:
        return subprocess.run(["openssl","pkeyutl","-sign","-keyform","DER","-inkey",str(key),
                               "-rawin","-in",str(data)],check=True,capture_output=True).stdout.hex()
    finally:
        key.unlink()


def packet(root,run,d,events,epoch=7,key=None):
    m=["xpo.016.commit.v1",run,epoch,d,sha(enc(ORIGIN)),len(events),sha(enc(events))]
    return [m,sign(root,d if key is None else key,m),events]


def journals(seed):
    def draw(k):
        nonlocal seed
        seed=(1664525*seed+1013904223)%2**32
        return (seed//65536)%k
    out=[]
    for d in range(3):
        batch=[]
        for i in range(36):
            a=draw(3)
            b=(a+1+draw(2))%3
            batch.append([d,i,d*3+a,d*3+b,1+draw(3)])
        out.append(batch)
    return out


def replay(j):
    x=ORIGIN.copy()
    for d,batch in enumerate(j):
        for i,(domain,seq,a,b,k) in enumerate(batch):
            assert domain==d and seq==i and a//3==b//3==d and a!=b and 0<k<=x[a]
            x=[v+k*((n==b)-(n==a)) for n,v in enumerate(x)]
    assert sum(x)==900 and all(sum(x[i:i+3])==300 for i in range(0,9,3))
    return x


def verify_return(root,raw,run,expected,response):
    if not isinstance(response,list) or len(response)!=3 or response[0]!="accepted":
        return "shape"
    _,receipt,sig=response
    if not isinstance(receipt,list) or len(receipt)!=5 or not isinstance(sig,str) or len(sig)!=128:
        return "shape"
    try:
        sigbytes=bytes.fromhex(sig)
    except ValueError:
        return "shape"
    key=root/"return-public.der"
    key.write_bytes(bytes.fromhex("302a300506032b6570032100"+RETURN_PUB))
    data=root/"return.bin"
    data.write_bytes(enc(receipt))
    sigfile=root/"return.sig"
    sigfile.write_bytes(sigbytes)
    check=subprocess.run(["openssl","pkeyutl","-verify","-pubin","-keyform","DER","-inkey",str(key),
                          "-rawin","-in",str(data),"-sigfile",str(sigfile)],capture_output=True)
    if check.returncode:
        return "signature"
    if receipt[:3]!=["xpo.017.return.v1",run,sha(raw)]:
        return "context"
    if receipt[3]!=expected or receipt[4]!=108:
        return "replay"
    return "ok"


def receive(run,raw):
    p=subprocess.run(["node",str(ROOT/"scripts/emet_receive.mjs"),str(run)],input=raw,
                     check=True,capture_output=True,timeout=10)
    return json.loads(p.stdout)


def main():
    rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        for run in SEEDS:
            j=journals(run)
            p=[packet(root,run,d,e) for d,e in enumerate(j)]
            req=lambda packets,identity=run: enc(["xpo.017.request.v1",identity,packets])
            replace=lambda q: [q,p[1],p[2]]
            raw=req(p)
            ordered=receive(run,raw)
            expected=replay(j)
            altered=[e.copy() for e in j[0]]
            altered[0][4]+=1
            boundary=[e.copy() for e in j[0]]
            boundary[0][3]=3
            cases=[
                ("ordered",raw,"ok"),
                ("reordered-domains",req([p[2],p[0],p[1]]),"ok"),
                ("missing-domain",req(p[:2]),"domains"),
                ("duplicate-domain",req([p[0],p[0],p[2]]),"domains"),
                ("missing-suffix",req(replace([p[0][0],p[0][1],j[0][:-1]])),"completeness"),
                ("signed-short",req(replace(packet(root,run,0,j[0][:-1]))),"completeness"),
                ("tamper",req(replace([p[0][0],p[0][1],altered])),"digest"),
                ("wrong-key",req(replace(packet(root,run,0,j[0],key=1))),"signature"),
                ("stale",req(replace(packet(root,run,0,j[0],epoch=6))),"context"),
                ("wrong-run",req(p,run+1),"context"),
                ("signed-boundary",req(replace(packet(root,run,0,boundary))),"event"),
                ("noncanonical",raw+b" ","wire"),
                ("invalid-utf8",b"\xff","wire"),
                ("oversized",b" "*65537,"size"),
            ]
            for name,wire,reason in cases:
                response=receive(run,wire)
                observed=verify_return(root,wire,run,expected,response) if reason=="ok" else response[1]
                assert observed==reason,(name,response,observed)
                if reason!="ok":
                    assert response==["refused",reason]
                rows.append(dict(run=run,stage="request",name=name,expected=reason,observed=observed,
                                 requestHash=sha(wire),response=response))
            receipt=ordered[1]
            badstate=expected.copy()
            badstate[0]-=1
            badstate[1]+=1
            wrong=[*receipt[:3],badstate,108]
            stale=[receipt[0],run+1,*receipt[2:]]
            sig=ordered[2]
            badsig=("0" if sig[0]!="0" else "1")+sig[1:]
            returns=[
                ("valid",raw,ordered,"ok"),
                ("altered-result",raw,["accepted",wrong,sig],"signature"),
                ("bad-signature",raw,["accepted",receipt,badsig],"signature"),
                ("signed-wrong-result",raw,["accepted",wrong,sign(root,3,wrong)],"replay"),
                ("signed-wrong-run",raw,["accepted",stale,sign(root,3,stale)],"context"),
                ("replayed-for-other-request",req([p[2],p[0],p[1]]),ordered,"context"),
            ]
            for name,wire,response,reason in returns:
                observed=verify_return(root,wire,run,expected,response)
                assert observed==reason,(name,observed)
                rows.append(dict(run=run,stage="return",name=name,expected=reason,observed=observed,
                                 requestHash=sha(wire),response=response))
    assert len(rows)==60
    print(json.dumps(dict(schema="xpo.017.interop.e0",synthetic=True,authority="NONE",rows=rows),indent=2))


if __name__=="__main__":
    main()

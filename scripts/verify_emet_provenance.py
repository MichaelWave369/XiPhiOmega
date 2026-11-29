"""Independent OpenSSL Ed25519 + Python replay oracle for XPO-016."""
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

TAG="xpo.016.commit.v1"
ORIGIN=[100]*9
SEEDS=(369,636,963)
NAMES=("ordered","reordered-domains","missing-domain","duplicate-domain","missing-suffix",
       "signed-short","tamper","reordered-events","wrong-signature","wrong-key","wrong-origin",
       "stale-epoch","wrong-run","signed-boundary","signed-gap","signed-overspend","malformed")
REASONS=("ok","ok","domains","domains","completeness","completeness","digest","digest",
         "signature","signature","context","context","context","event","event","balance","shape")


def encode(x):
    return json.dumps(x,separators=(",",":"),ensure_ascii=False).encode()


def digest(x):
    return hashlib.sha256(encode(x)).hexdigest()


def hexstr(x,n):
    return isinstance(x,str) and re.fullmatch("[0-9a-f]{"+str(n)+"}",x) is not None


def pubkeys(root):
    keys=[]
    for d in range(3):
        private=root/f"fixture{d}.der"
        private.write_bytes(bytes.fromhex("302e020100300506032b657004220420")+bytes([d+1])*32)
        public=root/f"public{d}.pem"
        subprocess.run(["openssl","pkey","-inform","DER","-in",str(private),
                        "-pubout","-out",str(public)],check=True,capture_output=True)
        private.unlink()
        keys.append(public)
    return keys


def signature_ok(root,key,manifest,signature):
    data=root/"manifest.bin"
    sig=root/"sig.bin"
    data.write_bytes(encode(manifest))
    sig.write_bytes(bytes.fromhex(signature))
    result=subprocess.run(["openssl","pkeyutl","-verify","-pubin","-inkey",str(key),
                           "-rawin","-in",str(data),"-sigfile",str(sig)],capture_output=True)
    return result.returncode==0


def validate(seed,packets,root,keys):
    def reject(reason):
        return dict(accepted=False,reason=reason,state=None,events=0)
    if not isinstance(packets,list) or len(packets)!=3:
        return reject("domains")
    ordered={}
    for p in packets:
        if not isinstance(p,dict) or set(p)!={"manifest","signature","events"}:
            return reject("shape")
        m,sig,events=p["manifest"],p["signature"],p["events"]
        if not isinstance(m,list) or len(m)!=7 or not hexstr(sig,128) or not isinstance(events,list) or len(events)>128:
            return reject("shape")
        tag,run,revision,d,base,n,h=m
        if tag!=TAG or any(type(v) is not int for v in (run,revision,d,n)) or d not in range(3) or not hexstr(base,64) or not hexstr(h,64):
            return reject("shape")
        if d in ordered:
            return reject("domains")
        if not signature_ok(root,keys[d],m,sig):
            return reject("signature")
        if (run,revision,base)!=(seed,7,digest(ORIGIN)):
            return reject("context")
        if n!=36 or len(events)!=n:
            return reject("completeness")
        if digest(events)!=h:
            return reject("digest")
        ordered[d]=events
    x=ORIGIN.copy()
    for d in range(3):
        for i,e in enumerate(ordered[d]):
            if not isinstance(e,list) or len(e)!=5 or any(type(v) is not int for v in e):
                return reject("event")
            domain,seq,a,b,k=e
            if domain!=d or seq!=i or a//3!=d or b//3!=d or a==b or not 1<=k<=900:
                return reject("event")
            if x[a]<k:
                return reject("balance")
            x=[v+k*((j==b)-(j==a)) for j,v in enumerate(x)]
    assert all(sum(x[i:i+3])==300 for i in range(0,9,3))
    return dict(accepted=True,reason="ok",state=x,events=108)


def canonical(seed):
    def draw(k):
        nonlocal seed
        seed=(1664525*seed+1013904223)%2**32
        return (seed//65536)%k
    result=[]
    for d in range(3):
        batch=[]
        for i in range(36):
            a=draw(3)
            b=(a+1+draw(2))%3
            batch.append([d,i,3*d+a,3*d+b,1+draw(3)])
        result.append(batch)
    return result


def main():
    data=json.load(sys.stdin)
    assert data["schema"]=="xpo.016.emet.e0" and data["authority"]=="NONE" and data["synthetic"] is True
    assert data["origin"]==ORIGIN and data["epoch"]==7 and data["count"]==36
    assert [(r["seed"],r["name"]) for r in data["rows"]]==[(s,n) for s in SEEDS for n in NAMES]
    with tempfile.TemporaryDirectory() as temp:
        root=Path(temp)
        keys=pubkeys(root)
        for i,seed in enumerate(SEEDS):
            rows=data["rows"][i*len(NAMES):(i+1)*len(NAMES)]
            expected=canonical(seed)
            assert [p["events"] for p in rows[0]["delivery"]]==expected
            assert rows[1]["delivery"]==[rows[0]["delivery"][i] for i in (2,0,1)]
            for row,reason in zip(rows,REASONS):
                result=validate(seed,row["delivery"],root,keys)
                assert result["reason"]==reason and result==row["out"], (row["name"],result)
                if result["accepted"]:
                    assert result==rows[0]["out"]
    print("OpenSSL/Python oracle: 51 cases, 6 accepted and 45 intentional refusals verified")


if __name__=="__main__":
    main()

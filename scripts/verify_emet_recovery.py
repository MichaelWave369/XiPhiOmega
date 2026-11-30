"""Independent byte, HMAC chain and accounting audit for EMET E6 fixtures."""
import hashlib
import hmac
import json
import sys

VARIANTS={"ordered":"ok","reordered":"ok","duplicate":"ok","missing-middle":"missing",
          "missing-suffix":"missing","conflict":"conflict","tamper":"digest","bad-index":"fragment"}
EXTRA={"stale-manifest":"pin","wrong-key":"native-authentication","wrong-head":"native-authentication",
       "wrong-record-count":"record-count","wrong-session":"context","torn-tail":"native-authentication",
       "signed-invalid-transition":"native-semantics"}

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def check_positive(row):
    m=row["manifest"]
    slots={}
    for f in row["fragments"]:
        v=bytes.fromhex(f["hex"])
        assert f["index"] not in slots or slots[f["index"]]==v
        slots[f["index"]]=v
    assert sorted(slots)==list(range((m["bytes"]+127)//128))
    raw=b"".join(slots[i] for i in sorted(slots))
    assert len(raw)==m["bytes"] and digest(raw)==m["sha256"] and raw.endswith(b"\n")
    assert row["out"]["candidate"]==raw.hex()
    pin_fields=[m[k] for k in ("schema","session","bytes","records","head","sha256")]
    assert digest(json.dumps(pin_fields,separators=(",",":")).encode())==row["expectedPin"]
    previous=None
    records=[]
    for i,line in enumerate(raw.splitlines()):
        env=json.loads(line)
        payload=env["payload"]
        computed=hmac.new(bytes([6])*32,b"PhiGenesis checkpoint v1\0"+payload.encode(),hashlib.sha256).hexdigest()
        assert env["version"]==1 and hmac.compare_digest(env["mac"],computed)
        p=json.loads(payload)
        assert p["seq"]==i and p["prev"]==previous
        records.append(p["record"])
        previous=env["mac"]
    assert previous==m["head"] and len(records)==m["records"]
    assert records[0]["session"]==m["session"]==row["out"]["session"]
    out=row["out"]
    assert out["head"]==previous and out["records"]==len(records)
    expected=["header","reserve","start","result","reserve"]
    if row["name"]!="reserved":
        expected.append("start")
    if row["name"]=="abandoned":
        expected.append("abandon")
    assert [r["kind"] for r in records]==expected
    assert out["completed"]==1
    assert out["abandoned"]==(row["name"]=="abandoned")
    assert out["pending"]==(None if out["abandoned"] else dict(stage="retrieve",started=row["name"]=="interrupted"))
    assert out["localStatus"]==("INCOMPLETE_ABANDONED" if out["abandoned"] else "INTERRUPTED")
    budget=records[1]["budget"]
    measured=records[3]["measured"]
    assert measured["workerCalls"]==1 and measured["fixtureRows"]==1296
    assert all(v==0 for k,v in measured.items() if k not in ("workerCalls","fixtureRows"))
    for k,b in budget.items():
        assert out["totals"]["reserved"][k]==2*b
        assert out["totals"]["measured"][k]==measured[k]
        assert out["totals"]["unused"][k]==b-measured[k]
        assert out["totals"]["open"][k]==(b if row["name"]=="reserved" else 0)
        assert out["totals"]["uncertain"][k]==(0 if row["name"]=="reserved" else b)

def main():
    data=json.load(sys.stdin)
    assert data["schema"]=="xpo.emet.recovery.e6.evidence" and data["synthetic"] is True and data["authority"]=="NONE"
    rows=data["rows"]
    expected=[(n,v,r) for n in ("reserved","interrupted","abandoned") for v,r in VARIANTS.items()]
    expected.extend(("extra",v,r) for v,r in EXTRA.items())
    assert [(r["name"],r["variant"],r["out"]["reason"]) for r in rows]==expected
    for row in rows:
        out=row["out"]
        assert out["status"]=="HELD" and out["authority"]=="NONE"
        assert out["matched"]==(out["reason"]=="ok")
        if out["matched"]:
            check_positive(row)
        else:
            assert out["candidate"] is None
    print("Python oracle: 9 recovered native journals independently checked; 22 JS refusal outcomes recorded")

if __name__=="__main__":
    main()

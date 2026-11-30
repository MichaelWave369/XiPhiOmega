"""Independent finite-domain semantic oracle for EMET E5."""
import hashlib
import itertools
import json
import sys

def main():
    data=json.load(sys.stdin)
    assert data["schema"]=="xpo.emet.semantic.e5.evidence"
    assert data["synthetic"] is True and data["authority"]=="NONE"
    # Build equivalence classes from all admissible eight-bit inputs.
    classes={}
    for digits in itertools.product("01",repeat=8):
        s="".join(digits)
        classes.setdefault(s.count("1"),[]).append(s)
    summary=dict(foldKnown=0,foldUnknown=0,reverseKnown=0,unfoldKnown=0)
    rows=iter(data["rows"])
    claims=[dict(kind="length",index=None),dict(kind="ones",index=None)]
    claims.extend(dict(kind="bit",index=i) for i in range(8))
    for n in range(256):
        s=format(n,"08b")
        context=f"fixture:{n}"
        provenance="UNKNOWN" if n%2 else "DECLARED"
        pin=hashlib.sha256(json.dumps(["emet.e5.source.v1",context,s,provenance],separators=(",",":")).encode()).hexdigest()
        for op in ("fold","reverse","unfold"):
            for claim in claims:
                row=next(rows)
                r=row["receipt"]
                assert row["source"]==s and r["claim"]==claim and r["operation"]==op
                assert r["context"]==context and r["sourcePin"]==pin and r["provenance"]==provenance
                assert r["schema"]=="xpo.emet.semantic.e5.v1" and r["synthetic"] is True
                assert r["authority"]=="NONE" and r["status"]=="HELD" and r["independentEvidenceEstablished"] is False
                kind,i=claim["kind"],claim["index"]
                before=8 if kind=="length" else s.count("1") if kind=="ones" else int(s[i])
                output=s.count("1") if op=="fold" else s[::-1] if op=="reverse" else s
                assert row["output"]==output
                mapped=dict(claim)
                if op=="reverse" and kind=="bit":
                    mapped["index"]=7-i
                assert r["mappedClaim"]==mapped
                possibilities=classes[s.count("1")] if op=="fold" else [s]
                possible={8 if kind=="length" else v.count("1") if kind=="ones" else int(v[i]) for v in possibilities}
                known=len(possible)==1
                assert r["before"]==dict(state="KNOWN",value=before)
                assert r["after"]==dict(state="KNOWN" if known else "UNKNOWN",value=next(iter(possible)) if known else None)
                assert r["continuity"]==("PRESERVED_FOR_CLAIM" if known else "INFORMATION_LOST")
                summary[op+("Known" if known else "Unknown")]+=1
    assert next(rows,None) is None
    assert summary==data["summary"]==dict(foldKnown=528,foldUnknown=2032,reverseKnown=2560,unfoldKnown=2560)
    c=data["collision"]
    assert c["inputs"]==["10000000","00000001"] and c["foldResults"]==[1,1]
    assert c["unfoldResults"]==c["inputs"] and len(set(c["foldHeads"]))==len(set(c["unfoldHeads"]))==1
    assert data["refusals"]==["source-rewrite","provenance-promotion","wrong-context","wrong-count","wrong-reconstruction","wrong-reversal","invalid-claim","unfold-denied","fold-denied"]
    print("Python oracle: 7680 finite claim records verified; nine JS refusal outcomes recorded")

if __name__=="__main__":
    main()

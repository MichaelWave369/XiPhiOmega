"""Independent combinatorial check of the E4 positive evidence rows."""
import hashlib
import itertools
import json
import sys

EXPECTED = {
    "native-route-shared-ancestry": (1,0,0),
    "three-agree-one-source": (1,0,0),
    "alias-acquisition": (1,0,0),
    "disjoint": (3,0,0),
    "overlap-not-transitive": (2,0,0),
    "unknown-ancestor": (1,1,0),
    "all-unknown": (0,2,0),
    "opposing-and-abstaining": (1,0,1),
    "native-council-shared-parent": (0,0,0),
}
NEGATIVE = ["cycle","missing-parent","wrong-claim","duplicate-participant","graph-rewrite","duplicate-node"]


def main():
    data=json.load(sys.stdin)
    assert data["schema"]=="xpo.emet.lineage.e4.evidence" and data["synthetic"] is True and data["authority"]=="NONE"
    assert data["nativeRoute"]["decision"]=="ROUTE"
    assert len(set(data["nativeRoute"]["selected"]["lineages"]))==2
    assert [r["name"] for r in data["rows"]]==list(EXPECTED)+NEGATIVE
    for row in data["rows"][:len(EXPECTED)]:
        graph={n["id"]:n for n in row["graph"]}
        assert len(graph)==len(row["graph"])
        canonical=[dict(graph[k],parents=sorted(graph[k]["parents"])) for k in sorted(graph)]
        pin=hashlib.sha256(json.dumps(canonical,sort_keys=True,separators=(",",":")).encode()).hexdigest()
        out=row["out"]
        assert out["graphDigest"]==pin
        results=[]
        for report in sorted(row["reports"],key=lambda r:r["participant"]):
            pending=[report["node"]]
            visited=set()
            roots=set()
            unknown=set()
            while pending:
                node=pending.pop()
                if node in visited:
                    continue
                visited.add(node)
                n=graph[node]
                if n["kind"]=="source":
                    roots.add(n["acquisition"])
                elif n["kind"]=="unknown":
                    unknown.add(node)
                else:
                    pending.extend(n["parents"])
            results.append(dict(report,roots=sorted(roots),unknown=sorted(unknown)))
        assert out["rows"]==results
        support=[r for r in results if r["position"]=="support" and not r["unknown"] and r["roots"]]
        pairs=[dict(participants=[a["participant"],b["participant"]],shared=sorted(set(a["roots"])&set(b["roots"])))
               for a,b in itertools.combinations(results,2) if set(a["roots"])&set(b["roots"])]
        assert out["overlaps"]==pairs
        candidates=[c for k in range(len(support)+1) for c in itertools.combinations(support,k)
                    if sum(len(x["roots"]) for x in c)==len(set().union(*(set(x["roots"]) for x in c)))]
        best=max(map(len,candidates))
        assert any([r["participant"] for r in c]==out["selected"] for c in candidates if len(c)==best)
        actual=(best,sum(bool(r["unknown"]) for r in results),sum(r["position"]=="oppose" for r in results))
        assert actual==EXPECTED[row["name"]]
        assert actual==(out["declaredDisjointSupportCount"],out["unknownAncestryReports"],out["opposingReports"])
        assert out["independentEvidenceEstablished"] is False and out["status"]=="HELD" and out["authority"]=="NONE"
    assert all(r==dict(name=n,refused=True) for r,n in zip(data["rows"][len(EXPECTED):],NEGATIVE))
    print("Python oracle: nine ancestry records independently checked; six JS refusal outcomes recorded")


if __name__=="__main__":
    main()

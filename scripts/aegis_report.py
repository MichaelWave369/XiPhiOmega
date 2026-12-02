"""Compact, deterministic views of recorded AEGIS evidence."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def row(label,details,slots=None,healed=None,healed_slots=None):
    result=dict(label=label,details=details)
    if slots is not None:result["slots"]=slots
    if healed is not None:result.update(healed=healed,healed_slots=healed_slots)
    return result

def slots(n,lost=(),isolated=(),repaired=()):
    return ["lost" if i in lost else "isolated" if i in isolated else "repaired" if i in repaired else "available" for i in range(n)]

def partition_view(v):
    return dict(status=v["result"]["status"],rank=v["result"]["rank"],
                destroyed=len(v["destroyed"]),isolated=len(v["isolated"]),reachable=len(v["reachable"]),
                available_payload_bytes=v["available_payload_bytes"],remote_payload_bytes=v["remote_payload_bytes"],
                payload_byte_hops=v["payload_byte_hops"])

def summarize(data,index):
    panels=[]
    def add(n,title,rows):
        panels.append(dict(id=f"XPO-{n:03d}",title=title,rows=rows))
    add(37,"Graph controls",[row(c["name"],dict(vertices=c["graph"]["vertices"],edges=c["graph"]["edges"],
             degrees=c["metrics"]["degrees"],diameter=c["metrics"]["diameter"],
             vertex_connectivity=c["metrics"]["vertex_connectivity"]["value"],
             edge_connectivity=c["metrics"]["edge_connectivity"]["value"])) for c in data[37]["cases"]])
    c=data[38]
    add(38,"Cycle code detection",[row(k+" / "+str(r["edges"]),dict(edges=r["edges"],syndrome=r["syndrome"],
        detected=r.get("detected",not r.get("undetected",False))),slots(39,lost=r["edges"]))
        for k in ("single_errors","double_errors","undetectable_cycles") for r in c[k]])
    c=data[39]
    add(39,"Conditional correction and known erasures",
        [row(k+" / "+str(r["edges"]),dict(default=r["default"]["status"],conditional=r["conditional"]["status"],
            candidate=r["default"]["candidate_edge"],truth_restored=r["truth_restored"],
            wrong_correction=r["wrong_zero_syndrome_correction"]),slots(39,lost=r["edges"]))
            for k in ("single_errors","double_errors","single_syndrome_alternatives","undetectable_cycles") for r in c[k]]
        +[row(r["name"]+" / "+str(r["erased_edges"]),dict(status=r["result"]["status"],rank=r["result"]["rank"],
            nullity=r["result"]["nullspace_dimension"],truth_restored=r["truth_restored"],unerased_errors=r["unerased_errors"]),
            slots(39,lost=r["erased_edges"])) for r in c["erasures"]])
    add(40,"Distributed erasure recovery",[row(c["scheme"]+" / nodes "+str(c["failed_nodes"]),
        dict(status=c["result"]["status"],rank=c["result"]["rank"],read_bytes=c["read_bytes"],
             erased_slots=c["erased_slots"]),slots(39,lost=c["erased_slots"])) for c in data[40]["cases"]])
    add(41,"Partition and healing",[row(c["topology"]+" / "+c["scenario"]+" / receiver "+str(c["receiver"])+" / "+c["scheme"],
        partition_view(c["before"]),slots(39,lost=c["before"]["destroyed"],isolated=c["before"]["isolated"]),
        partition_view(c["after_healing"]),slots(39,lost=c["after_healing"]["destroyed"],isolated=c["after_healing"]["isolated"]))
        for c in data[41]["cases"]])
    add(42,"Nested domains",[row(c["scheme"]+" / "+c["name"],dict(status=c["result"]["status"],
        local_repairs=c["result"]["local_repairs"],global_repairs=c["result"]["global_repairs"],
        unresolved=c["result"]["unresolved"]),slots(104,lost=c["result"]["unresolved"],
        repaired=c["result"]["local_repairs"]+c["result"]["global_repairs"])) for c in data[42]["cases"]])
    add(43,"Topology search",[row(c["name"],dict(train=c["train"],heldout=c["heldout"],edges=c["graph"]["edges"]))
        for c in data[43]["baselines"]]+[row(c["method"]+" / seed "+str(c["seed"]),
        dict(train=c["train"],heldout=c["heldout"],latent=c["latent"],edges=c["best"]["edges"],
            accepted=sum(r["accepted"] for r in c["trace"]),evaluations=len(c["trace"]))) for c in data[43]["runs"]])
    add(44,"Protected file-backed weights",[row(c["scheme"]+" / "+c["scenario"]+" / "+c["workload"]+" / seed "+str(c["seed"]),
        dict(status=c["result"]["status"],failure=c["result"]["failure"],stats=c["result"]["stats"],
            outputs=c["result"]["outputs"])) for c in data[44]["cases"]])
    return dict(schema="xpo-045-summary-v1",authority="NONE",entries=index["entries"],panels=panels,
                qualifications=["Classical synthetic research; not a production or quantum system.",
                    "Static transport costs are modeled, not measured network traffic.",
                    "XPO-044 counts actual application reads and CPU arithmetic; no GPU or throughput claim.",
                    "The symbolic source is synthetic, not an Enochian transcription.",
                    "PhiGenesis license, native recurrence contracts, real browser layout and independent maintainer reproduction remain open."])

def render(summary):
    template=(ROOT/"templates/aegis-report.html").read_text(encoding="utf8")
    payload=summary.decode("ascii").replace("<","\\u003c").strip()
    return template.replace("@@SUMMARY@@",payload).encode("utf8")

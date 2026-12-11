"""Bounded in-process revision fence for the offline Formation fixture."""
from hashlib import sha256
import json
from threading import Lock

def canonical(o):
    return json.dumps(o, sort_keys=True, separators=(",",":"), allow_nan=False).encode()

def hx(o):
    return sha256(canonical(o)).hexdigest()

def need(ok, msg):
    if not ok: raise ValueError(msg)

class Fence:
    def __init__(self, engine, build_request, invoke_route, read_matrix):
        self.lock=Lock()
        self.engine=engine
        self.build_request=build_request
        self.invoke_route=invoke_route
        self.effect=read_matrix
        self.policy_epoch=1
        self.enabled=True
        self.next_token=0
        self.issued={}
        self.consumed=set()
        self.reads=[]
        self.events=[]

    def snapshot(self):
        return self.build_request(self.engine)

    def edit(self, key, value):
        with self.lock:
            self.engine.edit(key,value,self.engine.revision)
            self.events.append(["edit-committed",self.engine.revision])
            return self.engine.revision

    def set_enabled(self, enabled):
        with self.lock:
            self.policy_epoch+=1
            self.enabled=enabled
            self.events.append(["policy",self.policy_epoch,enabled])

    def prepare(self):
        with self.lock:
            need(self.enabled,"policy-disabled")
            self.next_token+=1
            need(self.next_token<=16,"proposal-budget")
            key=self.next_token
            req=self.snapshot()
            epoch=self.policy_epoch
        response=self.invoke_route(req)
        need(response.get("schema")=="xpo.formation-route-evidence.v1" and response.get("authority")=="none"
             and response.get("request_sha256")==req["sha256"],"route-scope")
        r=response["route"]
        signed={k:v for k,v in r.items() if k!="receiptSha256"}
        need(r["receiptSha256"]==hx(signed) and r["origin"]=="SIMULATED"
             and r["authority"]=="NONE" and r["decision"]=="ROUTE","route-custody")
        wanted="matrix-"+("odd" if req["request"]["bits"].count("1")%2 else "even")
        need(response["selected"]==wanted and r["selected"]["nodes"]==[wanted],"route-selection")
        ticket={"id":key,"revision":req["request"]["revision"],"request_sha256":req["sha256"],
                "policy_epoch":epoch,"route":response}
        with self.lock:
            self.issued[key]=hx(ticket)
        return ticket

    def read(self,ticket, after_admit=None):
        with self.lock:
            tid=ticket["id"]
            need(self.issued.get(tid)==hx(ticket),"ticket-custody")
            need(tid not in self.consumed,"duplicate")
            need(self.enabled and ticket["policy_epoch"]==self.policy_epoch,"policy-changed")
            need(ticket["revision"]==self.engine.revision,"stale-revision")
            need(ticket["request_sha256"]==self.snapshot()["sha256"],"snapshot-changed")
            self.consumed.add(tid)
            if after_admit is not None: after_admit()
            selected=ticket["route"]["selected"]
            y=self.effect(selected)
            record={"ticket":tid,"revision":self.engine.revision,"policy_epoch":self.policy_epoch,
                    "request_sha256":ticket["request_sha256"],"selected":selected,"output":y}
            self.reads.append(record)
            self.events.append(["read-completed",tid,self.engine.revision])
            return record

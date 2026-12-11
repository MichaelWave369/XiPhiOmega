import {createHash} from "node:crypto";
import {readFileSync} from "node:fs";
import {deepStrictEqual as eq,throws,match} from "node:assert/strict";
const read=f=>readFileSync(new URL(f,import.meta.url));
const hash=x=>createHash("sha256").update(x).digest("hex");
const stable=x=>x===null||typeof x!=="object"?JSON.stringify(x):Array.isArray(x)?"["+x.map(stable).join(",")+"]":
 "{"+Object.keys(x).sort().map(k=>JSON.stringify(k)+":"+stable(x[k])).join(",")+"}";
const dg=x=>hash(stable(x));
const parent="3a4018109d485980375c20eb52a5202ec5c814505beb50eb474dec9d62ea407c";
const old="87aad01ec359a21a7b2cbc627fb1325d8627069bc68592469f5d9622c647c3ef";
eq(hash(read("competing-supervisors.zip")),parent);
const stop=status=>({status,authority:"none"});
const expect=(id,exit,e,w,answer,scope=[5,3])=>{
 const request={id,authority:"none",effect:exit===74?"outside-db-fixture":"same-db-add",revision:5,epoch:3,left:8,right:18};
 const base=exit===null?"PREPARED":"CLAIMED";
 const trail=exit===null?["PREPARED"]:e?["PREPARED","CLAIMED","EFFECT_AND_WITNESS"]:["PREPARED","CLAIMED"];
 const before={state:base,effects:e,witnesses:w,final_scope:scope,trail};
 const out={case:id,request,owner_exit:exit,before,after:before,cold:[stop(answer)],
  repeated:stop(answer),altered:stop("request-mismatch"),outside_marker_witnessed:exit===74};
 if(answer==="finalized"){
   const witness={schema:"xpo.same-db-effect-witness.v1",kind:"sqlite-effect",authority:"none",
     id,request_sha256:dg(request),revision:5,epoch:3,value:request.left+request.right};
   out.after={...before,state:"RESULT",trail:[...trail,"FINALIZED"]};
   out.cold=[{status:"finalized",witness}];out.repeated={status:"replayed",witness};
   if(id==="committed")out.cold.push(out.repeated);
 }
 return out;
};
const cases=[
 expect("prepared",null,0,0,"not-claimed"),
 expect("claimed-only",71,0,0,"unresolved-no-commit-witness"),
 expect("rollback",72,0,0,"unresolved-no-commit-witness"),
 expect("committed",73,1,1,"finalized"),
 expect("historical-after-drift",73,1,1,"finalized",[7,4]),
 expect("outer-effect",74,0,0,"unresolved-no-commit-witness"),
 expect("missing-witness",73,1,0,"inconsistent-evidence"),
 expect("foreign-resealed-witness",73,1,1,"inconsistent-evidence")
];
const check=x=>{
 match(x.sqlite,/^\d+\.\d+\.\d+$/);
 eq(x,{schema:"xpo.cold-evidence-recovery.v1",authority:"none",parent_sha256:parent,
   parent_receipt_sha256:old,sqlite:x.sqlite,cases});
};
const a=read("cold-1.json");
eq(a,read("cold-2.json"));eq(a,read("cold-3.json"));
const o=JSON.parse(a);eq(a.toString(),stable(o));check(o);
const changes=[
 x=>x.cases[2].before.effects++,
 x=>x.cases[3].after.trail.push("FINALIZED"),
 x=>x.cases[4].cold[0].witness.epoch=4,
 x=>x.cases[5].cold=x.cases[3].cold,
 x=>x.cases[6].after.state="RESULT",
 x=>x.cases[7].cold[0].status="finalized"
];
for(const mutate of changes){const x=structuredClone(o);mutate(x);throws(()=>check(x));}
console.log(stable({schema:"xpo.cold-evidence-independent-verification.v1",cases:cases.length,
 actual_process_exit_cuts:cases.filter(x=>x.owner_exit!==null).length,
 cold_finalizations:cases.filter(x=>x.after.state==="RESULT").length,
 cold_external_retries:0,inconsistent_receipts_refused:changes.length,
 receipt_sha256:hash(a),identical_receipts:3,launches_producer:false}));

import {createHash} from "node:crypto";
import {readFileSync} from "node:fs";
import assert from "node:assert/strict";
const folder=new URL("./",import.meta.url);
const get=(f)=>readFileSync(new URL(f,folder));
const hash=(s)=>createHash("sha256").update(s).digest("hex");
const stable=(x)=>x===null||typeof x!=="object"?JSON.stringify(x):
  Array.isArray(x)?"["+x.map(stable).join(",")+"]":
  "{"+Object.keys(x).sort().map(k=>JSON.stringify(k)+":"+stable(x[k])).join(",")+"}";
const dg=x=>hash(stable(x));
const parent="2e05f1bbeefc5051aea460960801a7171d01d1f290805cf31aa663bab5b25841";
const prior="ac02023210026ed27498c72bb291e670ffea03b99996d6ab66697cec8610c87a";
const candidate="84413c7547652c3b4c151098662b5c7006d9999b57ea88f8cbded782527c32f9";
assert.equal(hash(get("revision-fence.zip")),parent);
const result=[[1,2],[3,4]].map(row=>row[0]*2+row[1]*3);
const rh=dg(result);
const read={witness:"fixture-read-completed",output:result,payload_bytes:16};
const finished={status:"finished",result,result_sha256:rh};
const replayed={status:"replayed",result,result_sha256:rh};
const modified=[{status:"digest-mismatch"}],uncertain=[{status:"uncertain"}];
const stale=[{status:"stale-or-revoked"}];
const expected=[
  ["preclaim","before-claim-commit",[81,0,0,0],["PREPARED","PREPARED","PREPARED","RESULT","RESULT"],["PREPARED","CLAIMED","RESULT"],[[],[read,finished],modified,[replayed]],[5,3,1]],
  ["claimed","after-claim",[82,0,0,0],["PREPARED","CLAIMED","UNCERTAIN","UNCERTAIN","UNCERTAIN"],["PREPARED","CLAIMED","UNCERTAIN"],[[],uncertain,modified,uncertain],[5,3,1]],
  ["postread","before-result-commit",[83,0,0,0],["PREPARED","CLAIMED","UNCERTAIN","UNCERTAIN","UNCERTAIN"],["PREPARED","CLAIMED","UNCERTAIN"],[[read],uncertain,modified,uncertain],[5,3,1]],
  ["committed","after-result-commit",[84,0,0,0],["PREPARED","RESULT","RESULT","RESULT","RESULT"],["PREPARED","CLAIMED","RESULT"],[[read],[replayed],modified,[replayed]],[5,3,1]],
  ["stale","none",[0],["PREPARED","REFUSED"],["PREPARED","REFUSED"],[stale],[7,3,1]],
  ["revoked","none",[0],["PREPARED","REFUSED"],["PREPARED","REFUSED"],[stale],[5,5,1]],
  ["disabled","none",[0],["PREPARED","REFUSED"],["PREPARED","REFUSED"],[stale],[5,3,0]]
];
const check=x=>{
  assert.equal(x.schema,"xpo.durable-request-recovery.v1");
  assert.equal(x.authority,"none");
  assert.equal(x.scope,"serial-owned-child-local-filesystem");
  assert.equal(x.parent_zip_sha256,parent);
  assert.equal(x.prior_receipt_sha256,prior);
  assert.equal(x.journal_mode,"DELETE");
  assert.equal(x.synchronous,"FULL");
  assert.match(x.sqlite_version,/^[0-9]+\.[0-9]+\.[0-9]+$/);
  assert.equal(x.cases.length,expected.length);
  for(const [i,[name,fault,codes,views,trail,children,control]] of expected.entries()){
    const req={id:"request-"+name,authority:"none",revision:5,epoch:3,
      candidate,parent_receipt_sha256:prior,selected:"matrix-even",payload_bytes:16};
    assert.deepEqual(x.cases[i],{case:name,fault,observed_exit_codes:codes,request:req,
      request_sha256:dg(req),views:views.map(state=>[state,...(state==="RESULT"?[rh,rh]:[null,null])]),
      warning_codes:children.map(events=>events.some(e=>e.witness==="fixture-read-completed")?"torch-optional-numpy-unavailable":null),trail,children,control});
  }
};
const one=get("recovery-1.json"), two=get("recovery-2.json"), three=get("recovery-3.json");
assert.deepEqual(one,two);assert.deepEqual(one,three);
const x=JSON.parse(one);
assert.equal(one.toString(),stable(x));
check(x);
const mutations=[
  z=>z.cases[2].children[1]=[replayed],
  z=>z.cases[3].views[1][1]="0".repeat(64),
  z=>{const c=z.cases[0];c.request.selected="matrix-odd";c.request_sha256=dg(c.request);},
  z=>z.cases[1].observed_exit_codes[0]=0,
  z=>z.cases[5].control[1]=3
];
for(const mutate of mutations){
  const copy=structuredClone(x);
  mutate(copy);
  assert.throws(()=>check(copy));
}
const reads=x.cases.flatMap(c=>c.children).flat().filter(e=>e.witness==="fixture-read-completed");
console.log(stable({schema:"xpo.durable-request-independent-verifier.v1",cases:expected.length,
  deliberate_process_exits:4,fixture_matrix_reads:reads.length,
  application_matrix_payload_bytes:reads.reduce((total,e)=>total+e.payload_bytes,0),
  receipt_sha256:hash(one),inconsistent_evidence_refusals:mutations.length,replays_byte_identical:3,
  does_not_run_producer:true,power_loss_tested:false}));

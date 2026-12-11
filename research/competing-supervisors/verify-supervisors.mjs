import {createHash} from "node:crypto";
import {readFileSync} from "node:fs";
import {deepStrictEqual as eq, throws, match} from "node:assert/strict";
const read=f=>readFileSync(new URL(f,import.meta.url));
const hash=x=>createHash("sha256").update(x).digest("hex");
const stable=x=>x===null||typeof x!=="object"?JSON.stringify(x):Array.isArray(x)?
 "["+x.map(stable).join(",")+"]":"{"+Object.keys(x).sort().map(k=>JSON.stringify(k)+":"+stable(x[k])).join(",")+"}";
const digest=x=>hash(stable(x));
const parent="1cc7c32ee828c5166432bf4c4bbc6979ff5e612079d9580cfa95d920158c4904";
const old="2381562ceec0e425b7536e478542a198c757eeef3273eddb65966d1c952e77ff";
eq(hash(read("./durable-recovery.zip")),parent);
const matrix=[[1,2],[3,4]], v=[2,3];
const buf=Buffer.alloc(16);
matrix.flat().forEach((x,i)=>buf.writeFloatLE(x,i*4));
const y=matrix.map(row=>row.reduce((z,x,i)=>z+x*v[i],0));
const req={schema:"xpo.competing-supervisors.fixture.v1",authority:"none",revision:5,epoch:3,
 selected:"matrix-even",previous_receipt_sha256:old,matrix_sha256:hash(buf)};
const readEvent={event:"read",bytes:16,output:y},rh=digest(y);
const expected=(name,kind,scope=[5,3])=>{
 const isCrash=kind===81||kind===82;
 const end=isCrash?"UNCERTAIN":kind==="ok"?"RESULT":"REFUSED";
 const denials=["missing-owned-handle","not-owner-of-claim","owner-still-live"];
 if(isCrash)denials.push("missing-owned-handle");
 const owner_events=kind==="ok"?[readEvent,{event:"result",output:y,sha256:rh}]:
  kind===81?[]:kind===82?[readEvent]:[{event:"scope-refused"}];
 return {case:name,events:["admitted","claimed"],distinct_processes:true,
  barriers:["both-ready","claim-commands-issued","effect-held"],owner_events,
  exits:[0,isCrash?kind:0,0,0],denials,states:isCrash?
   ["CLAIMED","CLAIMED","CLAIMED",end,end]:["CLAIMED",end,end,end],
  retirement:isCrash?"uncertain":"not-needed",
  cold:kind==="ok"?{event:"replay",output:y,sha256:rh}:{event:end.toLowerCase()},
  altered:{event:"digest-refused"},trail:["PREPARED","CLAIMED",end],final_scope:scope};
};
const cases=[1,2,3,4].map(i=>expected("race-"+i,"ok")).concat([
 expected("crash-before",81),expected("crash-after",82),
 expected("revision-drift","refused",[7,3]),expected("policy-drift","refused",[5,4])
]);
function check(e){
 match(e.sqlite,/^\d+\.\d+\.\d+$/);
 eq(e,{schema:"xpo.competing-supervisors.v1",authority:"none",parent_archive_sha256:parent,
  sqlite:e.sqlite,request:req,request_sha256:digest(req),mode:"single-host-rollback-journal-full-sync",cases});
}
const a=read("./supervisors-1.json");
eq(a,read("./supervisors-2.json"));eq(a,read("./supervisors-3.json"));
const x=JSON.parse(a);eq(a.toString(),stable(x));check(x);
const mods=[
 z=>z.cases[0].events[1]="admitted",
 z=>z.cases[0].cold=z.cases[0].owner_events[0],
 z=>z.cases[4].denials[1]="uncertain",
 z=>z.cases[5].states[2]="PREPARED",
 z=>z.cases[6].owner_events=[readEvent],
 z=>{z.request.epoch=9;z.request_sha256=digest(z.request);}
];
for(const m of mods){const t=structuredClone(x);m(t);throws(()=>check(t));}
const reads=x.cases.flatMap(c=>c.owner_events).filter(e=>e.event==="read");
console.log(stable({schema:"xpo.competing-supervisors-independent-check.v1",
 checked_cases:cases.length,paired_claim_attempts:cases.length,fixture_reads:reads.length,
 matrix_payload_bytes:reads.reduce((n,e)=>n+e.bytes,0),replayed_results:4,
 inconsistent_receipts_refused:mods.length,identical_receipts:3,receipt_sha256:hash(a),
 launches_producer:false}));

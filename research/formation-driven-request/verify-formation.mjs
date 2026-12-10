import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { statSync, readFileSync } from 'node:fs';
const sha=x=>createHash('sha256').update(x).digest('hex');
const stable=x=>JSON.stringify(x,(_,v)=>v&&typeof v==='object'&&!Array.isArray(v)
 ? Object.fromEntries(Object.keys(v).sort().map(k=>[k,v[k]])):v);
const h=o=>sha(stable(o));
const parent='48804dd151d0a40df768d9547da8c81411bb9323add74424f2419384a849055e';
const fixed=[0,1,0,1,0], phases=['initial','one-factor-edit','contradiction','remove-conflict','restore-original-factor'];
function check(o){
 assert.equal(o.schema,'xpo.formation-driven-request.v1');assert.equal(o.authority,'none');
 assert.equal(o.integrated_parent_sha256,parent);assert.equal(o.xi_integrated_head,'e9a2be00350c8f4bd7de7296aaddeb68b53216bf');
 assert.equal(o.live_route,false);assert.equal(o.physical_storage_measured,false);
 assert.equal(o.steps_sha256,h(o.steps));assert.deepEqual(o.steps.map(x=>x.phase),phases);
 assert.equal(o.matrix_reads,4);assert.equal(o.read_payload_bytes,64);
 for(const [i,s] of o.steps.entries()){
  if(i===2){
   assert.deepEqual(s,{phase:phases[i],revision:3,solutions:0,request:null,output:null});
   continue;
  }
  const t=i===1||i===3?1:0, bits=fixed.concat(t), rev=i+1;
  assert.equal(s.solutions,1);assert.equal(s.request.sha256,h(s.request.request));
  const p=s.request.request;
  assert.equal(p.authority,'none');assert.equal(p.schema,'xpo.formation-request.v1');
  assert.equal(p.bits,bits.join(''));assert.equal(p.revision,rev);
  assert.equal(p.pocket9,parseInt(p.bits,2).toString(9).padStart(3,'0'));
  const f=fixed.map((v,j)=>['anchor-'+j,[j],v]).concat([['gate',[5],t]]);
  assert.equal(p.snapshot_sha256,h({factors:f,witness:bits,revision:rev}));
  const e=s.route_evidence,r=e.route;
  const {receiptSha256,...body}=r;
  const id=t?'odd':'even',target='matrix-'+id;
  assert.equal(e.request_sha256,s.request.sha256);assert.equal(e.authority,'none');
  assert.equal(e.ones,bits.reduce((a,b)=>a+b,0));assert.equal(e.selected,target);
  assert.equal(receiptSha256,h(body));assert.equal(r.authority,'NONE');assert.equal(r.origin,'SIMULATED');
  assert.equal(r.decision,'ROUTE');assert.deepEqual(r.selected.nodes,[target]);
  assert.equal(r.task.capability,'parity-'+id);
  assert.equal(r.task.id,'formation-'+rev+'-'+s.request.sha256.slice(0,12));
  assert(r.excluded.some(x=>x.id==='remote-temptation'&&x.reason==='REMOTE_NOT_AUTHORIZED'));
  const m=t?[5,7,11,13]:[1,2,3,4], b=Buffer.alloc(16);
  m.forEach((v,j)=>b.writeFloatLE(v,j*4));
  assert.equal(s.matrix_sha256,sha(b));assert.deepEqual(s.output,[2*m[0]+3*m[1],2*m[2]+3*m[3]]);
 }
}
const f=new URL('./formation-1.json',import.meta.url);assert(statSync(f).size<=32768);
const raw=readFileSync(f), r=JSON.parse(raw);
assert.equal(stable(r),raw.toString());check(r);
for(const mutate of [
  o=>o.steps[1].output[0]++,
  o=>{const s=o.steps[1];s.request.request.revision=1;s.request.sha256=h(s.request.request);},
  o=>{o.steps[2].request=o.steps[1].request;},
  o=>{o.authority='execute';},
  o=>{const e=o.steps[1].route_evidence;e.route.selected.nodes=['matrix-even'];const {receiptSha256,...body}=e.route;e.route.receiptSha256=h(body);}
]) {
 const c=structuredClone(r);mutate(c);c.steps_sha256=h(c.steps);assert.throws(()=>check(c));
}
console.log(stable({replay_sha256:sha(raw),matrix_reads:4,checked_phases:5,resealed_mutations_refused:5,producer_code_executed:false,authority:'none'}));

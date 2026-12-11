import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync, statSync } from 'node:fs';
const stable=x=>JSON.stringify(x,(_,v)=>v&&typeof v==='object'&&!Array.isArray(v)
 ? Object.fromEntries(Object.keys(v).sort().map(k=>[k,v[k]])):v);
const sha=b=>createHash('sha256').update(b).digest('hex');
const h=x=>sha(stable(x));
const source=new URL('./fence-1.json',import.meta.url);assert(statSync(source).size<16384);
const raw=readFileSync(source);
function req(revision, last){
 const anchors=[0,1,0,1,0], witness=[...anchors,last];
 const factors=anchors.map((n,i)=>['anchor-'+i,[i],n]).concat([['gate',[5],last]]);
 const bits=witness.join('');
 return h({schema:'xpo.formation-request.v1',authority:'none',revision,bits,
           snapshot_sha256:h({factors,witness,revision}),pocket9:parseInt(bits,2).toString(9).padStart(3,'0')});
}
function check(r){
 assert.equal(r.schema,'xpo.formation-revision-fence.v1');
 assert.equal(r.authority,'none');assert.equal(r.live_route,false);assert.equal(r.persistent_exactly_once,false);
 assert.equal(r.xi_formation_head,'0a7c823f7edf5f6d81ff95a179b48e380ef674fe');
 assert.equal(r.parent_sha256,'926d260413397de8d4b296b57946e616299fbba88b4497553b16c03784bed2db');
 assert.equal(r.edit_lock_witnessed,true);
 assert.deepEqual(r.events,[['edit-committed',2],['read-completed',2,2],['edit-committed',3],['edit-committed',4],
 ['edit-committed',5],['policy',2,false],['policy',3,true],['read-completed',5,5]]);
 assert.deepEqual(r.blocked,[['edit-before-read','stale-revision',0],['edit-away-and-back','stale-revision',1],
 ['revoked-after-route','policy-changed',1],['revocation-not-resurrected','policy-changed',1],['resealed-selection','ticket-custody',1]]);
 assert.deepEqual(r.receipts,[
 {ticket:2,revision:2,policy_epoch:1,request_sha256:req(2,1),selected:'matrix-odd',output:[31,61]},
 {ticket:5,revision:5,policy_epoch:3,request_sha256:req(5,0),selected:'matrix-even',output:[8,18]}
 ]);
 assert.deepEqual(r.matrix_read_calls,['matrix-odd','matrix-even']);assert.equal(r.read_payload_bytes,32);
 assert.deepEqual(r.contender_outcomes,['duplicate','read']);
}
const r=JSON.parse(raw);
assert.equal(stable(r),raw.toString());check(r);
for(const mutate of [a=>a.events.splice(1,2,...a.events.slice(1,3).reverse()),
 a=>{a.blocked[0][2]=1;},a=>{a.receipts[1].policy_epoch=1;},a=>{a.contender_outcomes=['read','read'];}]){
 const s=structuredClone(r);mutate(s);assert.throws(()=>check(s));
}
console.log(stable({witness_sha256:sha(raw),matrix_reads:2,mutation_controls:4,producer_code_executed:false}));

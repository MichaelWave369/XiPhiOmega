// Separate Node verifier: no import from the Python reference.
import { readFileSync, statSync } from 'node:fs';
import { createHash } from 'node:crypto';
import assert from 'node:assert/strict';
const file=process.argv[2];
if(!file||statSync(file).size>65536) throw new Error('bounded receipt required');
const raw=readFileSync(file,'utf8');
const p=JSON.parse(raw);
const sort=x=>Array.isArray(x)?x.map(sort):x&&typeof x==='object'?
  Object.fromEntries(Object.keys(x).sort().map(k=>[k,sort(x[k])])):x;
const enc=x=>JSON.stringify(sort(x));
const hash=x=>createHash('sha256').update(x).digest('hex');
function verify(r) {
 assert.equal(r.schema,'xpo.first-convergence.reference.v1');
 assert.equal(r.classification,'bounded local CPU reference');
 assert.equal(r.events.length,13);
 let prev='0'.repeat(64);
 for(const e of r.events){
    assert.equal(e.prev,prev);
    const {sha256,...body}=e;
    prev=hash(enc(body)); assert.equal(sha256,prev);
 }
 assert.equal(r.head,prev);
 assert.deepEqual(r.events.map(e=>e.phase),['R0.2',...Array(6).fill('R0.3'),'R0.4','R0.5','R0.6','R0.7','R0.8','R0.9']);
 const part=r.events.filter(e=>e.phase==='R0.3').map(e=>e.data);
 assert.deepEqual(part.map(e=>e.count),[2,1,0,1,1,2]);
 assert.equal(part[0].nodes,2*20736-1);
 assert.ok(part.slice(1).every(x=>x.coordinates===20736&&x.nodes<=90&&x.width<=10));
 assert.equal(part[2].witness_digest,null);
 const [pocket,stream,last]=[r.events[0].data,r.events[9].data,r.events[12].data];
 assert.equal(pocket.logical_leaves,(9n**18n).toString());
 assert.equal(pocket.stored_boundary_bits,2*81-1);
 assert.equal(stream.shared_payload_bytes*4,stream.independent_payload_bytes);
 assert.equal(last.digit_window,((314159265n*4n/1000n)%1000000n).toString());
 assert.equal(last.route,(BigInt(last.digit_window)%6561n).toString(9).padStart(4,'0'));
 assert.equal(last.exact_count,1);
 assert.equal(last.authority,'none');
}
assert.equal(enc(p)+'\n',raw);
verify(p);
const mutant=structuredClone(p);mutant.events[2].data.count=99;
assert.throws(()=>verify(mutant));
console.log(JSON.stringify({schema:'xpo.first-convergence.node-check.v1',event_count:p.events.length,head:p.head,mutation_rejected:true}));

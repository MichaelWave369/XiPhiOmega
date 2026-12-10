import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync, statSync } from 'node:fs';
const sha=b=>createHash('sha256').update(b).digest('hex');
const stable=x=>JSON.stringify(x,(_,v)=>v&&typeof v==='object'&&!Array.isArray(v)
  ? Object.fromEntries(Object.keys(v).sort().map(k=>[k,v[k]])):v);
const states=[0,1,2,3], names=['a','b','c'];
function perms(xs) {
  if(!xs.length) return [[]];
  return xs.flatMap((x,j)=>perms(xs.filter((_,i)=>i!==j)).map(p=>[x,...p]));
}
const p24=perms(states);
const inp=new URL('./stream-replay.json',import.meta.url);
assert(statSync(inp).size<8192);
const stream=sha(readFileSync(inp));
assert.equal(stream,'7a936b44ffa7853d859106c7cab6c67d63d051d28a747934b905245a88454714');
function verify(report) {
  assert.equal(report.schema,'xpo.first-discovery-handoff.v1');
  assert.equal(report.authority,'none');
  assert.equal(report.stream_sha256,stream);
  assert.equal(report.genesis_pin,'aa0b139fec5f8bc4ec562b0bd1b0e512f6fce75a4a61967d2e23a9bdb207097c');
  assert.equal(report.genesis_commit,'0ea4c24a3b0961fccf7d38cf2d8445e24df391bc');
  const rows=report.evidence;assert.equal(rows.length,369);assert.equal(report.worlds,369);
  assert.equal(sha(stable(rows)),report.ordered_evidence_sha256);
  let programs=0;const sizes={};
  for(const [id,r] of rows.entries()) {
    assert.equal(r.id,id);
    const tag=Buffer.alloc(2);tag.writeUInt16BE(id);
    const key=createHash('sha256').update('XPO/first-discovery/v1\0').update(Buffer.from(stream,'hex')).update(tag).digest();
    const select=i=>p24[key.readUInt16BE(i*2)%24];
    const world=Object.fromEntries(names.map((t,i)=>[t,select(i)]));
    const order=select(3);assert.deepEqual(r.order,order);
    const expected=names.flatMap(t=>order.slice(0,3).map(i=>[t,i,world[t][i]]));
    assert.deepEqual(r.observations,expected);
    assert.deepEqual(r.holdout,names.map(t=>world[t][order[3]]));
    assert.equal(r.holdout_counterfactual_a,world.a[order[0]]);
    assert.notEqual(r.holdout_counterfactual_a,r.holdout[0]);
    const dst=new Map([['0123',0]]), queue=[states];
    for(let i=0;i<queue.length;i++){
      for(const g of Object.values(world)){
        const next=queue[i].map(s=>g[s]), k=next.join('');
        if(!dst.has(k)){dst.set(k,dst.get(queue[i].join(''))+1);queue.push(next);}
      }
    }
    assert.equal(r.programs.length,dst.size);sizes[dst.size]=(sizes[dst.size]??0)+1;
    const seen=new Set();
    for(const [target,word] of r.programs){
      const k=target.join('');assert(!seen.has(k));seen.add(k);
      assert.equal(word.length,dst.get(k));
      assert.deepEqual([...word].reduce((p,t)=>p.map(s=>world[t][s]),states),target);
      programs++;
    }
  }
  assert.deepEqual(report.group_sizes,sizes);
  assert.equal(report.counts.shortest_programs_verified,programs);
  assert.equal(report.counts.training_queries,3321);
  assert.equal(report.counts.heldout_transitions_verified,1107);
  assert.equal(report.counts.holdout_only_conflicts_refused,369);
  return programs;
}
const input=new URL('./replay-1.json',import.meta.url);assert(statSync(input).size<262144);
const checked=JSON.parse(readFileSync(input));const programs=verify(checked);
for(const mutation of [
  s=>{s.authority='execute';},
  s=>{s.evidence[0].holdout[0]=(s.evidence[0].holdout[0]+1)%4;s.ordered_evidence_sha256=sha(stable(s.evidence));},
  s=>{s.evidence[0].programs[0][1]+='ab';s.ordered_evidence_sha256=sha(stable(s.evidence));}
]) {
  const copy=structuredClone(checked);mutation(copy);assert.throws(()=>verify(copy));
}
console.log(JSON.stringify({programs,heldout:1107,mutation_controls:3,external_authority:false}));

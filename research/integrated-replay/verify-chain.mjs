import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync, statSync } from 'node:fs';
const sha=b=>createHash('sha256').update(b).digest('hex');
const stable=x=>JSON.stringify(x,(_,v)=>v&&typeof v==='object'&&!Array.isArray(v)
  ? Object.fromEntries(Object.keys(v).sort().map(k=>[k,v[k]])):v);
const archives={"cpu":["XiPhiOmega-First-Convergence-CPU-Reference.zip","3ebca480db8797b7615dfb8ebf4b9b841b91a79f5c7eaae468fc31d9e42f997d"],"interpreter":["XiPhiOmega-First-Interpreter.zip","3bd26fc29b50ebd80eff34cad3da08d0c2f26244e0288c2f18cd8beefaecffed"],"mesh":["XiPhiOmega-First-Mesh-Handoff.zip","21ee9c5374d63930580cb3979c82356dc8f1b841b68ca6fa437e0fc98fac10ff"],"stream":["XiPhiOmega-First-Stream-Handoff.zip","2bbe9fc0f4cd84d480cc735ad7b7a3941b4969fb23b1ea140aefc90b5015ef37"],"discovery":["XiPhiOmega-First-Discovery-Handoff.zip","686db912d3b93b45275b0d23541b5c8fd890b977f505a718c990e2b94345e4a2"],"witness":["XiPhiOmega-First-Witness-Handoff.zip","a99fa9eb9ff9fb75f0a9ea5b2374e589197d2299a45e5b9bfff085fc8c33571b"]};
const exactStages=[["reflection","ea783885363d10048c9e6b23a7d645e06f435dfa88880ddbe6f488eeff309493"],["pocket-formation-cpu-reference","359abbe6dbd172a8ac41b3ee1ed71fba65b25381c5635d1e1254034a30eee693"],["interpreter","cf1de795b30005a3b09d3dfce56bb01c5475f268e82b59bd947a40d152345774"],["mesh","258eb59d5909ddadcbdf74edb7485adfceb31c782bc31580d8688b623ca47caa"],["stream","7a936b44ffa7853d859106c7cab6c67d63d051d28a747934b905245a88454714"],["discovery","3cdb81cb3fb9308b1177a1319f74154372a7e9da1ccc9377b37c87f916fc8f8c"],["source-free-witness","f27ae5ba934b5e28149ca6a8652191290d9bc2e5a1797c70c18aafd2eb9dd6b1"]];
const resource=(path,limit)=>{const p=new URL(path,import.meta.url);assert(statSync(p).size<=limit);return readFileSync(p);};
const digest=x=>sha(stable(x));
function verify(r){
  assert.equal(r.schema,'xpo.integrated-replay.v1');
  assert.equal(r.authority,'none');
  assert.equal(r.repository_witness_head,'db705c44c21598ef7f6400dd7cf02b9d5bbb9be5');
  assert.equal(r.live_integration,false);
  assert.equal(r.physical_storage_measured,false);
  assert.deepEqual(r.capsules,Object.entries(archives).map(([k,[,pin]])=>[k,pin]));
  assert.deepEqual(r.stages.map(x=>[x.stage,x.sha256??x.ordered_cases_sha256]),exactStages);
  assert.equal(r.chain_sha256,digest(r.stages));
  for(let i=3;i<r.stages.length;i++) assert.equal(r.stages[i].input_sha256,r.stages[i-1].sha256);
  assert.equal(r.stages[1].chain_head,'d1a403e7d5cfb412f3e10511cab3ed72853744f8b8e14e70d500024a5d4e430d');
  assert.equal(r.stages[2].input_sha256,'8b8f78e57e20e2c032e8dad118315177ca3946b78d63f90da146be746ebcf991');
  assert.deepEqual([r.stages[2].windows,r.stages[3].synthetic_routes,r.stages[4].cpu_outputs,r.stages[5].worlds,r.stages[6].shortest_programs],[1000,1000,9000,369,7176]);
}
for(const [file,pin] of Object.values(archives)) assert.equal(sha(resource('./capsules/'+file,1048576)),pin);
const raw=resource('./integrated-1.json',8192);
const report=JSON.parse(raw);
assert.equal(stable(report),raw.toString());
verify(report);
for(const edit of [
  r=>{r.authority='execute';},
  r=>{r.stages[4].input_sha256=r.stages[2].sha256;},
  r=>{r.stages[5].worlds=999;},
  r=>{r.stages=r.stages.filter(x=>x.stage!=='mesh');}
]){
  const clone=structuredClone(report);edit(clone);clone.chain_sha256=digest(clone.stages);
  assert.throws(()=>verify(clone));
}
console.log(stable({receipt_sha256:sha(raw),chain_sha256:report.chain_sha256,stages:7,causal_receipt_links:4,
                    capsule_pins:6,reseal_refusals:4,producer_code_executed:false}));

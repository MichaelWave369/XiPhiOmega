// Research-only Mesh E0 adapter. All work stays in-process; no remote dispatch.
import assert from 'node:assert/strict';
import { openSync, fstatSync, readSync, closeSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
const root=fileURLToPath(new URL('.',import.meta.url));
const sha=b=>createHash('sha256').update(b).digest('hex');
const stable=x=>JSON.stringify(x,(_,v)=>v!==null&&typeof v==='object'&&!Array.isArray(v)
  ? Object.fromEntries(Object.keys(v).sort().map(k=>[k,v[k]])):v);
const digest=x=>sha(stable(x));
function pinned(path,hash,cap=65536) {
  const fd=openSync(join(root,path),'r');
  const buf=Buffer.alloc(cap+1); let n=0;
  try {
    assert(fstatSync(fd).isFile(),'regular file required');
    for(let r;n<buf.length&&(r=readSync(fd,buf,n,buf.length-n,null))>0;) n+=r;
  } finally {closeSync(fd);}
  assert(n<=cap,'input byte budget');
  const b=buf.subarray(0,n);assert.equal(sha(b),hash,'pin mismatch');return b;
}
const routerPin='cf1140006d8b02d54d2a5429942bd8737f2aa239706beddb83da4e615d7f2156';
const ablPin='3eed0a6389855d2bdf645ef6d3fd263933d19d151c6bf20c4c18a4ac0aad3a22';
const fixturePin='8b8f78e57e20e2c032e8dad118315177ca3946b78d63f90da146be746ebcf991';
const priorPin='cf1de795b30005a3b09d3dfce56bb01c5475f268e82b59bd947a40d152345774';
const load=async(path,hash)=>import('data:text/javascript;base64,'+pinned(path,hash,16384).toString('base64'));
assert.throws(()=>pinned('src/router.mjs','0'.repeat(64)),/pin mismatch/);
const {route,verifyReceipt,EPOCH,SCHEMA}=await load('src/router.mjs',routerPin);
const {runABL,verifyABLReceipts}=await load('interpreter/abl-belt.mjs',ablPin);
assert.equal(SCHEMA,'NBGPocketMesh.E0.v1');assert.equal(EPOCH,1);
const evidence=JSON.parse(pinned('interpreter/replay-1.json',priorPin));
const {schema,cases}=JSON.parse(pinned('interpreter/fixture.json',fixturePin));
assert.equal(schema,'xpo.abl.decimal-windows.v1');assert.equal(cases.length,1000);
assert.equal(evidence.fixture_sha256,fixturePin);
assert.equal(evidence.upstream_sha256,ablPin);
const task=(id,changes={})=>({id,capability:'decimal-verify',input:'text',output:'text',privacy:'private',
  remoteConsent:false,requiredLineages:1,latencyBudgetMs:12,memoryBudgetMiB:4,...changes});
const node=(id,changes={})=>({id,revision:'r1',capabilities:['decimal-verify'],inputs:['text'],outputs:['text'],
  transport:'local',status:'admitted',validThroughEpoch:1,estimatedLatencyMs:3,workingSetMiB:2,
  lineage:'fixture-a',resident:false,...changes});
const local=node('local-abl'), fastRemote=node('remote-fast',{transport:'remote',estimatedLatencyMs:1,workingSetMiB:1});
const decoy=node('revoked',{status:'revoked'});
const grants={root:{descend:['3']},'root/3':{observe:['bits'],gear:['count-ones'],execute:['count-ones'],fold:['bits'],unfold:['bits'],ascend:['..']}};
const program=['DESCEND 3','OBSERVE bits','GEAR count-ones','EXECUTE','FOLD bits','UNFOLD bits','ASCEND','RETURN'].join('\n');
let calls=0;
const ordered=[];
function replay(row) {
  const bits=[...row.digits].map(c=>Number(c).toString(2).padStart(4,'0')).join('');
  const r=runABL({program,pockets:{root:{fields:{},links:[]},'root/3':{fields:{bits},links:[]}},grants,maxSteps:8,maxDepth:1});
  assert.equal(r.result,bits);assert.equal(r.steps,8);assert(verifyABLReceipts(r.receipts));
  assert.equal(r.authority,'SIMULATED_LOCAL / NONE');
  return {id:row.id,digits:row.digits,bits,head:r.receiptHead,steps:r.steps};
}
const rows=cases.map((row,i)=>{
  assert.equal(row.id,i);assert(/^[0-9]{6}$/.test(row.digits));
  const t=task('digit-'+i);
  const ms=[fastRemote,decoy,local];
  const r=route(t,ms);
  assert.deepEqual(r.selected,{nodes:['local-abl'],lineages:['fixture-a'],latencyMs:3,additionalMemoryMiB:2});
  assert.deepEqual(r.excluded,[{id:'remote-fast',reason:'REMOTE_NOT_AUTHORIZED'},{id:'revoked',reason:'NOT_ADMITTED'}]);
  assert.deepEqual(route(t,[...ms].reverse()),r);
  assert(verifyReceipt(r,t,ms));assert.equal(r.origin,'SIMULATED');assert.equal(r.authority,'NONE');
  const {receiptSha256,...unsigned}=r;assert.equal(digest(unsigned),receiptSha256);
  // The research harness calls a fixed local oracle. Receipt is evidence, never a dispatch permission.
  const out=replay(row);calls++;ordered.push(out);
  return {id:i,router_receipt_sha256:receiptSha256,verified_output_sha256:digest(out)};
});
assert.equal(sha(JSON.stringify(ordered)),evidence.results_sha256);
const t=task('negative');
let refusalCount=0;
const denials=[
  ['private-remote-even-with-consent',task('n1',{remoteConsent:true}),[fastRemote],'REMOTE_NOT_AUTHORIZED'],
  ['public-without-consent',task('n2',{privacy:'public'}),[fastRemote],'REMOTE_NOT_AUTHORIZED'],
  ['revoked',t,[decoy],'NOT_ADMITTED'],
  ['stale',t,[node('old',{validThroughEpoch:0})],'STALE_MANIFEST'],
  ['memory',task('n5',{memoryBudgetMiB:1}),[local],'MEMORY_BUDGET'],
  ['latency',task('n6',{latencyBudgetMs:1}),[local],'LATENCY_BUDGET'],
  ['missing-capability',t,[node('other',{capabilities:['other']})],'MISSING_CAPABILITY'],
  ['wrong-modality',t,[node('wrong',{inputs:['audio']})],'INCOMPATIBLE_INTERFACE'],
];
for(const [,request,candidates,reason] of denials) {
  const r=route(request,candidates);
  assert.equal(r.decision,'REFUSE');assert.equal(r.selected,null);assert.equal(r.excluded[0].reason,reason);
  assert.equal(r.authority,'NONE');refusalCount++;
}
const two=task('two',{requiredLineages:2});
assert.equal(route(two,[local,node('copy')]).decision,'REFUSE');refusalCount++;
const second=node('second',{lineage:'fixture-b'});
assert.deepEqual(route(two,[second,local]).selected.nodes,['local-abl','second']);
assert.equal(route({...two,memoryBudgetMiB:3},[local,second]).decision,'REFUSE');refusalCount++;
assert.throws(()=>route(t,[local,local]),/unique/);refusalCount++;
const r=route(t,[local]);
assert.equal(verifyReceipt({...r,authority:'EXECUTE'},t,[local]),false);refusalCount++;
assert.equal(verifyReceipt(r,task('changed-task'),[local]),false);refusalCount++;
assert.equal(verifyReceipt(r,t,[{...local,revision:'r2'}]),false);refusalCount++;
assert.equal(calls,1000);
console.log(JSON.stringify({schema:'xpo.first-mesh-handoff.v1',authority:'NONE',router_origin:'SIMULATED',
  node:process.versions.node,xi_commit:'07d454bd85611f9142d28eed3fded73c1c957f40',
  mesh_commit:'7912d5bab40effb621906833f0ab83bad511018f',mesh_source_sha256:routerPin,abl_source_sha256:ablPin,
  fixture_sha256:fixturePin,prior_receipt_sha256:priorPin,verified_routes:rows.length,independent_positive_controls:1,
  refused_controls:refusalCount+1,verified_abl_calls:calls,ordered_results_sha256:evidence.results_sha256,
  bound_handoffs_sha256:digest(rows),handoffs:rows}));

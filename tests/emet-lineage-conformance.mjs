import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {resolve,join} from 'node:path';
import {pathToFileURL} from 'node:url';
import {reviewLineage,graphPin} from '../src/emet-lineage.mjs';
const root=process.env.EMET_MESH_ROOT;
assert.ok(root,'explicit pinned PocketMesh source required');
const {route,verifyReceipt}=await import(pathToFileURL(resolve(root,'src/router.mjs')));
const {TASK,MANIFESTS}=await import(pathToFileURL(resolve(root,'src/fixtures.mjs')));
const task={...TASK,requiredLineages:2};
const base=MANIFESTS[0];
const manifests=['a','b','c'].map(id=>({...base,id,lineage:'family-'+id}));
const receipt=route(task,manifests);
assert.equal(receipt.decision,'ROUTE');assert.ok(verifyReceipt(receipt,task,manifests));
assert.equal(receipt.selected.lineages.length,2);
const claim='fixture-claim',source=(id,acquisition=id)=>({id,kind:'source',parents:[],acquisition}),
  derived=(id,parents)=>({id,kind:'derived',parents,acquisition:null}),
  unknown=id=>({id,kind:'unknown',parents:[],acquisition:null}),
  report=(participant,node,position='support')=>({participant,claim,position,node});
const rows=[];
function run(name,g,r,count,unknownCount=0,opposing=0){
  const options={claim,expectedDigest:graphPin(g)};
  const out=reviewLineage(g,r,options);
  assert.equal(out.declaredDisjointSupportCount,count,name);
  assert.equal(out.unknownAncestryReports,unknownCount,name);
  assert.equal(out.opposingReports,opposing,name);
  assert.equal(out.independentEvidenceEstablished,false);assert.equal(out.status,'HELD');
  assert.deepEqual(reviewLineage([...g].reverse().map(n=>({...n,parents:[...n.parents].reverse()})),[...r].reverse(),options),out);
  rows.push({name,graph:g,reports:r,out});
}
const shared=[source('s'),derived('a',['s']),derived('b',['a']),derived('c',['s'])];
run('native-route-shared-ancestry',shared,receipt.selected.nodes.map(n=>report(n,n)),1);
run('three-agree-one-source',shared,['a','b','c'].map(n=>report(n,n)),1);
run('alias-acquisition',[source('s1','same-event'),source('s2','same-event')],[report('a','s1'),report('b','s2')],1);
run('disjoint',[source('s1'),source('s2'),source('s3')],[report('a','s1'),report('b','s2'),report('c','s3')],3);
run('overlap-not-transitive',[source('s1'),source('s2'),derived('both',['s1','s2'])],
 [report('a','s1'),report('b','both'),report('c','s2')],2);
run('unknown-ancestor',[source('s'),unknown('u'),derived('mix',['s','u'])],[report('a','mix'),report('b','s')],1,1);
run('all-unknown',[unknown('u'),unknown('v')],[report('a','u'),report('b','v')],0,2);
run('opposing-and-abstaining',[source('s1'),source('s2'),source('s3')],[report('a','s1'),report('b','s2','oppose'),report('c','s3','abstain')],1,0,1);
const council=JSON.parse(readFileSync(join(root,'tests/fixtures/council-e1-source-golden.json'),'utf8'));
assert.equal(council.independentEvidence,false);
assert.equal(council.sourceProvenance,'DECLARED_UNVERIFIED');
assert.ok(council.receipts.every(r=>r.parentE0Sha256===council.e0ReceiptSha256));
const councilGraph=[source('parent','e0:'+council.e0ReceiptSha256),...council.receipts.map(r=>derived(r.participant,['parent']))];
// These roles are not observations of a common factual claim: treat as abstentions.
run('native-council-shared-parent',councilGraph,council.receipts.map(r=>report(r.participant,r.participant,'abstain')),0);
assert.equal(rows.at(-1).out.overlaps.length,3);
function refuse(name,g,r,opts,regex){
  assert.throws(()=>reviewLineage(g,r,opts),regex);rows.push({name,refused:true});
}
const opts=g=>({claim,expectedDigest:graphPin(g)});
const r=[report('a','a')];
refuse('cycle',[derived('a',['b']),derived('b',['a'])],r,opts([derived('a',['b']),derived('b',['a'])]),/cycle/);
const dangling=[derived('a',['missing'])];
refuse('missing-parent',dangling,r,opts(dangling),/missing parent/);
refuse('wrong-claim',shared,[{...r[0],claim:'other'}],opts(shared),/report context/);
refuse('duplicate-participant',shared,[r[0],r[0]],opts(shared),/report context/);
refuse('graph-rewrite',[...shared.slice(0,-1),source('c')],r,opts(shared),/graph pin/);
const duplicate=[source('a'),source('a')];
refuse('duplicate-node',duplicate,r,opts(duplicate),/node shape/);
console.log(JSON.stringify({schema:'xpo.emet.lineage.e4.evidence',synthetic:true,authority:'NONE',nativeRoute:receipt,councilParent:council.e0ReceiptSha256,rows},null,2));

// Licensed pinned native APIs on explicitly simulated adapter metadata.
import assert from 'node:assert/strict';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {spawnSync} from 'node:child_process';
const root=resolve(process.argv[2]);
for(const [role,pin] of [['altermath','919f3ec1fedb0f447d8bbec56cf9bccb7a4eecc8'],['mesh','7912d5bab40effb621906833f0ab83bad511018f']]){
 const result=spawnSync('git',['-C',resolve(root,role),'rev-parse','HEAD'],{encoding:'utf8'});
 assert.equal(result.status,0);assert.equal(result.stdout.trim(),pin);
}
const {runABL,verifyABLReceipts}=await import(pathToFileURL(resolve(root,'altermath/src/abl-belt.mjs')));
const {route,verifyReceipt}=await import(pathToFileURL(resolve(root,'mesh/src/router.mjs')));
const chunks=[];let size=0;for await(const chunk of process.stdin){size+=chunk.length;assert.ok(size<=65536);chunks.push(chunk);}
const input=JSON.parse(Buffer.concat(chunks).toString('utf8'));
assert.equal(input.packets.length,6);assert.equal(input.projections.length,2);
const manifests=[{id:'memory',revision:'v1',capabilities:['xpo035-store-v1'],inputs:['text'],outputs:['text'],transport:'local',status:'admitted',validThroughEpoch:1,
 estimatedLatencyMs:1,workingSetMiB:1,lineage:'memory-fixture',resident:false}];
const task=(id,capability='xpo035-store-v1')=>({id,capability,input:'text',output:'text',privacy:'private',remoteConsent:false,requiredLineages:1,latencyBudgetMs:9,memoryBudgetMiB:9});
const routes=input.packets.map(packet=>{
 const t=task('packet-'+packet.kind),receipt=route(t,manifests);
 assert.ok(verifyReceipt(receipt,t,manifests));assert.equal(receipt.decision,'ROUTE');
 assert.deepEqual(receipt.selected.nodes,['memory']);assert.equal(receipt.authority,'NONE');assert.equal(receipt.origin,'SIMULATED');
 return {kind:packet.kind,receipt};
});
const unsupportedTask=task('unsupported','native-phase-execute-v1'),unsupported=route(unsupportedTask,manifests);
assert.ok(verifyReceipt(unsupported,unsupportedTask,manifests));assert.equal(unsupported.decision,'REFUSE');
const program='OBSERVE bits\nGEAR reverse-bits\nEXECUTE\nRETURN',grants={root:{observe:['bits'],gear:['reverse-bits'],execute:['reverse-bits']}};
const run=(bits,g=grants)=>runABL({program,pockets:{root:{fields:{bits},links:[]}},grants:g,maxSteps:4,maxDepth:1});
const transformations=input.projections.map(projection=>{
 assert.ok(typeof projection.bits==='string'&&/^[01]+$/.test(projection.bits)&&projection.bits.length<=256);
 const first=run(projection.bits),second=run(first.result);
 assert.ok(verifyABLReceipts(first.receipts)&&verifyABLReceipts(second.receipts));assert.equal(second.result,projection.bits);
 assert.throws(()=>run(projection.bits,{root:{}}),/permission denied/);
 return {kind:projection.kind,input:projection.bits,transformed:first.result,restored:second.result,steps:[first.steps,second.steps],
  receipts_verified:true,unauthorized_transform_refused:true,authority:first.authority,full_packet:false};
});
console.log(JSON.stringify({routes,unsupported_execution:unsupported,transformations}));

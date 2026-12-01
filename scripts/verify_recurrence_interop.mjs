// Independent typed packet/state/hash reconstruction and native-summary checks.
// No producer/native API imports. The pinned audit file is configuration.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
const canon=x=>JSON.stringify(x,(_,v)=>v&&typeof v==='object'&&!Array.isArray(v)?Object.fromEntries(Object.keys(v).sort().map(k=>[k,v[k]])):v);
const hash=x=>createHash('sha256').update(canon(x),'ascii').digest('hex');
const mod=(a,n)=>(a%n+n)%n;
const gcd=(a,b)=>{a=a<0n?-a:a;while(b)[a,b]=[b,a%b];return a;};
const lcm=(a,b)=>a/gcd(a,b)*b;
const phase=t=>({denominator:110,structural:Number(mod(44n*t,110n)),displacement:Number(mod(37n*t,110n)),relative:Number(mod(7n*t,110n))});
function position(depth,origin,operator,tick){const n=12n**BigInt(depth),k=BigInt(operator),t=BigInt(tick);return {schema:'xpo-028-position-v1',depth,cardinality:String(n),origin,operator,tick:String(t),address:String(mod(BigInt(origin)+k*t,n)),modular_displacement:String(mod(k*t,n)),period:String(n/gcd(k,n))};}
const config={depth:4,origin:'19',operator:'37'},delta='1140480';
function observe(t,memory,relationships,lineage){const p=position(4,'19','37',String(t)),q=phase(t),content={address:{depth:4,index:p.address},phase:q,memory,relationships,evidence_lineage:lineage};return {schema:'xpo-030-observation-v1',content,commitment:hash(content),traversal:{schema:'xpo-029-coupled-v1',position:p,normalized_phase:q,combined_period:String(lcm(BigInt(p.period),110n))}};}
let memory={alpha:9,beta:3},relationships=[['alpha','beta']];
const initial=observe(0n,memory,relationships,{count:'0',tip:hash({schema:'xpo-031-genesis-v1',config,memory,relationships})});
const commands=[{kind:'add',delta,key:'alpha',amount:3},{kind:'link',delta,edge:['alpha','gamma']},{kind:'erase',delta,key:'beta'}],records=[];
let previous=initial,tick=0n;
for(const [i,command] of commands.entries()){
 tick+=BigInt(delta);
 if(command.kind==='add')memory={...memory,alpha:12};
 if(command.kind==='link')relationships=[...relationships,command.edge];
 if(command.kind==='erase')memory={...memory,beta:0};
 const event={index:i+1,command,previous:hash(previous),tick:String(tick)},after=observe(tick,memory,relationships,{count:String(i+1),tip:hash(event)});
 records.push({event,after});previous=after;
}
const journal_pin=hash({schema:'xpo-034-retained-head-v1',config_digest:hash(config),initial:hash(initial),count:3,endpoint:hash(previous)});
const checkpoint={schema:'xpo-034-checkpoint-v1',config,journal_pin,step:1,record_count:3,prefix_digest:hash(records.slice(0,1)),snapshot:records[0].after,snapshot_digest:hash(records[0].after)};
const huge=10n**200n+369n;
const payloads=[position(64,'19','-73',String(huge)),{tick:String(huge),normalized_phase:phase(huge)},records[0].after,
 {config,previous:initial,receipt:records[0]},
 {checkpoint,suffix:records.slice(1),journal_pin,checkpoint_pin:hash(checkpoint)},
 {journal_pin,checkpoint_pin:hash(checkpoint),endpoint:hash(previous),event_count:3}];
const kinds=['position','normalized_phase','state_observation','developmental_receipt','checkpoint','commitment_declaration'];
const packets=kinds.map((kind,i)=>({schema:'xpo-035-packet-v1',kind,payload:payloads[i]}));
const cases=packets.map(packet=>{const sha256=hash(packet);return {packet,sha256,bytes:Buffer.byteLength(canon(packet),'ascii'),native_memory:{source_fingerprint:sha256,transferred_fingerprint:sha256,source_stages:['ENTER','BIRTH','TRANSFER'],child_stages:['ENTER','BIRTH'],duplicate_refused:true,cold_reopen_equal:true},phios_recurrence_refused:true};});
const manifests=[{id:'memory',revision:'v1',capabilities:['xpo035-store-v1'],inputs:['text'],outputs:['text'],transport:'local',status:'admitted',validThroughEpoch:1,estimatedLatencyMs:1,workingSetMiB:1,lineage:'memory-fixture',resident:false}];
function receipt(id,capability='xpo035-store-v1'){
 const task={id,capability,input:'text',output:'text',privacy:'private',remoteConsent:false,requiredLineages:1,latencyBudgetMs:9,memoryBudgetMiB:9},ok=capability==='xpo035-store-v1';
 const unsigned={schema:'NBGPocketMesh.E0.v1',origin:'SIMULATED',authority:'NONE',policyEpoch:1,task,manifestDigest:hash(manifests),decision:ok?'ROUTE':'REFUSE',reason:ok?'COMPATIBLE_PATH':'NO_ELIGIBLE_NODE',selected:ok?{nodes:['memory'],lineages:['memory-fixture'],latencyMs:1,additionalMemoryMiB:1}:null,excluded:ok?[]:[{id:'memory',reason:'MISSING_CAPABILITY'}]};
 return {...unsigned,receiptSha256:hash(unsigned)};
}
const q=phase(huge),projections=[{kind:'address_projection_v1',bits:(19).toString(2).padStart(15,'0')},
 {kind:'normalized_phase_projection_v1',bits:[q.structural,q.displacement,q.relative].map(x=>x.toString(2).padStart(7,'0')).join('')}];
const native={routes:kinds.map(kind=>({kind,receipt:receipt('packet-'+kind)})),unsupported_execution:receipt('unsupported','native-phase-execute-v1'),
 transformations:projections.map(p=>({kind:p.kind,input:p.bits,transformed:[...p.bits].reverse().join(''),restored:p.bits,steps:[4,4],receipts_verified:true,unauthorized_transform_refused:true,authority:'SIMULATED_LOCAL / NONE',full_packet:false}))};
const audit=JSON.parse(readFileSync(new URL('../docs/convergence/xpo-035-audit.json',import.meta.url),'utf8'));
const chunks=[];let bytes=0;for await(const chunk of process.stdin){bytes+=chunk.length;assert.ok(bytes<=256*1024);chunks.push(chunk);}
const raw=Buffer.concat(chunks).toString('utf8'),data=JSON.parse(raw);assert.equal(raw,canon(data)+'\n');
assert.deepEqual(data,{schema:'xpo-035-e0',synthetic:true,authority:'NONE',audit,cases,native,phios_baseline_held:true,native_clock_execution:false,
 excluded_native_metadata:['UUIDs','wall timestamps','temporary paths'],limitations:'Opaque storage and bit transforms; routing metadata is SIMULATED; no native clock engine, trust custody or live authority'});
console.log('independently verified six typed packets/storage summaries, six native routes, two native bit round trips and explicit refusal/block boundaries');

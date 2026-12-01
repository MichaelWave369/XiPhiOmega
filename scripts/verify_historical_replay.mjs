// Independent fixture/history/checkpoint reconstruction. No producer imports.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
const canon=x=>JSON.stringify(x,(_,v)=>v&&typeof v==='object'&&!Array.isArray(v)?Object.fromEntries(Object.keys(v).sort().map(k=>[k,v[k]])):v);
const hash=x=>createHash('sha256').update(canon(x),'ascii').digest('hex');
const mod=(x,n)=>(x%n+n)%n;
const gcd=(a,b)=>{a=a<0n?-a:a;while(b)[a,b]=[b,a%b];return a;};
const lcm=(a,b)=>a/gcd(a,b)*b;
function position(config,tick){
 const {depth,origin,operator}=config,n=12n**BigInt(depth),k=BigInt(operator),t=BigInt(tick);
 return {schema:'xpo-028-position-v1',depth,cardinality:String(n),origin,operator,tick:String(t),
  address:String(mod(BigInt(origin)+k*t,n)),modular_displacement:String(mod(k*t,n)),period:String(n/gcd(k,n))};
}
function observation(config,tick,memory,relationships,evidence_lineage){
 const p=position(config,tick),t=BigInt(tick),phase={denominator:110,structural:Number(mod(44n*t,110n)),displacement:Number(mod(37n*t,110n)),relative:Number(mod(7n*t,110n))};
 const content={address:{depth:config.depth,index:p.address},phase,memory,relationships,evidence_lineage};
 return {schema:'xpo-030-observation-v1',content,commitment:hash(content),traversal:{schema:'xpo-029-coupled-v1',position:p,normalized_phase:phase,combined_period:String(lcm(BigInt(p.period),110n))}};
}
const cases=[],checkpoints=[],inverse_addresses=[];
for(const depth of [1,4,64])for(const operator of ['1','37','-37','73','-73','36','72','0']){
 const config={depth,origin:'0',operator},n=12n**BigInt(depth),p=n/gcd(BigInt(operator),n),delta=String(lcm(p,110n));
 const plans=[
  ['lineage_only',[{kind:'advance',delta}]],
  ['memory_change',[{kind:'add',delta,key:'alpha',amount:3}]],
  ['compensation',[{kind:'add',delta,key:'alpha',amount:3},{kind:'link',delta,edge:['alpha','gamma']},{kind:'add',delta,key:'alpha',amount:-3},{kind:'unlink',delta,edge:['alpha','gamma']}]],
  ['address_only',[{kind:'advance',delta:String(p)}]],
  ['destructive',[{kind:'add',delta,key:'alpha',amount:13},{kind:'erase',delta,key:'alpha'},{kind:'add',delta,key:'alpha',amount:22}]]
 ];
 for(const [name,commands] of plans){
  let memory={alpha:9,beta:3},relationships=[['alpha','beta']],tick=0n;
  const initial=observation(config,tick,memory,relationships,{count:'0',tip:hash({schema:'xpo-031-genesis-v1',config,memory,relationships})});
  let previous=initial;const records=[];
  for(const [i,command] of commands.entries()){
   tick+=BigInt(command.delta);
   if(command.kind==='add')memory={...memory,[command.key]:memory[command.key]+command.amount};
   if(command.kind==='erase')memory={...memory,[command.key]:0};
   if(command.kind==='link')relationships=[...relationships,command.edge].sort((a,b)=>canon(a)<canon(b)?-1:1);
   if(command.kind==='unlink')relationships=relationships.filter(e=>canon(e)!==canon(command.edge));
   const event={index:i+1,command,previous:hash(previous),tick:String(tick)};
   const after=observation(config,tick,memory,relationships,{count:String(i+1),tip:hash(event)});
   records.push({event,after});previous=after;
  }
  const changed=['address','phase','memory','relationships','evidence_lineage'].filter(k=>canon(initial.content[k])!==canon(previous.content[k]));
  const comparison={address_equal:!changed.includes('address'),address_phase_equal:!changed.includes('address')&&!changed.includes('phase'),complete_state_equal:changed.length===0,changed};
  const journal={schema:'xpo-034-journal-v1',config,initial,records,endpoint:hash(previous),comparison};
  const retained_pin=hash({schema:'xpo-034-retained-head-v1',config_digest:hash(config),initial:hash(initial),count:records.length,endpoint:hash(previous)});
  const caseIndex=cases.length;cases.push({name,journal,retained_pin,final_commitment:hash(previous)});
  const steps=[...new Set([0,Math.floor(commands.length/2),commands.length])].sort((a,b)=>a-b);
  for(const step of steps){
   const snapshot=step?records[step-1].after:initial;
   const checkpoint={schema:'xpo-034-checkpoint-v1',config,journal_pin:retained_pin,step,record_count:records.length,
    prefix_digest:hash(records.slice(0,step)),snapshot,snapshot_digest:hash(snapshot)};
   checkpoints.push({case:caseIndex,checkpoint,checkpoint_pin:hash(checkpoint),replayed_events:commands.length-step,endpoint:hash(previous)});
  }
  if(name==='lineage_only'){
   const source=position(config,'369'),inverse=position({depth,origin:source.address,operator:String(-BigInt(operator))},'369');
   assert.equal(inverse.address,config.origin);
   inverse_addresses.push({schema:'xpo-034-address-inverse-v1',source,inverse,restored_origin:true});
  }
 }
}
const reversible_transforms=[...Array.from({length:256},(_,i)=>i),20735].map(value=>{
 const before=value.toString(2).padStart(15,'0'),after=[...before].reverse().join('');
 return {before,after,restored:[...after].reverse().join('')};
});
const chunks=[];let bytes=0;
for await(const chunk of process.stdin){bytes+=chunk.length;assert.ok(bytes<=2*1024*1024);chunks.push(chunk);}
const raw=Buffer.concat(chunks).toString('utf8'),data=JSON.parse(raw);
assert.equal(raw,canon(data)+'\n');
assert.deepEqual(data,{schema:'xpo-034-e0',cases,checkpoints,inverse_addresses,reversible_transforms,
 information_loss:{prior_values:[9,22],erased_values:[0,0],unique_payload_inverse:false,retained_checkpoint_can_preserve_prior_value:true}});
console.log(`independently verified ${cases.length} histories, ${checkpoints.length} retained checkpoints, ${inverse_addresses.length} inverse projections and ${reversible_transforms.length} involutions`);

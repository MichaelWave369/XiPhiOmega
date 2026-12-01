// Independent cache/control/accounting reconstruction and exact dense reference.
// No production imports or trusted producer summaries.
import assert from 'node:assert/strict';
const canon=x=>JSON.stringify(x,(_,v)=>v&&typeof v==='object'&&!Array.isArray(v)?Object.fromEntries(Object.keys(v).sort().map(k=>[k,v[k]])):v);
const mod=(a,n)=>(a%n+n)%n;
const gcd=(a,b)=>{while(b)[a,b]=[b,a%b];return a;};
const workloads=['sequential','plus37','minus37','plus73','minus73','restricted36','restricted72','shift','phase_track','phase_break','anti_stride'];
const policies=['lru','fifo','stride','phase'];
const publicK=p=>[1,37,-37,73,-73][Math.floor((44*p%110)/22)];
function demand(workload,p){
 if(workload==='anti_stride')return Array.from({length:48},(_,g)=>[0,1,2].map(j=>3*((5*g+7*p)%48)+j)).flat();
 const k=workload==='shift'?[37,-73,1][p]:workload.startsWith('phase_')?publicK(p)*(workload==='phase_break'?-1:1):
  {sequential:1,plus37:37,minus37:-37,plus73:73,minus73:-73,restricted36:36,restricted72:72}[workload];
 const d=gcd(Math.abs(k),144),out=[];
 for(let start=0;start<d;start++)for(let t=0;t<144/d;t++)out.push(mod(start+k*t,144));
 return out;
}
const chunks=[];let bytes=0;
for await(const chunk of process.stdin){bytes+=chunk.length;assert.ok(bytes<=8*1024*1024);chunks.push(chunk);}
const raw=Buffer.concat(chunks).toString('utf8'),data=JSON.parse(raw);
assert.equal(raw,canon(data)+'\n');
assert.deepEqual(Object.keys(data).sort(),['block_bytes','cases','dimension','matched_read_limit_per_pass','schema']);
assert.equal(data.schema,'xpo-033-e0');assert.equal(data.block_bytes,32);assert.equal(data.dimension,48);assert.equal(data.matched_read_limit_per_pass,180);
assert.equal(data.cases.length,176);
let caseIndex=0;
for(const seed of [369,19])for(const workload of workloads)for(const capacity of [12,72])for(const policy of policies){
 const cache=[],pending=new Set(),stats={hits:0,demand_reads:0,prefetch_reads:0,useful_prefetch:0,wasted_prefetch:0,peak_payload_bytes:0};
 const passes=[];let predictionsCount=0,correctCount=0;
 function access(id,pre,ops){
  let evicted=null,kind;
  const found=cache.indexOf(id);
  if(found>=0){
   assert.equal(pre,false);kind='hit';stats.hits++;
   if(pending.delete(id))stats.useful_prefetch++;
   if(policy!=='fifo'){cache.splice(found,1);cache.push(id);}
  }else{
   if(cache.length===capacity){evicted=cache.shift();if(pending.delete(evicted))stats.wasted_prefetch++;}
   kind=pre?'prefetch':'demand';stats[kind+'_reads']++;if(pre)pending.add(id);cache.push(id);
  }
  stats.peak_payload_bytes=Math.max(stats.peak_payload_bytes,32*cache.length);ops.push({kind,id,evicted});
 }
 for(let pass_index=0;pass_index<3;pass_index++){
  const order=demand(workload,pass_index);assert.equal(new Set(order).size,144);
  const observed=[],ops=[],predictions=[];let prefetches=0;
  const before=stats.demand_reads+stats.prefetch_reads;
  for(let offset=0;offset<144;offset++){
   const id=order[offset];access(id,false,ops);observed.push(id);
   let guess=null;
   if(offset<143){
    if(policy==='phase')guess=mod(id+publicK(pass_index),144);
    if(policy==='stride'&&observed.length>=3){
     const [a,b,c]=observed.slice(-3);
     if(mod(b-a,144)===mod(c-b,144))guess=mod(2*c-b,144);
    }
   }
   if(guess!==null){
    let loaded=false;
    const used=stats.demand_reads+stats.prefetch_reads-before,remaining=143-offset;
    if(!cache.includes(guess)&&prefetches<36&&used+1+remaining<=180){access(guess,true,ops);prefetches++;loaded=true;}
    const correct=guess===order[offset+1];predictionsCount++;if(correct)correctCount++;
    predictions.push({after:offset,id:guess,correct,loaded});
   }
  }
  const output=Array.from({length:48},(_,r)=>Array.from({length:48},(_,c)=>
   (((seed+17*r+31*c+3*r*c)%63)-31)*(((seed+11*c+7*pass_index)%19)-9)).reduce((a,b)=>a+b,0));
  const read_calls=stats.demand_reads+stats.prefetch_reads-before;assert.ok(read_calls<=180);
  passes.push({pass_index,order,output,ops,predictions,prefetches,read_calls,read_bytes:32*read_calls});
 }
 const read_calls=stats.demand_reads+stats.prefetch_reads;
 Object.assign(stats,{pending_prefetch:pending.size,read_calls,read_bytes:32*read_calls,predictions:predictionsCount,next_correct:correctCount,
  prediction_accuracy:predictionsCount?{numerator:correctCount,denominator:predictionsCount}:null});
 assert.equal(stats.prefetch_reads,stats.useful_prefetch+stats.wasted_prefetch+stats.pending_prefetch);
 assert.equal(stats.hits+stats.demand_reads,432);
 const expected={seed,workload,policy,capacity_blocks:capacity,read_limit_per_pass:180,prefetch_limit_per_pass:36,passes,stats,numerical_parity:true};
 assert.deepEqual(data.cases[caseIndex++],expected);
}
console.log('independently verified 176 file-residency cases, 528 full matrix passes, causal predictors and matched byte caps');

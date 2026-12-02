// Independent replay: all proposals and shortest paths reconstructed, no producer imports.
import fs from 'node:fs';
import assert from 'node:assert/strict';
const d=JSON.parse(fs.readFileSync(0,'utf8'));
const range=n=>Array.from({length:n},(_,i)=>i);
const pairs=range(18).flatMap(u=>range(18).filter(v=>v>u).map(v=>[u,v]));
const key=e=>e.join(',');
const order=(a,b)=>a[0]-b[0]||a[1]-b[1];
const graph=es=>({schema:'xpo-037-graph-v1',vertices:18,edges:es.map(e=>e.slice().sort((a,b)=>a-b)).sort(order)});
const backbone=new Set(range(18).map(i=>key([i,(i+1)%18].sort((a,b)=>a-b))));
const free=pairs.filter(e=>!backbone.has(key(e)));
const aegis=graph(pairs.filter(([u,v])=>v<6||(u>=6&&Math.floor(u/6)===Math.floor(v/6)&&[1,5].includes(v-u))||(u<6&&v>=6&&v%6===u)));
const circulant=graph([...range(18).flatMap(i=>[1,2].map(k=>[i,(i+k)%18])),...[0,3,6].map(i=>[i,i+9])]);
const torus=graph([...range(18).map(i=>[i,6*Math.floor(i/6)+(i+1)%6]),...range(18).map(i=>[i,(i+6)%18]),[0,7],[2,9],[4,11]]);
const base=new Set(circulant.edges.map(key)),cos=[2,1,-1,-2,-1,1];
const loads=Array(18).fill(0),owners=aegis.edges.map(([u,v])=>{const a=loads[u]<=loads[v]?u:v;loads[a]++;return a;});
const ra=range(6).map(i=>i+6),rb=range(6).map(i=>i+12);
const scenarios=[
 ['healthy',[],[]],['core_loss',range(6),[]],['ring_a_loss',ra,[]],['ring_b_loss',rb,[]],
 ['column_loss',[0,6,12],[]],['three_core_loss',[0,1,2],[]],['isolate_ring_a',[],[ra]],
 ['isolate_ring_b',[],[rb]],['isolate_both_rings',[],[ra,rb]],['split_columns',[],[range(18).filter(v=>v%6<3)]],
 ['mixed_loss_partition',[0,1,2],[ra]],['all_nodes_lost',range(18),[]]
];
const train=['healthy','ring_a_loss','column_loss','three_core_loss','isolate_ring_a'];
const heldout=['core_loss','ring_b_loss','isolate_ring_b','isolate_both_rings','split_columns','mixed_loss_partition','all_nodes_lost'];
function evaluate(g,names){
  let score=[0,0,0],witness=[];
  for(const [scenario,failed,groups] of scenarios){
    if(!names.includes(scenario))continue;
    const group=v=>groups.findIndex(a=>a.includes(v));
    const a=range(18).map(i=>range(18).map(j=>i===j&&!failed.includes(i)?0:Infinity));
    for(const [u,v] of g.edges)if(!failed.includes(u)&&!failed.includes(v)&&group(u)===group(v))a[u][v]=a[v][u]=1;
    for(let k=0;k<18;k++)for(let i=0;i<18;i++)for(let j=0;j<18;j++)a[i][j]=Math.min(a[i][j],a[i][k]+a[k][j]);
    for(const receiver of [0,6,12]){
      const ds=owners.map(v=>a[receiver][v]).filter(Number.isFinite),available=ds.length,byte_hops=4*ds.reduce((x,y)=>x+y,0);
      const offline=failed.includes(receiver),ok=available>=22;
      score[0]+=Number(ok);score[1]+=available;score[2]-=byte_hops;
      witness.push({scenario,receiver,status:offline?'RECEIVER_OFFLINE':ok?'RECOVERED':'AMBIGUOUS',rank:offline?null:Math.min(22,available),available,byte_hops});
    }
  }
  return {score,witness};
}
function decode(z){
  function score([u,v]){
    const t=(v-u)%6,f=[cos[t],cos[2*t%6],cos[3*t%6],Number(Math.floor(u/6)===Math.floor(v/6)),Number(Math.floor(u/6)!==Math.floor(v/6)&&u%6===v%6),Number(u<6)+Number(v<6)];
    return 4*Number(base.has(key([u,v])))+f.reduce((s,x,i)=>s+x*z[i],0);
  }
  return graph([...pairs.filter(e=>backbone.has(key(e))),...free.slice().sort((a,b)=>score(b)-score(a)||order(a,b)).slice(0,21)]);
}
const gt=(a,b)=>{for(let i=0;i<3;i++){if(a[i]!==b[i])return a[i]>b[i];}return false;};
function search(method,seed){
  let state=seed;const take=n=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return state%n;};
  function swap(g){
    const present=new Set(g.edges.map(key)),remove=g.edges.filter(e=>!backbone.has(key(e))),add=free.filter(e=>!present.has(key(e)));
    const gone=key(remove[take(remove.length)]),added=add[take(add.length)];
    return graph([...g.edges.filter(e=>key(e)!==gone),added]);
  }
  let z=Array(6).fill(0),initial=decode(z),best=initial,bestScore=evaluate(best,train).score;
  const trace=[{graph:initial,score:bestScore,accepted:true,latent:method==='latent'?z.slice():null}];
  for(let t=1;t<33;t++){
    let proposal=null,candidate;
    if(method==='latent'){
      proposal=z.slice();const j=take(6),delta=1+take(4),sign=take(2)?1:-1;
      proposal[j]=Math.max(-8,Math.min(8,proposal[j]+sign*delta));candidate=decode(proposal);
    }else{
      candidate=swap(method==='direct'?best:initial);
      if(method==='random')for(let j=0;j<3;j++)candidate=swap(candidate);
    }
    const score=evaluate(candidate,train).score,accepted=gt(score,bestScore);
    trace.push({graph:candidate,score,accepted,latent:proposal});
    if(accepted){best=candidate;bestScore=score;if(proposal)z=proposal;}
  }
  return {method,seed,trace,best,train:bestScore,heldout:evaluate(best,heldout).score,latent:method==='latent'?z:null,
    witness:evaluate(best,scenarios.map(x=>x[0])).witness};
}
assert.equal(d.schema,'xpo-043-e0');assert.equal(d.authority,'NONE');assert.equal(d.synthetic,true);
assert.equal(d.evaluation_budget,33);assert.deepEqual(d.owners,owners);
assert.deepEqual(d.train_scenarios,train);assert.deepEqual(d.heldout_scenarios,heldout);
const baselines=Object.entries({aegis,circulant_plus3:circulant,torus_plus3:torus}).map(([name,g])=>({name,graph:g,train:evaluate(g,train).score,heldout:evaluate(g,heldout).score,witness:evaluate(g,scenarios.map(x=>x[0])).witness}));
assert.deepEqual(d.baselines,baselines);
const runs=['latent','direct','random'].flatMap(method=>[369,19,2026].map(seed=>search(method,seed)));
assert.deepEqual(d.runs,runs);
console.log('verified',runs.length*33,'training evaluations and',12*36,'final recovery observations');
for(const r of runs)console.log(r.method,r.seed,'train',r.train,'heldout',r.heldout);

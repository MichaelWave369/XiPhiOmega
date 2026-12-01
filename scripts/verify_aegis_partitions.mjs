// Independent topology reconstruction, Floyd-Warshall and algebraic rank witnesses.
import fs from 'node:fs';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
const d=JSON.parse(fs.readFileSync(0,'utf8'));
const range=n=>Array.from({length:n},(_,i)=>i);
const graph=edges=>({schema:'xpo-037-graph-v1',vertices:18,edges:edges.map(e=>e.slice().sort((a,b)=>a-b)).sort((a,b)=>a[0]-b[0]||a[1]-b[1])});
const pairs=range(18).flatMap(u=>range(18).filter(v=>v>u).map(v=>[u,v]));
const aegis=graph(pairs.filter(([u,v])=>(v<6)||(u>=6&&Math.floor(u/6)===Math.floor(v/6)&&[1,5].includes(v-u))||(u<6&&v>=6&&v%6===u)));
const circulant=graph([...range(18).flatMap(i=>[1,2].map(k=>[i,(i+k)%18])),...[0,3,6].map(i=>[i,i+9])]);
const torus=graph([...range(18).map(i=>[i,6*Math.floor(i/6)+(i+1)%6]),
  ...range(18).map(i=>[i,(i+6)%18]),[0,7],[2,9],[4,11]]);
const graphs={aegis,circulant_plus3:circulant,torus_plus3:torus};
const loads=range(18).map(()=>0),owners=aegis.edges.map(([u,v])=>{const a=loads[u]<=loads[v]?u:v;loads[a]++;return a;});
const payload=Buffer.from([...range(84),0,0,0,0]),pin=createHash('sha256').update(payload).digest('hex');
assert.equal(d.schema,'xpo-041-e0');assert.equal(d.authority,'NONE');assert.equal(d.synthetic,true);
assert.deepEqual(d.graphs,graphs);assert.deepEqual(d.owners,owners);assert.equal(d.retained_pin,pin);
const ra=range(6).map(i=>i+6),rb=range(6).map(i=>i+12);
const scenarios=[
 ['healthy',[],[]],['core_loss',range(6),[]],['ring_a_loss',ra,[]],['ring_b_loss',rb,[]],
 ['column_loss',[0,6,12],[]],['three_core_loss',[0,1,2],[]],['isolate_ring_a',[],[ra]],
 ['isolate_ring_b',[],[rb]],['isolate_both_rings',[],[ra,rb]],
 ['split_columns',[],[range(18).filter(v=>v%6<3)]],
 ['mixed_loss_partition',[0,1,2],[ra]],['all_nodes_lost',range(18),[]]
];
const schemes=['cycle','xor','replication','rs'];
function rank(s,missing){
  const m=new Set(missing);
  if(s==='rs')return Math.min(22,39-m.size);
  if(s==='replication')return range(22).filter(i=>!m.has(i)||(i<17&&!m.has(22+i))).length;
  if(s==='xor')return range(22).filter(i=>!m.has(i)).length+
    range(17).filter(i=>!m.has(22+i)&&range(22).some(j=>j%17===i&&m.has(j))).length;
  const p=range(18);const root=x=>{while(p[x]!==x)x=p[x];return x;};
  let independent=0;
  for(const i of missing){const [u,v]=aegis.edges[i],a=root(u),b=root(v);if(a!==b){p[a]=b;independent++;}}
  return 22-m.size+independent;
}
function distance(g,receiver,failed,cut){
  const a=range(18).map(i=>range(18).map(j=>i===j&&!failed.includes(i)?0:Infinity));
  for(const [i,[u,v]] of g.edges.entries())if(!cut.includes(i)&&!failed.includes(u)&&!failed.includes(v))a[u][v]=a[v][u]=1;
  for(let k=0;k<18;k++)for(let i=0;i<18;i++)for(let j=0;j<18;j++)a[i][j]=Math.min(a[i][j],a[i][k]+a[k][j]);
  return a[receiver].map(v=>Number.isFinite(v)?v:null);
}
const views={row_major:range(84),column_major:range(12).flatMap(c=>range(7).map(r=>r*12+c)),window:range(4).flatMap(r=>range(3).map(c=>(r+1)*12+c+4))};
function assess(g,s,r,failed,cut){
  const distances=distance(g,r,failed,cut);
  const destroyed=range(39).filter(i=>failed.includes(owners[i]));
  const isolated=range(39).filter(i=>!failed.includes(owners[i])&&distances[owners[i]]===null);
  const reachable=range(39).filter(i=>distances[owners[i]]!==null);
  const offline=failed.includes(r),q=offline?null:rank(s,[...destroyed,...isolated]),ok=q===22;
  return {distances,destroyed,isolated,reachable,available_payload_bytes:reachable.length*4,
    remote_payload_bytes:4*reachable.filter(i=>distances[owners[i]]>0).length,
    payload_byte_hops:4*reachable.reduce((a,i)=>a+distances[owners[i]],0),
    result:{status:offline?'RECEIVER_OFFLINE':ok?'RECOVERED':'AMBIGUOUS',rank:q,data_hex:ok?payload.toString('hex'):null},
    views:ok?views:null};
}
const cases=[];
for(const [topology,g] of Object.entries(graphs))for(const [scenario,failed_nodes,groups] of scenarios){
  const membership=v=>groups.findIndex(group=>group.includes(v));
  const cut_edges=range(39).filter(i=>membership(g.edges[i][0])!==membership(g.edges[i][1]));
  for(const receiver of [0,6,12])for(const scheme of schemes){
    cases.push({topology,scenario,failed_nodes,cut_edges,receiver,scheme,
      before:assess(g,scheme,receiver,failed_nodes,cut_edges),after_healing:assess(g,scheme,receiver,failed_nodes,[])});
  }
}
assert.deepEqual(d.cases,cases);
console.log('verified',cases.length,'scenarios,',cases.length*2,'routed recovery observations');

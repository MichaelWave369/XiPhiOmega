// Independent graph/erasure rank oracle; GF multiplication uses polynomial reduction.
import fs from 'node:fs';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
const d=JSON.parse(fs.readFileSync(0,'utf8'));
const range=n=>Array.from({length:n},(_,i)=>i);
const hash=x=>createHash('sha256').update(x).digest('hex');
const edges=[];
for(let u=0;u<18;u++)for(let v=u+1;v<18;v++){
  const core=u<6&&v<6;
  const ring=u>=6&&Math.floor(u/6)===Math.floor(v/6)&&([1,5].includes(v-u));
  const spoke=u<6&&v>=6&&v%6===u;
  if(core||ring||spoke)edges.push([u,v]);
}
assert.equal(edges.length,39);
const loads=range(18).map(()=>0),owners=edges.map(([u,v])=>{
  const a=loads[u]<=loads[v]?u:v;loads[a]++;return a;
});
const payload=Buffer.from([...range(84),0,0,0,0]),pin=hash(payload);
assert.equal(d.schema,'xpo-040-e0');assert.equal(d.authority,'NONE');assert.equal(d.synthetic,true);
assert.deepEqual(d.shape,[7,12]);assert.equal(d.data_shards,22);assert.equal(d.total_shards,39);assert.equal(d.shard_bytes,4);
assert.equal(d.payload_hex,payload.toString('hex'));assert.equal(d.retained_pin,pin);assert.deepEqual(d.owners,owners);
const schemes=['cycle','xor','replication','rs'];
const blocks=range(22).map(j=>Array.from(payload.subarray(4*j,4*j+4)));
const xor=(a,b)=>a.map((x,i)=>x^b[i]);
function mul(a,b){let r=0;while(b){if(b&1)r^=a;b>>=1;a<<=1;if(a&256)a^=0x11d;}return r;}
function pow(a,n){let r=1;while(n){if(n&1)r=mul(r,a);a=mul(a,a);n>>=1;}return r;}
const parent=range(18).map(()=>-1),parentEdge=range(18).map(()=>-1),q=[0];parent[0]=0;
for(let p=0;p<q.length;p++){
  const u=q[p];
  for(let v=0;v<18;v++){
    const i=edges.findIndex(([a,b])=>(a===u&&b===v)||(a===v&&b===u));
    if(i>=0&&parent[v]<0){parent[v]=u;parentEdge[v]=i;q.push(v);}
  }
}
const tree=parentEdge.slice(1),chords=range(39).filter(i=>!tree.includes(i));
const cycle=range(39).map(()=>[0,0,0,0]);
for(const [j,i] of chords.entries()){
  cycle[i]=xor(cycle[i],blocks[j]);
  for(let v of edges[i])while(v!==0){cycle[parentEdge[v]]=xor(cycle[parentEdge[v]],blocks[j]);v=parent[v];}
}
const grouped=range(17).map(i=>blocks.filter((_,j)=>j%17===i).reduce(xor,[0,0,0,0]));
const rs=range(39).map(i=>{
  if(i<22)return blocks[i];
  const a=i+1,row=[0,0,0,0];
  for(let j=1;j<=22;j++){
    let w=1;
    for(let h=1;h<=22;h++)if(j!==h)w=mul(w,mul(a^h,pow(j^h,254)));
    for(let b=0;b<4;b++)row[b]^=mul(w,blocks[j-1][b]);
  }
  return row;
});
const enc={cycle,xor:[...blocks,...grouped],replication:[...blocks,...blocks.slice(0,17)],rs};
assert.deepEqual(d.encoded,Object.fromEntries(schemes.map(s=>[s,enc[s].map(b=>Buffer.from(b).toString('hex'))])));
function rank(s,erased){
  const missing=new Set(erased);
  if(s==='rs')return Math.min(22,39-erased.length);
  if(s==='replication')return range(22).filter(i=>!missing.has(i)||(i<17&&!missing.has(22+i))).length;
  if(s==='xor')return range(22).filter(i=>!missing.has(i)).length+
    range(17).filter(i=>!missing.has(22+i)&&range(22).some(j=>j%17===i&&missing.has(j))).length;
  const p=range(18);const root=x=>{while(p[x]!==x)x=p[x];return x;};
  let independent=0;
  for(const i of erased){const [u,v]=edges[i],a=root(u),b=root(v);if(a!==b){p[a]=b;independent++;}}
  return 22-erased.length+independent;
}
const views={row_major:range(84),column_major:range(12).flatMap(c=>range(7).map(r=>r*12+c)),
 window:range(4).flatMap(r=>range(3).map(c=>(r+1)*12+c+4))};
const failures=[[],...range(18).map(v=>[v]),...range(18).flatMap(u=>range(18).filter(v=>v>u).map(v=>[u,v]))];
const cases=schemes.flatMap(scheme=>failures.map(failed_nodes=>{
  const erased_slots=range(39).filter(i=>failed_nodes.includes(owners[i])),r=rank(scheme,erased_slots),ok=r===22;
  return {scheme,failed_nodes,erased_slots,read_bytes:4*(39-erased_slots.length),
    result:{status:ok?'RECOVERED':'AMBIGUOUS',rank:r,data_hex:ok?payload.toString('hex'):null},views:ok?views:null};
}));
assert.deepEqual(d.cases,cases);
const controls=schemes.flatMap(scheme=>[
 {scheme,name:'all_erased',result:{status:'AMBIGUOUS',rank:0,data_hex:null}},
 {scheme,name:'alternate_valid_payload',result:{status:'PIN_MISMATCH',rank:22,data_hex:null}}
]);
assert.deepEqual(d.controls,controls);
console.log('verified',cases.length,'placement/failure cases and',controls.length,'controls');
for(const s of schemes)console.log(s,cases.filter(c=>c.scheme===s&&c.result.status==='RECOVERED').length,'of',failures.length);

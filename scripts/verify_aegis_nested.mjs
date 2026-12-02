// Independent generator construction, rank, and simultaneous erasure closure.
import fs from 'node:fs';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
const d=JSON.parse(fs.readFileSync(0,'utf8'));
const range=n=>Array.from({length:n},(_,i)=>i);
const data=range(7).flatMap(r=>range(12).map(c=>13*r+c));
const parity=range(104).filter(i=>!data.includes(i));
const rows=range(8).map(r=>range(13).map(c=>13*r+c));
const cols=range(13).map(c=>range(8).map(r=>13*r+c));
const flat=parity.map((p,i)=>[...data.filter((_,j)=>j%20===i),p]);
const schemes=['nested','flat'],payload=Buffer.from(range(84));
const pin=createHash('sha256').update(payload).digest('hex');
assert.equal(d.schema,'xpo-042-e0');assert.equal(d.authority,'NONE');assert.equal(d.synthetic,true);
assert.deepEqual(d.source_shape,[7,12]);assert.deepEqual(d.stored_shape,[8,13]);
assert.equal(d.data_symbols,84);assert.equal(d.stored_symbols,104);assert.equal(d.retained_pin,pin);
const generators={};
for(const scheme of schemes){
  generators[scheme]=range(104).map(i=>{
    const r=Math.floor(i/13),c=i%13,j=data.indexOf(i);
    const support=j>=0?[j]:scheme==='flat'?range(84).filter(k=>k%20===parity.indexOf(i)):
      range(84).filter(k=>(r===7||Math.floor(k/12)===r)&&(c===12||k%12===c));
    return support.reduce((a,k)=>a|(1n<<BigInt(k)),0n);
  });
  const encoded=generators[scheme].map(mask=>range(84).reduce((a,j)=>a^((mask>>BigInt(j)&1n)?payload[j]:0),0));
  assert.deepEqual(d.encoded[scheme],encoded);
}
function rank(s,missing){
  const basis=Array(84).fill(0n);let n=0;
  for(const [i,row] of generators[s].entries()){
    if(missing.includes(i))continue;
    let x=row;
    for(let j=83;j>=0&&x;j--)if((x>>BigInt(j))&1n){
      if(basis[j])x^=basis[j];else{basis[j]=x;n++;break;}
    }
  }
  return n;
}
function closure(missing,checks){
  const initial=new Set(missing),rest=new Set(missing);
  while(true){
    const next=new Set();
    for(const group of checks){
      const unknown=group.filter(i=>rest.has(i));
      if(unknown.length===1)next.add(unknown[0]);
    }
    if(!next.size)break;
    for(const i of next)rest.delete(i);
  }
  return {missing:[...rest].sort((a,b)=>a-b),repaired:[...initial].filter(i=>!rest.has(i)).sort((a,b)=>a-b)};
}
const scenarios=[['healthy',[]],...range(104).map(i=>['single_'+i,[i]]),
  ...range(104).map(i=>['adjacent_pair_'+i,[i,(i+1)%104].sort((a,b)=>a-b)]),
  ...rows.map((r,i)=>['row_'+i,r]),...cols.map((c,i)=>['column_'+i,c]),
  ...range(3).flatMap(r=>range(4).map(c=>['rectangle_'+r+'_'+c,[13*r+c,13*r+c+1,13*(r+1)+c,13*(r+1)+c+1]])),
  ['two_rows',[...rows[0],...rows[1]]],['parity_only',parity],['all_lost',range(104)],
  ['distributed',[0,14,28,42,56,70,84]]];
const views={row_major:range(84),column_major:range(12).flatMap(c=>range(7).map(r=>12*r+c)),
  window:range(4).flatMap(r=>range(3).map(c=>(r+1)*12+c+4))};
const cases=schemes.flatMap(scheme=>scenarios.map(([name,erased])=>{
  const local=closure(erased,scheme==='nested'?rows.slice(0,7):[]);
  const global=closure(local.missing,scheme==='nested'?[...rows,...cols]:flat);
  const ok=global.missing.length===0;
  assert.equal(ok,rank(scheme,erased)===84,'full recovery iff full generator rank');
  return {scheme,name,erased,result:{status:ok?'RECOVERED':'UNRESOLVED',
    local_repairs:local.repaired,global_repairs:global.repaired,unresolved:global.missing,
    data_hex:ok?payload.toString('hex'):null},views:ok?views:null};
}));
assert.deepEqual(d.cases,cases);
assert.deepEqual(d.controls,schemes.flatMap(scheme=>[
  {scheme,name:'corrupt_known',result:{status:'INCONSISTENT',local_repairs:[],global_repairs:[],unresolved:[],data_hex:null}},
  {scheme,name:'alternate_payload',result:{status:'PIN_MISMATCH',local_repairs:[],global_repairs:[],unresolved:[],data_hex:null}}]));
console.log('verified',cases.length,'nested/flat cases and four negative controls');
for(const s of schemes)console.log(s,cases.filter(c=>c.scheme===s&&c.result.status==='RECOVERED').length,'of',scenarios.length);

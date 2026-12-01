// Independent exact arithmetic, fixture reconstruction and state equality.
import fs from 'node:fs';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
const canonical=x=>JSON.stringify(x,(_,v)=>v&&typeof v==='object'&&!Array.isArray(v)
  ?Object.fromEntries(Object.keys(v).sort().map(k=>[k,v[k]])):v);
const hash=x=>createHash('sha256').update(canonical(x),'ascii').digest('hex');
const gcd=(a,b)=>{a=a<0n?-a:a;while(b)[a,b]=[b,a%b];return a;};
const mod=(a,b)=>(a%b+b)%b;
function record(depth,op,t,memory,relationships,evidence_lineage){
  const n=12n**BigInt(depth),k=BigInt(op),p=n/gcd(k,n),l=p/gcd(p,110n)*110n;
  const a=String(mod(k*t,n));
  const [structural,displacement,relative]=[44n,37n,7n].map(k=>Number(mod(k*t,110n)));
  const phase={denominator:110,structural,displacement,relative};
  const content={address:{depth,index:a},phase,memory,relationships,evidence_lineage};
  return {schema:'xpo-030-observation-v1',content,commitment:hash(content),
    traversal:{schema:'xpo-029-coupled-v1',combined_period:String(l),normalized_phase:phase,
      position:{schema:'xpo-028-position-v1',depth,cardinality:String(n),origin:'0',operator:op,
        tick:String(t),address:a,modular_displacement:a,period:String(p)}}};
}
const expected=[];
for(const depth of [1,2,4,8,64])for(const op of ['1','37','-37','73','-73','36','72','0']){
  const n=12n**BigInt(depth),p=n/gcd(BigInt(op),n),t=p/gcd(p,110n)*110n;
  const m={alpha:9,beta:3},r=[['alpha','beta']],e={count:'0',tip:'0'.repeat(64)};
  const e1={count:'1',tip:'1'.repeat(64)},m1={alpha:10,beta:3};
  const baseline=record(depth,op,0n,m,r,e);
  for(const [name,tick,mem,rel,lin] of [
    ['address_return',p,m,r,e],['joint_return',t,m,r,e],
    ['memory_changed',t,m1,r,e],['relationships_changed',t,m,[['alpha','gamma']],e],
    ['lineage_changed',t,m,r,e1],['all_changed',t,m1,[],e1],['negative_return',-t,m,r,e]]){
    const observed=record(depth,op,tick,mem,rel,lin);
    const changed=['address','phase','memory','relationships','evidence_lineage'].filter(
      k=>canonical(baseline.content[k])!==canonical(observed.content[k]));
    expected.push({name,baseline,observed,result:{address_equal:!changed.includes('address'),
      address_phase_equal:!changed.includes('address')&&!changed.includes('phase'),
      complete_state_equal:changed.length===0,changed}});
  }
}
const data=JSON.parse(fs.readFileSync(0,'utf8'));
assert.deepEqual(data,{schema:'xpo-030-e0',cases:expected});
console.log('independently verified',expected.length,'observations and equality controls');

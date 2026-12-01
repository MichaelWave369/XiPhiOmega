// Independent oracle derives results directly with BigInt, no production imports.
import fs from 'node:fs';
import assert from 'node:assert/strict';
const mod=(x,n)=>(x%n+n)%n;
const gcd=(a,b)=>{a=a<0n?-a:a;while(b){[a,b]=[b,a%b];}return a;};
const lcm=(a,b)=>a/gcd(a,b)*b;
const phase=t=>({denominator:110,structural:Number(mod(44n*t,110n)),
  displacement:Number(mod(37n*t,110n)),relative:Number(mod(7n*t,110n))});
const data=JSON.parse(fs.readFileSync(0,'utf8'));
assert.equal(data.schema,'xpo-029-e0');
assert.deepEqual(data.phase_cycle,Array.from({length:110},(_,i)=>phase(BigInt(i))));
const expected=[];
for(const depth of [1,2,3,4,5,6,7,8,16,32,64]){
  const n=12n**BigInt(depth),start=n-1n;
  for(const op of ['1','37','-37','73','-73','36','72','0','-110']){
    const k=BigInt(op),p=n/gcd(k,n),combined=lcm(p,110n);
    const returns=t=>mod(k*t,n)===0n&&mod(37n*t,110n)===0n;
    assert(returns(combined));
    // All possible prime factors of the combined period are covered.
    for(const prime of [2n,3n,5n,11n]){
      if(combined%prime===0n)assert(!returns(combined/prime));
    }
    for(const t of [0n,1n,-1n,combined-1n,combined,-combined,10n**255n,-(10n**255n)]){
      const d=mod(k*t,n);
      expected.push({schema:'xpo-029-coupled-v1',
        position:{schema:'xpo-028-position-v1',depth,cardinality:String(n),origin:String(start),
          operator:op,tick:String(t),address:String(mod(start+d,n)),
          modular_displacement:String(d),period:String(p)},
        normalized_phase:phase(t),combined_period:String(combined)});
    }
  }
}
assert.deepEqual(data.samples,expected);
let a=0,s=0,d=0,r=0,first=0;
for(let t=1;t<=1140480;t++){
  a=(a+37)%20736;s=(s+44)%110;d=(d+37)%110;r=(r+7)%110;
  assert.equal((s-d+110)%110,r);
  if(a===0&&s===0&&d===0&&r===0){first=t;break;}
}
assert.equal(first,1140480);
assert.equal(data.canonical_first_return,String(first));
console.log('verified',expected.length,'state vectors, 110 phase rows and canonical first return');

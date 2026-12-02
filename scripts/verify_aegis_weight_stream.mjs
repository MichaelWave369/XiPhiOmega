// Independent byte construction, GF arithmetic, dense reference and LRU/fault replay.
import fs from 'node:fs';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
const data=JSON.parse(fs.readFileSync(0,'utf8'));
const range=n=>Array.from({length:n},(_,i)=>i);
const hash=b=>createHash('sha256').update(b).digest('hex');
const weight=(s,r,c)=>(s+17*r+31*c+3*r*c)%63-31;
function mul(a,b){let r=0;while(b){if(b&1)r^=a;b>>=1;a<<=1;if(a&256)a^=0x11d;}return r;}
function pow(a,n){let r=1;while(n){if(n&1)r=mul(r,a);a=mul(a,a);n>>=1;}return r;}
const rsRows=range(39).map(i=>range(22).map(j=>{
  if(i<22)return Number(i===j);
  let v=1;
  for(let h=0;h<22;h++)if(h!==j)v=mul(v,mul((i+1)^(h+1),pow((j+1)^(h+1),254)));
  return v;
}));
function encode(p,scheme){
  if(scheme==='rs')return Buffer.from(rsRows.flatMap(row=>range(4).map(b=>
    row.reduce((v,a,j)=>v^mul(a,p[4*j+b]),0))));
  return Buffer.from(range(104).map(i=>{
    const r=Math.floor(i/13),c=i%13;
    return range(84).filter(j=>(r===7||Math.floor(j/12)===r)&&(c===12||j%12===c)).reduce((v,j)=>v^p[j],0);
  }));
}
function source(seed){
  const b=Buffer.alloc(4608);
  for(let tile=0;tile<144;tile++)for(let r=0;r<4;r++)for(let c=0;c<4;c++)
    b.writeInt16LE(weight(seed,4*Math.floor(tile/12)+r,4*(tile%12)+c),32*tile+2*(4*r+c));
  return b;
}
function fixture(raw,scheme,scenario){
  const pins=[],pieces=[];
  for(let i=0;i<72;i++){
    const p=Buffer.alloc(scheme==='rs'?88:84);
    raw.copy(p,0,64*i,64*(i+1));pins.push(hash(p));
    if(i===5&&scenario==='alternate')p[0]^=1;
    const enc=encode(p,scheme);
    if(i===5&&scenario==='corrupt')enc[0]^=1;
    pieces.push(enc);
  }
  return {source_sha256:hash(raw),encoded_sha256:hash(Buffer.concat(pieces)),pins};
}
function missing(s,scenario,i){
  if(scenario==='single_erasure')return [i%(s==='rs'?39:104)];
  if(i===5&&scenario==='domain_erasure')return range(s==='rs'?17:13);
  if(i===5&&scenario==='unrecoverable')return s==='rs'?range(18):[0,1,13,14];
  return [];
}
function expected(seed,s,scenario,workload){
  const cache=[],receipts=[],outputs=[];
  const n=s==='rs'?39:104,b=s==='rs'?4:1;
  const stats={hits:0,misses:0,read_bytes:0,read_calls:0,peak_payload_bytes:0,completed_tiles:0};
  let failure=null;
  for(let p=0;p<3;p++){
    const k=workload==='sequential'?1:workload==='plus37'?37:[37,-73,1][p];
    for(let t=0;t<144;t++){
      const tile=((t*k)%144+144)%144,stripe=Math.floor(tile/2);
      const j=cache.indexOf(stripe);
      if(j>=0){stats.hits++;cache.splice(j,1);cache.push(stripe);}
      else{
        stats.misses++;
        const erased=missing(s,scenario,stripe);
        stats.read_calls+=n-erased.length;stats.read_bytes+=b*(n-erased.length);
        let status='RECOVERED';
        if(stripe===5){
          if(scenario==='unrecoverable')status=s==='rs'?'AMBIGUOUS':'UNRESOLVED';
          if(scenario==='corrupt')status='INCONSISTENT';
          if(scenario==='alternate')status='PIN_MISMATCH';
        }
        receipts.push({pass_index:p,tile,stripe,erased,status});
        if(status!=='RECOVERED'){failure={pass_index:p,tile,stripe,status};break;}
        if(cache.length===12)cache.shift();cache.push(stripe);
        stats.peak_payload_bytes=Math.max(stats.peak_payload_bytes,64*cache.length);
      }
      stats.completed_tiles++;
    }
    if(failure)break;
    outputs.push(range(48).map(r=>range(48).reduce((sum,c)=>sum+weight(seed,r,c)*((seed+11*c+7*p)%19-9),0)));
  }
  return {status:failure?'REFUSED':'COMPLETE',failure,outputs:failure?null:outputs,stats,receipts};
}
assert.equal(data.schema,'xpo-044-e0');assert.equal(data.authority,'NONE');assert.equal(data.synthetic,true);
assert.equal(data.stripe_payload_bytes,64);assert.equal(data.stripes,72);assert.equal(data.capacity_stripes,12);
const cases=[];
for(const seed of [369,19]){
  const raw=source(seed);
  for(const scheme of ['rs','nested'])for(const scenario of ['healthy','single_erasure','domain_erasure','unrecoverable','corrupt','alternate']){
    const manifest=fixture(raw,scheme,scenario);
    for(const workload of ['sequential','plus37','shift'])
      cases.push({seed,scheme,scenario,workload,manifest,result:expected(seed,scheme,scenario,workload)});
  }
}
assert.deepEqual(data.cases,cases);
console.log('verified',cases.length,'protected streams,',cases.filter(c=>c.result.status==='COMPLETE').length,'complete and',cases.filter(c=>c.result.status==='REFUSED').length,'refused');

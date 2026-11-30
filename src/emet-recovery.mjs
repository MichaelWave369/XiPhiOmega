// EMET E6: exact-byte reconstruction of bounded synthetic native journal fragments.
// No recovery writes to an existing journal, execution, or authority.
import {createHash} from 'node:crypto';
import {mkdtempSync,writeFileSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
const CHUNK=128,MAX=16384;
const sha=b=>createHash('sha256').update(b).digest('hex');
const hex=x=>typeof x==='string'&&/^[a-f0-9]{64}$/.test(x);
const exact=(o,ks)=>o&&Object.getPrototypeOf(o)===Object.prototype&&Object.keys(o).length===ks.length&&ks.every(k=>Object.hasOwn(o,k));
export const manifestPin=m=>sha(JSON.stringify([m.schema,m.session,m.bytes,m.records,m.head,m.sha256]));
export function describe(raw,session,records,head){
  return {schema:'xpo.emet.recovery.e6.v1',session,bytes:raw.length,records,head,sha256:sha(raw)};
}
export function fragment(raw){
  return Array.from({length:Math.ceil(raw.length/CHUNK)},(_,i)=>({index:i,hex:raw.subarray(i*CHUNK,(i+1)*CHUNK).toString('hex')}));
}
export function recover({manifest,expectedPin,fragments,key,openJournal,replay}){
  const refuse=reason=>({matched:false,reason,status:'HELD',authority:'NONE',candidate:null});
  if(!exact(manifest,['schema','session','bytes','records','head','sha256'])||manifest.schema!=='xpo.emet.recovery.e6.v1'
    ||typeof manifest.session!=='string'||!/^[a-f0-9-]{36}$/.test(manifest.session)
    ||!Number.isSafeInteger(manifest.bytes)||manifest.bytes<1||manifest.bytes>MAX
    ||!Number.isSafeInteger(manifest.records)||manifest.records<1||manifest.records>64
    ||!hex(manifest.head)||!hex(manifest.sha256)||!hex(expectedPin))return refuse('manifest');
  if(manifestPin(manifest)!==expectedPin)return refuse('pin');
  const count=Math.ceil(manifest.bytes/CHUNK);
  if(!Array.isArray(fragments)||fragments.length>256)return refuse('fragment');
  const slots=new Map();
  for(const f of fragments){
    if(!exact(f,['index','hex'])||!Number.isSafeInteger(f.index)||f.index<0||f.index>=count
      ||typeof f.hex!=='string'||f.hex.length!==2*Math.min(CHUNK,manifest.bytes-f.index*CHUNK)
      ||!/^[a-f0-9]+$/.test(f.hex))return refuse('fragment');
    if(slots.has(f.index)&&slots.get(f.index)!==f.hex)return refuse('conflict');
    slots.set(f.index,f.hex);
  }
  if(slots.size!==count)return refuse('missing');
  const raw=Buffer.concat(Array.from({length:count},(_,i)=>Buffer.from(slots.get(i),'hex')));
  if(sha(raw)!==manifest.sha256)return refuse('digest');
  const dir=mkdtempSync(join(tmpdir(),'emet-e6-'));
  try{
    const path=join(dir,'candidate.journal');
    writeFileSync(path,raw,{flag:'wx',mode:0o600});
    let native;
    try{native=openJournal(path,key,{expectedHead:manifest.head,repairTail:false});}catch{return refuse('native-authentication');}
    if(native.records.length!==manifest.records)return refuse('record-count');
    let state;
    try{state=replay(native.records);}catch{return refuse('native-semantics');}
    if(state.session!==manifest.session||state.authority!=='NONE'||state.release!=='BLOCKED')return refuse('context');
    return {matched:true,reason:'ok',status:'HELD',authority:'NONE',candidate:raw.toString('hex'),
      records:native.records.length,head:native.head,session:state.session,localStatus:state.status,
      pending:state.pending?{stage:state.pending.stage,started:state.pending.started}:null,
      completed:state.operations.filter(o=>o.status==='completed').length,abandoned:state.abandoned,totals:state.totals};
  }finally{rmSync(dir,{recursive:true,force:true});}
}

// Independent Node reconstruction of the frozen Python evidence corpus.
import {createHash} from 'node:crypto';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {position,canonical,OPERATORS,MAX_DEPTH,MAX_INDEX_DIGITS,MAX_OPERATOR} from '../src/modular-traversal.mjs';
export const MAX_EVIDENCE_BYTES=512*1024;
const requireValue=ok=>{if(!ok)throw Error('invalid traversal evidence');};

function walk(operator){
  // Repeated addition and first-return counting do not use the producer's period
  // helper or closed-form address function. Bitmap allocation is canonical only.
  const step=Number(operator),size=20736,bits=new Uint8Array(2592),digest=createHash('sha256');
  let address=0,count=0;
  do{
    const byte=Math.floor(address/8),bit=1<<(address%8);
    requireValue((bits[byte]&bit)===0);bits[byte]|=bit;
    digest.update(String(address).padStart(6,'0')+'\n');count++;
    address=((address+step)%size+size)%size;
    requireValue(count<=size);
  }while(address!==0);
  requireValue(String(count)===position(4,'0',operator,'0').period);
  return {operator,visited:count,first_return:String(count),trace_sha256:digest.digest('hex'),coverage_bitmap_bytes:bits.length};
}

export function expectedEvidence(){
  const cases=[];
  for(let depth=1;depth<=64;depth++)for(const operator of OPERATORS){
    const row=position(depth,'0',operator,'0'),size=BigInt(row.cardinality),cycle=BigInt(row.period),step=BigInt(operator);
    requireValue((step*cycle)%size===0n);
    if(['1','37','-37','73','-73'].includes(operator))requireValue(cycle===size);
    for(const prime of [2n,3n])if(cycle%prime===0n)requireValue((step*(cycle/prime))%size!==0n);
    cases.push(row);
  }
  const huge=10n**200n+369n,large_indices=[];
  for(const operator of OPERATORS)for(const tick of [huge,-huge])large_indices.push(position(64,'19',operator,String(tick)));
  return {schema:'xpo-028-e0',limits:{max_depth:MAX_DEPTH,max_index_digits:MAX_INDEX_DIGITS,max_operator:String(MAX_OPERATOR)},
    cases,canonical_walks:OPERATORS.map(walk),large_indices};
}

export function verifyEvidence(raw){
  requireValue(Buffer.isBuffer(raw)&&raw.length>0&&raw.length<=MAX_EVIDENCE_BYTES);
  // Exact expected canonical bytes also reject duplicate keys, unsafe numeric
  // representations, unsupported versions, additions and record omissions.
  requireValue(raw.equals(Buffer.from(canonical(expectedEvidence()),'ascii')));
  return {cases:448,canonical_walks:7,large_indices:14};
}

if(process.argv[1]&&resolve(process.argv[1])===fileURLToPath(import.meta.url)){
  try{
    const chunks=[];let count=0;
    for await(const chunk of process.stdin){count+=chunk.length;requireValue(count<=MAX_EVIDENCE_BYTES);chunks.push(chunk);}
    const result=verifyEvidence(Buffer.concat(chunks));
    console.log(`verified ${result.cases} atlas/operator cases; ${result.canonical_walks} exhaustive canonical walks; ${result.large_indices} large-index samples`);
  }catch{console.error('Traversal evidence refused');process.exitCode=1;}
}

// EMET E5: finite typed observation contract, not natural-language equivalence.
import {createHash} from 'node:crypto';
const must=(ok,m)=>{if(!ok)throw Error(m)};
const bits=x=>typeof x==='string'&&/^[01]{1,12}$/.test(x);
const hex=x=>typeof x==='string'&&/^[a-f0-9]{64}$/.test(x);
const token=x=>typeof x==='string'&&/^[a-zA-Z0-9][a-zA-Z0-9_.:-]{0,95}$/.test(x);
const exact=(o,ks)=>o&&Object.getPrototypeOf(o)===Object.prototype&&Object.keys(o).length===ks.length&&ks.every(k=>Object.hasOwn(o,k));
const sha=x=>createHash('sha256').update(JSON.stringify(x)).digest('hex');
const ones=x=>[...x].filter(c=>c==='1').length;
export function sourcePin(context,source,provenance){
  must(token(context)&&bits(source)&&['DECLARED','UNKNOWN'].includes(provenance),'source contract');
  return sha(['emet.e5.source.v1',context,source,provenance]);
}
export function observe(view,claim){
  must(exact(view,['kind','length','ones','bits'])&&['exact','summary'].includes(view.kind)
    &&Number.isSafeInteger(view.length)&&view.length>=1&&view.length<=12
    &&Number.isSafeInteger(view.ones)&&view.ones>=0&&view.ones<=view.length,'view shape');
  must(view.kind==='exact'?bits(view.bits)&&view.bits.length===view.length&&ones(view.bits)===view.ones:view.bits===null,'view semantics');
  must(exact(claim,['kind','index'])&&['length','ones','bit'].includes(claim.kind),'claim shape');
  if(claim.kind!=='bit'){
    must(claim.index===null,'scalar claim index');
    return {state:'KNOWN',value:view[claim.kind]};
  }
  must(Number.isSafeInteger(claim.index)&&claim.index>=0&&claim.index<view.length,'claim index');
  if(view.kind==='exact')return {state:'KNOWN',value:Number(view.bits[claim.index])};
  // Even without residuals, all-zero/all-one summaries entail each bit.
  if(view.ones===0||view.ones===view.length)return {state:'KNOWN',value:Number(view.ones!==0)};
  return {state:'UNKNOWN',value:null};
}
export function review({context,source,provenance,expectedPin,operation,output,claim}){
  must(hex(expectedPin)&&sourcePin(context,source,provenance)===expectedPin,'source pin mismatch');
  must(['fold','reverse','unfold'].includes(operation),'operation');
  const input={kind:'exact',length:source.length,ones:ones(source),bits:source};
  let view,mapped=claim;
  if(operation==='fold'){
    must(Number.isSafeInteger(output)&&output===input.ones,'fold output mismatch');
    view={kind:'summary',length:input.length,ones:output,bits:null};
  }else{
    const expected=operation==='reverse'?[...source].reverse().join(''):source;
    must(output===expected,'exact output mismatch');
    view={kind:'exact',length:expected.length,ones:ones(expected),bits:expected};
    if(operation==='reverse'&&claim?.kind==='bit'){
      observe(input,claim);mapped={kind:'bit',index:source.length-1-claim.index};
    }
  }
  const before=observe(input,claim),after=observe(view,mapped);
  must(after.state==='UNKNOWN'||before.value===after.value,'semantic mismatch');
  return {schema:'xpo.emet.semantic.e5.v1',authority:'NONE',status:'HELD',synthetic:true,
    context,sourcePin:expectedPin,provenance,operation,claim,mappedClaim:mapped,before,after,
    continuity:after.state==='UNKNOWN'?'INFORMATION_LOST':'PRESERVED_FOR_CLAIM',
    independentEvidenceEstablished:false};
}

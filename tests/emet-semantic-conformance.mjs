import assert from 'node:assert/strict';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {review,sourcePin} from '../src/emet-semantic.mjs';
assert.ok(process.env.EMET_ALTERMATH_ROOT,'pinned native Altermath required');
const {runABL,verifyABLReceipts}=await import(pathToFileURL(resolve(process.env.EMET_ALTERMATH_ROOT,'src/abl-belt.mjs')));
const grants={root:{observe:['bits'],gear:['reverse-bits'],execute:['reverse-bits'],fold:['bits'],unfold:['bits']}};
const programs={fold:'FOLD bits\nRETURN',reverse:'OBSERVE bits\nGEAR reverse-bits\nEXECUTE\nRETURN',unfold:'FOLD bits\nUNFOLD bits\nRETURN'};
function native(source,operation,g=grants){
  const out=runABL({program:programs[operation],pockets:{root:{fields:{bits:source},links:[]}},grants:g});
  assert.ok(verifyABLReceipts(out.receipts));assert.equal(out.authority,'SIMULATED_LOCAL / NONE');
  return out;
}
const rows=[],summary={foldKnown:0,foldUnknown:0,reverseKnown:0,unfoldKnown:0};
for(let n=0;n<256;n++){
  const source=n.toString(2).padStart(8,'0'),context='fixture:'+n,provenance=n%2?'UNKNOWN':'DECLARED';
  const pin=sourcePin(context,source,provenance);
  const nativeResults=Object.fromEntries(Object.keys(programs).map(op=>[op,native(source,op)]));
  const claims=[{kind:'length',index:null},{kind:'ones',index:null},...Array.from({length:8},(_,index)=>({kind:'bit',index}))];
  for(const operation of Object.keys(programs))for(const claim of claims){
    const receipt=review({context,source,provenance,expectedPin:pin,operation,output:nativeResults[operation].result,claim});
    assert.equal(receipt.status,'HELD');assert.equal(receipt.provenance,provenance);
    const known=operation!=='fold'||claim.kind!=='bit'||n===0||n===255;
    assert.equal(receipt.after.state,known?'KNOWN':'UNKNOWN');
    summary[operation+(known?'Known':'Unknown')]++;
    rows.push({source,receipt,output:nativeResults[operation].result});
  }
}
assert.deepEqual(summary,{foldKnown:528,foldUnknown:2032,reverseKnown:2560,unfoldKnown:2560});
const a=native('10000000','fold'),b=native('00000001','fold');
assert.equal(a.result,b.result);assert.equal(a.receiptHead,b.receiptHead);
const u=native('10000000','unfold'),v=native('00000001','unfold');
assert.notEqual(u.result,v.result);assert.equal(u.receiptHead,v.receiptHead);
const base={context:'fixture:negative',source:'10000000',provenance:'UNKNOWN',operation:'fold',output:1,claim:{kind:'bit',index:0}};
base.expectedPin=sourcePin(base.context,base.source,base.provenance);
const controls=[
 ['source-rewrite',()=>review({...base,source:'00000001'}),/source pin/],
 ['provenance-promotion',()=>review({...base,provenance:'DECLARED'}),/source pin/],
 ['wrong-context',()=>review({...base,context:'fixture:other'}),/source pin/],
 ['wrong-count',()=>review({...base,output:2}),/fold output/],
 ['wrong-reconstruction',()=>review({...base,operation:'unfold',output:'00000001'}),/exact output/],
 ['wrong-reversal',()=>review({...base,operation:'reverse',output:'10000000'}),/exact output/],
 ['invalid-claim',()=>review({...base,claim:{kind:'bit',index:8}}),/claim index/],
 ['unfold-denied',()=>native(base.source,'unfold',{root:{observe:['bits'],fold:['bits']}}),/permission denied/],
 ['fold-denied',()=>native(base.source,'fold',{root:{observe:['bits']}}),/permission denied/]
];
for(const [,fn,re] of controls)assert.throws(fn,re);
console.log(JSON.stringify({schema:'xpo.emet.semantic.e5.evidence',synthetic:true,authority:'NONE',summary,rows,
 collision:{inputs:['10000000','00000001'],foldResults:[a.result,b.result],foldHeads:[a.receiptHead,b.receiptHead],
 unfoldResults:[u.result,v.result],unfoldHeads:[u.receiptHead,v.receiptHead]},refusals:controls.map(([name])=>name)},null,2));

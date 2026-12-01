// Independent endpoint parity and graph-component/leaf-peeling erasure oracle.
// No production imports or Gaussian erasure solver.
import assert from 'node:assert/strict';
let raw='';for await(const chunk of process.stdin){raw+=chunk;assert.ok(raw.length<=4194304);}
const d=JSON.parse(raw);assert.equal(d.schema,'xpo-039-e0');assert.equal(d.authority,'NONE');assert.equal(d.synthetic,true);assert.equal(d.quantum_code,false);assert.equal(d.syndrome_authentication,false);
const edges=[];for(let u=0;u<6;u++)for(let v=u+1;v<6;v++)edges.push([u,v]);for(const b of [6,12])for(let i=0;i<6;i++)edges.push([b+i,b+(i+1)%6],[i,b+i]);edges.forEach(e=>e.sort((a,b)=>a-b));edges.sort((a,b)=>a[0]-b[0]||a[1]-b[1]);assert.deepEqual(d.graph,{schema:'xpo-037-graph-v1',vertices:18,edges});
function checkWord(word){assert.equal(typeof word,'string');assert.match(word,/^[01]{39}$/);}
function syndrome(word){checkWord(word);const result=Array(18).fill(0);[...word].forEach((c,i)=>{if(c==='1')for(const v of edges[i])result[v]^=1;});return result.join('');}
const flip=(word,indices)=>[...word].map((c,i)=>String(Number(c)^Number(indices.includes(i)))).join('');
const column=i=>Array.from({length:18},(_,v)=>String(Number(edges[i].includes(v)))).join('');
const adjacency=Array.from({length:18},()=>[]);edges.forEach(([u,v],i)=>{adjacency[u].push([v,i]);adjacency[v].push([u,i]);});adjacency.forEach(r=>r.sort((a,b)=>a[0]-b[0]));
const queue=[0],seen=new Set([0]),tree=[];for(let i=0;i<queue.length;i++)for(const [v,e] of adjacency[queue[i]])if(!seen.has(v)){seen.add(v);queue.push(v);tree.push(e);}tree.sort((a,b)=>a-b);assert.equal(tree.length,17);const chords=Array.from({length:39},(_,i)=>i).filter(i=>!tree.includes(i));
assert.equal(d.base_message,Array.from({length:22},(_,i)=>String((369>>i)&1)).join(''));assert.equal(syndrome(d.base_word),'0'.repeat(18));assert.equal(chords.map(e=>d.base_word[e]).join(''),d.base_message);
function localization(word,flag,result){
 const s=syndrome(word),found=edges.findIndex((_,i)=>column(i)===s),candidate=found<0?null:found;
 const status=s==='0'.repeat(18)?'NO_DETECTED_ERROR':candidate===null?'UNSUPPORTED_SYNDROME':flag?'CORRECTED_UNDER_ASSUMPTION':'CANDIDATE_ONLY';
 const corrected=candidate!==null&&flag?flip(word,[candidate]):null;
 assert.equal(result.schema,'xpo-039-localization-v1');assert.equal(result.syndrome,s);assert.equal(result.candidate_edge,candidate);assert.equal(result.status,status);assert.equal(result.corrected_word,corrected);assert.equal(result.assume_at_most_one,flag);assert.equal(result.no_error_proven,false);assert.ok(result.assurance.includes('premise'));
 return corrected;
}
function errorCase(c,support){
 assert.deepEqual(c.edges,support);assert.deepEqual(support,[...new Set(support)].sort((a,b)=>a-b));assert.ok(support.every(e=>Number.isInteger(e)&&e>=0&&e<39));
 const received=flip(d.base_word,support);assert.equal(c.received,received);localization(received,false,c.default);const corrected=localization(received,true,c.conditional);
 assert.equal(c.truth_restored,corrected===d.base_word);assert.equal(c.wrong_zero_syndrome_correction,corrected!==null&&corrected!==d.base_word);if(corrected!==null)assert.equal(syndrome(corrected),'0'.repeat(18));
}
assert.equal(d.single_errors.length,39);d.single_errors.forEach((c,i)=>{errorCase(c,[i]);assert.equal(c.default.status,'CANDIDATE_ONLY');assert.equal(c.truth_restored,true);assert.equal(c.conditional.candidate_edge,i);});
const pairs=[];for(let i=0;i<39;i++)for(let j=i+1;j<39;j++)pairs.push([i,j]);assert.equal(d.double_errors.length,741);d.double_errors.forEach((c,i)=>errorCase(c,pairs[i]));
const mistakes=d.double_errors.filter(c=>c.wrong_zero_syndrome_correction).length,refusals=d.double_errors.filter(c=>c.conditional.status==='UNSUPPORTED_SYNDROME').length;
assert.equal(mistakes,60);assert.equal(refusals,681);assert.equal(d.double_error_miscorrections,mistakes);assert.equal(d.double_error_refusals,refusals);
assert.equal(d.single_syndrome_alternatives.length,39);d.single_syndrome_alternatives.forEach((c,i)=>{assert.equal(c.candidate_edge,i);assert.ok(c.edges.length>=2&&!c.edges.includes(i));errorCase(c,c.edges);assert.equal(c.default.candidate_edge,i);assert.equal(c.default.status,'CANDIDATE_ONLY');assert.equal(c.wrong_zero_syndrome_correction,true);});
const edge=(u,v)=>edges.findIndex(e=>e[0]===Math.min(u,v)&&e[1]===Math.max(u,v));
const cycles=[{name:'central_triangle',edges:[edge(0,1),edge(0,2),edge(1,2)].sort((a,b)=>a-b)},{name:'peripheral_six_cycle',edges:Array.from({length:6},(_,i)=>edge(6+i,6+(i+1)%6)).sort((a,b)=>a-b)}];
assert.equal(d.undetectable_cycles.length,2);d.undetectable_cycles.forEach((c,i)=>{assert.equal(c.name,cycles[i].name);errorCase(c,cycles[i].edges);assert.equal(c.default.status,'NO_DETECTED_ERROR');});
function erasureOracle(observed){
 assert.match(observed,/^[01?]{39}$/);const erased=[...observed].flatMap((c,i)=>c==='?'?[i]:[]),unknown=new Set(erased),known=observed.replaceAll('?','0'),need=[...syndrome(known)].map(Number);
 const a=Array.from({length:18},()=>[]);for(const e of erased){const [u,v]=edges[e];a[u].push(e);a[v].push(e);}
 const unseen=new Set(Array.from({length:18},(_,i)=>i));let componentCount=0,consistent=true;
 while(unseen.size){const start=unseen.values().next().value,vertices=[start];unseen.delete(start);let parity=0;for(let i=0;i<vertices.length;i++){const u=vertices[i];parity^=need[u];for(const e of a[u])for(const v of edges[e])if(unseen.delete(v))vertices.push(v);}if(parity)consistent=false;componentCount++;}
 const rank=18-componentCount,free=erased.length-rank,status=!consistent?'INCONSISTENT':free?'AMBIGUOUS':'RECOVERED_UNDER_ERASURE_ASSUMPTION';let word=null;
 if(status==='RECOVERED_UNDER_ERASURE_ASSUMPTION'){
  const q=Array.from({length:18},(_,i)=>i).filter(v=>a[v].length===1),output=[...observed];
  for(let i=0;i<q.length;i++){const u=q[i],pending=a[u].filter(e=>unknown.has(e));if(pending.length!==1)continue;const e=pending[0],value=need[u];output[e]=String(value);unknown.delete(e);for(const v of edges[e]){need[v]^=value;if(a[v].filter(x=>unknown.has(x)).length===1)q.push(v);}}
  assert.equal(unknown.size,0);assert.ok(need.every(x=>x===0));word=output.join('');assert.equal(syndrome(word),'0'.repeat(18));
 }
 return {erased,rank,free,status,word};
}
const patterns=[];for(let i=0;i<39;i++)patterns.push({name:'one_erasure',edges:[i],errors:[]});for(const pair of pairs)patterns.push({name:'two_erasures',edges:pair,errors:[]});patterns.push({name:'none',edges:[],errors:[]},{name:'spanning_tree',edges:tree,errors:[]},...cycles.map(c=>({name:c.name,edges:c.edges,errors:[]})),{name:'all_edges',edges:Array.from({length:39},(_,i)=>i),errors:[]},{name:'inconsistent_without_erasure',edges:[],errors:[0]},{name:'inconsistent_outside_erasure',edges:[0],errors:[1]},{name:'tree_with_unerased_error',edges:tree,errors:[chords[0]]});
assert.equal(d.erasures.length,788);d.erasures.forEach((c,i)=>{const p=patterns[i];assert.equal(c.name,p.name);assert.deepEqual(c.erased_edges,p.edges);assert.deepEqual(c.unerased_errors,p.errors);const observed=[...flip(d.base_word,p.errors)].map((v,e)=>p.edges.includes(e)?'?':v).join('');assert.equal(c.observed,observed);const expected=erasureOracle(observed),r=c.result;assert.equal(r.schema,'xpo-039-erasure-v1');assert.equal(r.status,expected.status);assert.deepEqual(r.erased_edges,expected.erased);assert.equal(r.rank,expected.rank);assert.equal(r.nullspace_dimension,expected.free);assert.equal(r.recovered_word,expected.word);assert.equal(c.truth_restored,expected.word===d.base_word);assert.ok(r.assurance.includes('unerased'));});
assert.equal(d.erasures.at(-1).result.status,'RECOVERED_UNDER_ERASURE_ASSUMPTION');assert.equal(d.erasures.at(-1).truth_restored,false);
console.log('Independent localization oracle: 39 single/741 double errors, 39 aliases, 788 erasure cases; 60 conditional miscorrections and explicit uncertainty passed');

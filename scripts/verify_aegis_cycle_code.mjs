// Independent binary elimination and parity oracle. No production imports.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
let raw='';for await(const chunk of process.stdin){raw+=chunk;assert.ok(raw.length<=1048576);}
const d=JSON.parse(raw);assert.equal(d.schema,'xpo-038-e0');assert.equal(d.authority,'NONE');assert.equal(d.synthetic,true);assert.equal(d.quantum_code,false);
const stable=x=>Array.isArray(x)?'['+x.map(stable).join(',')+']':x&&typeof x==='object'?'{'+Object.keys(x).sort().map(k=>JSON.stringify(k)+':'+stable(x[k])).join(',')+'}':JSON.stringify(x);
const edges=[];for(let u=0;u<6;u++)for(let v=u+1;v<6;v++)edges.push([u,v]);for(const b of [6,12])for(let i=0;i<6;i++)edges.push([b+i,b+(i+1)%6],[i,b+i]);edges.forEach(e=>e.sort((a,b)=>a-b));edges.sort((a,b)=>a[0]-b[0]||a[1]-b[1]);
assert.deepEqual(d.graph,{schema:'xpo-037-graph-v1',vertices:18,edges});assert.equal(d.graph_sha256,createHash('sha256').update(stable(d.graph)).digest('hex'));assert.equal(d.length,39);
const mask=(s,n)=>{assert.equal(typeof s,'string');assert.equal(s.length,n);assert.match(s,/^[01]+$/);return [...s].reduce((a,c,i)=>a|(BigInt(c)<<BigInt(i)),0n);};
const binary=(v,n)=>Array.from({length:n},(_,i)=>String(Number((v>>BigInt(i))&1n))).join('');
const parity=v=>{let p=0;while(v){v&=v-1n;p^=1;}return p;};
const h=Array.from({length:18},(_,v)=>edges.reduce((row,e,i)=>e.includes(v)?row|(1n<<BigInt(i)):row,0n));assert.deepEqual(d.incidence,h.map(r=>binary(r,39)));
function rank(rows,width){const pivots=new Map();for(let row of rows){for(let c=width-1;c>=0;c--){if(!(row>>BigInt(c)&1n))continue;if(pivots.has(c))row^=pivots.get(c);else{pivots.set(c,row);break;}}}return pivots.size;}
assert.equal(rank(h,39),17);assert.equal(d.rank,17);assert.equal(d.dimension,39-17);
const a=Array.from({length:18},()=>[]);edges.forEach(([u,v],i)=>{a[u].push([v,i]);a[v].push([u,i]);});a.forEach(r=>r.sort((x,y)=>x[0]-y[0]));
const seen=new Set([0]),q=[0],tree=[];for(let i=0;i<q.length;i++)for(const [v,e] of a[q[i]])if(!seen.has(v)){seen.add(v);tree.push(e);q.push(v);}tree.sort((a,b)=>a-b);assert.equal(tree.length,17);assert.deepEqual(d.tree_edges,tree);
const chords=Array.from({length:39},(_,i)=>i).filter(i=>!tree.includes(i));assert.deepEqual(d.chord_edges,chords);
const syndrome=word=>h.map(row=>String(parity(row&mask(word,39)))).join('');
assert.equal(d.basis.length,22);for(const [j,word] of d.basis.entries()){assert.equal(syndrome(word),'0'.repeat(18));assert.equal(chords.map(i=>word[i]).join(''),binary(1n<<BigInt(j),22));}assert.equal(rank(d.basis.map(b=>mask(b,39)),39),22);
const expectedMessages=['0'.repeat(22),'1'.repeat(22),...Array.from({length:22},(_,i)=>binary(1n<<BigInt(i),22)),...Array.from({length:128},(_,i)=>binary(((BigInt(i)*2654435761n)^369n)%(1n<<22n),22))];
assert.deepEqual(d.encodings.map(c=>c.message),expectedMessages);
// Zero parity plus the independently fixed chord coordinates uniquely determine
// each codeword because the remaining 17 tree columns have full rank.
assert.equal(rank(h.map(row=>tree.reduce((r,e,i)=>r|(((row>>BigInt(e))&1n)<<BigInt(i)),0n)),17),17);
for(const c of d.encodings){mask(c.message,22);assert.equal(syndrome(c.word),'0'.repeat(18));assert.equal(chords.map(i=>c.word[i]).join(''),c.message);assert.equal(c.decoded_message,c.message);}
for(const [field,weight] of [['single_errors',1],['double_errors',2]]){
 const expected=[];for(let i=0;i<39;i++){if(weight===1)expected.push([i]);else for(let j=i+1;j<39;j++)expected.push([i,j]);}assert.equal(d[field].length,expected.length);
 d[field].forEach((c,i)=>{assert.deepEqual(c.edges,expected[i]);const word=binary(c.edges.reduce((v,e)=>v|(1n<<BigInt(e)),0n),39);assert.equal(c.word,word);assert.equal(c.syndrome,syndrome(word));assert.notEqual(c.syndrome,'0'.repeat(18));assert.equal(c.detected,true);});
}
const cycles=[[[0,1],[0,2],[1,2]],Array.from({length:6},(_,i)=>[6+i,6+(i+1)%6])];assert.equal(d.undetectable_cycles.length,2);
for(const [i,c] of d.undetectable_cycles.entries()){const ids=cycles[i].map(pair=>edges.findIndex(e=>e[0]===Math.min(...pair)&&e[1]===Math.max(...pair))).sort((a,b)=>a-b);assert.deepEqual(c.edges,ids);assert.equal(c.word,binary(ids.reduce((v,e)=>v|(1n<<BigInt(e)),0n),39));assert.equal(syndrome(c.word),'0'.repeat(18));assert.equal(c.syndrome,'0'.repeat(18));assert.equal(c.undetected,true);}
assert.equal(d.undetectable_cycles[0].edges.length,3);assert.equal(d.minimum_distance.value,3);assert.equal(d.guaranteed_detection_through_weight,2);assert.equal(d.guaranteed_unique_correction_through_weight,1);assert.equal(d.correction_implemented,false);
console.log('Independent cycle oracle: rank 17, dimension 22, 152 encodings, 39 single/741 double errors and undetectable cycles passed');

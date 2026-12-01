// Independent oracle: Floyd-Warshall and exhaustive cuts, no production imports.
import assert from 'node:assert/strict';
let raw='';for await(const chunk of process.stdin){raw+=chunk;assert.ok(raw.length<=524288);}
const data=JSON.parse(raw);assert.equal(data.schema,'xpo-037-e0');assert.equal(data.authority,'NONE');
assert.equal(data.synthetic,true);assert.equal(data.optimality_claim,false);assert.equal(data.quantum_code,false);
assert.deepEqual(data.budget,{vertices:18,undirected_unweighted_edges:39});assert.equal(data.cases.length,3);
const canon=edges=>[...new Map(edges.map(([u,v])=>{const pair=[u,v].sort((a,b)=>a-b);return [pair.join(','),pair];})).values()].sort((a,b)=>a[0]-b[0]||a[1]-b[1]);
const expected={aegis:[],circulant_plus3:[],torus_plus3:[]};
for(let u=0;u<6;u++)for(let v=u+1;v<6;v++)expected.aegis.push([u,v]);
for(let ring=1;ring<=2;ring++)for(let i=0;i<6;i++)expected.aegis.push([6*ring+i,6*ring+(i+1)%6],[i,6*ring+i]);
for(let i=0;i<18;i++)for(const d of [1,2])expected.circulant_plus3.push([i,(i+d)%18]);
for(const i of [0,3,6])expected.circulant_plus3.push([i,i+9]);
for(let r=0;r<3;r++)for(let c=0;c<6;c++)expected.torus_plus3.push([6*r+c,6*r+(c+1)%6],[6*r+c,6*((r+1)%3)+c]);
expected.torus_plus3.push([0,7],[2,9],[4,11]);
function parts(edges,removedV=[],removedE=[]){
 const a=Array.from({length:18},()=>[]),vertices=new Set(removedV),missing=new Set(removedE);
 edges.forEach(([u,v],i)=>{if(!missing.has(i)&&!vertices.has(u)&&!vertices.has(v)){a[u].push(v);a[v].push(u);}});
 const unseen=new Set(Array.from({length:18},(_,i)=>i).filter(i=>!vertices.has(i))),result=[];
 while(unseen.size){const start=Math.min(...unseen),q=[start],component=[];unseen.delete(start);for(let i=0;i<q.length;i++){const u=q[i];component.push(u);for(const v of a[u])if(unseen.delete(v))q.push(v);}result.push(component.sort((a,b)=>a-b));}
 return result;
}
function* choose(n,k,start=0,prefix=[]){if(k===0){yield prefix;return;}for(let i=start;i<=n-k;i++)yield* choose(n,k-1,i+1,[...prefix,i]);}
const gcd=(a,b)=>b?gcd(b,a%b):a;let cutControls=0;
for(const [index,name] of Object.keys(expected).entries()){
 const c=data.cases[index],g=c.graph,m=c.metrics,e=canon(expected[name]);assert.equal(c.name,name);
 assert.deepEqual(g,{schema:'xpo-037-graph-v1',vertices:18,edges:e});assert.equal(e.length,39);
 const a=Array.from({length:18},()=>[]);for(const [u,v] of e){a[u].push(v);a[v].push(u);}a.forEach(row=>row.sort((a,b)=>a-b));
 const degree=a.map(x=>x.length);assert.deepEqual(m.degrees,degree);assert.equal(m.edge_count,39);assert.equal(m.connected,true);assert.deepEqual(m.components,[Array.from({length:18},(_,i)=>i)]);
 const d=Array.from({length:18},(_,i)=>Array.from({length:18},(_,j)=>i===j?0:1000));for(const [u,v] of e)d[u][v]=d[v][u]=1;
 for(let k=0;k<18;k++)for(let i=0;i<18;i++)for(let j=0;j<18;j++)d[i][j]=Math.min(d[i][j],d[i][k]+d[k][j]);
 assert.deepEqual(m.distances,d);assert.equal(m.diameter,Math.max(...d.flat()));
 const sum=d.flat().reduce((a,b)=>a+b,0),div=gcd(sum,306);assert.deepEqual(m.mean_distance,{numerator:sum/div,denominator:306/div});
 const paths=d.map((row,s)=>row.map((length,t)=>{const p=[s];while(p.at(-1)!==t){const u=p.at(-1);p.push(a[u].find(v=>d[v][t]===d[u][t]-1));assert.ok(p.length<=18);}assert.equal(p.length,length+1);return p;}));assert.deepEqual(m.shortest_paths,paths);
 assert.deepEqual(m.articulation_points,Array.from({length:18},(_,i)=>i).filter(i=>parts(e,[i]).length>1));
 assert.deepEqual(m.bridges,Array.from({length:39},(_,i)=>i).filter(i=>parts(e,[],[i]).length>1));
 for(const kind of ['vertex','edge']){
  const result=m[kind+'_connectivity'],n=kind==='vertex'?18:39;assert.ok(Number.isInteger(result.value)&&result.value>=1&&result.value<=Math.min(...degree));
  assert.equal(result.cut.length,result.value);assert.deepEqual(result.cut,[...new Set(result.cut)].sort((a,b)=>a-b));assert.ok(result.cut.every(x=>Number.isInteger(x)&&x>=0&&x<n));
  const components=cut=>kind==='vertex'?parts(e,cut):parts(e,[],cut);assert.ok(components(result.cut).length>1);
  for(let k=0;k<result.value;k++)for(const cut of choose(n,k)){assert.equal(components(cut).length,1);cutControls++;}
 }
}
assert.deepEqual(data.cases[0].metrics.degrees,[...Array(6).fill(7),...Array(12).fill(3)]);
console.log('Independent graph oracle: three matched budgets, all-pairs paths and '+cutControls+' smaller-cut controls passed');

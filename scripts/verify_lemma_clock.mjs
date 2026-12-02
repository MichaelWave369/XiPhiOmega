// Independent BigInt rational clock and frame-plan commitment reconstruction.
import fs from 'node:fs';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
const d=JSON.parse(fs.readFileSync(0,'utf8'));
const abs=x=>x<0n?-x:x;
const gcd=(a,b)=>b===0n?abs(a):gcd(b,a%b);
function frac(a,b=1n){a=BigInt(a);b=BigInt(b);const g=gcd(a,b);assert.ok(b>0n);return [a/g,b/g];}
const plus=(a,b)=>frac(a[0]*b[1]+b[0]*a[1],a[1]*b[1]);
const mul=(a,b)=>frac(a[0]*b[0],a[1]*b[1]);
const floor=([a,b])=>a<0n?(a-b+1n)/b:a/b;
const pair=a=>a.map(x=>{const n=Number(x);assert.ok(Number.isSafeInteger(n));return n;});
const mod=(a,b)=>(a%b+b)%b;
function canon(v){
 if(Array.isArray(v))return '['+v.map(canon).join(',')+']';
 if(v!==null&&typeof v==='object')return '{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canon(v[k])).join(',')+'}';
 return JSON.stringify(v);
}
const digest=v=>createHash('sha256').update(canon(v)+'\n').digest('hex');
const spec=(id,parent,rate,offset)=>({id,parent,rate,offset,traversal:{depth:2,origin:'0',operator:'37'}});
assert.deepEqual(d.domain_specification,[spec('root',null,[12,1],[0,1]),spec('child','root',[3,2],[-1,3]),spec('stationary',null,[0,1],[-1,2])]);
function domains(t){
 // Independently composed affine functions: no intermediate flooring.
 return [['child',plus(mul(t,frac(18)),frac(-1,3))],['root',mul(t,frac(12))],['stationary',frac(-1,2)]].map(([id,x])=>{
  const q=floor(x);const [structural,displacement,relative]=[44n,37n,7n].map(k=>Number(mod(k*q,110n)));
  return {id,exact_tick:pair(x),sampled_tick:String(q),normalized_phase:{denominator:110,structural,displacement,relative}};
 });
}
function plan(r,f){
 const c=r.canvas,p=r.palette,s=r.source;
 const phases=r.objects.map(o=>{const m=o.motion,q=(f+m.phase)%m.period;return {id:o.id,phase:q,dx:q*m.dx,dy:q*m.dy};});
 const ops=[{kind:'clear',color:p[c.background]}];
 let work=c.width*c.height;
 for(const [i,o] of r.objects.entries()){
  const {dx,dy}=phases[i],x=o.x+dx,y=o.y+dy;
  if(o.kind==='line'){
   ops.push({kind:'line',id:o.id,x,y,x2:o.x2+dx,y2:o.y2+dy,color:p[o.color]});
   work+=1+Math.max(Math.abs(o.x2-o.x),Math.abs(o.y2-o.y));
  }else if(o.kind==='rect'){
   ops.push({kind:'rect',id:o.id,x,y,width:o.width,height:o.height,color:p[o.color],source:null});
   work+=o.width*o.height;
  }else{
   assert.equal(o.kind,'grid');
   for(const [cell,index] of o.mapping.entries()){
    const value=s.symbols[index];
    ops.push({kind:'rect',id:o.id,x:x+cell%o.cols*o.cell_w,y:y+Math.floor(cell/o.cols)*o.cell_h,
     width:o.cell_w,height:o.cell_h,color:p[value%p.length],source:{id:s.id,cell,index,value}});
    work+=o.cell_w*o.cell_h;
   }
  }
 }
 return {schema:'lemma-003-frame-v1',recipe_sha256:digest(r),scene_id:r.id,frame:f,canvas:{width:c.width,height:c.height},phases,operations:ops,pixel_work_bound:work};
}
function seek(r,t){
 const step=frac(r.timeline.fps_den,r.timeline.fps_num),duration=mul(frac(r.timeline.frames),step);
 const base={schema:'lemma-004-seek-v1',recipe_sha256:digest(r),requested:pair(t),duration:pair(duration)};
 if(t[0]<0n||t[0]*duration[1]>=duration[0]*t[1])return {...base,status:'OUT_OF_RANGE',frame:null,interval:null,plan_sha256:null,requested_domains:null,frame_domains:null};
 const f=floor(mul(t,frac(step[1],step[0]))),start=mul(frac(f),step);
 return {...base,status:'SELECTED',frame:Number(f),interval:[pair(start),pair(plus(start,step))],
  plan_sha256:digest(plan(r,Number(f))),requested_domains:domains(t),frame_domains:domains(start)};
}
assert.equal(d.schema,'lemma-004-e0');assert.equal(d.authority,'NONE');assert.equal(d.synthetic,true);
assert.deepEqual(d.cases.map(c=>c.name),['matrix-views','periodic-motion','aegis-geometry','negative-motion','wide-boundaries','moving-overlap']);
assert.deepEqual(d.cases.map(c=>c.recipe.timeline.frames),[12,110,12,110,1,17]);
let count=0;
for(const c of d.cases){
 const r=c.recipe,n=r.timeline.frames,step=frac(r.timeline.fps_den,r.timeline.fps_num),rows=[];
 assert.equal(c.name,r.id);
 for(let f=0;f<n;f++)for(const [kind,offset] of [['start',frac(0)],['midpoint',frac(1,2)],['pre-end',frac(999,1000)]])
  rows.push({kind,result:seek(r,mul(plus(frac(f),offset),step))});
 rows.push({kind:'before-zero',result:seek(r,mul(frac(-1,1000),step))},{kind:'endpoint',result:seek(r,mul(frac(n),step))});
 assert.deepEqual(c.queries,rows);count+=rows.length;
}
assert.equal(count,798);
const shared=[[0,1],[1,24],[2,75],[1,2],[1,1],[3,1],[10,1]].map(timestamp=>{
 const t=frac(...timestamp);return {timestamp,domains:domains(t),scenes:d.cases.map(c=>({name:c.name,result:seek(c.recipe,t)}))};
});
assert.deepEqual(d.shared,shared);
console.log('verified',count,'boundary queries and',shared.length*d.cases.length,'shared-time scene selections');

// Independent frame expansion from recipe data; does not import the producer.
import fs from 'node:fs';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
const d=JSON.parse(fs.readFileSync(0,'utf8'));
function canonical(v){
 if(Array.isArray(v))return '['+v.map(canonical).join(',')+']';
 if(v!==null&&typeof v==='object')return '{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}';
 return JSON.stringify(v);
}
const hash=x=>createHash('sha256').update(x).digest('hex');
const digest=v=>hash(canonical(v)+'\n');
function plan(r,f){
 const c=r.canvas,s=r.source,p=r.palette;
 const phases=r.objects.map(o=>{
   const m=o.motion,q=(f+m.phase)%m.period;
   return {id:o.id,phase:q,dx:q*m.dx,dy:q*m.dy};
 });
 const operations=[{kind:'clear',color:p[c.background]},...r.objects.flatMap((o,i)=>{
   const {dx,dy}=phases[i],x=o.x+dx,y=o.y+dy;
   if(o.kind==='line')return [{kind:'line',id:o.id,x,y,x2:o.x2+dx,y2:o.y2+dy,color:p[o.color]}];
   if(o.kind==='rect')return [{kind:'rect',id:o.id,x,y,width:o.width,height:o.height,color:p[o.color],source:null}];
   assert.equal(o.kind,'grid');
   return o.mapping.map((index,cell)=>({kind:'rect',id:o.id,x:x+(cell%o.cols)*o.cell_w,
       y:y+Math.floor(cell/o.cols)*o.cell_h,width:o.cell_w,height:o.cell_h,
       color:p[s.symbols[index]%p.length],source:{id:s.id,cell,index,value:s.symbols[index]}}));
 })];
 let work=c.width*c.height;
 for(const o of operations.slice(1)){
   assert.ok(o.x>=0&&o.y>=0&&o.x<c.width&&o.y<c.height);
   if(o.kind==='rect'){assert.ok(o.x+o.width<=c.width&&o.y+o.height<=c.height);work+=o.width*o.height;}
   else{assert.ok(o.x2>=0&&o.y2>=0&&o.x2<c.width&&o.y2<c.height);work+=Math.max(Math.abs(o.x2-o.x),Math.abs(o.y2-o.y))+1;}
 }
 assert.ok(operations.length<=32769&&work*r.timeline.frames<=64*1024*1024);
 const result={schema:'lemma-003-frame-v1',recipe_sha256:digest(r),scene_id:r.id,frame:f,
   canvas:{width:c.width,height:c.height},phases,operations,pixel_work_bound:work};
 assert.ok(Buffer.byteLength(canonical(result)+'\n')<=8*1024*1024);
 return result;
}
// Independent wire reconstruction for the retained commitment, using the LMR v1 field order.
function u(n){const b=[];do{const q=Math.floor(n/128);b.push(n%128+(q?128:0));n=q;}while(n);return Buffer.from(b);}
const str=s=>Buffer.concat([u(s.length),Buffer.from(s,'ascii')]);
const zig=n=>u(n<0?-2*n-1:2*n);
function wire(r){
 const c=r.canvas,t=r.timeline,s=r.source;
 const parts=[str(r.id),...[c.width,c.height,c.background,t.frames,t.fps_num,t.fps_den].map(u),
   str(s.id),u(s.rows),u(s.cols),Buffer.from(s.symbols),u(r.palette.length),
   ...r.palette.map(x=>Buffer.from(x.slice(1),'hex')),u(r.objects.length)];
 for(const o of r.objects){
   const k=['rect','line','grid'].indexOf(o.kind);assert.ok(k>=0);
   parts.push(u(k),str(o.id),u(o.x),u(o.y));
   parts.push(...(k===0?[o.width,o.height,o.color]:k===1?[o.x2,o.y2,o.color]:[o.rows,o.cols,o.cell_w,o.cell_h]).map(u));
   if(k===2)parts.push(Buffer.from(o.mapping));
   parts.push(u(o.motion.period),u(o.motion.phase),zig(o.motion.dx),zig(o.motion.dy));
 }
 const b=Buffer.concat(parts);return Buffer.concat([Buffer.from([76,77,82,1]),u(b.length),b]);
}
assert.equal(d.schema,'lemma-003-e0');assert.equal(d.authority,'NONE');assert.equal(d.synthetic,true);
assert.deepEqual(d.cases.map(c=>c.name),['matrix-views','periodic-motion','aegis-geometry','negative-motion','wide-boundaries','moving-overlap']);
assert.deepEqual(d.cases.map(c=>c.recipe.timeline.frames),[12,110,12,110,1,17]);
let count=0;
for(const c of d.cases){
 const r=c.recipe,n=r.timeline.frames;assert.equal(c.name,r.id);assert.equal(c.wire_sha256,hash(wire(r)));
 const frames=[],samples=[];
 for(let f=0;f<n;f++){
   const p=plan(r,f);frames.push({frame:f,sha256:digest(p),operations:p.operations.length,pixel_work_bound:p.pixel_work_bound});
   if(f===0||f===n-1)samples.push(p);
 }
 assert.deepEqual(c.frames,frames);assert.deepEqual(c.samples,samples);count+=n;
}
const overlap=d.cases.at(-1).samples[0];
assert.deepEqual(overlap.operations.map(o=>o.kind),['clear','rect','rect','rect','rect','rect','rect','rect','line','rect']);
assert.deepEqual(overlap.operations.slice(2,8).map(o=>o.source.index),[5,2,0,4,1,3]);
assert.deepEqual(overlap.operations.slice(2,8).map(o=>o.source.value),[0,9,255,6,17,3]);
assert.equal(overlap.operations.at(-1).id,'overlay');
assert.deepEqual(overlap.phases[1],{id:'moving-grid',phase:2,dx:-4,dy:6});
assert.equal(count,262);
console.log('verified',count,'frame commitments and exact sampled operation lists; no pixels rendered');

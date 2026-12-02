// Independent parsed-object validator and canonical commitment oracle.
import fs from 'node:fs';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
const data=JSON.parse(fs.readFileSync(0,'utf8'));
const check=(ok)=>{if(!ok)throw new Error('invalid recipe');};
const obj=(v,names)=>{check(v!==null&&typeof v==='object'&&!Array.isArray(v)&&Object.keys(v).sort().join(' ')===names.split(' ').sort().join(' '));};
const int=(v,a,b)=>{check(Number.isInteger(v)&&v>=a&&v<=b);return v;};
const id=v=>{check(typeof v==='string'&&/^[a-z][a-z0-9_-]{0,31}$/.test(v)&&!v.endsWith('\n'));return v;};
const gcd=(a,b)=>b===0?a:gcd(b,a%b);
function canonical(v){
 if(Array.isArray(v))return '['+v.map(canonical).join(',')+']';
 if(v!==null&&typeof v==='object')return '{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}';
 return JSON.stringify(v);
}
function validate(r){
 obj(r,'schema id canvas timeline source palette objects');check(r.schema==='lemma-001-scene-v1');id(r.id);
 const c=r.canvas,t=r.timeline,s=r.source,p=r.palette;
 obj(c,'width height background');const w=int(c.width,1,512),h=int(c.height,1,512);
 check(Array.isArray(p)&&p.length>=1&&p.length<=32&&p.every(v=>typeof v==='string'&&v.length===7&&/^#[0-9a-f]{6}$/.test(v)));int(c.background,0,p.length-1);
 obj(t,'frames fps_num fps_den');const f=int(t.frames,1,3600),a=int(t.fps_num,1,120000),b=int(t.fps_den,1,1000);
 check(gcd(a,b)===1&&a>=b&&a<=120*b);
 obj(s,'kind id rows cols symbols');check(s.kind==='synthetic');id(s.id);
 const count=int(s.rows,1,16)*int(s.cols,1,16);check(Array.isArray(s.symbols)&&s.symbols.length===count);s.symbols.forEach(v=>int(v,0,255));
 check(Array.isArray(r.objects)&&r.objects.length>=1&&r.objects.length<=128);
 const names=new Set();let work=w*h;
 for(const o of r.objects){
  check(o!==null&&typeof o==='object');const fields={rect:'x y width height color',line:'x y x2 y2 color',grid:'x y rows cols cell_w cell_h mapping'}[o.kind];
  check(typeof fields==='string');obj(o,'id kind motion '+fields);id(o.id);check(!names.has(o.id));names.add(o.id);
  const x=int(o.x,0,w-1),y=int(o.y,0,h-1);let points;
  if(o.kind==='line'){
   const u=int(o.x2,0,w-1),v=int(o.y2,0,h-1);int(o.color,0,p.length-1);
   points=[[x,y],[u,v]];work+=1+Math.max(Math.abs(x-u),Math.abs(y-v));
  }else{
   let width,height;
   if(o.kind==='grid'){
    const rows=int(o.rows,1,16),cols=int(o.cols,1,16);
    width=cols*int(o.cell_w,1,w);height=rows*int(o.cell_h,1,h);
    check(Array.isArray(o.mapping)&&o.mapping.length===rows*cols&&new Set(o.mapping).size===o.mapping.length);o.mapping.forEach(v=>int(v,0,count-1));
   }else{width=int(o.width,1,w);height=int(o.height,1,h);int(o.color,0,p.length-1);}
   points=[[x,y],[x+width-1,y+height-1]];work+=width*height;
  }
  const m=o.motion;obj(m,'period phase dx dy');const period=int(m.period,1,4096);int(m.phase,0,period-1);
  const dx=int(m.dx,-32,32),dy=int(m.dy,-32,32);
  for(const [px,py] of points)for(const q of [0,period-1])check(px+q*dx>=0&&px+q*dx<w&&py+q*dy>=0&&py+q*dy<h);
 }
 check(work*f<=64*1024*1024);const raw=canonical(r)+'\n',bytes=Buffer.byteLength(raw);check(bytes<=65536);
 return {bytes,sha256:createHash('sha256').update(raw).digest('hex'),objects:r.objects.length,source_symbols:count,pixel_work_bound:work*f};
}
assert.equal(data.schema,'lemma-001-e0');assert.equal(data.authority,'NONE');assert.equal(data.synthetic,true);
const expected=['matrix-views','periodic-motion','aegis-geometry','version','unknown-field','boolean','canvas','color','background','rate-zero','rate-bound','source-kind','source-shape','source-byte','primitive','duplicate-id','mapping-length','mapping-range','mapping-repeat','motion-period','motion-phase','geometry-overflow','work-limit'];
assert.deepEqual(data.cases.map(c=>c.name),expected);
for(const [i,c] of data.cases.entries()){
 let receipt=null;try{receipt=validate(c.recipe);}catch{}
 assert.equal(c.accepted,i<3);assert.equal(receipt!==null,c.accepted,c.name);assert.deepEqual(receipt,c.receipt);
}
const matrix=data.cases[0].recipe,range=n=>Array.from({length:n},(_,i)=>i);
assert.deepEqual(matrix.source.symbols,range(84));
assert.deepEqual(matrix.objects.map(o=>o.mapping),[range(84),range(12).flatMap(c=>range(7).map(r=>12*r+c)),range(4).flatMap(r=>range(3).map(c=>(r+1)*12+c+4))]);
const g=data.cases[2].recipe,edges=[];
for(let u=0;u<18;u++)for(let v=u+1;v<18;v++)if(v<6||(u>=6&&Math.floor(u/6)===Math.floor(v/6)&&[1,5].includes(v-u))||(u<6&&v>=6&&v%6===u))edges.push([u,v]);
const point=i=>[12+20*(i%6),16+40*Math.floor(i/6)];
assert.equal(g.objects.length,57);
for(const [i,[u,v]] of edges.entries()){const o=g.objects[i];assert.equal(o.kind,'line');assert.deepEqual([o.x,o.y,o.x2,o.y2],[...point(u),...point(v)]);}
console.log('verified',data.cases.length,'recipe cases; no rendering executed');

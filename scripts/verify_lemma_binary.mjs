// Independent typed binary codec and semantic bounds; no Python imports.
import fs from 'node:fs';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
const data=JSON.parse(fs.readFileSync(0,'utf8'));
const check=(v)=>{if(!v)throw new Error('invalid binary recipe');};
const int=(v,a,b)=>{check(Number.isInteger(v)&&v>=a&&v<=b);return v;};
const id=v=>{check(typeof v==='string'&&/^[a-z][a-z0-9_-]{0,31}$/.test(v)&&!v.endsWith('\n'));return v;};
const hash=b=>createHash('sha256').update(b).digest('hex');
const magic=Buffer.from([76,77,82,1]),kinds=['rect','line','grid'];
const fields=[['width','height','color'],['x2','y2','color'],['rows','cols','cell_w','cell_h']];
const gcd=(a,b)=>b?gcd(b,a%b):a;
function canonical(v){
 if(Array.isArray(v))return '['+v.map(canonical).join(',')+']';
 if(v!==null&&typeof v==='object')return '{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}';
 return JSON.stringify(v);
}
function validate(r){
 const c=r.canvas,t=r.timeline,s=r.source,p=r.palette;
 id(r.id);id(s.id);
 const w=int(c.width,1,512),h=int(c.height,1,512);
 int(c.background,0,p.length-1);int(p.length,1,32);
 const f=int(t.frames,1,3600),a=int(t.fps_num,1,120000),b=int(t.fps_den,1,1000);
 check(gcd(a,b)===1&&a>=b&&a<=120*b);
 check(s.symbols.length===int(s.rows,1,16)*int(s.cols,1,16));
 int(r.objects.length,1,128);let work=w*h;const ids=new Set();
 for(const o of r.objects){
  id(o.id);check(!ids.has(o.id));ids.add(o.id);
  const x=int(o.x,0,w-1),y=int(o.y,0,h-1);let u,v;
  if(o.kind==='line'){
   u=int(o.x2,0,w-1);v=int(o.y2,0,h-1);int(o.color,0,p.length-1);
   work+=1+Math.max(Math.abs(x-u),Math.abs(y-v));
  }else{
   let width,height;
   if(o.kind==='rect'){width=int(o.width,1,w);height=int(o.height,1,h);int(o.color,0,p.length-1);}
   else{
    width=int(o.cols,1,16)*int(o.cell_w,1,w);height=int(o.rows,1,16)*int(o.cell_h,1,h);
    check(o.mapping.length===o.rows*o.cols&&new Set(o.mapping).size===o.mapping.length);
    o.mapping.forEach(i=>int(i,0,s.symbols.length-1));
   }
   u=x+width-1;v=y+height-1;work+=width*height;
  }
  const m=o.motion,k=int(m.period,1,4096);int(m.phase,0,k-1);
  const dx=int(m.dx,-32,32),dy=int(m.dy,-32,32);
  for(const [px,py] of [[x,y],[u,v]])for(const q of [0,k-1])check(px+q*dx>=0&&px+q*dx<w&&py+q*dy>=0&&py+q*dy<h);
 }
 check(work*f<=64*1024*1024&&Buffer.byteLength(canonical(r)+'\n')<=65536);
}
function uint(x){
 int(x,0,131071);const out=[];
 do{const q=Math.floor(x/128);out.push(x%128+(q?128:0));x=q;}while(x);
 return Buffer.from(out);
}
const zig=x=>uint(x<0?-2*x-1:2*x);
function str(s){const b=Buffer.from(s,'ascii');return Buffer.concat([uint(b.length),b]);}
function body(r){
 const c=r.canvas,t=r.timeline,s=r.source;
 const parts=[str(r.id),...[c.width,c.height,c.background,t.frames,t.fps_num,t.fps_den].map(uint),
 str(s.id),uint(s.rows),uint(s.cols),Buffer.from(s.symbols),uint(r.palette.length),
 ...r.palette.map(x=>Buffer.from(x.slice(1),'hex')),uint(r.objects.length)];
 for(const o of r.objects){
  const k=kinds.indexOf(o.kind);int(k,0,2);
  parts.push(uint(k),str(o.id),uint(o.x),uint(o.y),...fields[k].map(f=>uint(o[f])));
  if(k===2)parts.push(Buffer.from(o.mapping));
  parts.push(uint(o.motion.period),uint(o.motion.phase),zig(o.motion.dx),zig(o.motion.dy));
 }
 return Buffer.concat(parts);
}
function envelope(b){return Buffer.concat([magic,uint(b.length),b]);}
function encode(r){validate(r);const b=envelope(body(r));check(b.length<=65536);return b;}
function reader(b){
 let i=0;
 function take(n){check(Number.isInteger(n)&&n>=0&&i+n<=b.length);const out=b.subarray(i,i+n);i+=n;return out;}
 function u(max=131071){let v=0;for(let k=0;k<3;k++){const x=take(1)[0];v+=(x%128)*128**k;
  if(x<128){check(v<=max&&(k===0||x!==0));return v;}}throw new Error('varint overflow');}
 function positive(max){return int(u(max),1,max);}
 function text(){const a=take(positive(32));check(a.every(x=>x<128));return a.toString('ascii');}
 return {take,u,positive,text,delta:()=>{const v=u(64);return v%2?-(v+1)/2:v/2;},done:()=>check(i===b.length)};
}
function decode(raw){
 check(raw.length>0&&raw.length<=65536);const h=reader(raw);check(h.take(4).equals(magic));
 const p=reader(h.take(h.u(65536)));h.done();
 const scene=p.text(),canvas={width:p.positive(512),height:p.positive(512),background:p.u(31)};
 const timeline={frames:p.positive(3600),fps_num:p.positive(120000),fps_den:p.positive(1000)};
 const sourceId=p.text(),rows=p.positive(16),cols=p.positive(16);
 const source={kind:'synthetic',id:sourceId,rows,cols,symbols:[...p.take(rows*cols)]};
 const palette=Array.from({length:p.positive(32)},()=> '#'+p.take(3).toString('hex'));
 const objects=Array.from({length:p.positive(128)},()=>{
  const k=p.u(2),o={kind:kinds[k],id:p.text(),x:p.u(511),y:p.u(511)};
  for(const f of fields[k])o[f]=p.u(f==='color'?31:['rows','cols'].includes(f)?16:512);
  if(k===2){check(o.rows>0&&o.cols>0);o.mapping=[...p.take(o.rows*o.cols)];}
  o.motion={period:p.positive(4096),phase:p.u(4095),dx:p.delta(),dy:p.delta()};return o;
 });
 p.done();const r={schema:'lemma-001-scene-v1',id:scene,canvas,timeline,source,palette,objects};
 validate(r);check(encode(r).equals(raw));return r;
}
assert.equal(data.schema,'lemma-002-e0');assert.equal(data.authority,'NONE');assert.equal(data.synthetic,true);
assert.deepEqual(data.accepted.map(x=>x.name),['matrix-views','periodic-motion','aegis-geometry','negative-motion','wide-boundaries']);
for(const c of data.accepted){
 const wire=Buffer.from(c.wire_hex,'hex'),r=decode(wire),json=Buffer.from(canonical(r)+'\n');
 assert.equal(wire.toString('hex'),c.wire_hex);assert.deepEqual(r,c.recipe);assert.ok(encode(c.recipe).equals(wire));
 assert.equal(c.wire_bytes,wire.length);assert.equal(c.json_bytes,json.length);
 assert.equal(c.wire_sha256,hash(wire));assert.equal(c.recipe_sha256,hash(json));
}
const recipes=data.accepted.map(c=>c.recipe),base=encode(recipes[1]),p=body(recipes[1]),len=uint(p.length);
const negatives=[
 ['empty',Buffer.alloc(0)],['magic',Buffer.concat([Buffer.from([66,65,68,1]),base.subarray(4)])],
 ['version',Buffer.concat([Buffer.from([76,77,82,2]),base.subarray(4)])],
 ['trailing',Buffer.concat([base,Buffer.from([0])])],
 ['short-length',Buffer.concat([magic,uint(p.length-1),p])],['long-length',Buffer.concat([magic,uint(p.length+1),p])],
 ['overlong-length',Buffer.concat([magic,len.subarray(0,-1),Buffer.from([len.at(-1)|128,0]),p])],
 ['overflow-length',Buffer.concat([magic,Buffer.from([128,128,128,0]),p])],
 ['overlong-id',envelope(Buffer.concat([Buffer.from([p[0]|128,0]),p.subarray(1)]))],
 ['nonascii-id',envelope(Buffer.concat([p.subarray(0,1),Buffer.from([255]),p.subarray(2)]))],
 ['oversize',Buffer.alloc(65537)]];
for(const [name,path,value] of [
 ['zero-width',['canvas','width'],0],['rate-not-reduced',['timeline','fps_num'],76],
 ['palette-index',['canvas','background'],31],['duplicate-object',['objects',1,'id'],'marker'],
 ['motion-overflow',['objects',0,'motion','dx'],32],['motion-phase',['objects',0,'motion','phase'],11],
 ['negative-bound',['objects',0,'motion','dx'],-32]]){
 const r=structuredClone(recipes[1]);let t=r;for(const k of path.slice(0,-1))t=t[k];t[path.at(-1)]=value;negatives.push([name,envelope(body(r))]);
}
for(const [name,value] of [['mapping-repeat',1],['mapping-range',255]]){
 const r=structuredClone(recipes[0]);r.objects[0].mapping[0]=value;negatives.push([name,envelope(body(r))]);
}
assert.deepEqual(data.refused,negatives.map(([name,b])=>({name,wire_hex:b.toString('hex')})));
for(const [,b] of negatives)assert.throws(()=>decode(b));
assert.equal(data.truncated_prefixes,base.length);
for(let i=0;i<base.length;i++)assert.throws(()=>decode(base.subarray(0,i)));
console.log('verified',data.accepted.length,'binary roundtrips,',negatives.length,'negative vectors and',base.length,'truncated prefixes');
for(const c of data.accepted)console.log(c.name,c.json_bytes,'JSON bytes;',c.wire_bytes,'binary bytes');

// Independent rational composition, direct clocks and exhaustive small solver.
// No production imports.
import assert from 'node:assert/strict';
const canon=x=>JSON.stringify(x,(_,v)=>v&&typeof v==='object'&&!Array.isArray(v)?Object.fromEntries(Object.keys(v).sort().map(k=>[k,v[k]])):v);
const mod=(a,n)=>(a%n+n)%n;
const gcd=(a,b)=>{a=a<0n?-a:a;while(b)[a,b]=[b,a%b];return a;};
const lcm=(a,b)=>a/gcd(a,b)*b;
const frac=(a,b=1n)=>{const d=gcd(a,b);return [a/d,b/d];};
const add=([a,b],[c,d])=>frac(a*d+c*b,b*d);
const mul=([a,b],[c,d])=>frac(a*c,b*d);
const floor=(a,b)=>a/b-(a<0n&&a%b!==0n?1n:0n);
const domain=(id,parent=null,rate=[1,1],offset=[0,1],depth=4,operator='37')=>({id,parent,rate,offset,traversal:{depth,origin:'0',operator}});
const specifications={
 family:[domain('root'),domain('child','root',[1,2],[-1,2],2,'73'),domain('sibling','root',[3,2],[1,3],4,'-37'),domain('grandchild','child',[2,3],[-1,3],1,'36')],
 conflict:[domain('root'),domain('alpha','root'),domain('beta','root',[1,1],[1,1])],
 synchronized:[domain('root'),domain('slow','root',[1,2]),domain('fast','root',[2,1])],
 static:[domain('root',null,[0,1],[3,2]),domain('child','root',[3,2],[-1,4])]
};
function compile(spec){
 const out={};
 function visit(d){
  if(out[d.id])return out[d.id];
  const parent=d.parent?visit(spec.find(x=>x.id===d.parent)):{a:[1n,1n],b:[0n,1n]};
  const r=d.rate.map(BigInt),a=mul(r,parent.a),b=add(mul(r,parent.b),d.offset.map(BigInt));
  return out[d.id]={spec:d,a,b};
 }
 for(const d of spec)visit(d);return out;
}
function local(d,t){const [a,b]=add(mul(d.a,[t,1n]),d.b);return floor(a,b);}
function sample(spec,tick){
 const model=compile(spec),t=BigInt(tick),domains=[];
 for(const id of Object.keys(model).sort()){
  const d=model[id],exact=add(mul(d.a,[t,1n]),d.b),time=floor(...exact),{depth,origin,operator}=d.spec.traversal;
  const n=12n**BigInt(depth),k=BigInt(operator),p=n/gcd(k,n),phase={denominator:110,
   structural:Number(mod(44n*time,110n)),displacement:Number(mod(37n*time,110n)),relative:Number(mod(7n*time,110n))};
  const position={schema:'xpo-028-position-v1',depth,cardinality:String(n),origin,operator,tick:String(time),
   address:String(mod(BigInt(origin)+k*time,n)),modular_displacement:String(mod(k*time,n)),period:String(p)};
  domains.push({id,parent:d.spec.parent,local_tick:String(time),exact_local:{numerator:String(exact[0]),denominator:String(exact[1])},
   clock:{schema:'xpo-029-coupled-v1',position,normalized_phase:phase,combined_period:String(lcm(p,110n))}});
 }
 return {schema:'xpo-032-nested-v1',global_tick:tick,domains};
}
const constraint=(domain,modulus,residue=0)=>({domain,modulus:String(modulus),residue:String(residue)});
const result=(period,residues,after)=>({schema:'xpo-032-alignment-v1',satisfiable:residues.length>0,period:String(period),residues:residues.map(String),at_or_after:String(after),
 first:residues.length?String(residues.map(a=>a-floor(a-after,period)*period).reduce((a,b)=>a<b?a:b)):null});
const chunks=[];let bytes=0;
for await(const chunk of process.stdin){bytes+=chunk.length;assert.ok(bytes<=2*1024*1024);chunks.push(chunk);}
const raw=Buffer.concat(chunks).toString('utf8'),data=JSON.parse(raw);
assert.equal(raw,canon(data)+'\n');
assert.deepEqual(data.specifications,specifications);
const huge=10n**200n+369n,states=[];
for(const [name,spec] of Object.entries(specifications))for(const tick of [-huge,-111n,-1n,0n,1n,110n,20736n,1140480n,huge])states.push({model:name,snapshot:sample(spec,String(tick))});
assert.deepEqual(data.states,states);
const small=[],model=compile(specifications.family);
for(let a=0;a<3;a++)for(let b=0;b<4;b++)for(let c=0;c<5;c++){
 const constraints=[constraint('root',3,a),constraint('child',4,b),constraint('grandchild',5,c)];
 let period=1n;
 for(const x of constraints){const d=model[x.domain],q=lcm(d.a[1],d.b[1]),aa=d.a[0]*(q/d.a[1]),m=q*BigInt(x.modulus);period=lcm(period,m/gcd(aa,m));}
 assert.ok(period<=4096n);const residues=[];
 for(let t=0n;t<period;t++)if(constraints.every(x=>mod(local(model[x.domain],t),BigInt(x.modulus))===BigInt(x.residue)))residues.push(t);
 small.push({constraints,result:result(period,residues,-369n),exhaustive_period:Number(period),exhaustive_residues:residues.map(String)});
}
assert.deepEqual(data.small_alignments,small);
const p=1140480n;
const canonical_alignments=[
 {model:'synchronized',constraints:['root','slow','fast'].map(x=>constraint(x,p)),result:result(2n*p,[0n],1n)},
 {model:'conflict',constraints:['alpha','beta'].map(x=>constraint(x,110)),result:result(110n,[],1n)},
 {model:'static',constraints:[constraint('root',2,1)],result:result(1n,[0n],1n)},
 {model:'static',constraints:[constraint('root',2,0)],result:result(1n,[],1n)}
];
assert.deepEqual(data,{schema:'xpo-032-e0',specifications,states,small_alignments:small,canonical_alignments});
console.log('independently verified 36 nested snapshots, 60 exhaustive small alignments and 4 canonical/static/refusal controls');

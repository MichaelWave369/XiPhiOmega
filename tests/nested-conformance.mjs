// XPO-012 E0: exact nested accounting, synthetic policy labels only.
function nested(){
 const N=27, total=2700, seeds=[369,636,963], policies=["closed","local","open"];
 const assert=(b,m)=>{if(!b)throw Error(m)};
 const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
 const sum=a=>a.reduce((s,v)=>s+v,0);
 const groups=[...Array.from({length:3},(_,i)=>({id:`D${i}`,lo:i*9,hi:i*9+9,level:1})),...Array.from({length:9},(_,i)=>({id:`P${i}`,lo:i*3,hi:i*3+3,level:2}))];
 const inside=(g,i)=>g.lo<=i&&i<g.hi;
 const aggregates=x=>groups.map(g=>sum(x.slice(g.lo,g.hi)));
 function step(x,e,policy){
  assert(policies.includes(policy)&&x.length===N&&x.every(v=>Number.isSafeInteger(v)&&v>=0)&&sum(x)===total,"invalid fixture");
  const {from,to,amount}=e;
  if(!Number.isInteger(from)||!Number.isInteger(to)||from<0||from>=N||to<0||to>=N||from===to||!Number.isSafeInteger(amount)||amount<=0||amount>x[from])return {accepted:false,reason:"invalid",state:x.slice(),flux:groups.map(()=>0)};
  const crossed=groups.filter(g=>inside(g,from)!==inside(g,to));
  const blocked=crossed.some(g=>policy==="closed"||(policy==="local"&&g.level===1));
  if(blocked)return {accepted:false,reason:"boundary",state:x.slice(),flux:groups.map(()=>0)};
  const y=x.slice();y[from]-=amount;y[to]+=amount;
  const flux=groups.map(g=>amount*(Number(inside(g,to))-Number(inside(g,from))));
  const before=aggregates(x),after=aggregates(y);
  assert(sum(y)===total&&y.every(v=>v>=0)&&after.every((v,i)=>v-before[i]===flux[i]),"boundary accounting");
  return {accepted:true,reason:"ok",state:y,flux};
 }
 const rows=[];
 for(const seed of seeds){
  let s=seed>>>0;const draw=k=>{s=(Math.imul(1664525,s)+1013904223)>>>0;return s%k};
  const initial=Array(N).fill(100);const events=[{from:0,to:1,amount:9},{from:0,to:3,amount:9},{from:0,to:9,amount:9},{from:0,to:27,amount:1},{from:0,to:1,amount:2701},{from:1,to:1,amount:1}];
  for(let i=0;i<369;i++)events.push({from:draw(N),to:draw(N),amount:1+draw(18)});
  for(const policy of policies){
   let x=initial.slice(),flux=groups.map(()=>0);const receipts=[];
   for(const e of events){const old=x.slice(),r=step(x,e,policy);assert(eq(x,old),"input mutation");if(!r.accepted)assert(eq(r.state,old)&&r.flux.every(v=>v===0),"non-atomic refusal");x=r.state;flux=flux.map((v,i)=>v+r.flux[i]);receipts.push({accepted:r.accepted,reason:r.reason,flux:r.flux});}
   assert(aggregates(x).every((v,i)=>v-aggregates(initial)[i]===flux[i]),"cumulative flux");
   const expected=policy==="closed"?[true,false,false]:policy==="local"?[true,true,false]:[true,true,true];
   assert(eq(receipts.slice(0,3).map(r=>r.accepted),expected)&&receipts.slice(3,6).every(r=>!r.accepted&&r.reason==="invalid"),"policy fixtures");
   if(policy!=="open")assert(aggregates(x).slice(0,3).every(v=>v===900),"domain isolation");
   if(policy==="closed")assert(aggregates(x).every((v,i)=>v===aggregates(initial)[i]),"pocket isolation");
   rows.push({seed,policy,initial,events,receipts,final:x,aggregates:aggregates(x),netFlux:flux});
  }
 }
 const a=Array(N).fill(100),b=a.slice();b[0]-=9;b[1]+=9;
 assert(eq(aggregates(a),aggregates(b))&&!eq(a,b),"keyhole collision");
 const probe={from:0,to:1,amount:95},ra=step(a,probe,"open"),rb=step(b,probe,"open");
 assert(ra.accepted&&!rb.accepted,"causal distinguishability");
 return {schema:"xpo.012.nested.e0",synthetic:true,authority:"NONE",groups,rows,collision:{a,b,aggregates:aggregates(a),probe,accepted:[ra.accepted,rb.accepted]}};
}
console.log(JSON.stringify(nested(),null,2));

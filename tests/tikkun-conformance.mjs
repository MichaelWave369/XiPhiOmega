// XPO-015 E0: synthetic reconciliation of disjoint-domain journals.
// Trusted complete inputs assumed; no authenticated provenance or live distributed commit.
function tikkun(){
 const assert=(b,m)=>{if(!b)throw Error(m)};
 const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b),sum=a=>a.reduce((x,y)=>x+y,0);
 const origin=[100,100,100,100,100,100,100,100,100],seeds=[369,636,963],domains=[0,1,2];
 const keys=["amount","domain","from","id","seq","to"];
 function reconcile(base,journals){
  const reject=reason=>({accepted:false,reason,state:null,receipts:[]});
  if(!Array.isArray(base)||base.length!==9||!base.every(v=>Number.isSafeInteger(v)&&v>=0)||sum(base)!==900)return reject("base");
  if(!Array.isArray(journals)||journals.length>12)return reject("envelope");
  const byDomain=domains.map(()=>new Map());
  for(const journal of journals){
   if(!Array.isArray(journal)||journal.length>128)return reject("envelope");
   for(const e of journal){
    if(!e||typeof e!=="object"||!eq(Object.keys(e).sort(),keys)||!domains.includes(e.domain)||!Number.isInteger(e.seq)||e.seq<0||e.seq>=128||e.id!==`${e.domain}:${e.seq}`||!Number.isInteger(e.from)||!Number.isInteger(e.to)||Math.floor(e.from/3)!==e.domain||Math.floor(e.to/3)!==e.domain||e.from===e.to||!Number.isSafeInteger(e.amount)||e.amount<1||e.amount>900)return reject("event");
    const m=byDomain[e.domain],normalized=Object.fromEntries(keys.map(k=>[k,e[k]]));
    if(m.has(e.seq)&&!eq(m.get(e.seq),normalized))return reject("conflict");
    m.set(e.seq,normalized);
   }
  }
  const x=base.slice(),receipts=[];
  for(const d of domains){
   const events=[...byDomain[d].values()].sort((a,b)=>a.seq-b.seq);
   for(let i=0;i<events.length;i++){
    const e=events[i];if(e.seq!==i)return reject("gap");
    if(x[e.from]<e.amount)return reject("balance");
    x[e.from]-=e.amount;x[e.to]+=e.amount;receipts.push(e);
   }
  }
  assert(sum(x)===900&&domains.every(d=>sum(x.slice(d*3,d*3+3))===sum(base.slice(d*3,d*3+3))),"conservation");
  return {accepted:true,reason:"ok",state:x,receipts};
 }
 const rows=[];
 for(const seed of seeds){
  let s=seed>>>0;const draw=k=>{s=(Math.imul(s,1664525)+1013904223)>>>0;return (s>>>16)%k};
  const journals=domains.map(domain=>Array.from({length:36},(_,seq)=>{const a=draw(3),b=(a+1+draw(2))%3;return {domain,seq,id:`${domain}:${seq}`,from:domain*3+a,to:domain*3+b,amount:1+draw(3)}}));
  const canonical=reconcile(origin,journals);
  assert(canonical.accepted&&canonical.receipts.length===108,"canonical");
  const damaged=canonical.state.slice();damaged[0]--;damaged[1]++;
  assert(sum(damaged)===900&&!eq(damaged,canonical.state),"damage");
  const variants=[
   ["ordered",journals,"ok"],
   ["reordered",[...journals].reverse().map(j=>[...j].reverse()),"ok"],
   ["duplicate-delivery",[...journals,journals[0]],"ok"],
   ["split-delivery",[...journals.flatMap(j=>[j.slice(0,18),j.slice(18)])].reverse(),"ok"],
   ["fork",[...journals,[{...journals[0][4],amount:journals[0][4].amount+1}]],"conflict"],
   ["gap",[journals[0].filter(e=>e.seq!==4),journals[1],journals[2]],"gap"],
   ["boundary",[journals[0].map((e,i)=>i===0?{...e,to:3}:e),journals[1],journals[2]],"event"],
   ["overspend",[journals[0].map((e,i)=>i===0?{...e,amount:901-1}:e),journals[1],journals[2]],"balance"],
   ["wrong-id",[journals[0].map((e,i)=>i===0?{...e,id:"wrong"}:e),journals[1],journals[2]],"event"]
  ];
  for(const [name,delivery,expected] of variants){
   const before=JSON.stringify([origin,delivery]),out=reconcile(origin,delivery);
   assert(out.reason===expected&&out.accepted===(expected==="ok"),name);
   assert(before===JSON.stringify([origin,delivery]),"input mutation");
   if(out.accepted)assert(eq(out,canonical),"canonical convergence");else assert(out.state===null&&out.receipts.length===0,"atomic refusal");
   rows.push({seed,name,delivery,out});
  }
  rows.push({seed,name:"recovery",damaged,out:canonical,reset:origin.slice(),restored:canonical.state.slice()});
 }
 return {schema:"xpo.015.tikkun.e0",synthetic:true,authority:"NONE",origin,rows};
}
console.log(JSON.stringify(tikkun(),null,2));

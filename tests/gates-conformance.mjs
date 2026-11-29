// XPO-011: exact integer gossip, matched attempted edge updates, no physical claim.
function gates(){
 const n=22, budget=693, seeds=[369,636,963], kinds=["impulse","block","binary"], graphs={ring:[1],local4:[1,2],stride4:[1,5],complete:Array.from({length:11},(_,i)=>i+1)};
 const assert=(b,m)=>{if(!b)throw Error(m)};
 function rng(seed){let s=seed>>>0;return k=>{s=(Math.imul(1664525,s)+1013904223)>>>0;return s%k}}
 function shuffle(a,next){const b=a.slice();for(let i=b.length-1;i>0;i--){const j=next(i+1);[b[i],b[j]]=[b[j],b[i]]}return b}
 function edges(strides){const e=[];for(let a=0;a<n;a++)for(let b=a+1;b<n;b++)if(strides.includes(Math.min(b-a,n-(b-a))))e.push([a,b]);return e}
 function initial(kind,seed){const x=Array(n).fill(0);if(kind==="impulse")x[seed%n]=22000;else if(kind==="block"){for(let i=0;i<11;i++)x[(seed+i)%n]=2000}else for(const i of shuffle(Array.from({length:n},(_,i)=>i),rng(seed)).slice(0,11))x[i]=2000;return x}
 const sum=x=>x.reduce((a,b)=>a+b,0), score=x=>x.reduce((s,v)=>s+(v-1000)**2,0);
 const rows=[];
 for(const [graph,strides] of Object.entries(graphs)){
  const es=edges(strides);assert(es.length===({ring:22,local4:44,stride4:44,complete:231})[graph],"edge count");
  for(const kind of kinds)for(const seed of seeds){
   const x=initial(kind,seed), start=x.slice(), next=rng(seed+10000), checkpoints=[score(x)];let order=[], pos=0, changed=0, prev=score(x);
   for(let t=1;t<=budget;t++){
    if(pos===order.length){order=shuffle(es,next);pos=0}
    const [a,b]=order[pos++],d=Math.trunc((x[a]-x[b])/2); x[a]-=d;x[b]+=d;if(d!==0)changed++;
    const q=score(x);assert(sum(x)===22000&&x.every(v=>Number.isSafeInteger(v)&&v>=0)&&q<=prev,"conservation or monotonicity");prev=q;if(t%231===0)checkpoints.push(q);
   }
   rows.push({graph,kind,seed,edges:es.length,budget,changed,initial:start,final:x,checkpoints});
  }
 }
 return {schema:"xpo.011.gates.e0",synthetic:true,authority:"NONE",rows};
}
console.log(JSON.stringify(gates(),null,2));

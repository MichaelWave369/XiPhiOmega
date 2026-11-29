// XPO-014 E0: simulated graph cuts and reconnection; synthetic, authority NONE.
function shevirah(){
 const assert=(b,m)=>{if(!b)throw Error(m)};
 const N=9, initial=Array(N).fill(100), seeds=[369,636,963], policies=["intact","partition","reconnect"];
 const local=[];for(let g=0;g<3;g++)for(let a=3*g;a<3*g+3;a++)for(let b=a+1;b<3*g+3;b++)local.push([a,b]);
 const bridges=[[0,8],[2,3],[5,6]], full=[...local,...bridges];
 const sum=a=>a.reduce((x,y)=>x+y,0), eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
 const domainTotals=x=>[0,1,2].map(g=>sum(x.slice(g*3,g*3+3)));
 function components(edges){const seen=new Set(),out=[];for(let i=0;i<N;i++){if(seen.has(i))continue;const q=[i];seen.add(i);for(let k=0;k<q.length;k++)for(const [a,b] of edges){const j=a===q[k]?b:b===q[k]?a:-1;if(j>=0&&!seen.has(j)){seen.add(j);q.push(j)}}out.push(q.sort((a,b)=>a-b))}return out}
 assert(eq(components(full),[[0,1,2,3,4,5,6,7,8]])&&eq(components(local),[[0,1,2],[3,4,5],[6,7,8]]),"topology");
 const rows=[];
 for(const seed of seeds){
  let s=seed>>>0;const draw=k=>{s=(Math.imul(s,1664525)+1013904223)>>>0;return (s>>>16)%k};
  const epochs=Array.from({length:3},()=>[{from:2,to:3,amount:3},{from:0,to:1,amount:6},{from:5,to:6,amount:3},{from:8,to:0,amount:3},{from:0,to:9,amount:1},{from:1,to:1,amount:1},{from:0,to:1,amount:901},...Array.from({length:123},()=>{const [a,b]=full[draw(full.length)];const flip=draw(2);return {from:flip?b:a,to:flip?a:b,amount:1+draw(3)}})]);
  for(const policy of policies){
   let x=initial.slice();const history=[],checkpoints=[];
   for(let epoch=0;epoch<3;epoch++){
    const cut=epoch===1&&policy!=="intact"||epoch===2&&policy==="partition",edges=cut?local:full, before=domainTotals(x);
    for(let i=0;i<epochs[epoch].length;i++){
     const e=epochs[epoch][i],{from,to,amount}=e,old=x.slice();
     const valid=Number.isInteger(from)&&Number.isInteger(to)&&from>=0&&from<N&&to>=0&&to<N&&from!==to&&Number.isSafeInteger(amount)&&amount>0&&amount<=x[from];
     const available=valid&&edges.some(([a,b])=>(a===from&&b===to)||(a===to&&b===from));
     const reason=!valid?"invalid":!available?"link-down":"ok";
     if(reason==="ok"){x[from]-=amount;x[to]+=amount}
     else assert(eq(x,old),"refusal mutation");
     assert(sum(x)===900&&x.every(v=>Number.isSafeInteger(v)&&v>=0),"invariant");
     if(cut)assert(eq(domainTotals(x),before),"partition isolation");
     history.push({seq:history.length,epoch,index:i,...e,reason});
    }
    checkpoints.push({epoch,components:components(edges),state:x.slice(),domains:domainTotals(x),historyLength:history.length});
    const fixed=history.slice(epoch*130,epoch*130+7);assert(fixed[0].reason===(cut?"link-down":"ok")&&fixed[1].reason==="ok"&&fixed[2].reason===(cut?"link-down":"ok")&&fixed[3].reason===(cut?"link-down":"ok")&&fixed.slice(4).every(e=>e.reason==="invalid"),"fixed probes");
   }
   rows.push({seed,policy,history,checkpoints});
  }
  const [a,b,c]=rows.slice(-3);assert(eq(a.checkpoints[0],b.checkpoints[0])&&eq(b.checkpoints[0],c.checkpoints[0]),"common baseline");assert(eq(b.history.slice(0,260),c.history.slice(0,260))&&eq(b.checkpoints[1],c.checkpoints[1]),"partition prefix");assert(c.checkpoints[2].components.length===1&&b.checkpoints[2].components.length===3,"rejoin");
 }
 const reference=rows.find(r=>r.policy==="reconnect"),expected=reference.checkpoints[2].state.slice(),damaged=expected.slice();const donor=damaged.findIndex(v=>v>0),receiver=(donor+1)%N;damaged[donor]--;damaged[receiver]++;
 assert(sum(damaged)===sum(expected)&&!eq(damaged,expected),"silent corruption fixture");
 return {schema:"xpo.014.shevirah.e0",synthetic:true,authority:"NONE",initial,local,bridges,rows,corruption:{seed:reference.seed,expected,damaged,detectedByEndpointComparison:true}};
}
console.log(JSON.stringify(shevirah(),null,2));

// XPO-013 E0: analytic normal-mode solution of two unit masses with springs.
// Synthetic reference only; no physical measurement or runtime authority.
function resonance(){
 const assert=(b,m)=>{if(!b)throw Error(m)};
 const scenarios=[{id:"uncoupled",k1:1,k2:1,c:0},{id:"matched",k1:1,k2:1,c:.15},{id:"detuned",k1:1,k2:2.25,c:.15}];
 const fixtures=[{id:"localized",q:[1,0],v:[0,0]},{id:"in-phase",q:[1,1],v:[0,0]},{id:"anti-phase",q:[1,-1],v:[0,0]}];
 function evaluate(s,f,t){
  const a=s.k1+s.c,d=s.k2+s.c,b=-s.c,m=(a+d)/2,h=Math.hypot((a-d)/2,b);
  const modes=h===0?[{lambda:m,P:[[1,0],[0,1]]}]:[-1,1].map(sign=>({lambda:m+sign*h,P:[[.5*(1+sign*(a-d)/(2*h)),sign*b/(2*h)],[sign*b/(2*h),.5*(1-sign*(a-d)/(2*h))]]}));
  const q=[0,0],v=[0,0];
  for(const {lambda,P} of modes){const w=Math.sqrt(lambda),ct=Math.cos(w*t),st=Math.sin(w*t);
    for(let i=0;i<2;i++)for(let j=0;j<2;j++){q[i]+=P[i][j]*(f.q[j]*ct+f.v[j]*st/w);v[i]+=P[i][j]*(-f.q[j]*w*st+f.v[j]*ct);}
  }
  const e1=(v[0]**2+s.k1*q[0]**2)/2,e2=(v[1]**2+s.k2*q[1]**2)/2,link=s.c*(q[0]-q[1])**2/2;
  return {t,q,v,energy:[e1,e2,link],total:e1+e2+link};
 }
 const rows=[];
 for(const s of scenarios)for(const f of fixtures){
  const samples=Array.from({length:289},(_,i)=>evaluate(s,f,i/8));
  const initial=samples[0].total,maxDrift=Math.max(...samples.map(x=>Math.abs(x.total-initial)));
  assert(initial>0&&maxDrift<1e-10&&samples.every(x=>x.energy.every(e=>Number.isFinite(e)&&e>=0)),"energy invariant");
  const maxShare=Math.max(...samples.map(x=>(x.energy[1]+x.energy[2]/2)/initial));
  if(s.id==="uncoupled"&&f.id==="localized")assert(maxShare===0,"isolation control");
  if(s.id==="matched"&&f.id!=="localized")assert(samples.every(x=>Math.abs(x.q[0]-(f.id==="in-phase"?1:-1)*x.q[1])<1e-10),"normal mode relation");
  rows.push({scenario:s,fixture:f,maxDrift,maxShare,samples});
 }
 const matched=rows.find(r=>r.scenario.id==="matched"&&r.fixture.id==="localized"),detuned=rows.find(r=>r.scenario.id==="detuned"&&r.fixture.id==="localized");
 assert(matched.maxShare>.95&&detuned.maxShare<.2,"localized exchange control");
 return {schema:"xpo.013.resonance.e0",synthetic:true,authority:"NONE",rows};
}
console.log(JSON.stringify(resonance(),null,2));

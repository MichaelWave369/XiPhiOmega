// XPO-010 E0 — EMET / Alpha–Omega
// Synthetic, exact integer model; no runtime authority, signatures, or physics claim.
// Run: node tests/emet-conformance.mjs
// The two three-node domains share a conserved total of 63 units.
// Recovery assumes an intact trusted initial state and event sequence.
// The deliberately reversible swap is a discrete control, not a physical oscillator.
// Endpoint equality does not prove historical equality; replay is not authentication.
function experiment() {
  "use strict";
  const initial=[18,12,6,3,9,15], sum=a=>a.reduce((s,v)=>s+v,0);
  const equal=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
  const assert=(b,m)=>{if(!b)throw Error(m)};
  const check=s=>Array.isArray(s)&&s.length===6&&s.every(v=>Number.isSafeInteger(v)&&v>=0&&v<=63)&&sum(s)===63;
  const step=(s,e)=>{
    if(!check(s)||!e||!["transfer","swap","idle"].includes(e.kind))throw Error("invalid state or event");
    const t=s.slice();
    if(e.kind==="idle")return t;
    const {from,to}=e;
    if(!Number.isInteger(from)||!Number.isInteger(to)||from<0||from>=6||to<0||to>=6||from===to)throw Error("invalid endpoints");
    if(e.kind==="swap"){[t[from],t[to]]=[t[to],t[from]]}
    else {if(!Number.isSafeInteger(e.amount)||e.amount<0||e.amount>t[from])throw Error("invalid transfer");t[from]-=e.amount;t[to]+=e.amount}
    assert(check(t),"invariant");return t;
  };
  const replay=(s,events)=>events.reduce(step,s.slice());
  const swap=(from,to)=>({kind:"swap",from,to});
  const transfer=(from,to,amount)=>({kind:"transfer",from,to,amount});
  const cycle=[swap(0,3),swap(1,4),swap(2,5)];
  const cases=[];
  const record=(name,fn)=>{const evidence=fn();cases.push({name,passed:true,evidence})};
  record("equilibrium",()=>{const s=[10,10,10,11,11,11];const t=replay(s,[swap(0,1),swap(3,4),{kind:"idle"}]);assert(equal(s,t),"stationary control");return {state:t}});
  record("oscillation",()=>{const half=replay(initial,cycle), full=replay(half,cycle);assert(equal(full,initial)&&!equal(half,initial),"period two");return {initial,half,full}});
  record("asymmetry",()=>{const t=step(initial,transfer(0,4,7));assert(t[0]===11&&t[4]===16&&sum(t)===63,"directed exchange");return {state:t}});
  record("coupling",()=>{const t=replay(initial,cycle);assert(sum(t.slice(0,3))===sum(initial.slice(3))&&sum(t.slice(3))===sum(initial.slice(0,3)),"domain exchange");return {before:[36,27],after:[sum(t.slice(0,3)),sum(t.slice(3))]}});
  record("nesting",()=>{const t=step(initial,transfer(0,1,4));assert(sum(t.slice(0,3))===36&&sum(t.slice(3))===27,"internal exchange");return {domainTotals:[36,27],state:t}});
  record("perturbation",()=>{let s=initial.slice();for(let i=0;i<369;i++){let from=i%6,to=(i+1)%6;s=step(s,transfer(from,to,Math.min(s[from],1+(i%3))));}assert(check(s),"bounded long-run conservation");return {steps:369,state:s}});
  record("fragmentation",()=>{const s=initial.slice();let refused=0;for(const e of [transfer(0,6,1),transfer(0,3,19),transfer(0,3,-1)]){try{step(s,e)}catch{refused++}}assert(refused===3&&equal(s,initial),"invalid operations must not mutate input");return {refused}});
  record("recovery",()=>{const journal=[...cycle,transfer(3,0,2)], expected=replay(initial,journal);const damaged=expected.slice();damaged[0]-=1;assert(!check(damaged),"detect scalar loss");const silent=expected.slice();silent[0]-=1;silent[1]+=1;assert(check(silent)&&!equal(silent,expected),"conserved corruption");const recovered=replay(initial,journal);assert(equal(recovered,expected)&&!equal(recovered,silent),"trusted replay");return {expected,damaged,silent,recovered}});
  record("continuity",()=>{const journal=[transfer(0,1,1),transfer(1,0,1)], a=replay(initial,journal),b=replay(initial,[{kind:"idle"},{kind:"idle"}]);assert(equal(a,b)&&equal(a,initial),"endpoint collision");assert(!equal(journal,[{kind:"idle"},{kind:"idle"}]),"distinct histories");return {endpoint:a,distinctHistories:true}});
  return {schema:"xpo.010.emet.e0",authority:"NONE",synthetic:true,passed:cases.length,cases};
}
console.log(JSON.stringify(experiment(),null,2));

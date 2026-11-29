// XPO-016 E0: synthetic Ed25519 checkpoint authentication and complete replay.
import {createHash,createPrivateKey,createPublicKey,sign,verify} from "node:crypto";
const schema="xpo.016.emet.e0",tag="xpo.016.commit.v1",epoch=7,count=36;
const origin=Array(9).fill(100),seeds=[369,636,963],domains=[0,1,2];
const bytes=x=>Buffer.from(JSON.stringify(x),"utf8");
const digest=x=>createHash("sha256").update(bytes(x)).digest("hex");
const originHash=digest(origin);
const privateKey=d=>createPrivateKey({key:Buffer.concat([Buffer.from("302e020100300506032b657004220420","hex"),Buffer.alloc(32,d+1)]),format:"der",type:"pkcs8"});
// Public fixture keys are separately configured, not accepted from the evidence.
const trust=domains.map(d=>createPublicKey(privateKey(d)));
const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
const assert=(b,m)=>{if(!b)throw Error(m)};
function journals(seed){
 let s=seed>>>0;const draw=k=>{s=(Math.imul(s,1664525)+1013904223)>>>0;return (s>>>16)%k};
 return domains.map(d=>Array.from({length:count},(_,i)=>{const a=draw(3),b=(a+1+draw(2))%3;return [d,i,d*3+a,d*3+b,1+draw(3)]}));
}
function packet(seed,d,events,{run=seed,revision=epoch,base=originHash,key=d}={}){
 const manifest=[tag,run,revision,d,base,events.length,digest(events)];
 return {manifest,signature:sign(null,bytes(manifest),privateKey(key)).toString("hex"),events};
}
function validate(seed,packets){
 const reject=reason=>({accepted:false,reason,state:null,events:0});
 if(!Array.isArray(packets)||packets.length!==3)return reject("domains");
 const seen=new Set(),ordered=[];
 for(const p of packets){
  if(!p||!eq(Object.keys(p).sort(),["events","manifest","signature"])||!Array.isArray(p.manifest)||p.manifest.length!==7||typeof p.signature!=="string"||!/^[a-f0-9]{128}$/.test(p.signature)||!Array.isArray(p.events)||p.events.length>128)return reject("shape");
  const [t,run,revision,d,base,n,hash]=p.manifest;
  if(t!==tag||!domains.includes(d)||!Number.isSafeInteger(run)||!Number.isSafeInteger(revision)||typeof base!=="string"||!/^[a-f0-9]{64}$/.test(base)||!Number.isSafeInteger(n)||typeof hash!=="string"||!/^[a-f0-9]{64}$/.test(hash))return reject("shape");
  if(seen.has(d))return reject("domains");seen.add(d);
  if(!verify(null,bytes(p.manifest),trust[d],Buffer.from(p.signature,"hex")))return reject("signature");
  if(run!==seed||revision!==epoch||base!==originHash)return reject("context");
  if(n!==count||p.events.length!==n)return reject("completeness");
  if(digest(p.events)!==hash)return reject("digest");
  ordered[d]=p.events;
 }
 const x=origin.slice();
 for(const d of domains)for(let i=0;i<count;i++){
  const e=ordered[d][i];
  if(!Array.isArray(e)||e.length!==5||!e.every(Number.isSafeInteger))return reject("event");
  const [domain,seq,a,b,k]=e;
  if(domain!==d||seq!==i||Math.floor(a/3)!==d||Math.floor(b/3)!==d||a===b||k<1||k>900)return reject("event");
  if(x[a]<k)return reject("balance");
  x[a]-=k;x[b]+=k;
 }
 assert(x.reduce((a,b)=>a+b,0)===900,"conservation");
 return {accepted:true,reason:"ok",state:x,events:108};
}
const rows=[];
for(const seed of seeds){
 const j=journals(seed),p=j.map((e,d)=>packet(seed,d,e));
 const edit=(i,k,v)=>j[0].map((e,n)=>n===i?e.map((x,m)=>m===k?v:x):e);
 const replace=q=>[q,p[1],p[2]];
 const badsig=p[0].signature.replace(/^./,c=>c==="0"?"1":"0");
 const fixtures=[
 ["ordered",p,"ok"],["reordered-domains",[p[2],p[0],p[1]],"ok"],
 ["missing-domain",p.slice(0,2),"domains"],["duplicate-domain",[p[0],p[0],p[2]],"domains"],
 ["missing-suffix",replace({...p[0],events:j[0].slice(0,-1)}),"completeness"],
 ["signed-short",replace(packet(seed,0,j[0].slice(0,-1))),"completeness"],
 ["tamper",replace({...p[0],events:edit(0,4,j[0][0][4]+1)}),"digest"],
 ["reordered-events",replace({...p[0],events:[...j[0]].reverse()}),"digest"],
 ["wrong-signature",replace({...p[0],signature:badsig}),"signature"],
 ["wrong-key",replace(packet(seed,0,j[0],{key:1})),"signature"],
 ["wrong-origin",replace(packet(seed,0,j[0],{base:"0".repeat(64)})),"context"],
 ["stale-epoch",replace(packet(seed,0,j[0],{revision:6})),"context"],
 ["wrong-run",replace(packet(seed,0,j[0],{run:seed+1})),"context"],
 ["signed-boundary",replace(packet(seed,0,edit(0,3,3))),"event"],
 ["signed-gap",replace(packet(seed,0,edit(4,1,5))),"event"],
 ["signed-overspend",replace(packet(seed,0,edit(0,4,900))),"balance"],
 ["malformed",replace({...p[0],signature:"bad"}),"shape"]
 ];
 const expected=validate(seed,p);
 assert(expected.accepted,"baseline");
 for(const [name,delivery,reason] of fixtures){
  const before=JSON.stringify(delivery),out=validate(seed,delivery);
  assert(out.reason===reason&&out.accepted===(reason==="ok"),name+":"+out.reason);
  assert(before===JSON.stringify(delivery),"mutation");
  if(out.accepted)assert(eq(out,expected),"convergence");else assert(out.state===null&&out.events===0,"atomic refusal");
  rows.push({seed,name,delivery,out});
 }
}
console.log(JSON.stringify({schema,synthetic:true,authority:"NONE",origin,epoch,count,rows},null,2));

// XPO-017 E0: reference Node receiver, no operational authority.
import {createHash,createPrivateKey,createPublicKey,sign,verify} from "node:crypto";
import {readFileSync} from "node:fs";
const pubhex=["8a88e3dd7409f195fd52db2d3cba5d72ca6709bf1d94121bf3748801b40f6f5c","8139770ea87d175f56a35466c34c7ecccb8d8a91b4ee37a25df60f5b8fc9b394","ed4928c628d1c2c6eae90338905995612959273a5c63f93636c14614ac8737d1"];
const pub=d=>createPublicKey({key:Buffer.from("302a300506032b6570032100"+pubhex[d],"hex"),format:"der",type:"spki"});
const returnKey=createPrivateKey({key:Buffer.concat([Buffer.from("302e020100300506032b657004220420","hex"),Buffer.alloc(32,4)]),format:"der",type:"pkcs8"});
const enc=x=>Buffer.from(JSON.stringify(x),"utf8"),hash=b=>createHash("sha256").update(b).digest("hex");
const origin=Array(9).fill(100),base=hash(enc(origin));
const exact=(x,n)=>Array.isArray(x)&&x.length===n;
const hex=(x,n)=>typeof x==="string"&&x.length===n&&/^[0-9a-f]+$/.test(x);
function receive(raw,run){
 const reject=reason=>["refused",reason];
 if(![369,636,963].includes(run))return reject("context");
 if(raw.length>65536)return reject("size");
 let req;try{req=JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(raw))}catch{return reject("wire")}
 if(!enc(req).equals(raw))return reject("wire");
 if(!exact(req,3)||req[0]!=="xpo.017.request.v1"||req[1]!==run)return reject("context");
 if(!exact(req[2],3))return reject("domains");
 const byDomain=new Map();
 for(const p of req[2]){
  if(!exact(p,3)||!exact(p[0],7)||!hex(p[1],128)||!Array.isArray(p[2])||p[2].length>128)return reject("shape");
  const [m,sig,events]=p,[tag,id,epoch,d,originDigest,count,digest]=m;
  if(![0,1,2].includes(d)||!hex(digest,64))return reject("shape");
  if(byDomain.has(d))return reject("domains");
  if(!verify(null,enc(m),pub(d),Buffer.from(sig,"hex")))return reject("signature");
  if(tag!=="xpo.016.commit.v1"||id!==run||epoch!==7||originDigest!==base)return reject("context");
  if(count!==36||events.length!==36)return reject("completeness");
  if(hash(enc(events))!==digest)return reject("digest");
  byDomain.set(d,events);
 }
 const x=origin.slice();
 for(let d=0;d<3;d++)for(let i=0;i<36;i++){
  const e=byDomain.get(d)[i];
  if(!exact(e,5)||!e.every(Number.isSafeInteger))return reject("event");
  const [domain,seq,a,b,k]=e;
  if(domain!==d||seq!==i||Math.floor(a/3)!==d||Math.floor(b/3)!==d||a===b||k<1||k>900)return reject("event");
  if(x[a]<k)return reject("balance");
  x[a]-=k;x[b]+=k;
 }
 const receipt=["xpo.017.return.v1",run,hash(raw),x,108];
 return ["accepted",receipt,sign(null,enc(receipt),returnKey).toString("hex")];
}
const raw=readFileSync(0);
process.stdout.write(JSON.stringify(receive(raw,Number(process.argv[2]))));

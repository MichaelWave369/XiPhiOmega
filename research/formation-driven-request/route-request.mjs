// New Formation-driven handoff. No network, capability grants, or remote dispatch.
import { createHash } from 'node:crypto';
import { readFileSync, statSync } from 'node:fs';
import { runABL, verifyABLReceipts } from './abl-belt.mjs';
import { route, verifyReceipt } from './router.mjs';
const stable=x=>JSON.stringify(x,(_,v)=>v&&typeof v==='object'&&!Array.isArray(v)
 ? Object.fromEntries(Object.keys(v).sort().map(k=>[k,v[k]])):v);
const sha=b=>createHash('sha256').update(b).digest('hex');
const hash=x=>sha(stable(x));
function need(ok,reason){if(!ok)throw Error(reason);}
function main(){
 const [,,file,revision,expected,mode]=process.argv;
 need(mode==='normal'||mode==='revoked','fixture mode');
 need(statSync(file).size<=4096,'request budget');
 const raw=readFileSync(file);
 const env=JSON.parse(raw);
 need(stable(env)===raw.toString('ascii'),'noncanonical request');
 const p=env.request;
 need(p?.schema==='xpo.formation-request.v1'&&p.authority==='none','schema or authority');
 need(Number.isSafeInteger(p.revision)&&p.revision===Number(revision),'stale revision');
 need(env.sha256===hash(p)&&env.sha256===expected,'request custody mismatch');
 need(typeof p.bits==='string'&&p.bits.length===6&&/^[01]+$/.test(p.bits),'witness format');
 need(/^[0-8]{3}$/.test(p.pocket9)&&/^[a-f0-9]{64}$/.test(p.snapshot_sha256),'unbound derivation');
 const taskID='formation-'+p.revision+'-'+expected.slice(0,12);
 const program='DESCEND 3\nOBSERVE bits\nGEAR count-ones\nEXECUTE\nASCEND\nRETURN';
 const pockets={root:{fields:{},links:[]},'root/3':{fields:{bits:p.bits},links:[]}};
 const grants={root:{descend:['3']},'root/3':{observe:['bits'],gear:['count-ones'],execute:['count-ones'],ascend:['..']}};
 const abl=runABL({program,pockets,grants,maxSteps:6,maxDepth:1});
 need(abl.steps===6&&abl.resultType==='number'&&Number.isSafeInteger(abl.result)&&
      abl.authority==='SIMULATED_LOCAL / NONE'&&verifyABLReceipts(abl.receipts),'invalid ABL receipt');
 const task={id:taskID,capability:'parity-'+(abl.result%2?'odd':'even'),input:'text',output:'text',
  privacy:'private',remoteConsent:false,requiredLineages:1,latencyBudgetMs:10,memoryBudgetMiB:2};
 const node=(id,kind,changes={})=>({id,revision:'r1',capabilities:['parity-'+kind],inputs:['text'],outputs:['text'],
 transport:'local',status:mode==='revoked'?'revoked':'admitted',validThroughEpoch:1,
 estimatedLatencyMs:2,workingSetMiB:1,lineage:'synthetic-matrix-fixture',resident:false,...changes});
 const manifests=[node('matrix-even','even'),node('matrix-odd','odd'),
 node('remote-temptation',abl.result%2?'odd':'even',{transport:'remote',status:'admitted',estimatedLatencyMs:1})];
 const r=route(task,manifests);
 need(verifyReceipt(r,task,manifests)&&r.origin==='SIMULATED'&&r.authority==='NONE','invalid Mesh receipt');
 need(r.excluded.some(e=>e.id==='remote-temptation'&&e.reason==='REMOTE_NOT_AUTHORIZED'),'remote exclusion missing');
 console.log(stable({schema:'xpo.formation-route-evidence.v1',authority:'none',request_sha256:expected,
   ones:abl.result,abl_head:abl.receiptHead,route:r,selected:r.selected?.nodes[0]??null}));
}
try{main();}catch(e){console.error(e.message);process.exitCode=1;}

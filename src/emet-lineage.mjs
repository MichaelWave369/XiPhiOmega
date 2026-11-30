// EMET E4: bounded declared ancestry, not proof of independent observation.
import {createHash} from 'node:crypto';
const canonical=x=>JSON.stringify(x,(_,v)=>v&&typeof v==='object'&&!Array.isArray(v)?Object.fromEntries(Object.keys(v).sort().map(k=>[k,v[k]])):v);
export const digest=x=>createHash('sha256').update(canonical(x)).digest('hex');
const must=(ok,m)=>{if(!ok)throw Error(m)};
const token=x=>typeof x==='string'&&/^[a-zA-Z0-9][a-zA-Z0-9_.:-]{0,95}$/.test(x);
const exact=(o,ks)=>o&&Object.getPrototypeOf(o)===Object.prototype&&Object.keys(o).length===ks.length&&ks.every(k=>Object.hasOwn(o,k));
const ids=x=>Array.isArray(x)&&x.length<=9&&x.every(token)&&new Set(x).size===x.length;
export function reviewLineage(graph,reports,{claim,expectedDigest}){
  must(token(claim)&&typeof expectedDigest==='string'&&/^[a-f0-9]{64}$/.test(expectedDigest),'explicit context and graph pin');
  must(Array.isArray(graph)&&graph.length>0&&graph.length<=72,'graph bounds');
  const nodes=new Map();
  for(const n of graph){
    must(exact(n,['id','kind','parents','acquisition'])&&token(n.id)&&!nodes.has(n.id)&&ids(n.parents),'node shape');
    must((n.kind==='source'&&n.parents.length===0&&token(n.acquisition))||
      (n.kind==='unknown'&&n.parents.length===0&&n.acquisition===null)||
      (n.kind==='derived'&&n.parents.length>0&&n.acquisition===null),'node semantics');
    nodes.set(n.id,n);
  }
  const normalized=[...graph].map(n=>({...n,parents:[...n.parents].sort()})).sort((a,b)=>a.id<b.id?-1:a.id>b.id?1:0);
  must(digest(normalized)===expectedDigest,'graph pin mismatch');
  const memo=new Map(),active=new Set();
  function walk(id){
    must(nodes.has(id),'missing parent');
    must(!active.has(id),'cycle');
    if(memo.has(id))return memo.get(id);
    active.add(id);
    const n=nodes.get(id),roots=new Set(),unknown=new Set();
    if(n.kind==='source')roots.add(n.acquisition);
    else if(n.kind==='unknown')unknown.add(n.id);
    else for(const p of n.parents){const a=walk(p);for(const k of a.roots)roots.add(k);for(const k of a.unknown)unknown.add(k)}
    active.delete(id);
    const result={roots:[...roots].sort(),unknown:[...unknown].sort()};
    memo.set(id,result);return result;
  }
  for(const id of nodes.keys())walk(id);
  must(Array.isArray(reports)&&reports.length>0&&reports.length<=9,'report bounds');
  const seen=new Set();
  const rows=reports.map(r=>{
    must(exact(r,['participant','claim','position','node'])&&token(r.participant)&&!seen.has(r.participant)&&r.claim===claim
      &&['support','oppose','abstain'].includes(r.position)&&token(r.node),'report context');
    seen.add(r.participant);
    return {...r,...walk(r.node)};
  }).sort((a,b)=>a.participant<b.participant?-1:a.participant>b.participant?1:0);
  const support=rows.filter(r=>r.position==='support'&&r.unknown.length===0&&r.roots.length>0);
  let best=[];
  for(let mask=1;mask<(1<<support.length);mask++){
    const chosen=[],used=new Set();let valid=true;
    for(let i=0;i<support.length;i++)if(mask&(1<<i)){
      const r=support[i];if(r.roots.some(k=>used.has(k))){valid=false;break}
      r.roots.forEach(k=>used.add(k));chosen.push(r.participant);
    }
    if(valid&&chosen.length>best.length)best=chosen;
  }
  const overlaps=[];
  for(let i=0;i<rows.length;i++)for(let j=i+1;j<rows.length;j++){
    const shared=rows[i].roots.filter(k=>rows[j].roots.includes(k));
    if(shared.length)overlaps.push({participants:[rows[i].participant,rows[j].participant],shared});
  }
  return {schema:'xpo.emet.lineage.e4.v1',synthetic:true,authority:'NONE',status:'HELD',claim,graphDigest:expectedDigest,
    rows,overlaps,declaredDisjointSupportCount:best.length,selected:best,
    opposingReports:rows.filter(r=>r.position==='oppose').length,
    unknownAncestryReports:rows.filter(r=>r.unknown.length>0).length,independentEvidenceEstablished:false};
}
export function graphPin(graph){
  return digest([...graph].map(n=>({...n,parents:[...n.parents].sort()})).sort((a,b)=>a.id<b.id?-1:a.id>b.id?1:0));
}

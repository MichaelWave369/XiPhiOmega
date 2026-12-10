// Offline adapter for exact pinned Altermath ABL. No externally supplied program, grants, or code.
import { createHash } from 'node:crypto';
import { constants, fstatSync, openSync, closeSync, readSync } from 'node:fs';
import { resolve } from 'node:path';
import assert from 'node:assert/strict';
const sha = bytes => createHash('sha256').update(bytes).digest('hex');
const hash = value => sha(JSON.stringify(value));
const PIN = '3eed0a6389855d2bdf645ef6d3fd263933d19d151c6bf20c4c18a4ac0aad3a22';
const UPSTREAM = '9506ff78dec6e14b5006039b87cc34aba33d0bc9';
const BLOB = '4aa0615044d3f249e31720da6ec23215fa23888e';
const BASELINE = '2e2b2e85583d586f918d2875a3fb786298e5a715';
const SPEC = 'xpo.abl.decimal-windows.v1';
const ops = ['DESCEND 3','OBSERVE bits','GEAR count-ones','EXECUTE','FOLD bits','UNFOLD bits','ASCEND','RETURN'];
const makeGrants = () => ({root:{descend:['3']},'root/3':{observe:['bits'],gear:['count-ones'],execute:['count-ones'],fold:['bits'],unfold:['bits'],ascend:['..']}});
function readBounded(fd, cap) {
  const buf = Buffer.alloc(cap + 1);
  let n = 0;
  while (n < buf.length) {
    const count = readSync(fd, buf, n, buf.length - n, null);
    if (!count) break;
    n += count;
  }
  if (n > cap) throw Error('input exceeds byte budget');
  return buf.subarray(0, n);
}
async function runtime(path) {
  const fd = openSync(path, constants.O_RDONLY | (constants.O_NOFOLLOW ?? 0));
  let b;
  try {
    if (!fstatSync(fd).isFile()) throw Error('ordinary source file required');
    b = readBounded(fd, 16384);
  } finally { closeSync(fd); }
  if (sha(b) !== PIN) throw Error('ABL source pin mismatch');
  // Execute exactly the checked bytes, not a second path read. The reviewed module only imports node:crypto.
  const m = await import('data:text/javascript;base64,' + b.toString('base64'));
  if (m.ABL_VERSION !== 'Altermath.ABL.R0') throw Error('unexpected interpreter version');
  return m;
}
function execute(abl, row, grants=makeGrants(), maxSteps=8, program=ops.join('\n')) {
  if (!row || !Number.isInteger(row.id) || row.id<0 || row.id>=1000 ||
      typeof row.digits!=='string' || row.digits.length!==6 || /[^0-9]/.test(row.digits) ||
      Object.keys(row).length!==2) throw Error('invalid decimal window');
  const bits = [...row.digits].map(c => Number(c).toString(2).padStart(4,'0')).join('');
  const pockets = {root:{fields:{},links:[]},'root/3':{fields:{bits},links:[]}};
  return {bits, receipt:abl.runABL({program,pockets,grants,maxSteps,maxDepth:1})};
}
function verify(row, {bits,receipt:r}) {
  const back = (bits.match(/.{4}/g)??[]).map(s => parseInt(s,2)).join('');
  assert.equal(back,row.digits); assert.equal(r.result,bits); assert.equal(r.resultType,'bits');
  assert.equal(r.ok,true); assert.equal(r.pocket,'root'); assert.equal(r.archiveEntries,1);
  assert.equal(r.authority,'SIMULATED_LOCAL / NONE'); assert.equal(r.steps,ops.length);
  let prev='GENESIS';
  const routing = [['root','root/3'], ...Array(5).fill(['root/3','root/3']), ['root/3','root'], ['root','root']];
  assert.equal(r.receipts.length,ops.length);
  for (let i=0;i<ops.length;i++) {
    const {hash: h,...entry}=r.receipts[i];
    const wanted={version:'Altermath.ABL.R0',index:i+1,op:ops[i].split(' ')[0],at:routing[i][0],to:routing[i][1]};
    const annotations = {1:{field:'bits',type:'bits'},2:{gear:'count-ones'},3:{gear:'count-ones',resultType:'number'},4:{field:'bits',mode:'summary',length:24},5:{field:'bits',mode:'exact-reconstruction'}};
    if (Object.hasOwn(annotations,i)) wanted.info=annotations[i];
    wanted.previous=prev;
    assert.deepEqual(entry,wanted);
    assert.equal(h,hash(wanted)); prev=h;
  }
  assert.equal(r.receiptHead,prev);
  return {id:row.id,digits:row.digits,bits,head:prev,steps:r.steps};
}
async function main() {
  const [, , source, fixture, altered] = process.argv;
  if (!source || !fixture || !altered) throw Error('usage: node adapter.mjs PINNED_ABL FIXTURE ALTERED_ABL');
  await assert.rejects(runtime(resolve(altered)),/source pin mismatch/);
  const abl=await runtime(resolve(source));
  const fd=openSync(resolve(fixture),'r');
  let raw;
  try { if (!fstatSync(fd).isFile()) throw Error('ordinary fixture required'); raw=readBounded(fd,65536); } finally { closeSync(fd); }
  const f=JSON.parse(raw.toString('ascii'));
  assert.equal(f.schema,SPEC); assert.equal(Object.keys(f).length,2); assert.equal(f.cases.length,1000);
  const rows=f.cases.map((row,i)=>{
    assert.equal(row.id,i);
    return verify(row,execute(abl,row));
  });
  const first=f.cases[0], checks=['altered-source'];
  function refused(label, fn, re) {assert.throws(fn,re);checks.push(label);}
  refused('grant-missing',()=>{ const g=makeGrants();delete g['root/3'].execute;execute(abl,first,g);},/permission denied for execute/);
  refused('step-budget',()=>execute(abl,first,makeGrants(),7),/step budget exceeded/);
  refused('malformed-window',()=>execute(abl,{id:0,digits:'a00000'}),/invalid decimal window/);
  refused('residual-missing',()=>execute(abl,first,makeGrants(),8,'DESCEND 3\nUNFOLD bits\nASCEND\nRETURN'),/missing or damaged exact residual/);
  refused('ungranted-navigation',()=>execute(abl,first,makeGrants(),8,'DESCEND 3\nDESCEND 3\nRETURN'),/permission denied for descend/);
  const tamper=execute(abl,first);tamper.receipt.receipts[1].info.field='not-bits';
  refused('altered-receipt',()=>verify(first,tamper),/deep-equal/);
  const changed=execute(abl,first);const forged={...changed,receipt:{...changed.receipt,result:'1'+changed.bits.slice(1)}};
  refused('altered-result',()=>verify(first,forged),/strictly equal/);
  // Native ABL step heads do not bind field values. This outer research digest binds the complete outputs.
  const evidence={schema:'xpo.abl-handoff.receipt.v1',authority:'none',upstream_commit:UPSTREAM,
    upstream_git_blob:BLOB,upstream_sha256:PIN,xi_baseline:BASELINE,node:process.versions.node,
    fixture_sha256:sha(raw),verified_windows:rows.length,verified_steps:rows.reduce((n,r)=>n+r.steps,0),
    unique_native_heads:new Set(rows.map(r=>r.head)).size,negative_checks:checks,results_sha256:hash(rows)};
  console.log(JSON.stringify(evidence));
}
main().catch(e=>{console.error(e.message);process.exitCode=1;});

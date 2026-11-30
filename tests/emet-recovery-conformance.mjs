import assert from 'node:assert/strict';
import {mkdtempSync,readFileSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join,resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {describe,fragment,manifestPin,recover} from '../src/emet-recovery.mjs';
assert.ok(process.env.EMET_GENESIS_ROOT,'explicit pinned Genesis required');
const load=p=>import(pathToFileURL(resolve(process.env.EMET_GENESIS_ROOT,p)));
const {createJournal,openJournal}=await load('runtime/journal-disk-v10-rc2.mjs');
const {VERSION,BUDGET,hash,zero,classify,replay}=await load('runtime/cycle3/protocol.mjs');
const key=Buffer.alloc(32,6),session='00000000-0000-4000-8000-000000000369';
const root=mkdtempSync(join(tmpdir(),'emet-e6-test-')),rows=[];
try{
  const path=join(root,'source.journal');
  const header={kind:'header',schema:VERSION,session,sourceHash:hash('fixture'),authority:'NONE',budget:{...BUDGET}};
  const j=createJournal(path,key,header);
  const e=(kind,fields)=>({schema:VERSION,authority:'NONE',kind,...fields});
  j.append(e('reserve',{id:1,stage:'memory',inputHash:hash(null),budget:{...BUDGET}}));
  j.append(e('start',{id:1}));
  // Invented schema-conforming completed artifact, not an executed worker.
  const artifact={schema:'cycle3-memory/v1',authority:'NONE',snapshot:{schema:'phi030-v1',authority:'NONE',seed:7,
    regime:'delayed',policy:'context-tagged',next:24,memory:[]}};
  const measured={...zero(),workerCalls:1,fixtureRows:1296};
  j.append(e('result',{id:1,artifact,artifactHash:hash(artifact),measured,byCategory:classify('memory',measured,null,artifact),
    diagnostics:{elapsedMicros:0,requestBytes:0,responseBytes:0}}));
  j.append(e('reserve',{id:2,stage:'retrieve',inputHash:hash(artifact),budget:{...BUDGET}}));
  function scenario(name,started,abandoned){
    const raw=readFileSync(path),m=describe(raw,session,j.records.length,j.head),f=fragment(raw),pin=manifestPin(m);
    const expected=replay(j.records);
    assert.equal(expected.totals.measured.workerCalls,1);
    assert.equal(expected.totals.uncertain.workerCalls,started?1:0);
    const bad={...f[0],hex:(f[0].hex[0]==='0'?'1':'0')+f[0].hex.slice(1)};
    const cases=[
      ['ordered',f,'ok'],['reordered',[...f].reverse(),'ok'],['duplicate',[...f,f[0]],'ok'],
      ['missing-middle',f.filter((_,i)=>i!==1),'missing'],['missing-suffix',f.slice(0,-1),'missing'],
      ['conflict',[...f,bad],'conflict'],['tamper',[bad,...f.slice(1)],'digest'],
      ['bad-index',[...f,{...f[0],index:f.length}],'fragment']
    ];
    for(const [variant,fragments,reason] of cases){
      const out=recover({manifest:m,expectedPin:pin,fragments,key,openJournal,replay});
      assert.equal(out.reason,reason,variant);assert.equal(out.matched,reason==='ok');
      assert.equal(out.authority,'NONE');assert.equal(out.status,'HELD');
      if(out.matched){
        assert.equal(out.candidate,raw.toString('hex'));assert.equal(out.completed,1);
        assert.equal(out.abandoned,abandoned);assert.deepEqual(out.totals,expected.totals);
        assert.deepEqual(out.pending,abandoned?null:{stage:'retrieve',started});
      }else assert.equal(out.candidate,null);
      rows.push({name,variant,manifest:m,expectedPin:pin,fragments,out});
    }
    assert.deepEqual(readFileSync(path),raw);
    return {raw,m,f,pin};
  }
  const reserved=scenario('reserved',false,false);
  j.append(e('start',{id:2}));
  const interrupted=scenario('interrupted',true,false);
  j.append(e('abandon',{id:2,reason:'fixture interruption'}));
  const abandoned=scenario('abandoned',true,true);
  function negative(variant,m,f,pin,reason,k=key){
    const out=recover({manifest:m,expectedPin:pin,fragments:f,key:k,openJournal,replay});
    assert.equal(out.reason,reason,variant);assert.equal(out.candidate,null);
    rows.push({name:'extra',variant,manifest:m,expectedPin:pin,fragments:f,out});
  }
  negative('stale-manifest',reserved.m,reserved.f,abandoned.pin,'pin');
  negative('wrong-key',abandoned.m,abandoned.f,abandoned.pin,'native-authentication',Buffer.alloc(32,7));
  const wrongHead={...abandoned.m,head:'0'.repeat(64)};
  negative('wrong-head',wrongHead,abandoned.f,manifestPin(wrongHead),'native-authentication');
  const wrongCount={...abandoned.m,records:abandoned.m.records-1};
  negative('wrong-record-count',wrongCount,abandoned.f,manifestPin(wrongCount),'record-count');
  const wrongSession={...abandoned.m,session:'00000000-0000-4000-8000-000000000636'};
  negative('wrong-session',wrongSession,abandoned.f,manifestPin(wrongSession),'context');
  const torn=Buffer.concat([interrupted.raw,Buffer.from('partial')]),tornM=describe(torn,session,interrupted.m.records,interrupted.m.head);
  negative('torn-tail',tornM,fragment(torn),manifestPin(tornM),'native-authentication');
  const invalidPath=join(root,'invalid.journal'),invalid=createJournal(invalidPath,key,header);
  invalid.append(e('start',{id:1}));
  const invalidRaw=readFileSync(invalidPath),invalidM=describe(invalidRaw,session,invalid.records.length,invalid.head);
  negative('signed-invalid-transition',invalidM,fragment(invalidRaw),manifestPin(invalidM),'native-semantics');
  assert.equal(rows.length,31);
  console.log(JSON.stringify({schema:'xpo.emet.recovery.e6.evidence',synthetic:true,authority:'NONE',rows},null,2));
}finally{rmSync(root,{recursive:true,force:true});}

import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {clocks,state,coupledPeriod} from '../src/coupled-phase.mjs';
import {position} from '../src/modular-traversal.mjs';
const run=spawnSync('python3',['scripts/coupled_phase_lab.py'],{encoding:'utf8',maxBuffer:8*1024*1024});
assert.equal(run.status,0,run.stderr);
const data=JSON.parse(run.stdout);
for(const row of data.samples){
  const {depth,origin,operator,tick}=row.position;
  assert.deepEqual(state(depth,origin,operator,tick),row);
  assert.deepEqual(position(depth,origin,operator,tick),row.position);
}
for(let t=-220;t<=220;t++){
  const p=clocks(String(t));assert.equal((p.structural-p.displacement+110)%110,p.relative);
}
for(const t of [true,1,'','-0','01','+1','1.0','1\n','9'.repeat(257)])assert.throws(()=>clocks(t));
for(const args of [[0,'0','37','1'],[4,'20736','37','1'],[4,'0','2147483648','1']])assert.throws(()=>state(...args));
assert.equal(coupledPeriod(4,'37'),1140480n);
assert.notDeepEqual(clocks('20736'),clocks('0'));
console.log('cross-runtime states verified:',data.samples.length);

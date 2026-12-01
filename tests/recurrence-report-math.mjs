import assert from 'node:assert/strict';
import {exactScene} from '../src/recurrence-report-math.mjs';
import {state} from '../src/coupled-phase.mjs';
for(const operator of ['1','37','-37','73','-73','36','72','0'])for(const tick of [0n,1n,-1n,20736n,1140480n,10n**255n,-(10n**255n)])for(const origin of ['0','19','20735']){
 const view=exactScene(String(tick),operator,origin),reference=state(4,origin,operator,String(tick));
 assert.equal(view.address,reference.position.address);assert.equal(view.modular_displacement,reference.position.modular_displacement);
 assert.equal(view.structural,reference.normalized_phase.structural);assert.equal(view.displacement_phase,reference.normalized_phase.displacement);assert.equal(view.relative,reference.normalized_phase.relative);
 assert.equal(view.projection,Number(BigInt(view.address)%144n));
}
assert.deepEqual([exactScene('20736','37').structural,exactScene('20736','37').displacement_phase,exactScene('20736','37').relative],[44,92,62]);
assert.deepEqual([exactScene('1140480','37').structural,exactScene('1140480','37').displacement_phase,exactScene('1140480','37').relative],[0,0,0]);
for(const tick of ['-0','00','+1','1e9','9'.repeat(257),'1\n'])assert.throws(()=>exactScene(tick,'37'));
for(const origin of ['00','-1','20736'])assert.throws(()=>exactScene('0','37',origin));
assert.throws(()=>exactScene('0','999'));
console.log('Report math: 168 exact cross-contract scenes and canonical return/refusal controls passed');

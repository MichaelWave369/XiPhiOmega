import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {position,period,atlasSize,OPERATORS,canonical} from '../src/modular-traversal.mjs';
import {expectedEvidence,verifyEvidence,MAX_EVIDENCE_BYTES} from '../scripts/verify_modular_traversal.mjs';
const python=process.env.PYTHON||'python3';

for(const operator of OPERATORS){
  const size=20736,bits=new Uint8Array(2592);let address=0,tick=0;
  do{
    const byte=Math.floor(address/8),bit=1<<(address%8);
    assert.equal(bits[byte]&bit,0);bits[byte]|=bit;
    assert.equal(position(4,'0',operator,String(tick)).address,String(address));
    address=((address+Number(operator))%size+size)%size;tick++;
  }while(address!==0&&tick<=size);
  assert.equal(BigInt(tick),period(4,operator));
  assert.equal(tick,operator==='36'?576:operator==='72'?288:size);
}

const requests=[];
for(let index=0;index<128;index++){
  const depth=index%64+1,size=atlasSize(depth),operator=OPERATORS[index%7];
  const tick=BigInt(index%2?-1:1)*(10n**200n+BigInt(index));
  const origin=String(size/3n),request={depth,origin,operator,tick:String(tick)};
  requests.push(request);
  const row=position(depth,origin,operator,request.tick);
  assert.equal(position(depth,row.address,String(-BigInt(operator)),request.tick).address,origin);
  assert.equal(position(depth,origin,operator,String(-tick)).address,
    position(depth,origin,String(-BigInt(operator)),request.tick).address);
}
const result=spawnSync(python,['scripts/modular_traversal_bridge.py'],{input:canonical(requests),encoding:'utf8',maxBuffer:1024*1024});
assert.equal(result.status,0,result.stderr);
assert.equal(result.stdout,canonical(requests.map(r=>position(r.depth,r.origin,r.operator,r.tick))));

for(const args of [[0,'0','37','0'],[65,'0','37','0'],[true,'0','37','0'],[4,'00','37','0'],
  [4,'-0','37','0'],[4,'20736','37','0'],[4,'0','+37','0'],[4,'0','-0','0'],[4,'0','2147483648','0'],
  [4,'0','37','9'.repeat(257)],[4,'0','37','-0'],[4,'0','37',1],[4,'0','37','1\n']]){
  assert.throws(()=>position(...args));
  const invalid={depth:args[0],origin:args[1],operator:args[2],tick:args[3]};
  const bad=spawnSync(python,['scripts/modular_traversal_bridge.py'],{input:canonical([invalid]),encoding:'utf8'});
  assert.notEqual(bad.status,0);assert.equal(bad.stdout,'');
}

const corpus=spawnSync(python,['scripts/modular_traversal_lab.py'],{encoding:'utf8',maxBuffer:MAX_EVIDENCE_BYTES});
assert.equal(corpus.status,0,corpus.stderr);
assert.equal(corpus.stdout,canonical(expectedEvidence()));
assert.deepEqual(verifyEvidence(Buffer.from(corpus.stdout)),{cases:448,canonical_walks:7,large_indices:14});
for(const mutate of [d=>d.cases.pop(),d=>d.cases[0].cardinality='13',
  d=>d.canonical_walks[0].trace_sha256='0'.repeat(64),d=>d.schema='future-version',
  d=>d.large_indices[0].tick=369]){
  const value=JSON.parse(corpus.stdout);mutate(value);
  assert.throws(()=>verifyEvidence(Buffer.from(canonical(value))));
}
assert.throws(()=>verifyEvidence(Buffer.concat([Buffer.from(corpus.stdout),Buffer.from(' ')])));
assert.throws(()=>verifyEvidence(Buffer.alloc(MAX_EVIDENCE_BYTES+1)));
console.log('XPO-028: seven exhaustive walks; 448 period cases; 128 canonical Python/JS exchanges; reverse, huge-index and refusal controls passed');

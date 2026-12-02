// Execute the actual offline script in a minimal DOM fixture, not a layout engine.
import fs from 'node:fs';
import vm from 'node:vm';
import assert from 'node:assert/strict';
const raw=fs.readFileSync(0,'utf8');
const payload=raw.match(/<script type="application\/json" id="payload">([\s\S]*?)<\/script>/)[1];
const script=raw.match(/<script>([\s\S]*?)<\/script>/)[1];
const data=JSON.parse(payload);
class Node {
 constructor(){this.children=[];this.handlers={};this.value='';this.textContent='';this.hidden=false;}
 appendChild(e){this.children.push(e);}
 replaceChildren(){this.children=[];}
 addEventListener(k,f){this.handlers[k]=f;}
}
const ids=Object.fromEntries(['payload','phase','case','heal','details','slots','caption','evidence','limits'].map(x=>[x,new Node()]));
ids.payload.textContent=payload;
const document={getElementById:k=>ids[k],createElement:()=>new Node()};
vm.runInNewContext(script,{document},{timeout:2000});
assert.equal(ids.phase.children.length,8);assert.equal(ids.evidence.children.length,8);
let views=0;
for(const [p,panel] of data.panels.entries()){
 ids.phase.value=String(p);ids.phase.handlers.change();
 assert.equal(ids.case.children.length,panel.rows.length);
 for(const [i,r] of panel.rows.entries()){
  ids.case.value=String(i);ids.case.handlers.change();
  assert.deepEqual(JSON.parse(ids.details.textContent),r.details);
  assert.deepEqual(ids.slots.children.map(c=>c.className),r.slots||[]);
  assert.equal(ids.heal.hidden,r.healed===undefined);views++;
  if(r.healed!==undefined){
   ids.heal.handlers.click();assert.deepEqual(JSON.parse(ids.details.textContent),r.healed);
   assert.deepEqual(ids.slots.children.map(c=>c.className),r.healed_slots);views++;
   ids.heal.handlers.click();assert.deepEqual(JSON.parse(ids.details.textContent),r.details);
  }
 }
}
console.log('offline DOM controls:',views,'recorded views checked; no browser layout witness');

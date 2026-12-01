// Execute the actual embedded report script against a small DOM fixture.
// This catches data/control wiring failures; it does not witness browser layout.
import assert from 'node:assert/strict';
import vm from 'node:vm';
let html='';for await(const chunk of process.stdin)html+=chunk;
assert.ok(html.length<524288);
class Element{
 constructor(tag){this.tagName=tag;this.children=[];this.attributes={};this.listeners={};this.value='';this.checked=false;this.className='';this.text='';}
 set textContent(value){this.text=String(value);this.children=[];}
 get textContent(){return this.text+this.children.map(x=>x.textContent).join('');}
 get lastChild(){return this.children.at(-1);}
 append(...elements){for(const element of elements){this.children.push(element);if(this.tagName==='select'&&element.tagName==='option'&&this.children.length===1)this.value=element.value;}}
 replaceChildren(...elements){this.children=[];this.text='';this.append(...elements);}
 setAttribute(name,value){this.attributes[name]=String(value);}
 addEventListener(name,handler){this.listeners[name]=handler;}
 trigger(name){assert.equal(typeof this.listeners[name],'function','missing '+name);this.listeners[name]();}
}
const elements=new Map();
for(const match of html.matchAll(/<([a-z-]+)\b([^>]*\bid="([^"]+)"[^>]*)>/g)){
 const element=new Element(match[1]),value=/\bvalue="([^"]*)"/.exec(match[2]);
 if(value)element.value=value[1];elements.set(match[3],element);
}
for(const match of html.matchAll(/<select\b[^>]*id="([^"]+)"[^>]*>([\s\S]*?)<\/select>/g)){
 const element=elements.get(match[1]);
 for(const option of match[2].matchAll(/<option([^>]*)>([^<]*)<\/option>/g)){
  const child=new Element('option'),value=/value="([^"]*)"/.exec(option[1]);
  child.value=value?value[1]:option[2];child.textContent=option[2];element.append(child);
  if(/\bselected\b/.test(option[1]))element.value=child.value;
 }
}
const payload=/<script id="evidence-data" type="application\/json">([\s\S]*?)<\/script>/.exec(html)[1];
elements.get('evidence-data').textContent=payload;
const script=/<script>\n([\s\S]*?)<\/script>/.exec(html)[1];
const document={getElementById:id=>{assert.ok(elements.has(id),'unknown DOM id '+id);return elements.get(id);},createElement:tag=>new Element(tag),createElementNS:(_,tag)=>new Element(tag)};
vm.runInNewContext(script,{document,console},{timeout:3000});
const get=id=>elements.get(id),change=(id,value)=>{get(id).value=String(value);get(id).trigger('change');};
assert.equal(get('atlas').children.length,144);assert.equal(get('protocol-cards').children.length,8);
assert.equal(get('audit-rows').children.length,8);assert.equal(get('packet-cards').children.length,6);
assert.equal(get('scene-error').textContent,'');
get('address-return').trigger('click');assert.equal(JSON.parse(get('scene-values').textContent).address,'0');
assert.ok(get('phase-bars').textContent.includes('Displacement phase = 92/110'));
get('joint-return').trigger('click');assert.ok(get('phase-bars').textContent.includes('Displacement phase = 0/110'));
change('tick','-1');assert.equal(JSON.parse(get('scene-values').textContent).address,'20699');
change('tick','9'.repeat(256));assert.equal(get('scene-error').textContent,'');
change('tick','+1');assert.notEqual(get('scene-error').textContent,'');change('tick','0');
for(const [id,body] of [['nested-case','nested-rows'],['equality-case','equality-channels'],['timeline-case','timeline-events'],['replay-case','replay-values']]){
 assert.ok(get(id).children.length>0);for(const option of get(id).children){change(id,option.value);assert.ok(get(body).textContent.length>0);}
}
get('replay-altered').checked=true;get('replay-altered').trigger('change');assert.ok(get('replay-status').textContent.includes('Illustrated refusal'));
get('replay-altered').checked=false;get('replay-altered').trigger('change');assert.ok(get('replay-status').textContent.includes('matches'));
for(const workload of get('workload').children)for(const capacity of ['12','72'])for(const seed of ['19','369'])for(const metric of get('metric').children){
 change('workload',workload.value);change('capacity',capacity);change('seed',seed);change('metric',metric.value);
 assert.equal(get('residency-rows').children.length,4);assert.equal(get('residency-chart').children.length,12);
 assert.ok(!get('residency-rows').textContent.includes('undefined'));
 assert.ok(!get('residency-chart').textContent.includes('undefined'));
 for(const child of get('residency-chart').children)assert.ok(!Object.values(child.attributes).includes('NaN'));
}
console.log('Embedded report controls: initialization, every recorded selector, 176 cost views and refusal illustration passed; layout not tested');

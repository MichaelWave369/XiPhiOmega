// Independent fixture and event-chain reconstruction; no producer imports.
import fs from 'node:fs';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
const canon=x=>JSON.stringify(x,(_,v)=>v&&typeof v==='object'&&!Array.isArray(v)
  ?Object.fromEntries(Object.keys(v).sort().map(k=>[k,v[k]])):v);
const hash=x=>createHash('sha256').update(canon(x),'ascii').digest('hex');
const mod=(a,n)=>(a%n+n)%n;
const gcd=(a,b)=>{a=a<0n?-a:a;while(b)[a,b]=[b,a%b];return a;};
function setup(config){
  const {depth,origin,operator}=config,n=12n**BigInt(depth),k=BigInt(operator),
    p=n/gcd(k,n),l=p/gcd(p,110n)*110n;
  function observe(t,memory,relationships,evidence_lineage){
    const displacement=String(mod(k*t,n)),address=String(mod(BigInt(origin)+k*t,n));
    const [structural,d,relative]=[44n,37n,7n].map(x=>Number(mod(x*t,110n)));
    const phase={denominator:110,structural,displacement:d,relative};
    const content={address:{depth,index:address},phase,memory,relationships,evidence_lineage};
    return {schema:'xpo-030-observation-v1',content,commitment:hash(content),
      traversal:{schema:'xpo-029-coupled-v1',combined_period:String(l),normalized_phase:phase,
        position:{schema:'xpo-028-position-v1',depth,cardinality:String(n),origin,operator,
          tick:String(t),address,modular_displacement:displacement,period:String(p)}}};
  }
  return {l,observe};
}
const cases=[];
for(const depth of [1,4,8,64])for(const operator of ['1','37','-37','73','-73','36','72','0']){
  const config={depth,origin:'0',operator},{l,observe}=setup(config),delta=String(l);
  const add=amount=>({kind:'add',delta,key:'alpha',amount});
  const edge=kind=>({kind,delta,edge:['alpha','gamma']});
  const plans=[
    ['lineage_only',[{kind:'advance',delta}]],
    ['development',[add(3),edge('link')]],
    ['payload_reversal',[add(3),edge('link'),add(-3),edge('unlink')]],
    ['intermediate',[{kind:'advance',delta:'1'},{kind:'advance',delta:String(l-1n)}]]
  ];
  for(const [name,commands] of plans){
    let memory={alpha:9,beta:3},relationships=[['alpha','beta']],tick=0n;
    const tip=hash({schema:'xpo-031-genesis-v1',config,memory,relationships});
    const initial=observe(tick,memory,relationships,{count:'0',tip});
    let previous=initial;
    const records=[];
    for(const [j,command] of commands.entries()){
      tick+=BigInt(command.delta);
      if(command.kind==='add')memory={...memory,[command.key]:memory[command.key]+command.amount};
      if(command.kind==='link')relationships=[...relationships,command.edge].sort((a,b)=>canon(a)<canon(b)?-1:1);
      if(command.kind==='unlink')relationships=relationships.filter(e=>canon(e)!==canon(command.edge));
      const event={index:j+1,command,previous:hash(previous),tick:String(tick)};
      const after=observe(tick,memory,relationships,{count:String(j+1),tip:hash(event)});
      records.push({event,after});
      previous=after;
    }
    const changed=['address','phase','memory','relationships','evidence_lineage'].filter(
      key=>canon(initial.content[key])!==canon(previous.content[key]));
    const comparison={address_equal:!changed.includes('address'),
      address_phase_equal:!changed.includes('address')&&!changed.includes('phase'),
      complete_state_equal:changed.length===0,changed};
    const journal={schema:'xpo-031-journal-v1',config,initial,records,
      endpoint:hash(previous),comparison};
    cases.push({name,journal,pin:hash(journal),final:previous});
  }
}
const data=JSON.parse(fs.readFileSync(0,'utf8'));
assert.deepEqual(data,{schema:'xpo-031-e0',cases});
console.log('independently verified',cases.length,'developmental journals');

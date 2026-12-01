// XPO-028 independent exact BigInt implementation; no allocated atlas or history.
export const SCHEMA='xpo-028-position-v1';
export const MAX_DEPTH=64, MAX_INDEX_DIGITS=256, MAX_OPERATOR=2147483647n;
export const OPERATORS=Object.freeze(['1','37','-37','73','-73','36','72']);
const requireValue=ok=>{if(!ok)throw new RangeError('invalid bounded traversal');};
export function atlasSize(depth){
  requireValue(Number.isSafeInteger(depth)&&depth>=1&&depth<=MAX_DEPTH);
  return 12n**BigInt(depth);
}
export function decimal(value,signed=false){
  requireValue(typeof value==='string'&&value.length>=1&&value.length<=MAX_INDEX_DIGITS+Number(signed));
  requireValue((signed?/^(?:0|[1-9][0-9]*|-[1-9][0-9]*)$/:/^(?:0|[1-9][0-9]*)$/).test(value));
  requireValue(value.replace(/^-/,'').length<=MAX_INDEX_DIGITS);
  const number=BigInt(value);
  requireValue(String(number)===value);
  return number;
}
function operatorValue(value){
  const number=decimal(value,true);
  requireValue(number>=-MAX_OPERATOR&&number<=MAX_OPERATOR);
  return number;
}
function gcd(a,b){
  if(a<0n)a=-a;
  while(b){[a,b]=[b,a%b];}
  return a;
}
const mod=(value,size)=>(value%size+size)%size;
export function period(depth,operator){
  const size=atlasSize(depth),step=operatorValue(operator);
  return size/gcd(step,size);
}
export function position(depth,origin,operator,tick){
  const size=atlasSize(depth),start=decimal(origin),step=operatorValue(operator),time=decimal(tick,true);
  requireValue(start<size);
  const displacement=mod(step*time,size);
  return {schema:SCHEMA,depth,cardinality:String(size),origin,operator,tick,
    address:String(mod(start+displacement,size)),modular_displacement:String(displacement),
    period:String(size/gcd(step,size))};
}
// This version's wire records contain ASCII keys/decimal strings and safe depths.
export const canonical=value=>JSON.stringify(value,(_,item)=>
  item&&typeof item==='object'&&!Array.isArray(item)
    ?Object.fromEntries(Object.keys(item).sort().map(key=>[key,item[key]])):item)+'\n';

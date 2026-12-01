// Exact normalized phase channels; preserve original traversal record.
import {decimal,position,period} from './modular-traversal.mjs';
export const DENOMINATOR=110n;
const mod=(x,n)=>(x%n+n)%n;
const gcd=(a,b)=>{while(b){[a,b]=[b,a%b];}return a;};
const lcm=(a,b)=>a/gcd(a,b)*b;
export function clocks(tick){
  const t=decimal(tick,true);
  const [structural,displacement,relative]=[44n,37n,7n].map(k=>Number(mod(k*t,DENOMINATOR)));
  return {denominator:110,structural,displacement,relative};
}
export function coupledPeriod(depth,operator){
  return lcm(period(depth,operator),110n);
}
export function state(depth,origin,operator,tick){
  return {schema:'xpo-029-coupled-v1',position:position(depth,origin,operator,tick),
    normalized_phase:clocks(tick),combined_period:String(coupledPeriod(depth,operator))};
}

// Standalone browser projection. Exact integer math; no complete-state model.
export function exactScene(tick,operator,origin='0'){
 if(typeof tick!=='string'||tick.length>257||!/^(0|[1-9][0-9]*|-[1-9][0-9]*)$/.test(tick))throw Error('Use a canonical integer index up to 256 digits.');
 const t=BigInt(tick);if(String(t)!==tick||tick.replace('-','').length>256)throw Error('Invalid canonical index.');
 if(!['1','37','-37','73','-73','36','72','0'].includes(operator))throw Error('Unsupported operator.');
 const n=20736n,a=BigInt(origin);if(typeof origin!=='string'||String(a)!==origin||a<0n||a>=n)throw Error('Origin outside canonical atlas.');
 const mod=(x,m)=>(x%m+m)%m,k=BigInt(operator),address=mod(a+k*t,n),displacement=mod(k*t,n);
 return {tick,operator,address:String(address),modular_displacement:String(displacement),projection:Number(address%144n),
  structural:Number(mod(44n*t,110n)),displacement_phase:Number(mod(37n*t,110n)),relative:Number(mod(7n*t,110n))};
}

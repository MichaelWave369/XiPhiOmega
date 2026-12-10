"""Render an offline, read-only dashboard from measured evidence."""
import argparse, json
from html import escape
from pathlib import Path

TEMPLATE="""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>XiPhiOmega | First Convergence</title>
<style>
:root{color-scheme:dark}body{background:#08131b;color:#e6f2ee;font:16px/1.55 system-ui;margin:0}
main{max-width:70rem;margin:auto;padding:2rem 1.2rem}h1{font-size:clamp(2rem,6vw,4rem);line-height:1}
p{max-width:58rem}article{background:#11232d;padding:1rem;margin:1rem 0;border:1px solid #33515b;border-radius:.8rem}
strong,code{color:#85e9c8}table{border-collapse:collapse;width:100%}th,td{text-align:left;padding:.5rem;border-bottom:1px solid #33515b}
td.bar{width:30%}meter{width:100%}label{display:block}input{font:inherit;padding:.35rem;max-width:100%}
#grid{display:grid;grid-template-columns:repeat(3,1fr);max-width:22rem;gap:.35rem;padding-top:.5rem}
.gridcell{background:#193741;padding:.5rem;overflow-wrap:anywhere}summary{cursor:pointer}code{overflow-wrap:anywhere}
</style><main><p>ΞΦΩ · EVIDENCE DASHBOARD</p><h1>First Convergence</h1>
<p>Bounded local CPU reference. Recorded measurements, not a production deployment or proof of upstream compatibility. The address explorer is live arithmetic only.</p>
<article><h2>Exact formation counts</h2><p>Independent packed GF(2) and local hierarchy agree; complete witnesses were checked when satisfiable.</p>
<table><thead><tr><th>Operation</th><th>Models</th><th>Updated nodes</th><th>Width</th><th>Nodes vs. initial build</th></tr></thead><tbody>__TABLE__</tbody></table></article>
<article><h2>Pocket address explorer</h2><label>Enter up to 18 digits (0–8; keep leading zeros) <input id=address maxlength=18 value="__PATH__"></label>
<p id=out aria-live=polite></p><div id=grid></div></article>
<article><h2>Integrated trace</h2>__TRACE__<p>Chain head <code>__HEAD__</code></p></article>
</main><script>
const input=document.querySelector('#address'), out=document.querySelector('#out'), grid=document.querySelector('#grid');
function draw(){
 const s=input.value;grid.replaceChildren();
 if(!/^[0-8]{0,18}$/.test(s)){out.textContent='Invalid address: use 0–8 only.';return;}
 let ordinal=0n,row=0n,col=0n;
 for(const c of s){const i=Number(c);ordinal=ordinal*9n+BigInt(i);row=row*3n+BigInt(Math.floor(i/3));col=col*3n+BigInt(i%3);}
 out.textContent='Pocket9 ordinal '+ordinal+' · row '+row+' · column '+col+' · depth '+s.length;
 if(s.length===18)return;
 for(let d=0;d<9;d++){const el=document.createElement('div');el.className='gridcell';el.textContent=s+d;grid.append(el);}
}
input.addEventListener('input',draw);draw();
</script>"""

def main():
    ap=argparse.ArgumentParser();ap.add_argument("evidence",type=Path);ap.add_argument("output",type=Path)
    a=ap.parse_args()
    if a.evidence.stat().st_size>65536:raise ValueError("evidence exceeds size limit")
    r=json.loads(a.evidence.read_bytes());e=r["events"]
    table=[]
    for row in e:
        if row["phase"]=="R0.3":
            d=row["data"]
            fields="".join(f"<td>{escape(str(d[k]))}</td>" for k in ("operation","count","nodes","width"))
            bar=f'<td class="bar"><meter max="41471" value="{int(d["nodes"])}" aria-label="Updated nodes"></meter></td>'
            table.append("<tr>"+fields+bar+"</tr>")
    trace="".join(f"<details><summary>{escape(row['phase'])}</summary><pre>{escape(json.dumps(row['data'],indent=2))}</pre></details>" for row in e)
    html=TEMPLATE.replace("__TABLE__","".join(table)).replace("__TRACE__",trace).replace("__HEAD__",escape(r["head"])).replace("__PATH__",escape(e[-1]["data"]["route"],quote=True))
    with a.output.open("x",encoding="utf-8",newline="\n") as f:f.write(html)
if __name__=="__main__":main()

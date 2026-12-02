"""LEMMA-003: deterministic frame expansion; no raster or playback engine."""
from copy import deepcopy
from hashlib import sha256
from scripts.genesis_lab import canonical,require
from src.lemma_recipe import validate,parse,base,still
from src.lemma_binary import encode,decode,fixture_recipes

MAX_OPS=1+128*256
MAX_FRAME_BYTES=8*1024*1024

def digest(v):return sha256(canonical(v)).hexdigest()

def interpret(recipe,frame):
    receipt=validate(recipe)
    require(type(frame) is int and 0<=frame<recipe["timeline"]["frames"],"frame index")
    c=recipe["canvas"];palette=recipe["palette"];source=recipe["source"]
    operations=[dict(kind="clear",color=palette[c["background"]])]
    phases=[];work=c["width"]*c["height"]
    for o in recipe["objects"]:
        m=o["motion"];q=(frame+m["phase"])%m["period"]
        dx=q*m["dx"];dy=q*m["dy"];x=o["x"]+dx;y=o["y"]+dy
        phases.append(dict(id=o["id"],phase=q,dx=dx,dy=dy))
        if o["kind"]=="rect":
            operations.append(dict(kind="rect",id=o["id"],x=x,y=y,width=o["width"],
                                   height=o["height"],color=palette[o["color"]],source=None))
            work+=o["width"]*o["height"]
        elif o["kind"]=="line":
            x2=o["x2"]+dx;y2=o["y2"]+dy
            operations.append(dict(kind="line",id=o["id"],x=x,y=y,x2=x2,y2=y2,color=palette[o["color"]]))
            work+=max(abs(x2-x),abs(y2-y))+1
        else:
            for j,index in enumerate(o["mapping"]):
                row,col=divmod(j,o["cols"]);value=source["symbols"][index]
                operations.append(dict(kind="rect",id=o["id"],x=x+col*o["cell_w"],y=y+row*o["cell_h"],
                    width=o["cell_w"],height=o["cell_h"],color=palette[value%len(palette)],
                    source=dict(id=source["id"],cell=j,index=index,value=value)))
                work+=o["cell_w"]*o["cell_h"]
    require(len(operations)<=MAX_OPS,"operation bound")
    require(work*recipe["timeline"]["frames"]==receipt["pixel_work_bound"],"work accounting")
    result=dict(schema="lemma-003-frame-v1",recipe_sha256=receipt["sha256"],scene_id=recipe["id"],
                frame=frame,canvas=dict(width=c["width"],height=c["height"]),
                phases=phases,operations=operations,pixel_work_bound=work)
    require(len(canonical(result))<=MAX_FRAME_BYTES,"frame byte bound")
    return result

def from_json(raw,frame):
    recipe,_=parse(raw)
    return interpret(recipe,frame)

def from_wire(raw,frame):
    return interpret(decode(raw),frame)

def fixtures():
    out=fixture_recipes()
    r=base("moving-overlap")
    r["timeline"]=dict(frames=17,fps_num=24,fps_den=1)
    r["source"].update(id="overlap-source",rows=2,cols=3,symbols=[255,17,9,3,6,0])
    r["objects"]=[
        dict(id="underlay",kind="rect",x=8,y=8,width=24,height=24,color=1,motion=still()),
        dict(id="moving-grid",kind="grid",x=20,y=12,rows=2,cols=3,cell_w=5,cell_h=6,
             mapping=[5,2,0,4,1,3],motion=dict(period=5,phase=2,dx=-2,dy=3)),
        dict(id="reverse-line",kind="line",x=45,y=38,x2=6,y2=5,color=3,
             motion=dict(period=3,phase=1,dx=1,dy=-1)),
        dict(id="overlay",kind="rect",x=18,y=17,width=9,height=7,color=2,motion=still())]
    out.append(r)
    return out

def evidence():
    cases=[]
    for recipe in fixtures():
        wire=encode(recipe);raw=canonical(recipe);n=recipe["timeline"]["frames"];frames=[];samples=[]
        for f in range(n):
            plan=interpret(recipe,f)
            require(plan==from_json(raw,f)==from_wire(wire,f),"entry point mismatch")
            frames.append(dict(frame=f,sha256=digest(plan),operations=len(plan["operations"]),
                               pixel_work_bound=plan["pixel_work_bound"]))
            if f in (0,n-1):samples.append(plan)
        # Reverse traversal confirms no dependence on earlier frame requests.
        for f in reversed(range(n)):
            require(digest(interpret(recipe,f))==frames[f]["sha256"],"random access mismatch")
        cases.append(dict(name=recipe["id"],recipe=recipe,wire_sha256=sha256(wire).hexdigest(),
                          frames=frames,samples=samples))
    return dict(schema="lemma-003-e0",authority="NONE",synthetic=True,cases=cases)

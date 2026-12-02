"""LEMMA-001: bounded declarative scene data, not a renderer or code executor."""
from copy import deepcopy
from hashlib import sha256
from math import gcd
import re
from scripts.genesis_lab import canonical, strict_json, require
from src.aegis_distributed import views
from src.aegis_graph import fixtures

MAX_BYTES=65536
MAX_WORK=64*1024*1024
ID=re.compile(r"[a-z][a-z0-9_-]{0,31}",re.ASCII)
COLOR=re.compile(r"#[0-9a-f]{6}",re.ASCII)

def keys(v,names):
    require(type(v) is dict and set(v)==set(names.split()),"exact object fields")

def integer(v,lo,hi):
    require(type(v) is int and lo<=v<=hi,"integer bound")
    return v

def identifier(v):
    require(type(v) is str and ID.fullmatch(v) is not None,"identifier")
    return v

def validate(recipe):
    keys(recipe,"schema id canvas timeline source palette objects")
    require(recipe["schema"]=="lemma-001-scene-v1","schema")
    identifier(recipe["id"])
    c=recipe["canvas"];keys(c,"width height background")
    w=integer(c["width"],1,512);h=integer(c["height"],1,512)
    palette=recipe["palette"]
    require(type(palette) is list and 1<=len(palette)<=32 and
            all(type(v) is str and COLOR.fullmatch(v) is not None for v in palette),"RGB palette")
    integer(c["background"],0,len(palette)-1)
    t=recipe["timeline"];keys(t,"frames fps_num fps_den")
    frames=integer(t["frames"],1,3600)
    num=integer(t["fps_num"],1,120000);den=integer(t["fps_den"],1,1000)
    require(gcd(num,den)==1 and den<=num<=120*den,"canonical frame rate")
    s=recipe["source"];keys(s,"kind id rows cols symbols")
    require(s["kind"]=="synthetic","only synthetic source supported")
    identifier(s["id"]);rows=integer(s["rows"],1,16);cols=integer(s["cols"],1,16)
    symbols=s["symbols"]
    require(type(symbols) is list and len(symbols)==rows*cols,"source shape")
    for v in symbols:integer(v,0,255)
    objects=recipe["objects"]
    require(type(objects) is list and 1<=len(objects)<=128,"object count")
    seen=set();work=w*h
    for obj in objects:
        require(type(obj) is dict,"object")
        kind=obj.get("kind")
        common="id kind motion"
        if kind=="rect":keys(obj,common+" x y width height color")
        elif kind=="line":keys(obj,common+" x y x2 y2 color")
        elif kind=="grid":keys(obj,common+" x y rows cols cell_w cell_h mapping")
        else:raise ValueError("unsupported primitive")
        name=identifier(obj["id"]);require(name not in seen,"duplicate object id");seen.add(name)
        x=integer(obj["x"],0,w-1);y=integer(obj["y"],0,h-1)
        if kind=="rect":
            a=integer(obj["width"],1,w);b=integer(obj["height"],1,h)
            bounds=(x,y,x+a-1,y+b-1);work+=a*b
            integer(obj["color"],0,len(palette)-1)
        elif kind=="line":
            x2=integer(obj["x2"],0,w-1);y2=integer(obj["y2"],0,h-1)
            bounds=(min(x,x2),min(y,y2),max(x,x2),max(y,y2))
            work+=max(abs(x-x2),abs(y-y2))+1
            integer(obj["color"],0,len(palette)-1)
        else:
            r=integer(obj["rows"],1,16);q=integer(obj["cols"],1,16)
            a=integer(obj["cell_w"],1,w);b=integer(obj["cell_h"],1,h)
            mapping=obj["mapping"]
            require(type(mapping) is list and len(mapping)==r*q,"mapping size")
            for v in mapping:integer(v,0,len(symbols)-1)
            require(len(set(mapping))==len(mapping),"mapping repeats")
            bounds=(x,y,x+q*a-1,y+r*b-1);work+=r*q*a*b
        m=obj["motion"];keys(m,"period phase dx dy")
        period=integer(m["period"],1,4096);integer(m["phase"],0,period-1)
        dx=integer(m["dx"],-32,32);dy=integer(m["dy"],-32,32)
        # Bounds over the entire phase period, not just sampled frames.
        x0,y0,x1,y1=bounds
        require(x0+min(0,dx*(period-1))>=0 and x1+max(0,dx*(period-1))<w
                and y0+min(0,dy*(period-1))>=0 and y1+max(0,dy*(period-1))<h,"motion outside canvas")
    require(work*frames<=MAX_WORK,"pixel work budget")
    raw=canonical(recipe);require(len(raw)<=MAX_BYTES,"recipe byte budget")
    return dict(bytes=len(raw),sha256=sha256(raw).hexdigest(),objects=len(objects),
                source_symbols=len(symbols),pixel_work_bound=work*frames)

def parse(raw):
    require(type(raw) is bytes and 0<len(raw)<=MAX_BYTES,"recipe byte budget")
    obj=strict_json(raw)
    receipt=validate(obj)
    require(canonical(obj)==raw,"noncanonical recipe bytes")
    return obj,receipt

def still():
    return dict(period=1,phase=0,dx=0,dy=0)

def base(name):
    return dict(schema="lemma-001-scene-v1",id=name,
                canvas=dict(width=128,height=128,background=0),
                timeline=dict(frames=12,fps_num=24,fps_den=1),
                source=dict(kind="synthetic",id="matrix-84",rows=7,cols=12,symbols=list(range(84))),
                palette=["#101923","#298f91","#e0b553","#9a78bb"],objects=[])

def fixtures_for_recipe():
    matrix=base("matrix-views");m=views(bytes(range(84))+bytes(4))
    for name,r,c,x,y,mapping in [
        ("row-major",7,12,4,4,m["row_major"]),
        ("column-major",12,7,80,4,m["column_major"]),
        ("window",4,3,4,76,m["window"])]:
        matrix["objects"].append(dict(id=name,kind="grid",x=x,y=y,rows=r,cols=c,
                                      cell_w=5,cell_h=5,mapping=mapping,motion=still()))
    motion=base("periodic-motion")
    motion["timeline"]=dict(frames=110,fps_num=75,fps_den=2)
    motion["objects"]=[dict(id="marker",kind="rect",x=8,y=8,width=8,height=8,color=2,
                             motion=dict(period=11,phase=3,dx=2,dy=1)),
                       dict(id="axis",kind="line",x=4,y=60,x2=120,y2=60,color=1,motion=still())]
    g=base("aegis-geometry")
    points=[(12+20*(i%6),16+40*(i//6)) for i in range(18)]
    for i,(u,v) in enumerate(fixtures()["aegis"]["edges"]):
        x,y=points[u];x2,y2=points[v]
        g["objects"].append(dict(id=f"edge-{i}",kind="line",x=x,y=y,x2=x2,y2=y2,color=1,motion=still()))
    for i,(x,y) in enumerate(points):
        g["objects"].append(dict(id=f"node-{i}",kind="rect",x=x-2,y=y-2,width=5,height=5,color=2,motion=still()))
    return [matrix,motion,g]

def evidence():
    good=fixtures_for_recipe();cases=[dict(name=r["id"],recipe=r,accepted=True,receipt=validate(r)) for r in good]
    def reject(name,path,value):
        r=deepcopy(good[0]);target=r
        for key in path[:-1]:target=target[key]
        target[path[-1]]=value
        try:validate(r)
        except ValueError:cases.append(dict(name=name,recipe=r,accepted=False,receipt=None))
        else:raise AssertionError("accepted negative fixture "+name)
    for args in [
        ("version",["schema"],"lemma-002"),("unknown-field",["url"],"https://example.invalid"),
        ("boolean",["canvas","width"],True),("canvas",["canvas","height"],513),
        ("color",["palette",0],"#FFFFFF"),("background",["canvas","background"],9),
    ]:reject(*args)
    reject("rate-zero",["timeline","fps_den"],0)
    reject("rate-bound",["timeline","fps_num"],121)
    reject("source-kind",["source","kind"],"historical")
    reject("source-shape",["source","rows"],8)
    reject("source-byte",["source","symbols",0],256)
    reject("primitive",["objects",0,"kind"],"script")
    reject("duplicate-id",["objects",1,"id"],"row-major")
    reject("mapping-length",["objects",0,"mapping"],[])
    reject("mapping-range",["objects",0,"mapping",0],84)
    reject("mapping-repeat",["objects",0,"mapping",0],1)
    reject("motion-period",["objects",0,"motion","period"],0)
    reject("motion-phase",["objects",0,"motion","phase"],1)
    reject("geometry-overflow",["objects",0,"x"],127)
    reject("work-limit",["timeline","frames"],3600)
    return dict(schema="lemma-001-e0",authority="NONE",synthetic=True,cases=cases)

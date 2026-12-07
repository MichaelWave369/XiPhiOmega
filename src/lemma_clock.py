"""LEMMA-004: exact rational scene seeking and nested mathematical clocks."""
from fractions import Fraction
from math import gcd
from scripts.genesis_lab import require
from src.lemma_recipe import validate
from src.lemma_interpreter import interpret,digest,fixtures
from src.nested_phase import compile_domains
from src.coupled_phase import clocks

MAX_NUM=10**12
MAX_DEN=10**9

def rational(value):
    require(type(value) is list and len(value)==2 and all(type(x) is int for x in value),"timestamp pair")
    a,b=value
    require(abs(a)<=MAX_NUM and 1<=b<=MAX_DEN and gcd(a,b)==1,"canonical timestamp bounds")
    return Fraction(a,b)

def pair(x):return [x.numerator,x.denominator]

def specification():
    def domain(name,parent,rate,offset):
        return dict(id=name,parent=parent,rate=rate,offset=offset,
                    traversal=dict(depth=2,origin="0",operator="37"))
    return [domain("root",None,[12,1],[0,1]),
            domain("child","root",[3,2],[-1,3]),
            domain("stationary",None,[0,1],[-1,2])]

def domains_at(timestamp):
    t=rational(timestamp)
    model=compile_domains(specification())
    result=[]
    for name,d in model.items():
        exact=d["slope"]*t+d["offset"]
        local=exact.numerator//exact.denominator
        result.append(dict(id=name,exact_tick=pair(exact),sampled_tick=str(local),
                           normalized_phase=clocks(str(local))))
    return result

def seek(recipe,timestamp):
    receipt=validate(recipe);t=rational(timestamp)
    timeline=recipe["timeline"];step=Fraction(timeline["fps_den"],timeline["fps_num"])
    end=timeline["frames"]*step
    result=dict(schema="lemma-004-seek-v1",recipe_sha256=receipt["sha256"],
                requested=timestamp[:],duration=pair(end))
    if not 0<=t<end:
        return dict(result,status="OUT_OF_RANGE",frame=None,interval=None,
                    plan_sha256=None,requested_domains=None,frame_domains=None)
    q=t/step;frame=q.numerator//q.denominator
    start=frame*step
    plan=interpret(recipe,frame)
    return dict(result,status="SELECTED",frame=frame,interval=[pair(start),pair(start+step)],
                plan_sha256=digest(plan),requested_domains=domains_at(timestamp),
                frame_domains=domains_at(pair(start)))

def evidence():
    recipes=fixtures();cases=[]
    for r in recipes:
        t=r["timeline"];step=Fraction(t["fps_den"],t["fps_num"]);rows=[]
        for f in range(t["frames"]):
            for kind,instant in (("start",f*step),("midpoint",(f+Fraction(1,2))*step),
                                 ("pre-end",(f+Fraction(999,1000))*step)):
                v=seek(r,pair(instant));require(v["frame"]==f,"frame boundary")
                rows.append(dict(kind=kind,result=v))
        for kind,instant in (("before-zero",-step/1000),("endpoint",t["frames"]*step)):
            v=seek(r,pair(instant));require(v["status"]=="OUT_OF_RANGE","range")
            rows.append(dict(kind=kind,result=v))
        cases.append(dict(name=r["id"],recipe=r,queries=rows))
    shared=[]
    for t in ([0,1],[1,24],[2,75],[1,2],[1,1],[3,1],[10,1]):
        shared.append(dict(timestamp=t,domains=domains_at(t),
                           scenes=[dict(name=r["id"],result=seek(r,t)) for r in recipes]))
    return dict(schema="lemma-004-e0",authority="NONE",synthetic=True,
                domain_specification=specification(),cases=cases,shared=shared)

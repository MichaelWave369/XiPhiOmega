"""Independent RK4 oracle for the XPO-013 analytic oscillator solution."""
import json
import math
import sys

SCENARIOS = [
    dict(id="uncoupled", k1=1, k2=1, c=0),
    dict(id="matched", k1=1, k2=1, c=.15),
    dict(id="detuned", k1=1, k2=2.25, c=.15),
]
FIXTURES = [
    dict(id="localized", q=[1,0], v=[0,0]),
    dict(id="in-phase", q=[1,1], v=[0,0]),
    dict(id="anti-phase", q=[1,-1], v=[0,0]),
]
DT = 1/512
TOL = 1e-8


def deriv(y, s):
    q1,q2,v1,v2 = y
    force = s["c"] * (q2-q1)
    return [v1,v2,-s["k1"]*q1+force,-s["k2"]*q2-force]


def advance(y,s):
    a = deriv(y,s)
    b = deriv([v+DT*k/2 for v,k in zip(y,a)],s)
    c = deriv([v+DT*k/2 for v,k in zip(y,b)],s)
    d = deriv([v+DT*k for v,k in zip(y,c)],s)
    return [v+DT*(i+2*j+2*k+l)/6 for v,i,j,k,l in zip(y,a,b,c,d)]


def energies(y,s):
    q1,q2,v1,v2 = y
    return [(v1*v1+s["k1"]*q1*q1)/2,
            (v2*v2+s["k2"]*q2*q2)/2,
            s["c"]*(q1-q2)**2/2]


def near(a,b,tol=TOL):
    assert math.isfinite(a) and math.isfinite(b) and abs(a-b)<=tol, (a,b,tol)


def main():
    data=json.load(sys.stdin)
    assert data["schema"]=="xpo.013.resonance.e0" and data["synthetic"] is True and data["authority"]=="NONE"
    rows=data["rows"]
    assert [(r["scenario"],r["fixture"]) for r in rows]==[(s,f) for s in SCENARIOS for f in FIXTURES]
    max_error=0
    for r in rows:
        s,f=r["scenario"],r["fixture"]
        y=f["q"]+f["v"]
        initial=sum(energies(y,s))
        assert len(r["samples"])==289
        shares=[]
        drifts=[]
        for i, sample in enumerate(r["samples"]):
            assert sample["t"]==i/8
            if i:
                for _ in range(64):
                    y=advance(y,s)
            assert len(sample["q"])==len(sample["v"])==2 and len(sample["energy"])==3
            for a,b in zip(y,sample["q"]+sample["v"]):
                near(a,b)
                max_error=max(max_error,abs(a-b))
            e=energies(y,s)
            for a,b in zip(e,sample["energy"]):
                near(a,b)
            near(sum(e),sample["total"])
            near(sum(e),initial)
            near(sum(sample["energy"]),sample["total"],1e-12)
            shares.append((sample["energy"][1]+sample["energy"][2]/2)/initial)
            drifts.append(abs(sample["total"]-initial))
        near(max(shares),r["maxShare"],1e-12)
        near(max(drifts),r["maxDrift"],1e-12)
        assert max(drifts)<1e-10
    print(f"Python RK4 oracle: 9 trials, 2601 checkpoints; maximum state error {max_error:.3g}")


if __name__=="__main__":
    main()

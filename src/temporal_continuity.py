"""XPO-024: bounded checkpoint and deterministic continuation, authority NONE."""
import copy
import json
import random
from src.identity_inheritance import roots
from src.nested_activation import transition, BOUNDARIES, TOPOLOGIES, SEEDS
from src.reciprocal_mesh import digest
from src.weighted_domain import select

STEPS=36
CUTS=(0,1,9,18,27,35,36)
MAX_BYTES=2_000_000

def canonical(x):
    return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False)

def config(topology,policy,seed):
    if topology not in TOPOLOGIES or policy not in BOUNDARIES or type(seed) is not int or seed not in SEEDS:
        raise ValueError("invalid configuration")
    return dict(topology=topology,policy=policy,seed=seed)

def advance(state,rng,tip,cfg,start,stop):
    history=[]
    for t in range(start,stop):
        active=sorted(select("uniform",t,rng))
        state,event=transition(state,active,cfg["topology"],cfg["policy"])
        record=dict(event,step=t,selected=active,previous=tip)
        tip=digest(record)
        history.append(dict(record,digest=tip))
    return state,tip,history

def snapshot(state,cfg,step,tip,history):
    return dict(schema="xpo-024-checkpoint",config=cfg,step=step,tip=tip,
                history=history,frontier=[state[k] for k in sorted(state)])

def checkpoint(topology,policy,seed,step):
    cfg=config(topology,policy,seed)
    if type(step) is not int or not 0<=step<=STEPS:
        raise ValueError("invalid checkpoint step")
    state=roots(seed)
    tip=digest(list(state.values()))
    state,tip,history=advance(state,random.Random(seed),tip,cfg,0,step)
    snap=snapshot(state,cfg,step,tip,history)
    pin=dict(config=cfg,step=step,tip=tip,checkpoint_digest=digest(snap))
    return canonical(snap),copy.deepcopy(pin)

def resume(raw,pin):
    """Return continuation only after exact trusted-pin and prefix replay checks."""
    if not isinstance(raw,str) or len(raw.encode("utf-8"))>MAX_BYTES:
        raise ValueError("checkpoint size/type")
    try:
        snap=json.loads(raw)
        if not isinstance(snap,dict) or canonical(snap)!=raw:
            raise ValueError("noncanonical checkpoint")
        cfg=snap["config"]
        if not isinstance(cfg,dict) or set(cfg)!={"topology","policy","seed"}:
            raise ValueError("configuration shape")
        cfg=config(**cfg)
        step=snap["step"]
        if type(step) is not int or not 0<=step<=STEPS:
            raise ValueError("invalid step")
        expected_pin=dict(config=cfg,step=step,tip=snap["tip"],checkpoint_digest=digest(snap))
        if canonical(pin)!=canonical(expected_pin):
            raise ValueError("trusted pin mismatch")
        state=roots(cfg["seed"])
        tip=digest(list(state.values()))
        rng=random.Random(cfg["seed"])
        state,tip,prefix=advance(state,rng,tip,cfg,0,step)
        expected=snapshot(state,cfg,step,tip,prefix)
        if canonical(expected)!=raw:
            raise ValueError("prefix replay mismatch")
        state,tip,suffix=advance(state,rng,tip,cfg,step,STEPS)
        return dict(config=cfg,initial=list(roots(cfg["seed"]).values()),history=prefix+suffix,
                    frontier=[state[k] for k in sorted(state)],tip=tip,
                    resumed_at=step,suffix_steps=len(suffix))
    except (KeyError,TypeError,RecursionError,OverflowError) as exc:
        raise ValueError("malformed checkpoint") from exc

def experiment():
    # Three topology/boundary controls and three seeds, seven interruption cuts.
    from src.nested_activation import run
    cases=[]
    for seed in SEEDS:
        for topology,policy in (("local","tile"),("local","region"),("reflection","open")):
            baseline=run(topology,policy,seed)
            for step in CUTS:
                raw,pin=checkpoint(topology,policy,seed,step)
                recovered=resume(raw,pin)
                for field in ("initial","history","frontier","tip"):
                    if recovered[field]!=baseline[field]:
                        raise ValueError("continuation differs from baseline")
                cases.append(dict(config=pin["config"],step=step,pin=pin,
                                  checkpoint=json.loads(raw),baseline_tip=baseline["tip"],
                                  resumed_tip=recovered["tip"],
                                  endpoint_digest=digest(recovered["frontier"]),
                                  suffix_steps=recovered["suffix_steps"]))
    return dict(schema="xpo-024-e0",cases=cases)

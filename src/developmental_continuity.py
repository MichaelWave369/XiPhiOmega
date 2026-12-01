"""XPO-031: bounded synthetic developmental events and pinned replay."""
from src.complete_state import canonical, digest, observe, compare, label
from src.modular_traversal import decimal

MAX_EVENTS = 64
SCHEMA = "xpo-031-journal-v1"

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def genesis(config):
    require(type(config) is dict and set(config)=={"depth","origin","operator"}, "configuration")
    # Bind the initial lineage to the configuration and fixed genesis payload.
    memory={"alpha":9,"beta":3}
    relations=[["alpha","beta"]]
    tip=digest(dict(schema="xpo-031-genesis-v1",config=config,memory=memory,relationships=relations))
    return observe(**config,tick="0",memory=memory,relations=relations,
                   lineage=dict(count="0",tip=tip))

def transition(config, previous, command, index):
    require(type(command) is dict and type(index) is int and 1<=index<=MAX_EVENTS,"command/index")
    require("kind" in command and "delta" in command,"command fields")
    kind=command["kind"]
    delta=decimal(command["delta"])
    require(delta>0,"time must advance")
    c=previous["content"]
    memory=dict(c["memory"])
    relations=[list(e) for e in c["relationships"]]
    if kind=="advance":
        require(set(command)=={"kind","delta"},"advance fields")
    elif kind=="add":
        require(set(command)=={"kind","delta","key","amount"},"add fields")
        key,amount=command["key"],command["amount"]
        require(label(key) and key in memory and type(amount) is int and
                -2147483648<=amount<=2147483647,"memory command")
        value=memory[key]+amount
        require(-2147483648<=value<=2147483647,"memory overflow")
        memory[key]=value
    elif kind in ("link","unlink"):
        require(set(command)=={"kind","delta","edge"},"edge fields")
        e=command["edge"]
        require(type(e) is list and len(e)==2 and all(label(v) for v in e)
                and e[0]<e[1],"canonical edge")
        if kind=="link":
            require(e not in relations,"duplicate link")
            relations.append(list(e))
        else:
            require(e in relations,"missing link")
            relations.remove(e)
    else:
        raise ValueError("unsupported command")
    tick=str(decimal(previous["traversal"]["position"]["tick"])+delta)
    # The event commits to the full prior observation, not merely its projection.
    event=dict(index=index,command=command,previous=digest(previous),tick=tick)
    tip=digest(event)
    after=observe(**config,tick=tick,memory=memory,relations=relations,
                  lineage=dict(count=str(index),tip=tip))
    return dict(event=event,after=after)

def build(config,commands):
    require(type(commands) is list and len(commands)<=MAX_EVENTS,"event budget")
    initial=genesis(config)
    previous=initial
    records=[]
    for i,command in enumerate(commands,1):
        receipt=transition(config,previous,command,i)
        records.append(receipt)
        previous=receipt["after"]
    journal=dict(schema=SCHEMA,config=config,initial=initial,records=records,
                 endpoint=digest(previous),comparison=compare(initial,previous))
    # Return detached canonical data; callers cannot mutate original command objects.
    import json
    return json.loads(canonical(journal))

def replay(journal,retained_pin):
    require(type(journal) is dict and set(journal)==
            {"schema","config","initial","records","endpoint","comparison"},"journal shape")
    require(type(journal["records"]) is list and len(journal["records"])<=MAX_EVENTS,"event budget")
    try:
        commands=[r["event"]["command"] for r in journal["records"]]
        expected=build(journal["config"],commands)
        require(canonical(expected)==canonical(journal),"replay mismatch")
        require(type(retained_pin) is str and digest(expected)==retained_pin,"retained pin mismatch")
    except (KeyError,TypeError,AttributeError,RecursionError,OverflowError) as exc:
        raise ValueError("malformed journal") from exc
    return expected["records"][-1]["after"] if expected["records"] else expected["initial"]

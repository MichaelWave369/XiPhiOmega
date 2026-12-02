"""XPO-042: bounded nested XOR product-code erasure recovery."""
from functools import reduce
from operator import xor
from hashlib import sha256
from src.aegis_graph import require
from src.aegis_distributed import views

ROWS,COLS=8,13
DATA=[r*COLS+c for r in range(7) for c in range(12)]
PARITY=[i for i in range(104) if i not in DATA]
SCHEMES=("nested","flat")
ROW_CHECKS=[[r*COLS+c for c in range(COLS)] for r in range(ROWS)]
COL_CHECKS=[[r*COLS+c for r in range(ROWS)] for c in range(COLS)]
FLAT_CHECKS=[DATA[i::20]+[p] for i,p in enumerate(PARITY)]

def parity(values):
    return reduce(xor,values,0)

def checks(scheme):
    require(scheme in SCHEMES,"scheme")
    return ROW_CHECKS+COL_CHECKS if scheme=="nested" else FLAT_CHECKS

def encode(payload,scheme):
    require(type(payload) is bytes and len(payload)==84,"source length")
    checks(scheme)
    word=[0]*104
    for i,value in zip(DATA,payload):word[i]=value
    if scheme=="nested":
        for row in ROW_CHECKS[:7]:word[row[-1]]=parity(word[i] for i in row[:-1])
        for col in COL_CHECKS:word[col[-1]]=parity(word[i] for i in col[:-1])
    else:
        for group in FLAT_CHECKS:word[group[-1]]=parity(word[i] for i in group[:-1])
    return word

def recover(observed,scheme,pin):
    equations=checks(scheme)
    require(type(observed) is list and len(observed)==104 and
            all(v is None or type(v) is int and 0<=v<=255 for v in observed),"observed symbols")
    require(type(pin) is str and len(pin)==64 and all(c in "0123456789abcdef" for c in pin),"retained pin")
    word=observed[:]
    def peel(groups):
        repaired=[]
        while True:
            progress=False
            for group in groups:
                missing=[i for i in group if word[i] is None]
                value=parity(word[i] for i in group if word[i] is not None)
                if not missing and value:return sorted(repaired),False
                if len(missing)==1:
                    i=missing[0];word[i]=value;repaired.append(i);progress=True
            if not progress:return sorted(repaired),True
    local,ok=peel(ROW_CHECKS[:7]) if scheme=="nested" else ([],True)
    global_repairs,ok=peel(equations) if ok else ([],False)
    missing=[i for i,v in enumerate(word) if v is None]
    status="INCONSISTENT" if not ok else "UNRESOLVED" if missing else "RECOVERED"
    data=None
    if status=="RECOVERED":
        payload=bytes(word[i] for i in DATA)
        if sha256(payload).hexdigest()==pin:data=payload.hex()
        else:status="PIN_MISMATCH"
    return dict(status=status,local_repairs=local,global_repairs=global_repairs,
                unresolved=missing,data_hex=data)

def scenarios():
    out=[("healthy",[])]
    out += [("single_"+str(i),[i]) for i in range(104)]
    out += [("adjacent_pair_"+str(i),sorted([i,(i+1)%104])) for i in range(104)]
    out += [("row_"+str(r),ROW_CHECKS[r][:]) for r in range(8)]
    out += [("column_"+str(c),COL_CHECKS[c][:]) for c in range(13)]
    out += [("rectangle_"+str(r)+"_"+str(c),[13*r+c,13*r+c+1,13*(r+1)+c,13*(r+1)+c+1])
            for r in range(3) for c in range(4)]
    out += [("two_rows",ROW_CHECKS[0]+ROW_CHECKS[1]),
            ("parity_only",PARITY[:]),("all_lost",list(range(104))),
            ("distributed",[0,14,28,42,56,70,84])]
    return out

def experiment():
    payload=bytes(range(84));pin=sha256(payload).hexdigest()
    cases=[];controls=[];encoded={}
    for scheme in SCHEMES:
        word=encode(payload,scheme);encoded[scheme]=word
        for name,erased in scenarios():
            observed=[None if i in erased else v for i,v in enumerate(word)]
            result=recover(observed,scheme,pin)
            cases.append(dict(scheme=scheme,name=name,erased=erased,result=result,
                views=views(bytes.fromhex(result["data_hex"])+bytes(4)) if result["data_hex"] is not None else None))
        corrupt=word[:];corrupt[0]^=1
        alternate=encode(bytes([255])+payload[1:],scheme)
        for name,observed in [("corrupt_known",corrupt),("alternate_payload",alternate)]:
            controls.append(dict(scheme=scheme,name=name,result=recover(observed,scheme,pin)))
    return dict(schema="xpo-042-e0",authority="NONE",synthetic=True,source_shape=[7,12],
                stored_shape=[8,13],data_symbols=84,stored_symbols=104,retained_pin=pin,
                encoded=encoded,cases=cases,controls=controls)

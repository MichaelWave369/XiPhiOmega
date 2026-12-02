"""LEMMA-002: canonical typed wire format for unchanged v1 scene recipes."""
from copy import deepcopy
from hashlib import sha256
from scripts.genesis_lab import canonical,require
from src.lemma_recipe import validate,fixtures_for_recipe

MAGIC=b"LMR\x01"
MAX_WIRE=65536
MAX_UINT=131071
KINDS=("rect","line","grid")
FIELDS=(("width","height","color"),("x2","y2","color"),("rows","cols","cell_w","cell_h"))

def varint(v):
    require(type(v) is int and 0<=v<=MAX_UINT,"unsigned wire bound")
    out=bytearray()
    while v>=128:out.append((v&127)|128);v>>=7
    out.append(v)
    return bytes(out)

def signed(v):return varint(2*v if v>=0 else -2*v-1)

def text(v):
    raw=v.encode("ascii")
    return varint(len(raw))+raw

def body(r):
    c,t,s=r["canvas"],r["timeline"],r["source"]
    out=bytearray(text(r["id"]))
    def nums(*vs):
        for v in vs:out.extend(varint(v))
    nums(c["width"],c["height"],c["background"],t["frames"],t["fps_num"],t["fps_den"])
    out.extend(text(s["id"]));nums(s["rows"],s["cols"]);out.extend(bytes(s["symbols"]))
    nums(len(r["palette"]))
    for color in r["palette"]:out.extend(bytes.fromhex(color[1:]))
    nums(len(r["objects"]))
    for o in r["objects"]:
        tag=KINDS.index(o["kind"]);nums(tag);out.extend(text(o["id"]));nums(o["x"],o["y"])
        nums(*(o[k] for k in FIELDS[tag]))
        if tag==2:out.extend(bytes(o["mapping"]))
        m=o["motion"];nums(m["period"],m["phase"]);out.extend(signed(m["dx"]));out.extend(signed(m["dy"]))
    return bytes(out)

def envelope(payload):
    raw=MAGIC+varint(len(payload))+payload
    require(len(raw)<=MAX_WIRE,"wire budget")
    return raw

def encode(recipe):
    validate(recipe)
    return envelope(body(recipe))

class Reader:
    def __init__(self,raw):self.raw=raw;self.i=0
    def take(self,n):
        require(type(n) is int and 0<=n<=len(self.raw)-self.i,"truncated field")
        v=self.raw[self.i:self.i+n];self.i+=n;return v
    def uint(self,limit=MAX_UINT):
        start=self.i;v=0
        for shift in (0,7,14):
            b=self.take(1)[0];v|=(b&127)<<shift
            if b<128:
                require(v<=limit and self.raw[start:self.i]==varint(v),"noncanonical or bounded varint")
                return v
        raise ValueError("varint overflow")
    def positive(self,limit):
        v=self.uint(limit);require(v>0,"positive count");return v
    def string(self):
        raw=self.take(self.positive(32))
        try:return raw.decode("ascii")
        except UnicodeError as e:raise ValueError("non-ASCII identifier") from e
    def delta(self):
        v=self.uint(64);return -(v//2)-1 if v&1 else v//2
    def done(self):require(self.i==len(self.raw),"trailing bytes")

def decode(raw):
    require(type(raw) is bytes and 0<len(raw)<=MAX_WIRE,"wire budget")
    h=Reader(raw);require(h.take(4)==MAGIC,"magic/version")
    payload=h.take(h.uint(MAX_WIRE));h.done();r=Reader(payload)
    scene_id=r.string()
    canvas=dict(width=r.positive(512),height=r.positive(512),background=r.uint(31))
    timeline=dict(frames=r.positive(3600),fps_num=r.positive(120000),fps_den=r.positive(1000))
    source_id=r.string();rows=r.positive(16);cols=r.positive(16)
    source=dict(kind="synthetic",id=source_id,rows=rows,cols=cols,symbols=list(r.take(rows*cols)))
    palette=["#"+r.take(3).hex() for _ in range(r.positive(32))]
    objects=[]
    for _ in range(r.positive(128)):
        tag=r.uint(2);o=dict(kind=KINDS[tag],id=r.string(),x=r.uint(511),y=r.uint(511))
        for key in FIELDS[tag]:
            o[key]=r.uint(31 if key=="color" else 16 if key in ("rows","cols") else 512)
        if tag==2:
            require(o["rows"]>0 and o["cols"]>0,"grid count")
            o["mapping"]=list(r.take(o["rows"]*o["cols"]))
        o["motion"]=dict(period=r.positive(4096),phase=r.uint(4095),dx=r.delta(),dy=r.delta())
        objects.append(o)
    r.done()
    recipe=dict(schema="lemma-001-scene-v1",id=scene_id,canvas=canvas,timeline=timeline,source=source,palette=palette,objects=objects)
    validate(recipe)
    require(encode(recipe)==raw,"noncanonical wire")
    return recipe

def fixture_recipes():
    out=fixtures_for_recipe()
    negative=deepcopy(out[1]);negative["id"]="negative-motion"
    negative["objects"][0]["x"]=32;negative["objects"][0]["y"]=32
    negative["objects"][0]["motion"].update(dx=-2,dy=-1)
    out.append(negative)
    wide=deepcopy(out[0]);wide["id"]="wide-boundaries"
    wide["canvas"].update(width=512,height=512)
    wide["timeline"]=dict(frames=1,fps_num=119999,fps_den=1000)
    wide["source"].update(rows=16,cols=16,symbols=list(range(256)))
    wide["objects"][0]["mapping"][-1]=255
    wide["objects"][1]["motion"].update(period=4096,phase=4095)
    out.append(wide)
    return out

def negative_vectors(recipes):
    base=encode(recipes[1]);payload=body(recipes[1])
    length=varint(len(payload));last=length[-1]
    out=[("empty",b""),("magic",b"BAD\x01"+base[4:]),("version",b"LMR\x02"+base[4:]),
         ("trailing",base+b"\x00"),("short-length",MAGIC+varint(len(payload)-1)+payload),
         ("long-length",MAGIC+varint(len(payload)+1)+payload),
         ("overlong-length",MAGIC+length[:-1]+bytes([last|128,0])+payload),
         ("overflow-length",MAGIC+b"\x80\x80\x80\x00"+payload),
         ("overlong-id",envelope(bytes([payload[0]|128,0])+payload[1:])),
         ("nonascii-id",envelope(payload[:1]+b"\xff"+payload[2:])),
         ("oversize",b"\x00"*(MAX_WIRE+1))]
    # Construct syntactically representable but semantically invalid wire data
    # without exposing an unchecked public encoder.
    for name,path,value in [
        ("zero-width",["canvas","width"],0),("rate-not-reduced",["timeline","fps_num"],76),
        ("palette-index",["canvas","background"],31),
        ("duplicate-object",["objects",1,"id"],"marker"),
        ("motion-overflow",["objects",0,"motion","dx"],32),
        ("motion-phase",["objects",0,"motion","phase"],11),
        ("negative-bound",["objects",0,"motion","dx"],-32)]:
        r=deepcopy(recipes[1]);t=r
        for k in path[:-1]:t=t[k]
        t[path[-1]]=value;out.append((name,envelope(body(r))))
    for name,value in [("mapping-repeat",1),("mapping-range",255)]:
        r=deepcopy(recipes[0]);r["objects"][0]["mapping"][0]=value;out.append((name,envelope(body(r))))
    return out

def evidence():
    recipes=fixture_recipes();accepted=[]
    for r in recipes:
        raw=encode(r);restored=decode(raw)
        require(restored==r and encode(restored)==raw,"roundtrip")
        accepted.append(dict(name=r["id"],recipe=r,wire_hex=raw.hex(),wire_bytes=len(raw),
                             json_bytes=len(canonical(r)),wire_sha256=sha256(raw).hexdigest(),
                             recipe_sha256=validate(r)["sha256"]))
    refused=[]
    for name,raw in negative_vectors(recipes):
        try:decode(raw)
        except ValueError:refused.append(dict(name=name,wire_hex=raw.hex()))
        else:raise AssertionError("accepted "+name)
    sample=encode(recipes[1])
    for end in range(len(sample)):
        try:decode(sample[:end])
        except ValueError:continue
        raise AssertionError("accepted truncated prefix")
    return dict(schema="lemma-002-e0",authority="NONE",synthetic=True,
                accepted=accepted,refused=refused,truncated_prefixes=len(sample))

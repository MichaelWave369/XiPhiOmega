"""Reproduce exact finite trials without importing any upstream experiment."""
import json, random
from fractions import Fraction
from pathlib import Path
from hashlib import sha256
from phimirror import Tape, block, halo

ALPHABET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"

def long_division(x, b, p, n):
    """Oracle: exact rational quotient digits via remainder recurrence."""
    q = x * (Fraction(b) ** p)
    whole, remainder = divmod(q.numerator, q.denominator)
    digits = ALPHABET[whole % b]
    for _ in range(1, n):
        d, remainder = divmod(remainder*b, q.denominator)
        digits += ALPHABET[d]
    return digits

def nbase(n, b):
    out = ""
    while n:
        n, d = divmod(n, b)
        out = ALPHABET[d] + out
    return out or "0"

def corpus():
    rng = random.Random(36920261210)
    # 10,000 cases per direction across six families, decimal and nondecimal.
    families = [(10,4),(10,125),(2,32),(12,3),(12,4),(36,18)]
    for i in range(10_000):
        b,m = families[i % len(families)]
        d = rng.randint(1,65)
        q = rng.randrange(b**(d+3))
        p,L = rng.randint(-5, d+4), rng.randint(1,20)
        chars = nbase(q,b).rjust(d+1,"0")
        literal = chars[:-d]+"."+chars[-d:]
        yield b,m,q,b**d,literal,p,L

def main():
    counts={"forward_blocks":0,"inverse_blocks":0,"forward_digit_windows":0,"inverse_digit_windows":0,"nonterminating_prefix_blocks":0,"negative_witnesses":0,"guard_checks":0}
    evidence=sha256()
    for b,m,a,d,lit,p,L in corpus():
        t=Tape.literal(lit,b)
        x=Fraction(a,d)
        for op,y,key in (("times",x*m,"forward_blocks"),("divide",x/m,"inverse_blocks")):
            actual=block(t,m,p,L,op)
            expected=long_division(y,b,p,L)
            if actual!=expected: raise AssertionError((b,m,lit,p,L,op,actual,expected))
            counts[key]+=1
            rec=[b,m,str(a),str(d),lit,p,L,op,actual]
            evidence.update((json.dumps(rec,separators=(",",":"))+"\n").encode())
    for b,m,den in [(10,4,7),(12,3,13),(2,32,11),(36,18,7)]:
        for a in range(1,den):
            x=Fraction(a,den)
            t=Tape(b,0,long_division(x,b,0,100),False)
            for p in (1,14,54):
                for op,y in (("times",x*m),("divide",x/m)):
                    got=block(t,m,p,17,op)
                    assert got==long_division(y,b,p,17)
                    evidence.update((json.dumps([b,m,a,den,p,17,op,got],separators=(",",":"))+"\n").encode())
                    counts["nonterminating_prefix_blocks"]+=1
    # Exhaust every three-digit decimal window, using selected cuts in 0.abc1 and abc.1.
    for a in range(1000):
        s=f"{a:03d}"
        t=Tape.literal("0."+s+"1")
        assert block(t,4,1,1)==str((a//25)%10)
        counts["forward_digit_windows"]+=1
        t=Tape.literal(str(a)+".1")
        assert block(t,4,0,1,"divide")==str((a//4)%10)
        counts["inverse_digit_windows"]+=1
    negatives=[]
    # For each finite lookahead r, 1/3 is interior to its grid cell.
    for b,m,r in [(10,3,r) for r in range(33)]+[(10,4,1),(2,32,4),(12,4,0)]:
        g=b**r
        t=Fraction(1,m)
        a=Fraction(t*g//1,g)
        c=(t+Fraction(a*g+1,g))/2
        assert a<t<c and (a*g//1)==(c*g//1)
        left,right=long_division(a*m,b,0,1),long_division(c*m,b,0,1)
        assert left!=right
        negatives.append({"base":b,"m":m,"r":r,"same_cell":str(a*g//1),"inputs":[str(a),str(c)],"output_digits":[left,right]})
        counts["negative_witnesses"]+=1
    cases=[lambda:halo(10,3),lambda:halo(12,5),lambda:halo(10,True),
           lambda:block(Tape.literal("0.12",finite=False),4,1,1),
           lambda:block(Tape.literal("0.12"),4,1,0),
           lambda:block(Tape.literal("0.12"),4,1,3,"approximate"),
           lambda:Tape.literal("0.Z"), lambda:Tape.literal("00.4")]
    for c in cases:
        try: c()
        except ValueError: counts["guard_checks"]+=1
        else: raise AssertionError("invalid case admitted")
    for r in range(33):
        m=3
        shift=10**(r+1)
        # Q and Q+shift share the retained decimal suffix. At least one shift changes the quotient units.
        pair=next((q,q+shift) for q in range(m) if (q//m)%10!=((q+shift)//m)%10)
        before,after=(long_division(Fraction(q,m),10,0,1) for q in pair)
        assert pair[0]%shift==pair[1]%shift and before!=after
        negatives.append({"base":10,"m":m,"r":r,"direction":"divide","inputs":[str(q) for q in pair],"output_digits":[before,after]})
        counts["negative_witnesses"]+=1
    assert block(Tape.literal("0.24999"),4,0,1)=="0"
    assert block(Tape.literal("0.2500"),4,0,1)=="1"
    assert block(Tape.literal("0.2500"),4,1,1)=="0"
    assert block(Tape.literal("0.4",12),3,0,1)=="1"
    counts["exact_carry_checks"]=4
    assert [halo(12,k) for k in (1,2,3,4)]==[0,1,1,1]
    assert block(Tape.literal("3.14159265",finite=False),4,1,6)=="566370"
    r={"schema":"xpo.first-reflection.oracle.v1","counts":counts,"digest_of_ordered_cases":evidence.hexdigest(),"negative_controls":negatives}
    print(json.dumps(r,indent=2,sort_keys=True))
if __name__=="__main__": main()

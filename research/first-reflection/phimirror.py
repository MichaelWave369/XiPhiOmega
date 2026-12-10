"""Exact local block reconstruction for nonnegative radix tapes."""
from dataclasses import dataclass
from math import gcd

ALPHABET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
MAX_DIGITS, MAX_BLOCK, MAX_POS, MAX_MULTIPLIER = 100_000, 4096, 100_000, 2**63-1

def integer(label, value, lo, hi):
    if type(value) is not int or not lo <= value <= hi:
        raise ValueError(f"{label} outside [{lo}, {hi}]")
    return value

def radix(base):
    return integer("base", base, 2, 36)

def halo(base, multiplier):
    radix(base)
    remaining = integer("multiplier", multiplier, 1, MAX_MULTIPLIER)
    r = 0
    while remaining != 1:
        shared = gcd(base, remaining)
        if shared == 1:
            raise ValueError("no finite uniform halo for this multiplier and base")
        remaining //= shared
        r += 1
    return r

@dataclass(frozen=True, slots=True)
class Tape:
    """Digits left to right, units at position 0, tenths at +1 in base 10.

    Left padding is known zero. Right padding is allowed only for an exact
    finite representation, never for a known prefix of an unknown expansion.
    """
    base: int
    leftmost: int
    digits: str
    finite: bool
    def __post_init__(self):
        integer("leftmost", self.leftmost, -MAX_POS, 0)
        if type(self.digits) is not str or not 1 <= len(self.digits) <= MAX_DIGITS:
            raise ValueError("source digit count outside limit")
        if type(self.finite) is not bool:
            raise ValueError("finite must be Boolean")
        if any(c not in ALPHABET[:radix(self.base)] for c in self.digits):
            raise ValueError("invalid canonical source digit")
        if self.leftmost+len(self.digits)-1 < 0:
            raise ValueError("source must include the units digit")

    def _region(self, start, length):
        end = start+length
        i = max(0, start-self.leftmost)
        j = max(0, end-self.leftmost)
        if j > len(self.digits) and not self.finite:
            raise ValueError("requested digits are not in the known source prefix")
        left = max(0, min(end, self.leftmost)-start)
        data = self.digits[i:j]
        return "0"*left + data + "0"*(length-left-len(data))

    @classmethod
    def literal(cls, text, base=10, finite=True):
        if type(text) is not str or len(text) > MAX_DIGITS+1:
            raise ValueError("unsupported literal")
        whole, point, frac = text.partition(".")
        if not whole or (len(whole)>1 and whole[0]=="0") or (point and not frac):
            raise ValueError("noncanonical source literal")
        return cls(base, 1-len(whole), whole+frac, finite)

def encode(n, base, length):
    out = ["0"]*length
    for i in range(length-1, -1, -1):
        n, d = divmod(n, base)
        out[i] = ALPHABET[d]
    return "".join(out)

def block(tape, multiplier, start, length, direction="times"):
    """Only reads L+r consecutive source digits after one-time tape validation."""
    if not isinstance(tape, Tape):
        raise ValueError("validated Tape required")
    integer("start", start, -MAX_POS, MAX_POS)
    integer("length", length, 1, MAX_BLOCK)
    if start+length-1 > MAX_POS or direction not in ("times", "divide"):
        raise ValueError("invalid block or direction")
    b = tape.base
    r = halo(b, multiplier)
    window = tape._region(start if direction=="times" else start-r, length+r)
    w = 0
    for c in window:
        w = w*b+ALPHABET.index(c)
    output = (w*multiplier//(b**r)) if direction=="times" else (w//multiplier)
    return encode(output % (b**length), b, length)

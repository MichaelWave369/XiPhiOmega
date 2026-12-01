"""XPO-032: continuous rational composition, one floor at sampling, exact CRT."""
from fractions import Fraction
from math import gcd, lcm
import copy
from src.complete_state import label
from src.coupled_phase import state
from src.modular_traversal import decimal

MAX_DOMAINS, MAX_LEVELS, MAX_DENOMINATOR = 9, 4, 256
MAX_CONSTRAINTS, MAX_CLASSES, MAX_MERGES = 8, 4096, 65536


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def rational(value, rate=False):
    require(type(value) is list and len(value) == 2 and
            all(type(v) is int for v in value), "rational pair")
    a, b = value
    require(1 <= b <= 16 and gcd(a, b) == 1 and
            (0 <= a <= 16 if rate else abs(a) <= 256), "rational bounds/canonical form")
    return Fraction(a, b)


def compile_domains(specification):
    require(type(specification) is list and 1 <= len(specification) <= MAX_DOMAINS,
            "domain budget")
    pending = {}
    for domain in specification:
        require(type(domain) is dict and set(domain) ==
                {"id", "parent", "rate", "offset", "traversal"}, "domain shape")
        name = domain["id"]
        require(label(name) and name not in pending and
                (domain["parent"] is None or label(domain["parent"])), "domain identity")
        traversal = domain["traversal"]
        require(type(traversal) is dict and set(traversal) ==
                {"depth", "origin", "operator"}, "traversal shape")
        state(**traversal, tick="0")
        rational(domain["rate"], True)
        rational(domain["offset"])
        pending[name] = copy.deepcopy(domain)
    result, visiting = {}, set()

    def visit(name):
        require(name in pending and name not in visiting, "missing parent or cycle")
        if name in result:
            return result[name]
        visiting.add(name)
        domain = pending[name]
        if domain["parent"] is None:
            parent = dict(slope=Fraction(1), offset=Fraction(0), level=0)
        else:
            parent = visit(domain["parent"])
        rate = rational(domain["rate"], True)
        slope = rate * parent["slope"]
        offset = rate * parent["offset"] + rational(domain["offset"])
        level = parent["level"] + 1
        q = lcm(slope.denominator, offset.denominator)
        require(level <= MAX_LEVELS and q <= MAX_DENOMINATOR, "compiled domain budget")
        result[name] = dict(spec=domain, slope=slope, offset=offset, level=level)
        visiting.remove(name)
        return result[name]

    for name in sorted(pending):
        visit(name)
    return {name: result[name] for name in sorted(result)}


def local_tick(domain, global_tick):
    exact = domain["slope"] * global_tick + domain["offset"]
    return exact.numerator // exact.denominator


def snapshot(model, tick):
    time = decimal(tick, signed=True)
    rows = []
    for name, domain in model.items():
        exact = domain["slope"] * time + domain["offset"]
        local = exact.numerator // exact.denominator
        rows.append(dict(id=name, parent=domain["spec"]["parent"], local_tick=str(local),
                         exact_local=dict(numerator=str(exact.numerator), denominator=str(exact.denominator)),
                         clock=state(**domain["spec"]["traversal"], tick=str(local))))
    return dict(schema="xpo-032-nested-v1", global_tick=tick, domains=rows)


def local_classes(domain, modulus, residue):
    a, b = domain["slope"], domain["offset"]
    q = lcm(a.denominator, b.denominator)
    aa, bb = int(a * q), int(b * q)
    m = q * modulus
    divisor = gcd(aa, m)
    period = m // divisor
    classes = set()
    for j in range(q):
        wanted = q * residue + j - bb
        if wanted % divisor == 0:
            inverse = pow(aa // divisor, -1, period) if period > 1 else 0
            classes.add((wanted // divisor * inverse) % period)
    return period, sorted(classes)


def crt(a, m, b, n):
    divisor = gcd(m, n)
    if (b - a) % divisor:
        return None
    reduced = n // divisor
    shift = ((b - a) // divisor * pow(m // divisor, -1, reduced)) % reduced if reduced > 1 else 0
    return (a + m * shift) % lcm(m, n)


def align(model, constraints, at_or_after="0"):
    require(type(constraints) is list and len(constraints) <= MAX_CONSTRAINTS,
            "constraint budget")
    after = decimal(at_or_after, signed=True)
    period, classes, attempts = 1, [0], 0
    for constraint in constraints:
        require(type(constraint) is dict and set(constraint) ==
                {"domain", "modulus", "residue"}, "constraint shape")
        name = constraint["domain"]
        require(type(name) is str and name in model, "unknown constraint domain")
        modulus, residue = decimal(constraint["modulus"]), decimal(constraint["residue"])
        require(1 <= modulus <= 10**80 and residue < modulus, "congruence bounds")
        other_period, other_classes = local_classes(model[name], modulus, residue)
        merged_period = lcm(period, other_period)
        decimal(str(merged_period))
        merged = set()
        for a in classes:
            for b in other_classes:
                attempts += 1
                require(attempts <= MAX_MERGES, "alignment merge budget")
                value = crt(a, period, b, other_period)
                if value is not None:
                    merged.add(value)
                require(len(merged) <= MAX_CLASSES, "alignment class budget")
        period, classes = merged_period, sorted(merged)
    first = min((a + ((after - a + period - 1) // period) * period for a in classes), default=None)
    if first is not None:
        decimal(str(first), signed=True)
    return dict(schema="xpo-032-alignment-v1", satisfiable=bool(classes),
                period=str(period), residues=[str(a) for a in classes],
                at_or_after=at_or_after, first=None if first is None else str(first))

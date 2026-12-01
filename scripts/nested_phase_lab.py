"""Deterministic nested-clock fixtures and exhaustive small alignment witnesses."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.nested_phase import compile_domains, snapshot, align, local_tick
from src.complete_state import canonical
from src.coupled_phase import coupled_period


def domain(name, parent=None, rate=(1, 1), offset=(0, 1), depth=4, operator="37"):
    return dict(id=name, parent=parent, rate=list(rate), offset=list(offset),
                traversal=dict(depth=depth, origin="0", operator=operator))


def specifications():
    return dict(
        family=[domain("root"), domain("child", "root", (1, 2), (-1, 2), 2, "73"),
                domain("sibling", "root", (3, 2), (1, 3), 4, "-37"),
                domain("grandchild", "child", (2, 3), (-1, 3), 1, "36")],
        conflict=[domain("root"), domain("alpha", "root"),
                  domain("beta", "root", offset=(1, 1))],
        synchronized=[domain("root"), domain("slow", "root", (1, 2)),
                      domain("fast", "root", (2, 1))],
        static=[domain("root", rate=(0, 1), offset=(3, 2)),
                domain("child", "root", (3, 2), (-1, 4))])


def constraint(name, modulus, residue=0):
    return dict(domain=name, modulus=str(modulus), residue=str(residue))


def experiment():
    specs = specifications()
    states = [dict(model=name, snapshot=snapshot(compile_domains(spec), str(tick)))
              for name, spec in specs.items()
              for tick in (-(10**200 + 369), -111, -1, 0, 1, 110, 20736, 1140480, 10**200 + 369)]
    model = compile_domains(specs["family"])
    small = []
    for a in range(3):
        for b in range(4):
            for c in range(5):
                constraints = [constraint("root", 3, a), constraint("child", 4, b),
                               constraint("grandchild", 5, c)]
                result = align(model, constraints, "-369")
                period = int(result["period"])
                assert period <= 4096
                exhaustive = [str(t) for t in range(period)
                              if all(local_tick(model[x["domain"]], t) % int(x["modulus"]) ==
                                     int(x["residue"]) for x in constraints)]
                assert result["residues"] == exhaustive
                small.append(dict(constraints=constraints, result=result,
                                  exhaustive_period=period, exhaustive_residues=exhaustive))
    canonical_cases = []
    period = coupled_period(4, "37")
    for name, constraints in (
        ("synchronized", [constraint(x, period) for x in ("root", "slow", "fast")]),
        ("conflict", [constraint(x, 110) for x in ("alpha", "beta")]),
        ("static", [constraint("root", 2, 1)]),
        ("static", [constraint("root", 2, 0)])):
        canonical_cases.append(dict(model=name, constraints=constraints,
                                    result=align(compile_domains(specs[name]), constraints, "1")))
    return dict(schema="xpo-032-e0", specifications=specs, states=states,
                small_alignments=small, canonical_alignments=canonical_cases)


if __name__ == "__main__":
    print(canonical(experiment()))

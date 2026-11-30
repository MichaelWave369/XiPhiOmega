import math
import random
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.activation_mesh import mask
from src.weighted_domain import (cone_exact, cone_midpoint, select, measure,
                                 demand, experiment, POLICIES, SELECTION)

class WeightedDomainTests(unittest.TestCase):
    def test_original_formula(self):
        for a in (0.5, 1, 2, 3, 6):
            self.assertAlmostEqual(cone_exact(a, a),
                math.pi * ((a - 2)*math.exp(a) + a + 2), places=9)

    def test_volume_and_limit(self):
        for a in (0.1, 1, 3, 6):
            self.assertAlmostEqual(cone_exact(a, 0), math.pi*a**3/6)
            self.assertLess(abs(cone_exact(a, 1e-9)/cone_exact(a, 0)-1), 1e-9)

    def test_quadrature_and_independent_coordinates(self):
        for a in (0.1, 3, 6):
            for k in (-6, -0.001, 0, 0.001, 6):
                exact = cone_exact(a, k)
                self.assertLess(abs(cone_midpoint(a, k)/exact-1), 2e-6)
        # Independent z=a*v, r=z*u parameterization; Jacobian r dr dz.
        n = 192
        for k in (-3, 0, 3):
            a = 3
            mid = [(i+0.5)/n for i in range(n)]
            result = math.pi*a**3/n**2 * math.fsum(
                v*v*u*math.exp(k*v*u) for v in mid for u in mid)
            self.assertLess(abs(result/cone_exact(a, k)-1), 2e-4)

    def test_budget_and_eligibility(self):
        for p in POLICIES:
            rng = random.Random(369)
            for t in range(36):
                chosen = select(p, t, rng)
                self.assertEqual(len(chosen), SELECTION)
                self.assertTrue(chosen <= mask(t%4))
            self.assertAlmostEqual(measure(p, "uniform")["capture"], 0.25)

    def test_workload_counterexamples(self):
        self.assertGreater(measure("inward", "inner")["capture"],
                           measure("outward", "inner")["capture"])
        self.assertGreater(measure("outward", "outer")["capture"],
                           measure("inward", "outer")["capture"])
        self.assertGreater(measure("gaussian", "local")["capture"],
                           measure("uniform", "local")["capture"])

    def test_adaptive_uses_previous_observation(self):
        rng = random.Random(369)
        first = select("adaptive", 0, rng)
        self.assertEqual(first, select("adaptive", 0, random.Random(99)))
        inner = select("adaptive", 1, rng, demand("inner", 0))
        outer = select("adaptive", 1, rng, demand("outer", 0))
        eligible = mask(1)
        self.assertNotEqual(inner, outer)
        for chosen, workload in ((inner, "inner"), (outer, "outer")):
            scores = demand(workload, 0)
            self.assertEqual(len(chosen), SELECTION)
            self.assertTrue(chosen <= eligible)
            self.assertGreaterEqual(min(scores[i] for i in chosen),
                                    max(scores[i] for i in eligible - chosen))
            # At equal score, the documented step-dependent tie order wins.
            for i in chosen:
                for j in eligible - chosen:
                    if scores[i] == scores[j]:
                        self.assertLess((i - 37) % 144, (j - 37) % 144)
            self.assertEqual(chosen, select("adaptive", 1, random.Random(99), scores))
        # Every shared pocket must lie on the tied selection boundary.
        inward, outward = demand("inner", 0), demand("outer", 0)
        for i in inner & outer:
            self.assertEqual(inward[i], min(inward[j] for j in inner))
            self.assertEqual(outward[i], min(outward[j] for j in outer))

    def test_adaptive_distinct_scores_partition(self):
        # With strictly ordered opposing observations, disjointness IS required.
        for t in range(4):
            eligible = mask(t)
            low = tuple(float(144-i) for i in range(144))
            high = tuple(float(i) for i in range(144))
            rng = random.Random(369)
            a = select("adaptive", t, rng, low)
            b = select("adaptive", t, rng, high)
            self.assertEqual(a, frozenset(sorted(eligible)[:SELECTION]))
            self.assertEqual(b, frozenset(sorted(eligible)[SELECTION:]))
            self.assertFalse(a & b)
            self.assertEqual(a | b, eligible)

    def test_refusals(self):
        for a,k in ((0,1),(-1,0),(7,0),(1,7),(1,float("nan")),(True,1)):
            with self.assertRaises(ValueError):
                cone_exact(a,k)
        with self.assertRaises(ValueError):
            cone_midpoint(1,1,0)
        with self.assertRaises(ValueError):
            select("adaptive",1,random.Random(1),[1])
        with self.assertRaises(ValueError):
            measure("uniform","missing")

    def test_evidence_replay(self):
        result = experiment()
        self.assertEqual(len(result["cone"]), 32)
        self.assertEqual(len(result["cases"]), 108)
        self.assertEqual(result, experiment())
        for case in result["cases"]:
            self.assertTrue(0 <= case["capture"] <= case["eligible_capture"] <= 1)
            self.assertEqual(case["active_slot_steps"], 1296)
            self.assertLessEqual(case["slot_loads"], 1296)

if __name__ == "__main__":
    unittest.main()

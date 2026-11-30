import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.activation_mesh import BUDGET, SIZE, POLICIES, mask, schedule, measure, experiment

class ActivationMeshTests(unittest.TestCase):
    def test_observed_rows(self):
        rows = ("100110011001", "110011001100", "011001100110", "001100110011")
        for r in range(12):
            self.assertEqual("".join("1" if 12*r+c in mask(0) else "0"
                                     for c in range(12)), rows[r//3])

    def test_rotation_invariants(self):
        for p in range(4):
            self.assertEqual(len(mask(p)), BUDGET)
            self.assertEqual(len(mask(p) & mask((p+1)%4)), 36)
            self.assertFalse(mask(p) & mask((p+2)%4))
        self.assertEqual(len(set.union(*(set(mask(p)) for p in range(4)))), SIZE)

    def test_equal_budget_and_replay(self):
        for p in POLICIES:
            a = list(schedule(p, 36))
            self.assertEqual(a, list(schedule(p, 36)))
            self.assertEqual(len(a), 36)
            self.assertTrue(all(len(x) == BUDGET for x in a))
            self.assertEqual(measure(p, "uniform")["hits"], 2592)

    def test_coverage_and_loads(self):
        expected = {"static": (72, 72), "rotating": (144, 1332),
                    "complement": (144, 2592)}
        for p, (coverage, loads) in expected.items():
            result = measure(p, "uniform")
            self.assertEqual((result["covered"], result["slot_loads"]), (coverage, loads))
        r = measure("rotating", "uniform")
        self.assertEqual((r["min_visits"], r["max_visits"]), (18, 18))

    def test_matched_and_counterexample(self):
        self.assertEqual(measure("rotating", "forward")["hits"], 2592)
        self.assertEqual(measure("rotating", "reverse")["hits"], 1296)
        self.assertEqual(measure("static", "fixed")["hits"], 2592)
        self.assertEqual(measure("rotating", "fixed")["hits"], 1296)

    def test_refusals(self):
        for phase in (-1, 4, True, 1.0):
            with self.assertRaises(ValueError):
                mask(phase)
        for policy, steps in (("missing", 1), ("static", 0), ("static", 4097)):
            with self.assertRaises(ValueError):
                list(schedule(policy, steps))
        with self.assertRaises(ValueError):
            measure("static", "missing")

    def test_experiment_shape(self):
        self.assertEqual(len(experiment()), 48)
        self.assertEqual(experiment(), experiment())

if __name__ == "__main__":
    unittest.main()

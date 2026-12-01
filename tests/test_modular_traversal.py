"""Exact traversal, exhaustive coverage, minimality and strict boundary controls."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.modular_traversal import atlas_size, period, position, OPERATORS
from scripts.modular_traversal_bridge import receive, MAX_REQUEST_BYTES
from scripts.modular_traversal_lab import experiment
from scripts.genesis_lab import canonical


class ModularTraversalTests(unittest.TestCase):
    def test_exhaustive_canonical_walks(self):
        for operator in OPERATORS:
            size, address, tick = 20736, 0, 0
            visited = bytearray(2592)
            while True:
                byte, bit = divmod(address, 8)
                self.assertFalse(visited[byte] & (1 << bit))
                visited[byte] |= 1 << bit
                row = position(4, "0", str(operator), str(tick))
                self.assertEqual(int(row["address"]), address)
                self.assertEqual(row["modular_displacement"], row["address"])
                tick += 1
                address = (address + operator) % size
                if address == 0:
                    break
                self.assertLess(tick, size)
            self.assertEqual(tick, period(4, str(operator)))
            self.assertEqual(tick, 576 if operator == 36 else 288 if operator == 72 else size)

    def test_minimal_period_across_all_bounded_depths(self):
        for depth in range(1, 65):
            size = atlas_size(depth)
            for operator in (*OPERATORS, 0, -36, 12, 2147483647):
                cycle = period(depth, str(operator))
                self.assertEqual((operator * cycle) % size, 0)
                if operator in (1, 37, -37, 73, -73):
                    self.assertEqual(cycle, size)
                for prime in (2, 3):
                    if cycle % prime == 0:
                        self.assertNotEqual((operator * (cycle // prime)) % size, 0)

    def test_huge_signed_indices_and_reverse_equivalence(self):
        for depth in (1, 4, 17, 64):
            size = atlas_size(depth)
            for operator in OPERATORS:
                for tick in (0, 1, 20736, 10**200 + 369, -(10**200 + 369)):
                    row = position(depth, str(size - 1), str(operator), str(tick))
                    self.assertEqual(int(row["address"]), (size - 1 + operator * tick) % size)
                    reverse = position(depth, row["address"], str(-operator), str(tick))
                    self.assertEqual(reverse["address"], str(size - 1))
                    self.assertEqual(position(depth, "0", str(operator), str(-tick))["address"],
                                     position(depth, "0", str(-operator), str(tick))["address"])

    def test_periodic_displacement_and_static_controls(self):
        for operator in OPERATORS:
            cycle = period(4, str(operator))
            a = position(4, "19", str(operator), "369")
            b = position(4, "19", str(operator), str(369 + cycle))
            self.assertEqual(a["address"], b["address"])
            self.assertEqual(a["modular_displacement"], b["modular_displacement"])
            self.assertNotEqual(a["tick"], b["tick"])
        self.assertEqual(period(64, "0"), 1)
        self.assertEqual(period(1, "36"), 1)
        self.assertEqual(period(2, "72"), 2)

    def test_strict_representations_and_bounds(self):
        for depth in (0, 65, True, 4.0, "4", None):
            with self.assertRaises(ValueError):
                position(depth, "0", "37", "0")
        for origin in ("00", "-0", "-1", "20736", 0, True, "0\n"):
            with self.assertRaises(ValueError):
                position(4, origin, "37", "0")
        for operator in ("+37", "-0", "37.0", "2147483648", "-2147483648", 37):
            with self.assertRaises(ValueError):
                position(4, "0", operator, "0")
        for tick in ("00", "-0", "+1", "1e9", "9" * 257, "-" + "9" * 257, 1):
            with self.assertRaises(ValueError):
                position(4, "0", "37", tick)
        self.assertEqual(position(64, "0", "37", "9" * 256)["tick"], "9" * 256)

    def test_bounded_atomic_receiver(self):
        request = dict(depth=4, origin="19", operator="37", tick="9" * 200)
        self.assertEqual(receive(canonical([request])), canonical([position(**request)]))
        for raw in (b" " * (MAX_REQUEST_BYTES + 1), canonical([request] * 129),
                    b'[{"depth":4,"depth":4,"origin":"0","operator":"37","tick":"0"}]',
                    canonical([request, dict(request, tick="bad")]),
                    canonical([dict(request, command="untrusted")])):
            with self.assertRaises(ValueError):
                receive(raw)

    def test_deterministic_corpus(self):
        first, second = experiment(), experiment()
        self.assertEqual(canonical(first), canonical(second))
        self.assertEqual(len(first["cases"]), 448)
        self.assertEqual(len(first["canonical_walks"]), 7)
        self.assertEqual(len(first["large_indices"]), 14)
        self.assertLess(len(canonical(first)), 512 * 1024)


if __name__ == "__main__":
    unittest.main()

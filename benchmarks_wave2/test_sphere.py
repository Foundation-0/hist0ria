"""Stereographic witnesses, matched budgets and independent controls."""

import sys
import unittest
from fractions import Fraction as Q
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sphere


class SphereTests(unittest.TestCase):
    def test_exact_geometry(self):
        sphere.verify_geometry()
        p, du, dv, scale = sphere.geometry(Q(1, 2), Q(0), -1)
        self.assertEqual(p, (Q(4, 5), 0, Q(-3, 5)))
        self.assertEqual(du, (Q(24, 25), 0, Q(32, 25)))
        self.assertEqual(dv, (0, Q(8, 5), 0))
        self.assertEqual(scale, Q(8, 5))

    def test_controls(self):
        for line in ("4 513 0 0 0 173394 1 .1", "4 480 0 0 3 1024 1 .1",
                     "4 480 2 1 1 173394 nan .1", "4 480 1 1 0 123 1 .1"):
            with self.assertRaisesRegex(ValueError, "invalid spherical"):
                sphere.parse(line)
        with self.assertRaisesRegex(ValueError, "incomplete"):
            sphere.parse("")
        self.assertFalse(sphere.gate({0: (2, 1), 1: (2, 2), 2: (3, 2)}))

    def test_fields_and_poles(self):
        rows = sphere.parse(sphere.run_c("sphere"))
        for k in sphere.POINTS:
            self.assertTrue(sphere.gate(rows[k, 1, 3]))
            self.assertGreater(rows[k, 1, 3][1][0], 100)
            self.assertLess(rows[k, 1, 3][2][0], .036)
            self.assertFalse(sphere.gate(rows[k, 0, 4]))
        for zone in (0, 1):
            for op in (0, 1, 2):
                for chart in range(3):
                    self.assertLess(rows[32, zone, op][chart][1], rows[4, zone, op][chart][1])
        self.assertAlmostEqual(rows[32, 0, 0][0][1], .00137021207687687, places=12)
        self.assertAlmostEqual(rows[32, 1, 2][2][0], .00825598343152, places=10)


if __name__ == "__main__":
    unittest.main()

"""Exact continuants, polynomial exchange, accuracy checks and gate controls."""

from decimal import Decimal as D
from fractions import Fraction as F
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import activations as a


class ActivationTests(unittest.TestCase):
    def test_continuants(self):
        # Three odd denominators give tanh(x) ~ x (15+z)/(15+6z).
        self.assertEqual(a.collapse([(i, 0, 0, 1) for i in (1, 3, 5)]),
                         ([15, 6], [15, 1]))
        for bits in a.TARGETS:
            nodes, b, p, q, g, h, lap, den, _, _, th, td = a.fractions(bits)
            self.assertEqual(p[0], q[0])
            self.assertEqual((q[1]-p[1])/p[0], -F(1, 3))
            self.assertEqual((h[1]-g[1])/g[0], F(2, 3))
            self.assertEqual((lap[-2]-den[-2])/lap[-1], F(1, 2))
            x = F(5, 7)
            value = b[-1]
            for y, c in zip(reversed(nodes), reversed(b[:-1])):
                value = c+(x-y)/value
            self.assertEqual(value*a.polynomial(td, x), a.polynomial(th, x))
            self.assertNotEqual(value*a.polynomial(td, x), a.polynomial(th, x)+1)

    def test_minimax(self):
        xs = [D(i)*2/a.SAMPLES-1 for i in range(a.SAMPLES+1)]
        self.assertEqual(a.remez([x*x for x in xs], 1), [D("0.5"), D(0)])

    def test_gate(self):
        row = {m: {"max_abs": 1e-13, "ns": 10} for m in a.METHODS}
        row["pade"].update(ns=9, max_abs=1e-7)
        self.assertEqual(a.gate(row, 32), "WIN Padé")
        self.assertEqual(a.gate(row, 64), "OBSTRUCTION")
        row["estrin"]["ns"] = 9.1
        self.assertEqual(a.gate(row, 32), "OBSTRUCTION")

    def test_c(self):
        rows = a.measure(quick=True)["rows"]
        for key, row in rows.items():
            for name, v in row.items():
                with self.subTest(key=key, method=name):
                    self.assertLessEqual(v["max_abs"], a.TARGETS[int(key.split()[1])])
                    if key.endswith("tail"):
                        whole = rows[key.replace("tail", "all")][name]
                        self.assertLessEqual(v["max_abs"], whole["max_abs"])
                        self.assertLessEqual(v["max_ulp"], whole["max_ulp"])


if __name__ == "__main__":
    unittest.main()

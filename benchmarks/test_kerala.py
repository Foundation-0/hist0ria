import unittest
from fractions import Fraction as Q

import kerala


class Meter:
    """Count operations in the actual evaluation path."""

    def __init__(self):
        self.add = self.mul = self.div = 0

    def __add__(self, other):
        self.add += 1
        return self

    def __mul__(self, other):
        self.mul += 1
        return self

    def __truediv__(self, other):
        self.div += 1
        return self


class KeralaTests(unittest.TestCase):
    def test_signed_correction(self):
        r = kerala.correction
        self.assertEqual(r(3), Q(10, 123))
        self.assertEqual(sum(kerala.TABLES["kerala"]), Q(161, 205))
        for k in range(1, 9):
            defect = Q(1, 2 * k + 1) - r(k) - r(k + 1)
            d = (2 * k + 1) * k * (k + 1) * (4 * k**2 + 5) * (4 * (k + 1)**2 + 5)
            self.assertEqual(d * defect, -9)

    def test_oracle(self):
        self.assertEqual(kerala.oracle(0), (0, 0))
        with self.assertRaises(ValueError):
            kerala.oracle(Q(101, 100))
        # Machin's formula checks the endpoint with a different angle reduction.
        a, b = kerala.small_atan(Q(1, 5))
        c, d = kerala.small_atan(Q(1, 239))
        lo, hi = kerala.oracle(1)
        self.assertLessEqual(lo, 4 * a - d)
        self.assertLessEqual(4 * b - c, hi)
        self.assertLess(hi - lo, Q(1, 10**30))
        self.assertEqual(kerala.oracle(Q(1, 2)), kerala.HALF)

    def test_chebyshev_conversion(self):
        coeffs = kerala.TABLES["chebyshev"]
        self.assertTrue(all(Q(float(c)) == c for c in coeffs))
        for i in range(17):
            x = Q(i, 16)
            t = [Q(1), x]
            for _ in range(6):
                t.append(2 * x * t[-1] - t[-2])
            direct = sum(2 * (-1)**j * kerala.RHO**k * t[k] / k
                         for j, k in enumerate((1, 3, 5, 7)))
            y = kerala.evaluate("chebyshev", coeffs, x)
            self.assertLessEqual(abs(y - direct), Q(4, 2**53))

    def test_cost_and_separation(self):
        result = kerala.run()
        self.assertEqual(result["verdict"], "OBSTRUCTION")
        self.assertTrue(result["endpoint_wins"])
        methods = result["methods"]
        for name, coeffs in kerala.TABLES.items():
            probe = Meter()
            kerala.evaluate(name, (probe,) * len(coeffs), probe)
            self.assertEqual(probe.add + probe.mul + probe.div, methods[name]["flops"])
            self.assertEqual(probe.div, methods[name]["divisions"])
        for kind in ("rational", "float64"):
            candidate = methods["kerala"][kind]
            self.assertEqual(candidate["argmax"], "223/256")
            self.assertLess(candidate["max_abs"][1], methods["raw6"][kind]["max_abs"][0])
        proof = result["continuous_rational"]
        self.assertLess(proof["chebyshev_max_abs_upper"], 0.0001)
        self.assertLess(proof["pade_max_abs"][1], 0.0011)
        self.assertGreater(proof["kerala_at_witness_abs"][0], 0.0035)
        self.assertGreater(proof["kerala_max_abs"][0], methods["kerala"]["rational"]["max_abs"][1])

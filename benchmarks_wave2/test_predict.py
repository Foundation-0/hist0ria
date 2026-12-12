"""Exercise the packet format, predictor calibration and controls."""

from fractions import Fraction
from math import cos, sin, sqrt
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import predict as p


class TestPredict(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = p.check_fixture()
        cls.rows = p.measurements("--check")

    def test_white_and_innovations(self):
        rho = Fraction(19, 20)
        for b, denominator in zip((2, 3, 4), (16, 64, 256)):
            self.assertEqual(p.floor_mse(0, b), Fraction(1, denominator))
            self.assertEqual(p.floor_mse(rho, b), Fraction(39, 400*denominator))
            self.assertLess(self.rows[0, 0, b, "Delta"][0], self.rows[0, 0, b, "RTN"][0])
            for rope, name in enumerate(("AR1", "RoPE")):
                snr = self.rows[95, rope, b, name][0]
                for baseline in ("RTN", "Had", "Open"):
                    self.assertGreater(snr - self.rows[95, rope, b, baseline][0], 3)
            self.assertGreater(self.rows[95, 1, b, "RoPE"][0], self.rows[95, 1, b, "AR1"][0])

    def test_normal_equations(self):
        rho = 0.95
        for b in (2, 3, 4):
            cold, step, weights = self.fixture[b, "RoPE"][2]
            self.assertEqual(weights, [rho])
            c = p.gaussian_error(b, cold)
            for delta in (0.0001, -0.0001):
                self.assertGreater(p.gaussian_error(b, cold + delta), c)
            distortion = c * (1 - rho*rho) / (1 - c*rho*rho)
            self.assertAlmostEqual((step / cold)**2, distortion / c, places=11)
            r = p.modeled_crossover(c)
            self.assertAlmostEqual((1 - c*r*r)/(1 - r*r), 10**0.3)
            for k in (2, 4):
                _, step, w = self.fixture[b, f"LPC{k}"][2]
                self.assertEqual(len(w), k)
                self.assertTrue(all(weight > 0 for weight in w))
                for i in range(k):
                    estimate = sum(rho**abs(i-j) * w[j] for j in range(k))
                    self.assertAlmostEqual(estimate + distortion*w[i], rho**(i+1), places=11)
                explained = sum(rho**(j+1) * w[j] for j in range(k))
                self.assertAlmostEqual((step / cold)**2, 1 - explained, places=11)

    def test_drift_and_packing(self):
        # On zero input every open-loop delta encodes +1/2, even after drift.
        source = [[0] * p.D for _ in range(12)]
        args = (2, 1, 1, [1], False)
        encoded, drift = p.codec(source, "Open", *args)
        _, closed = p.codec(source, "Delta", *args)
        self.assertEqual(encoded, bytes([0xaa]) * (len(source)*p.D//4))
        self.assertEqual([row[0] for row in drift], [(i+1)/2 for i in range(len(source))])
        self.assertEqual([row[0] for row in closed], [0.5, 0.0] * 6)

    def test_transforms(self):
        basis = [0] * p.D
        basis[7] = 1
        expected = [(-1)**((j & 7).bit_count()) / sqrt(p.D) for j in range(p.D)]
        self.assertEqual(p.hadamard(basis), expected)
        row = [cos(2), sin(2)] + [0] * (p.D-2)
        advanced = p.forecast([row, row], 2, [0, 1], True)
        self.assertAlmostEqual(advanced[0], cos(4))
        self.assertAlmostEqual(advanced[1], sin(4))

    def test_crossover(self):
        below = Fraction(1995262314968879601, 10**18)
        above = below + Fraction(1, 10**18)
        self.assertEqual(float(below), float(above))
        self.assertEqual(p.crossover([1, below, above, below, 2]), (2, 1))
        self.assertEqual(p.crossover([1, below]), (None, 0))


if __name__ == "__main__":
    unittest.main()

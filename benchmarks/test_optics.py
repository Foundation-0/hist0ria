import math
import unittest
from fractions import Fraction
from itertools import product

import optics


class OpticsTests(unittest.TestCase):
    def test_exact_fold_and_trigonometric_path(self):
        for p in optics.PERCENT:
            n = Fraction(p, 75)
            turn, center = optics.fold(n)
            self.assertEqual(9 * (1 - turn), n**2 - turn)
            k = optics.channel(turn.numerator, turn.denominator, n, center, 1024)
            self.assertEqual(k, 0)
            for x in range(1, 102):
                i = math.asin(math.sqrt(x / 101))
                r = math.asin(math.sin(i) / n)
                q = 1024 * (math.cos(2 * i - 6 * r) - float(center))
                self.assertEqual(optics.channel(x, 101, n, center, 1024), math.floor(q))

    def test_equal_ray_count_and_area(self):
        for p in optics.PERCENT:
            turn, _ = optics.fold(Fraction(p, 75))
            for adaptive in (False, True):
                cells = list(optics.angular_cells(turn, adaptive))
                self.assertEqual(len(cells), 128)
                left = 0
                for x, weight in cells:
                    self.assertTrue(left < x < left + weight)
                    left += weight
                self.assertEqual(left, optics.UNIT)

    def test_oracle_against_closed_form_cumulative_areas(self):
        # The kth threshold cuts out [1/2 - k/32, 1/2 + k/32] in sin²(i').
        def detector(a, b):
            return 16 * abs(2 * a - b) // b

        edges = list(optics.crossings(Fraction(1, 2), detector))
        for slope in optics.PERCENT:
            def inverse(j):
                return Fraction(10000 * j, 10000 * j + slope**2 * (32 - j))

            prev = 0
            for k, (lo, hi) in enumerate(optics.reference(edges, slope), 1):
                area = (inverse(16 + k) - inverse(16 - k)) * optics.UNIT
                self.assertTrue(lo <= area - prev <= hi)
                self.assertLessEqual(hi - lo, 12)
                prev = area
            self.assertEqual(prev, optics.UNIT)

    def test_independent_jitter_by_exhaustion(self):
        def detector(a, b):
            return 16 * a // b

        cells = [(optics.UNIT // 2, 3), (optics.UNIT // 3, 5)]
        bins, variance = optics.histograms(cells, detector)
        predicted = sum(sum(row)**2 for row in zip(*bins)) + variance
        rays = [optics.histograms([cell], detector)[0] for cell in cells]
        actual = sum((x + y)**2 for a, b in product(*rays) for x, y in zip(a, b))
        self.assertEqual(predicted, actual)

    def test_window_and_full_field(self):
        result = optics.run()
        self.assertEqual(result["verdict"], "WIN")
        self.assertEqual(result["sweep_points"], 121)
        self.assertEqual(result["fold_window"]["sweep_points_passing"], 109)
        for key in ("mean", "worst", "independent_ray_jitter"):
            local = result["fold_window"][key]
            control = result["full_field_control"][key]
            self.assertLess(local["adaptive_mse"][1], 0.85 * local["uniform_mse"][0])
            self.assertGreater(control["adaptive_mse"][0], control["uniform_mse"][1])

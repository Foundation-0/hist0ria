import unittest
from fractions import Fraction as Q
from itertools import product

import nomography as nom


class ChartTests(unittest.TestCase):
    def test_alignment_and_projective_invariance(self):
        grid = [Q(i, 7) for i in range(8)]
        for name, x, y in product(nom.LAWS, grid, grid):
            w = nom.law(name, x, y)
            ab = nom.rows(name, x, y, nom.profile(name, x), nom.profile(name, y))
            for matrix in (nom.IDENTITY, nom.H, ((1, 2, 0), (0, 1, 1), (1, 0, 0))):
                self.assertEqual(nom.readout(*ab, matrix), w)
                for z in (w, w+1):
                    rows = (*ab, (1, z, 0))
                    det = nom.determinant(rows)
                    self.assertEqual(det == 0, z == w)
                    self.assertEqual(nom.determinant([nom.transform(r, matrix) for r in rows]),
                                     det * nom.determinant(matrix))
        with self.assertRaises(ArithmeticError):
            nom.readout((1, 0, 0), (1, 0, 0))

    def test_spline_interpolates_and_reproduces_cubics(self):
        for size in (4, 5, 16, 64):
            def f(x):
                return x**3-3*x*x+7*x-1
            samples = [f(i/(size-1)) for i in range(size)]
            coefs = nom.spline(samples)
            for j in range(75):
                x = j/74
                self.assertAlmostEqual(nom.combine(coefs, x, size), f(x), places=12)
            samples = [float(i % 3) for i in range(size)]
            coefs = nom.spline(samples)
            for i, y in enumerate(samples):
                self.assertAlmostEqual(nom.combine(coefs, i/(size-1), size), y, places=12)

    def test_control(self):
        proof = nom.obstruction()
        self.assertEqual(proof, {"minor": "81/256", "forced": [2, 2, 1], "actual": 3})
        # Interpolation succeeds where collinearity is impossible.
        _, evaluate = nom.grid_table("control", 4, 4, True)
        for x, y in product((0., .25, .5, .75, 1.), repeat=2):
            self.assertAlmostEqual(evaluate(x, y), nom.law("control", x, y), places=12)

    def test_budget_and_accuracy(self):
        for name in nom.LAWS:
            queries = [(float(x), float(y), nom.law(name, x, y))
                       for x, y in list(nom.points())[::32]]
            case = nom.compare(name, queries, 4096)
            self.assertTrue(case["pass"])
            self.assertGreaterEqual(case["ratio"], 5)
            self.assertTrue(any(k.startswith("linear_") for k in case["grids"]))
            self.assertTrue(any(k.startswith("cubic_") for k in case["grids"]))
            with self.assertRaises(ArithmeticError):
                nom.score(nom.chart(name, 511), 4096, queries)

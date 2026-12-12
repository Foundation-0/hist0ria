"""Independent rational witnesses, exchange extrema and dense matrix controls."""

import math
import subprocess
import sys
import unittest
from fractions import Fraction as F
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import matrix as m
from support import compile_c, run_c
import numpy as np


def coefficients(ell, d):
    header, *rows = run_c("matrix", "map", str(ell), str(d)).splitlines()
    return tuple(map(float, header.split())), np.array([r.split() for r in rows], float)


class MatrixTests(unittest.TestCase):
    def test_rational_witness(self):
        ell = F(1, 4)
        xs = [ell, F(1, 2), F(1)]
        # A pole at ell gives equal endpoint values and a peak at sqrt(ell).
        values = [F(10, 9)*x/(x*x+ell) for x in xs]
        self.assertEqual(values, [F(8, 9), F(10, 9), F(8, 9)])
        self.assertNotEqual(ell/(ell**2+ell+1), 1/(2+ell))
        (lo, hi, lead), terms = coefficients(float(ell), 2)
        np.testing.assert_allclose([lo, hi, lead, *terms[0]], [8/9, 10/9, 0, .25, 10/9],
                                   rtol=2e-15, atol=0)

    def test_equioscillation(self):
        x = np.geomspace(1e-6, 1, 50001)
        for d in (6, 10, 11):
            (lo, hi, lead), terms = coefficients(1e-6, d)
            self.assertEqual(lead > 0, d % 2 == 1)
            self.assertTrue((terms > 0).all())
            y = x*(lead + sum(w/(x*x+p) for p, w in terms))
            turns = np.flatnonzero(np.diff(np.sign(np.diff(y))))+1
            self.assertEqual(len(turns), d-1)
            np.testing.assert_allclose(y[[0, *turns, -1]],
                                       [lo if j % 2 == 0 else hi for j in range(d+1)],
                                       rtol=0, atol=2e-8)

    def test_minimax(self):
        for lo in (1e-6, 0.1, 0.8):
            (a, b, c), error = m.quintic(lo, 1)
            q, r = np.sqrt(sorted(np.roots([5*c, 3*b, a])))
            x = np.array([lo, q, r, 1])
            self.assertTrue((np.diff(x) > 0).all())
            np.testing.assert_allclose(1-x*(a+x*x*(b+x*x*c)),
                                       [error, -error, error, -error], atol=3e-14, rtol=0)

    def test_rejections(self):
        with self.assertRaises(ValueError):
            m.quintic(0, 1)
        with self.assertRaises(ValueError):
            m.oracle("white", np.diag([1, -1]))
        for ell, degree in (("0", "4"), ("nan", "4"), ("1", "17")):
            proc = subprocess.run([compile_c("matrix"), "map", ell, degree],
                                  capture_output=True, text=True)
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("invalid matrix case", proc.stderr)

    def test_dense(self):
        for task in m.TASKS:
            for k in (10, 10000, 1000000):
                a = m.fixture(task, 16, k)
                self.assertAlmostEqual(np.linalg.cond(a)/k, 1, places=8)
                ref = m.oracle(task, a)
                polar = task == "polar"
                rows = m.trace(task, a, ref, 1/k if polar else 1/math.sqrt(k))
                self.assertEqual(set(rows), {"NS", "PE", "Z2", "Z4", "Z6", "Z8", "Z10", "Z11"})
                for name, readings in rows.items():
                    if name in ("NS", "PE", "Z10", "Z11"):
                        self.assertLess(readings[-1][m.DISTANCE], 2e-9)
                    for step, gemm, chol, qr, *_ in readings:
                        if name.startswith("Z"):
                            self.assertEqual(chol+qr, step*(int(name[1:])//2))
                            self.assertEqual(gemm, step+qr if polar else 3*(step-1))
                        else:
                            self.assertEqual(chol+qr, 0)
                            self.assertEqual(gemm, (2*step if polar else 3*(step-1))
                                             + (step if name == "PE" else 0))
                if polar and k == 1000000:
                    self.assertGreater(rows["Z10"][0][m.QR], 0)
                x = a @ ((3*np.eye(16) - a.T@a)/2) if polar else (3*np.eye(16)-a)/2
                dist = np.linalg.norm(x-ref)/np.linalg.norm(ref)
                self.assertAlmostEqual(rows["NS"][0][m.DISTANCE], dist)

    def test_strict_target_and_margin(self):
        row = [1, 1, 0, 0, 1e-6, 1e-6, 10.]
        case = dict(task="polar", oracle_ms=12,
                    methods={k: rowlist for k, rowlist in
                             (("NS", [row]), ("PE", [row]), ("Z4", [[*row[:-1], 9.]]))})
        self.assertTrue(m.phase(case, 1e-3)[-1])
        self.assertFalse(m.phase(case, 1e-6)[-1])
        case["oracle_ms"] = 9.1
        self.assertFalse(m.phase(case, 1e-3)[-1])


if __name__ == "__main__":
    unittest.main()

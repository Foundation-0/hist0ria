import math
import unittest
from unittest.mock import patch

import rns


class ResidueTests(unittest.TestCase):
    def test_attainable_interval(self):
        for k in range(2, 9):
            for limit in range(1, 9):
                edge = (k-1) * limit**2
                for value in range(-edge, edge+1):
                    a, b = rns.dot_witness(value, k, limit)
                    self.assertEqual((len(a), len(b)), (k, k))
                    self.assertLessEqual(max(map(abs, a+b)), limit)
                    self.assertEqual(sum(x*y for x, y in zip(a, b)), value)

    def test_alias_in_the_actual_gemm(self):
        for bits, mod in rns.MODULI.items():
            for k in rns.DEPTHS:
                cert = rns.certificate(bits, k)
                job, oracle = rns.workload(bits, k, n=6)
                self.assertEqual(max(map(abs, oracle)), cert["bound"])
                self.assertEqual(cert["bound"].bit_length()+1, bits)
                self.assertLess(cert["fewer_lane_ceiling"], cert["reachable"])
                x, y = oracle[-job.n-2], oracle[-1]
                self.assertEqual([x, y], cert["alias"])
                self.assertEqual(y-x, math.prod(mod[:-1]))
                self.assertTrue(all(x % m == y % m for m in mod[:-1]))
                self.assertNotEqual(x % mod[-1], y % mod[-1])

    def test_reject_unsound_plans(self):
        prefix = rns.MODULI[128][:-1]
        with patch.dict(rns.MODULI, {128: prefix + (prefix[0],)}):
            with self.assertRaises(ValueError):
                rns.certificate(128, 6)
        with patch.dict(rns.MODULI, {128: prefix + (3,)}):
            with self.assertRaises(OverflowError):
                rns.certificate(128, 6)

    def test_native_and_portable_kernels(self):
        for flags in ((), ("-U__SIZEOF_INT128__",)):
            with rns.compiled(*flags) as repeat:
                for bits, mod in rns.MODULI.items():
                    for k in rns.DEPTHS:
                        job, oracle = rns.workload(bits, k, n=9)
                        rns.verify(repeat, job, oracle)
                    # Exercise both sides of the signed decoding boundary.
                    m = math.prod(mod)
                    values = [0, -1, 1, m//2, m//2+1-m, -(m//2)+1]
                    for q, value in enumerate(values):
                        for lane, p in enumerate(mod):
                            job.residue[q*len(mod)+lane] = value % p
                    repeat(job, rns.MODES.index("crt"), 1)
                    self.assertEqual([job.output[i].signed() for i in range(len(values))],
                                     values)

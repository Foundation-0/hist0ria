"""Arithmetic witnesses, numerical controls and speed-independent decision tests."""

import math
import struct
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lns
from support import compile_c


class LogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = lns.measure(quick=True)

    def test_decimals(self):
        lns.verify_row(3, 43, 300043)
        for bad in ((3, 44, 300044), (4, 4, 400005), (5, 1, 500001)):
            with self.assertRaises(ArithmeticError):
                lns.verify_row(*bad)

    def test_bad_table_and_overflow(self):
        with self.assertRaisesRegex(ValueError, "table size"):
            lns.parse("method L16-4 4097")
        result = subprocess.run([compile_c("lns"), "--overflow"], capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b"invalid log-number calculation", result.stderr)

    def test_extreme_rows(self):
        for name in ("FP16", "BF16", "FP32", "poly"):
            t = self.data[name]["tail"]
            self.assertIsNone(t["log700"])
            self.assertEqual(t["log100"] is None, name in ("FP16", "BF16"))
        for name in lns.LNS:
            # All the other probabilities are below the table cutoff.
            # Compute directly from each ideal code, independently of the C tree.
            scale = 32 if name.startswith("L16") else 2**20
            unit = math.log(2)/scale
            for n in (100, 700):
                y = round(-n/unit)*unit
                expected, = struct.unpack("f", struct.pack("f", y))
                self.assertEqual(self.data[name]["tail"][f"log{n}"], expected)

    def test_paths(self):
        for key in lns.PATHS:
            for name in ("FP32", "FP16", "BF16"):
                self.assertEqual(self.data[name][key]["zeros"], 64)
                self.assertFalse(lns.qualifies(key, self.data[name][key]))
            for name in ("logFP32", "scaled", "L32-16"):
                self.assertEqual(self.data[name][key]["zeros"], 0)
                self.assertTrue(lns.qualifies(key, self.data[name][key]))
        self.assertLess(self.data["L32-16"]["forward"]["error"],
                        self.data["L32-4"]["forward"]["error"])
        # Viterbi uses integer maxima and products, hence no table dependence.
        self.assertEqual(self.data["L32-4"]["viterbi"], self.data["L32-16"]["viterbi"])

    def test_mass_and_dots(self):
        for name in ("FP32", "L32-4", "L32-8", "L32-16"):
            for kind in (*lns.LENGTHS, "gemv"):
                self.assertTrue(lns.qualifies(kind, self.data[name][kind]))
        self.assertLess(self.data["FP32"]["gemv"]["error"], 1e-6)
        self.assertLess(self.data["L32-16"]["2048"]["kl"], 1e-12)
        self.assertGreater(self.data["L16-16"]["2048"]["mass"], 0.01)

    def test_gate(self):
        x = {"kl": 1e-8, "mass": 1e-6, "attention": 1e-6, "ns": 9}
        data = {m: {"64": dict(x, ns=10)} for m in lns.BASE}
        data["trial"] = {"64": x}
        self.assertTrue(lns.gate(data, "trial", "64"))
        x["mass"] = 1e-2
        self.assertFalse(lns.gate(data, "trial", "64"))
        x.update(mass=1e-6, ns=9.6)
        self.assertFalse(lns.gate(data, "trial", "64"))


if __name__ == "__main__":
    unittest.main()

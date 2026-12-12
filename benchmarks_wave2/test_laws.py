"""Witness, accuracy and accounting checks independent of clock speed."""

import sys
import unittest
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import laws
from oracles import certify_probe, verify_structure


class LawTests(unittest.TestCase):
    def test_structure(self):
        self.assertEqual(verify_structure(), Fraction(68, 19683))

    def test_refuse_bad_root(self):
        certify_probe("kepler 0 0.5 0.5")
        with self.assertRaises(ArithmeticError):
            certify_probe("kepler 0.9 0.5 0.5")

    def test_gate(self):
        row = dict.fromkeys(laws.GRIDS, laws.Reading(1e-3, 1))
        row.update(dict.fromkeys(laws.CHARTS, laws.Reading(1e-10, 9)))
        row.update(dict.fromkeys(laws.SOLVERS, laws.Reading(1e-14, 10)))
        self.assertTrue(laws.gate(row, 9))
        self.assertFalse(laws.gate(row, 9, raw=True))
        self.assertFalse(laws.gate(row, 12))
        row["bicubic"] = laws.Reading(5e-10, 8)
        self.assertFalse(laws.gate(row, 9))
        row["bicubic"] = laws.Reading(1e-11, 15)
        self.assertFalse(laws.gate(row, 9))

    def test_refuse_bad_payload(self):
        with self.assertRaisesRegex(ValueError, "invalid measurement"):
            laws.parse("kepler 4 bicubic 4104 0.01 3")

    def test_c(self):
        results = laws.run(quick=True)
        for (law, size), row in results.items():
            with self.subTest(law=law, size=size):
                if law == "control":
                    self.assertFalse(laws.gate(row, 6))
                else:
                    for k in laws.TARGETS:
                        self.assertLessEqual(row[f"pgl{k}"].error, 10**-k)
                    self.assertLess(row["pgl12"].error, row["bicubic"].error)


if __name__ == "__main__":
    unittest.main()

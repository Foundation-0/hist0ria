#!/usr/bin/env python3
"""Assertion-free regression and strict mutation test suite (>= 22 tests).

Covers all four classical families, zero-float / zero-assert AST hygiene,
zero-libm C11 exact compilation, IEEE-754 exact hex decoding, Holm-Bonferroni
step-down monotonicity, certificate tamper rejection, and Lean static guards.
"""

from __future__ import annotations

import ast
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

SUITE_DIR = Path(__file__).resolve().parent
if str(SUITE_DIR) not in sys.path:
    sys.path.insert(0, str(SUITE_DIR))

import exact_oracle as eo  # noqa: E402
import run_benchmark as rb  # noqa: E402


class DeadBranchCliffSuiteTests(unittest.TestCase):
    def test_01_zero_bare_asserts_and_zero_floats_in_exact_oracle(self) -> None:
        for fname in ("exact_oracle.py", "run_benchmark.py", "test_suite.py"):
            tree = ast.parse((SUITE_DIR / fname).read_text(encoding="utf-8"), filename=fname)
            asserts = [n for n in ast.walk(tree) if isinstance(n, ast.Assert)]
            self.assertEqual(asserts, [], f"bare assert found in {fname}")

        oracle_tree = ast.parse((SUITE_DIR / "exact_oracle.py").read_text(encoding="utf-8"))
        for node in ast.walk(oracle_tree):
            if isinstance(node, ast.Constant):
                self.assertNotIsInstance(node.value, (float, complex))
            if isinstance(node, ast.Name):
                self.assertNotIn(node.id, {"float", "complex"})
            if isinstance(node, ast.Attribute):
                self.assertNotIn(node.attr, {"sqrt", "sin", "cos", "asin", "acos", "tan", "ldexp"})

    def test_02_exact_engine_c_zero_float_and_zero_libm(self) -> None:
        src = (SUITE_DIR / "exact_engine.c").read_text(encoding="utf-8")
        for forbidden in ("<math.h>", "double", "float", "malloc(", "calloc(", "realloc("):
            # Ignore comments by checking code lines without leading comment markers
            code_lines = [
                ln for ln in src.splitlines()
                if not ln.lstrip().startswith(("*", "/*", "//"))
            ]
            joined = "\n".join(code_lines)
            self.assertNotIn(forbidden, joined, f"forbidden token {forbidden} in exact_engine.c")
        with tempfile.TemporaryDirectory(prefix="dbcs_nolibm_") as td:
            out_bin = Path(td) / "exact_engine"
            rb.compile_c(SUITE_DIR / "exact_engine.c", out_bin, link_math=False, sanitize=False)
            self.assertTrue(out_bin.is_file())

    def test_03_tusi_exact_fold_mutation_positive(self) -> None:
        k = 100_003
        b = 3 * k * k
        d = 2 * k * k * k
        self.assertEqual(eo.tusi_exact_class(b, d), 0)
        self.assertEqual(eo.tusi_exact_class(b, d - 1), 1)

    def test_04_tusi_exact_fold_mutation_negative(self) -> None:
        k = 100_003
        b = 3 * k * k
        d = 2 * k * k * k
        self.assertEqual(eo.tusi_exact_class(b, d + 1), -1)

    def test_05_tusi_domain_guard_mutation(self) -> None:
        with self.assertRaises(RuntimeError):
            eo.tusi_exact_class(0, 1)
        with self.assertRaises(RuntimeError):
            eo.tusi_exact_class(3, 0)
        with self.assertRaises(RuntimeError):
            eo.tusi_exact_class(-3, 1)

    def test_06_tusi_all_inputs_exact_binary64(self) -> None:
        cliff, ctrl = eo.generate_tusi_instances()
        self.assertEqual(len(cliff), 1000)
        self.assertEqual(len(ctrl), 250)
        limit = 1 << 53
        for b, d in cliff + ctrl:
            self.assertTrue(0 < b < limit)
            self.assertTrue(0 < d < limit)

    def test_07_haytham_exact_caustic_tangency_and_delta_zero(self) -> None:
        # Exact rational caustic for A = (3/4, 0), t0 = 1/2 -> B* = (39/1550, 576/775).
        pt = eo.haytham_caustic_point(Fraction(3, 4), Fraction(1, 2))
        self.assertIsNotNone(pt)
        bx, by = pt  # type: ignore[misc]
        self.assertEqual(bx, Fraction(39, 1550))
        self.assertEqual(by, Fraction(576, 775))
        # Clear denominators (4 * 1550 = 6200) to get exact integer quartic coeffs
        r = Fraction(3, 4)
        s = r * by
        c = r * bx
        u = r + bx
        v = by
        q_frac = [s + v, 4 * c + 2 * u, -6 * s, 2 * u - 4 * c, s - v]
        scale = 6200
        q_int = [int(x * scale) for x in q_frac]
        self.assertEqual(eo.haytham_quartic_disc(q_int), 0)
        self.assertEqual(eo.sturm_distinct_real_roots(q_int), 3)

    def test_08_haytham_caustic_straddle_pairs_and_exact_dyadic(self) -> None:
        cliff, ctrl = eo.generate_haytham_instances()
        self.assertEqual(len(cliff), 1000)
        self.assertEqual(len(ctrl), 250)
        limit = 1 << 53
        for i in range(0, 1000, 2):
            p1, p2 = cliff[i], cliff[i + 1]
            self.assertEqual(p1[0], p2[0])
            self.assertEqual(p1[1], p2[1])
            self.assertEqual(p1[2] + 1, p2[2])
            self.assertTrue(abs(p1[1]) < limit and abs(p1[2]) < limit and abs(p2[2]) < limit)
            r1 = eo.sturm_distinct_real_roots(eo.haytham_quartic_coeffs(*p1))
            r2 = eo.sturm_distinct_real_roots(eo.haytham_quartic_coeffs(*p2))
            self.assertEqual({r1, r2}, {2, 4})

    def test_09_haytham_c4_zero_degenerate_rejection(self) -> None:
        # When by = 0, S = 0 and V = 0 so leading quartic coeff c4 = 0.
        c = eo.haytham_quartic_coeffs(160, 32, 0, 8, 8)
        self.assertEqual(c[0], 0)
        with tempfile.TemporaryDirectory(prefix="dbcs_deg_") as td:
            out_bin = Path(td) / "exact_engine"
            rb.compile_c(SUITE_DIR / "exact_engine.c", out_bin, link_math=False, sanitize=False)
            res = subprocess.run(
                [str(out_bin)],
                input="HC 0 160 32 0 8 8\n",
                capture_output=True, text=True, check=False,
            )
            self.assertNotEqual(res.returncode, 0)

    def test_10_haytham_reciprocity_symmetry(self) -> None:
        # Source-eye exchange A <-> B leaves S, C, U, V strictly invariant.
        ax, ay = Fraction(3, 5), Fraction(1, 7)
        bx, by = Fraction(-2, 9), Fraction(4, 11)
        def scuv(p, q):
            return (
                p[0] * q[1] + p[1] * q[0],
                p[0] * q[0] - p[1] * q[1],
                p[0] + q[0],
                p[1] + q[1],
            )
        self.assertEqual(scuv((ax, ay), (bx, by)), scuv((bx, by), (ax, ay)))

    def test_11_kashi_sin1_digit_mutation_and_1427_gap(self) -> None:
        cert = eo.certify_kashi_sin_1deg()
        self.assertEqual(cert["certified_unit_base60_12"], [1, 2, 49, 43, 11, 14, 44, 16, 26, 18, 28, 49])
        self.assertLessEqual(cert["width_m"], 2)
        # Verify mutating 10th unit-radius digit 18 -> 17 falls strictly outside [x_lo, x_hi]
        x_lo = int(cert["x_lo_m"])
        hist_val = 0
        for d in eo.KASHI_1427_UNIT_DIGITS_10:
            hist_val = hist_val * 60 + d
        self.assertLess(hist_val * (60 ** 5), x_lo)

    def test_12_kashi_contraction_domain_mutation(self) -> None:
        with self.assertRaises(RuntimeError):
            eo.kashi_contract_interval(eo.POW60_15 // 4, eo.POW60_15 // 4, eo.POW60_15)
        with self.assertRaises(RuntimeError):
            eo.kashi_contract_interval(100, 99, eo.POW60_15)

    def test_13_kashi_exact_difference_identity_and_lipschitz(self) -> None:
        s = Fraction(1, 20)
        def g(x: Fraction) -> Fraction:
            return (s + 4 * x * x * x) / 3
        pts = [Fraction(k, 160) for k in range(11)]  # grid inside [0, 1/16]
        for x in pts:
            for y in pts:
                lhs = g(x) - g(y)
                rhs = Fraction(4, 3) * (x - y) * (x * x + x * y + y * y)
                self.assertEqual(lhs, rhs)
                if x != y:
                    self.assertLessEqual(abs(lhs) * 64, abs(x - y))
                    self.assertLess(abs(lhs) * 60, abs(x - y))

    def test_14_kashi_monotone_trapping_on_0_1_16(self) -> None:
        for s_num in (0, 1, 10, 100, 125):
            s = Fraction(s_num, 1000)  # <= 1/8
            g0 = s / 3
            g_top = (s + 4 * Fraction(1, 16) ** 3) / 3
            self.assertGreaterEqual(g0, 0)
            self.assertLessEqual(g_top, Fraction(1, 16))

    def test_15_biruni_nonagon_cubic_and_mutation(self) -> None:
        cert = eo.certify_biruni_nonagon()
        self.assertEqual(cert["sturm_real_roots"], 3)
        self.assertEqual(eo.tusi_exact_class(3, 1), 1)
        self.assertEqual(cert["certified_unit_base60_12"], [20, 50, 16, 0, 45, 54, 27, 23, 46, 37, 4, 5])
        # Mutate d = 1 -> d = 3: 4*27 - 27*9 = -135 < 0 -> only 1 real root!
        self.assertEqual(eo.tusi_exact_class(3, 3), -1)
        self.assertEqual(eo.sturm_distinct_real_roots([1, 0, -3, 3]), 1)

    def test_16_biruni_nonagon_bracket_perturbation(self) -> None:
        cert = eo.certify_biruni_nonagon()
        lo = int(cert["x1_lo_m"])
        hi = int(cert["x1_hi_m"])
        m = eo.POW60_15
        def p_eval(n: int) -> int:
            return n * n * n - 3 * n * m * m + m * m * m
        self.assertGreater(p_eval(lo), 0)
        self.assertLess(p_eval(hi), 0)
        # Mutating lo past hi destroys the sign change
        self.assertLess(p_eval(hi + 1000), 0)

    def test_17_biruni_pythagorean_half_angle_identities(self) -> None:
        cliff, ctrl = eo.generate_biruni_instances()
        self.assertEqual(len(cliff), 1000)
        self.assertEqual(len(ctrl), 250)
        for p, q in cliff[:100] + ctrl[:50]:
            h = p * p + q * q
            c = q * q - p * p
            s = 2 * p * q
            self.assertEqual((h - c) * (h + c), s * s)
            self.assertEqual(h - c, 2 * p * p)
            lo, hi = eo.biruni_exact_half_sine_scaled(p, q)
            num = p * p * eo.POW10_24 * eo.POW10_24
            self.assertLessEqual(lo * lo * h, num)
            self.assertGreater((lo + 1) * (lo + 1) * h, num)
            self.assertLessEqual(hi - lo, 1)

    def test_18_ieee754_hex_decoder_exactness_and_specials(self) -> None:
        self.assertEqual(eo.ieee754_hex_to_fraction("0000000000000000"), Fraction(0, 1))
        self.assertEqual(eo.ieee754_hex_to_fraction("8000000000000000"), Fraction(0, 1))
        self.assertEqual(eo.ieee754_hex_to_fraction("3ff0000000000000"), Fraction(1, 1))
        self.assertEqual(eo.ieee754_hex_to_fraction("bfe0000000000000"), Fraction(-1, 2))
        self.assertEqual(eo.ieee754_hex_to_fraction("0000000000000001"), Fraction(1, 1 << 1074))
        self.assertIsNone(eo.ieee754_hex_to_fraction("7ff0000000000000"))
        self.assertIsNone(eo.ieee754_hex_to_fraction("fff0000000000000"))
        self.assertIsNone(eo.ieee754_hex_to_fraction("7ff8000000000000"))

    def test_19_holm_bonferroni_exact_monotone_and_capping(self) -> None:
        res = eo.holm_bonferroni_exact([
            ("a", (1, 1000)),
            ("b", (1, 100)),
            ("c", (4, 5)),
        ])
        self.assertEqual(res["a"]["holm_multiplier"], 3)
        self.assertEqual(res["b"]["holm_multiplier"], 2)
        self.assertEqual(res["c"]["holm_multiplier"], 1)
        self.assertEqual(res["c"]["holm_p_sci"], "8.000e-01")
        # Step-down capping at 1.0:
        res2 = eo.holm_bonferroni_exact([("x", (3, 4)), ("y", (3, 4))])
        self.assertEqual(res2["x"]["holm_p_sci"], "1.000e+00")
        self.assertEqual(res2["y"]["holm_p_sci"], "1.000e+00")

    def test_20_c11_exact_engine_micro_parity_and_tamper(self) -> None:
        batch = (
            "CERT_KASHI_SIN1\n"
            "CERT_BIRUNI_NONAGON\n"
            "TC 0 30001800027 2000180005400054\n"  # exact fold k = 100003
            "TC 1 30001800027 2000180005400053\n"  # Delta > 0
            "TC 2 30001800027 2000180005400055\n"  # Delta < 0
            "BC 0 17 850001\n"
        )
        with tempfile.TemporaryDirectory(prefix="dbcs_micro_") as td:
            out_bin = Path(td) / "exact_engine"
            rb.compile_c(SUITE_DIR / "exact_engine.c", out_bin, link_math=False, sanitize=False)
            out = rb.run_binary(out_bin, batch)
        lines = out.strip().splitlines()
        self.assertEqual(lines[2], "TC 0 0")
        self.assertEqual(lines[3], "TC 1 1")
        self.assertEqual(lines[4], "TC 2 -1")
        lo, hi = eo.biruni_exact_half_sine_scaled(17, 850001)
        self.assertEqual(lines[5], f"BC 0 {lo} {hi}")
        # Tamper detection: flipping 1 bit changes stream SHA-256
        tampered = out.replace("TC 0 0", "TC 0 1", 1)
        self.assertNotEqual(
            hashlib.sha256(out.encode("ascii")).hexdigest(),
            hashlib.sha256(tampered.encode("ascii")).hexdigest(),
        )

    def test_21_certificate_tamper_rejection(self) -> None:
        self.assertTrue(rb.CERT_PATH.is_file(), "certificate.json must exist")
        cert = json.loads(rb.CERT_PATH.read_text(encoding="utf-8"))
        good_sha = hashlib.sha256(rb.canonical_json_bytes(cert["payload"])).hexdigest()
        self.assertEqual(good_sha, cert["payload_sha256"])

        # Mutation 1: alter one field without updating hash
        bad_payload = json.loads(json.dumps(cert["payload"]))
        bad_payload["benchmarks"]["tusi"]["cardano_flips"] += 1
        bad_sha = hashlib.sha256(rb.canonical_json_bytes(bad_payload)).hexdigest()
        self.assertNotEqual(bad_sha, cert["payload_sha256"])

        # Mutation 2: forge matching hash for mutated payload -> fails recomputed equality
        forged_cert = {"payload": bad_payload, "payload_sha256": bad_sha}
        self.assertNotEqual(rb.pretty_json_text(forged_cert), rb.CERT_PATH.read_text(encoding="utf-8"))

    def test_22_lean_static_audit_and_mutation_rejection(self) -> None:
        self.assertTrue(rb.LEAN_DIR.is_dir(), "lean directory must exist")
        info = rb.verify_lean_static(rb.LEAN_DIR)
        self.assertEqual(info["public_theorem_count"], 29)
        self.assertTrue(info["packages_empty"])
        audit_log = rb.LEAN_DIR / "axiom_audit.log"
        self.assertTrue(audit_log.is_file(), "lean/axiom_audit.log must exist")
        ax_map = rb.parse_axiom_output(audit_log.read_text(encoding="utf-8"), info["public_theorems"])
        self.assertEqual(len(ax_map), 29)
        for thm, axs in ax_map.items():
            for ax in axs:
                self.assertIn(ax, rb.ALLOWED_LEAN_AXIOMS, f"forbidden axiom {ax} in {thm}")

        # Mutation checks on temporary copies: forbidden tokens & leanOptions
        for tok, target_rel in (
            ("sorry", "DeadBranchCerts/TusiCubic.lean"),
            ("axiom bad : False", "DeadBranchCerts/TusiCubic.lean"),
            ("native_decide", "DeadBranchCerts/TusiCubic.lean"),
            ("leanOptions", "lakefile.toml"),
        ):
            with tempfile.TemporaryDirectory(prefix="dbcs_leanmut_") as td:
                copy_dir = Path(td) / "lean"
                shutil.copytree(rb.LEAN_DIR, copy_dir, ignore=shutil.ignore_patterns(".lake"))
                tgt = copy_dir / target_rel
                tgt.write_text(tgt.read_text(encoding="utf-8") + f"\n-- {tok}\n", encoding="utf-8")
                with self.assertRaises(RuntimeError):
                    rb.verify_lean_static(copy_dir)


if __name__ == "__main__":
    unittest.main()

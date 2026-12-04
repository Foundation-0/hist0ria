#!/usr/bin/env python3
"""Known-answer checks and must-fail controls for verify_transformed_fits.py.

Prints nothing and exits 0 when every check passes. Any failure prints one line per failed
check to stderr and exits 1. No bare assert statements, so the checks stay active under -O.

    python3 -I -B test_verify_transformed_fits.py
    python3 -I -O -B test_verify_transformed_fits.py
    python3 -I -B -W error test_verify_transformed_fits.py
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
VERIFIER = os.path.join(HERE, "verify_transformed_fits.py")
CERT = os.path.join(HERE, "transformed_fits_certificate.json")

_spec = importlib.util.spec_from_file_location("verify_transformed_fits", VERIFIER)
mod = importlib.util.module_from_spec(_spec)
sys.modules["verify_transformed_fits"] = mod
_spec.loader.exec_module(mod)

FAILURES: list[str] = []


def check(cond: bool, label: str) -> None:
    if cond is not True:
        FAILURES.append(label)


def must_fail(label: str, fn) -> None:
    """The call must raise VerificationError; anything else is a failed control."""
    try:
        fn()
    except mod.VerificationError:
        return
    except Exception as exc:  # a crash is not a refusal
        FAILURES.append(f"{label}: raised {type(exc).__name__} instead of VerificationError")
        return
    FAILURES.append(f"{label}: accepted a broken input")


def with_patch(name: str, value, fn):
    def run():
        old = getattr(mod, name)
        setattr(mod, name, value)
        try:
            fn()
        finally:
            setattr(mod, name, old)
    return run


def known_answers() -> None:
    check(mod.round_sqrt(16, 1, "floor") == 4 and mod.round_sqrt(16, 1, "ceil") == 4, "exact square root")
    check([mod.round_sqrt(17, 1, m) for m in mod.ROUNDINGS] == [4, 4, 5], "sqrt 17 by three roundings")
    check([mod.round_sqrt(41, 2, m) for m in mod.ROUNDINGS] == [4, 5, 5], "sqrt 20.5 by three roundings")
    check(mod.sexagesimal(Fraction(43, 4), 2) == [10, 45, 0], "sexagesimal 10;45")
    check(mod.base60(4825) == [1, 20, 25] and mod.base60(0) == [0], "base 60")
    check(mod.round_half_up(Fraction(5, 2), 1) == 3 and mod.round_half_up(Fraction(31416, 10000), Fraction(1, 100)) == Fraction(314, 100),
          "round half up")
    check(len(mod.proper_fractions(10)) == 31, "31 proper fractions with denominator up to 10")
    check(mod.little_schroeder(6)[1:7] == [1, 1, 3, 11, 45, 197], "little Schroeder numbers")
    check(len(mod.bracket_trees(("a", "b", "c"))) == 3 and len(mod.bracket_trees(("a", "b", "c", "d"))) == 11, "bracketings")
    check(mod.negation_has_one_operand((("N", "a"), "b")) is True and mod.negation_has_one_operand(("N", "a", "b")) is False,
          "negation operand test")
    check(mod.myriads(9999) == 0 and mod.myriads(10000) == 1 and mod.myriads(10 ** 172) == 43, "myriads")
    check([mod.shortest_addition_chain(n) for n in (1, 2, 7, 15, 19)] == [0, 1, 4, 5, 6], "shortest addition chains")
    check(mod.common_leading_digits(12345, 12399) == 3 and mod.common_leading_digits(5, 6) == 0, "common leading digits")
    # First doubling step by hand: leg sqrt(750000000000) = 866025.4..., short leg 133974.6, square 17949193445.16
    check(mod.liu_hui_replay(1, "floor")[0][12] == 250000000000 + 17949193445, "first step of the replay by hand")
    # Held-out search: the first figure alone leaves four conventions, the five that follow leave one.
    table = mod.liu_hui_table(mod.LIU_HUI_SQUARED_SIDES, mod.LIU_HUI_QUARTER_SQUARES)
    found = mod.liu_hui_search(table)
    check(found["conventions"] == 12 and found["calibrated"] == [(1, "floor"), (1, "nearest"), (2, "floor"), (2, "nearest")],
          "four conventions fit the first figure")
    check(found["passing"] == [(1, "floor")] and found["best_wrong"] == 0, "one convention passes the held-out figures")
    nulls = mod.liu_hui_null_tables(table, {24: 1, 48: 2, 96: 3}, {24: 4, 48: 5, 96: 6})
    check(len(nulls) == 12 and nulls[0]["side_24"] == table["side_24"] - 1 and nulls[9]["side_96"] == table["side_96"] + 1
          and nulls[10]["side_48"] == 2 and nulls[11]["quarter_48"] == 1 and nulls[10]["side_12"] == table["side_12"],
          "null tables: ten one-unit changes and two literal tables")
    check(mod.liu_hui_search(mod.liu_hui_table(*mod.liu_hui_replay(2, "nearest")))["passing"] == [(2, "nearest")],
          "the search finds a different convention when the table was made by one")
    check(mod.slip_types(25921, 161) == ["square"] and mod.slip_types(53, 106) == ["half"]
          and mod.slip_types(541, 481) == ["one_wedge"] and mod.slip_types(11521, 4825) == [], "slip types")
    check(mod.merged_digits((1, 2, 3), (3, 3)) is True and mod.merged_digits((1, 2, 3), (1, 6)) is False, "merged digits")
    check(sorted(mod.greek_one_letter_neighbours(12))[:3] == [11, 13, 14] and len(mod.greek_one_letter_neighbours(100)) == 8,
          "one-letter neighbours")
    chain = mod.fifths_chain(2, 1, "exact")
    check(chain == [Fraction(177147), Fraction(118098), Fraction(157464)], "first two fifths")
    pi = mod.pi_interval()
    check(pi.lo // (mod.SCALE // 10 ** 10) == 31415926535, "pi to ten places")
    sines = mod.unit_sines()
    check(mod.certain_floor(sines[1].scale(mod.RADIUS)) == 224 and mod.certain_floor(sines[12].scale(mod.RADIUS)) == 2431,
          "first and twelfth sine")
    # An independent recomputation of one derived table, written out step by step.
    r = 3438
    t16 = mod.round_sqrt(r * r - 1719 * 1719, 1, "ceil")
    t4 = mod.round_sqrt(1719 * 1719 + (r - t16) ** 2, 4, "nearest")
    check((t16, t4) == (2978, 890) and mod.derive_table("b", "nearest", "ceil")[15] == 2978
          and mod.derive_table("b", "nearest", "ceil")[3] == 890, "derivation by hand agrees")


def must_fail_controls() -> None:
    must_fail("req refuses False", lambda: mod.req(False, "x"))
    must_fail("req refuses a truthy non-bool", lambda: mod.req(1, "x"))
    must_fail("no_floats refuses a float", lambda: mod.no_floats({"a": [1, 0.5]}))
    must_fail("interval order", lambda: mod.Iv(2, 1))
    must_fail("certain_floor refuses a straddling interval", lambda: mod.certain_floor(mod.Iv(mod.SCALE - 1, mod.SCALE + 1)))
    # F1: had he added 35/625, the literal claim would hold and the case would have nothing to explain.
    must_fail("f1 literal claim holding", with_patch("LIU_HUI_ADDED", Fraction(35, 625), mod.f1_liu_hui))
    # F1: a different stated result is not what the rounded one-third rule gives.
    must_fail("f1 different stated area", with_patch("LIU_HUI_RESULT", 314 + Fraction(3, 25), mod.f1_liu_hui))
    # F1: a wider control family lets a second fraction through (4/11), and the uniqueness claim must then fail.
    must_fail("f1 wider control family", with_patch("NULL_DENOMINATOR_LIMIT", 12, mod.f1_liu_hui))
    # F1: a side that is not the true side cut at five places.
    must_fail("f1 wrong side", with_patch("LIU_HUI_SIDE_96", Fraction(65439, 100000), mod.f1_liu_hui))
    # F2: the correctly rounded table has no deviations to explain.
    correct = list(mod.ARYABHATA_TABLE)
    for k, v in ((6, 1316), (7, 1521), (16, 2977), (17, 3083), (18, 3176)):
        correct[k - 1] = v
    must_fail("f2 correctly rounded table", with_patch("ARYABHATA_TABLE", correct, mod.f2_aryabhata))
    # F2: one more entry off by one breaks the single threshold.
    broken = list(mod.ARYABHATA_TABLE)
    broken[10] -= 1
    must_fail("f2 an extra deviation", with_patch("ARYABHATA_TABLE", broken, mod.f2_aryabhata))
    # F2: too little working precision.
    must_fail("f2 precision too low", with_patch("SCALE", 10 ** 8, mod.f2_aryabhata))
    # F1: a working figure that the replay does not give.
    must_fail("f1 wrong working figure",
              with_patch("LIU_HUI_SQUARED_SIDES", {**mod.LIU_HUI_SQUARED_SIDES, 24: 68148349467}, mod.f1_liu_hui))
    must_fail("f1 last held-out figure off by one",
              with_patch("LIU_HUI_SQUARED_SIDES", {**mod.LIU_HUI_SQUARED_SIDES, 96: 4282154011}, mod.f1_liu_hui))
    must_fail("f1 a quarter square rounded instead of cut off",
              with_patch("LIU_HUI_QUARTER_SQUARES", {**mod.LIU_HUI_QUARTER_SQUARES, 48: 17037087367}, mod.f1_liu_hui))
    must_fail("f1 a table with a figure missing", lambda: mod.liu_hui_table({12: 1, 24: 2, 48: 3}, {24: 1, 48: 2, 96: 3}))
    # F3: with the fitting count in the note there is nothing to explain.
    must_fail("f3 note count that fits", with_patch("SHEN_KUO_NOTE_COUNT", 43, mod.f3_shen_kuo))
    must_fail("f3 an exact row figure", with_patch("SHEN_KUO_TRANSMITTED", {**mod.SHEN_KUO_TRANSMITTED, 19: 3 ** 19}, mod.f3_shen_kuo))
    must_fail("f3 a row figure off by more than one character",
              with_patch("SHEN_KUO_TRANSMITTED", {**mod.SHEN_KUO_TRANSMITTED, 19: 1062261468}, mod.f3_shen_kuo))
    # F4: the transmitted number equal to the model.
    must_fail("f4 transmitted number equal to the model", with_patch("PLUTARCH_SECOND", 310954, mod.f4_plutarch))
    must_fail("f4 a variant two letters away", with_patch("PLUTARCH_FIRST_VARIANT", 101059, mod.f4_plutarch))
    # F5: an extra discrepancy, and a tablet with none.
    short = list(mod.PLIMPTON_TABLET_SHORT)
    short[0] += 1
    must_fail("f5 an extra discrepancy", with_patch("PLIMPTON_TABLET_SHORT", tuple(short), mod.f5_plimpton))
    must_fail("f5 a generator that is not coprime",
              with_patch("PLIMPTON_GENERATORS", ((12, 6, 1),) + mod.PLIMPTON_GENERATORS[1:], mod.f5_plimpton))
    # F6: the exact whole part transmitted leaves nothing to explain.
    must_fail("f6 exact figure transmitted", with_patch("JING_FANG_TRANSMITTED_STEP_53", 176777, mod.f6_jing_fang))
    must_fail("f6 a figure no convention gives", with_patch("JING_FANG_TRANSMITTED_STEP_53", 176700, mod.f6_jing_fang))
    # F8: a printed row that is not the simplex value.
    must_fail("f8 wrong printed row", with_patch("INCENTRE_LATTICES_ROWS", {2: Fraction(1647, 10000)}, mod.f8_radius_ratios))


def run(args: list[str], cwd: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-I", "-B"] + args, cwd=cwd, capture_output=True, text=True, timeout=600)


def certificate_controls() -> None:
    cert = mod.build_certificate()
    check(mod.canonical(cert) == mod.canonical(mod.build_certificate()), "certificate is deterministic")
    with open(CERT, "rb") as fh:
        check(fh.read() == mod.canonical(cert), "committed certificate matches recomputation")
    records = cert["payload"]["law2b_records"]
    check(sorted(records) == ["F1_liu_hui_added_term", "F1_liu_hui_working_figures", "F2_aryabhata_rule", "F2_aryabhata_table",
                              "F7_jupiter_crossing_time"], "five Law 2b records")
    for name, rec in records.items():
        check(rec["transform_dof"] < rec["held_out_constraints"], f"{name}: fewer free choices than constraints")
        check(rec["target_pass_count"] == rec["target_total_count"], f"{name}: every target passes")
        check(10 * rec["null_false_passes"] <= rec["null_total"] and rec["null_total"] >= 10, f"{name}: control rate at most one in ten")
        check(rec["transform_family"] in rec["families_searched"], f"{name}: family used was searched")
    shape = {name: (rec["transform_dof"], rec["held_out_constraints"], rec["target_pass_count"], rec["target_total_count"],
                    rec["null_false_passes"], rec["null_total"]) for name, rec in records.items()}
    check(shape["F1_liu_hui_added_term"] == (0, 1, 2, 2, 0, 30), "added-term record counts one constraint and no free choice")
    check(shape["F1_liu_hui_working_figures"] == (2, 3, 5, 5, 0, 12), "working-figures record counts three held-out figures")
    check(shape["F2_aryabhata_table"] == (2, 20, 22, 22, 2, 22), "sine-table record counts the twenty forced entries")
    tmp = tempfile.mkdtemp(prefix="transformed-fits-test-")
    try:
        shutil.copyfile(VERIFIER, os.path.join(tmp, "verify_transformed_fits.py"))
        res = run(["verify_transformed_fits.py", "--check"], tmp)
        check(res.returncode == 1 and res.stderr.startswith("FAIL TRANSFORMED_FITS"), "missing certificate is refused")
        with open(CERT, "r", encoding="ascii") as fh:
            data = json.load(fh)
        data["payload"]["cases"]["F3_shen_kuo_go_count"]["fits_the_search_found_for_52"]["board_sides_2_to_25"] = [19]
        with open(os.path.join(tmp, mod.CERT_NAME), "wb") as fh:
            fh.write(mod.canonical(data))
        res = run(["verify_transformed_fits.py", "--check"], tmp)
        check(res.returncode == 1 and "FAIL" in res.stderr and res.stdout == "", "edited value is refused")
        data["payload_sha256"] = hashlib.sha256(mod.canonical(data["payload"])).hexdigest()
        with open(os.path.join(tmp, mod.CERT_NAME), "wb") as fh:
            fh.write(mod.canonical(data))
        res = run(["verify_transformed_fits.py", "--check"], tmp)
        check(res.returncode == 1 and "FAIL" in res.stderr, "re-hashed forgery is refused")
        with open(os.path.join(tmp, mod.CERT_NAME), "wb") as fh:
            fh.write(mod.canonical(cert) + b"\n")
        res = run(["verify_transformed_fits.py", "--check"], tmp)
        check(res.returncode == 1, "extra trailing newline is refused")
        shutil.copyfile(CERT, os.path.join(tmp, mod.CERT_NAME))
        res = run(["verify_transformed_fits.py", "--check"], tmp)
        check(res.returncode == 0 and res.stdout.startswith("PASS TRANSFORMED_FITS"), "true certificate is accepted")
        res = run(["verify_transformed_fits.py", "--nonsense"], tmp)
        check(res.returncode == 2, "unknown flag is refused")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main() -> int:
    known_answers()
    must_fail_controls()
    certificate_controls()
    for line in FAILURES:
        sys.stderr.write(f"FAIL {line}\n")
    return 1 if FAILURES else 0


if __name__ == "__main__":
    sys.exit(main())

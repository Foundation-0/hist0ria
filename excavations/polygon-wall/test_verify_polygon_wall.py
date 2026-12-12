#!/usr/bin/env python3
"""Known answers and must-fail controls for verify_polygon_wall.py. Prints nothing on success.

    python3 -I -B test_verify_polygon_wall.py
"""
from __future__ import annotations

import os
import subprocess
import sys
from fractions import Fraction

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import verify_polygon_wall as v  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "verify_polygon_wall.py")


def req(cond: bool, label: str) -> None:
    if cond is not True:
        raise SystemExit(f"FAIL {label}")


previous, current = v.replay(10**6, 1, "floor", 10)[-2:]
req(current["increment"] == 0 and current["n"] == 6144, "first absorbed increment")
req(current["n"]**2 * current["squared_side"] - previous["n"]**2 * previous["squared_side"]
    == -18874368, "a discarded remainder shortens the perimeter")


def refused(fn, label: str) -> None:
    try:
        fn()
    except v.VerificationError:
        return
    raise SystemExit(f"FAIL control passed that must fail: {label}")


# Known answers, worked by hand.
true = v.true_squared_sides(10 ** 6, 2)
req(true[6] == (Fraction(10 ** 12), Fraction(10 ** 12)), "the hexagon's side is the radius")
req(int(true[12][0]) == 267949192431, "(2 - sqrt 3) * 10^12 = 267949192431.12...")
rows = v.replay(10 ** 6, 1, "floor", 4)
req([r["squared_side"] for r in rows] == [267949193445, 68148349466, 17110278813, 4282154012],
    "the four squared sides Liu Hui states")
req(v.replay(10 ** 6, 1, "floor", 10)[-1]["increment"] == 0, "the increment into the 6144-gon is cut to nothing")
lo, hi = v.true_increment(10 ** 6, 3072, v.true_squared_sides(10 ** 6, 10))
req(Fraction(27, 100) < lo and hi < Fraction(28, 100), "true increment into the 6144-gon is 0.27 square hu")
lo, hi = v.true_increment(10 ** 6, 1536, v.true_squared_sides(10 ** 6, 10))
req(Fraction(437, 100) < lo and hi < Fraction(438, 100), "true increment into the 3072-gon is 4.37 square hu")
req(v.last_resolved(10 ** 6) == 3072 and v.last_resolved(5 * 10 ** 7) == 24576, "the two walls")
req(v.last_resolved(2 ** 53, 40) == 6 * 2 ** 26, "the wall for a radius of 2^53 units")

liu = v.liu_hui()
req(liu["increments_hu2"] == {"768": 1122, "1536": 70, "3072": 4, "6144": 0}, "increments")
req(liu["replay_minus_true_hu2"] == [1014, 2045, 1561, 490, 216, 64, 18, 4, 0], "replay minus true")
req(liu["areas_625ths"]["96"] == str(313 * 625 + 584) and liu["areas_625ths"]["192"] == str(314 * 625 + 64),
    "the two areas Liu Hui states")
req(liu["area_3072_whole_hu_side_625ths"] == [str(314 * 625 + 70), str(314 * 625 + 118)],
    "whole-hu sides give 314 70/625 or 314 118/625, never 314 100/625")
req(Fraction(liu["area_3072_tenth_hu_side"]) == Fraction(40906, 10) * Fraction(768, 10 ** 4), "4090.6 hu")
zu = v.zu_chongzhi()
req((zu["first_polygon_area_reaching_lower_bound"], zu["first_polygon_area_closing_upper_bound"]) == (24576, 49152),
    "areas needed for his two bounds")
req(zu["largest_side_needed"] == zu["last_resolved_polygon"] == 24576, "largest side needed is the last resolved")
req(len(v.must_fail_controls()) == 8, "eight controls inside the verifier")

# Further must-fail controls.
refused(lambda: v.liu_hui(2 * 10 ** 6), "liu hui with a radius of two chi")
refused(lambda: v.zu_chongzhi(10 ** 8), "zu chongzhi with a radius, not a diameter, of 10^8")
refused(lambda: v.last_resolved(10 ** 6, 5), "too few doublings to reach the wall")
refused(lambda: v.replay(10 ** 6, 1, "up", 3), "an unknown rounding mode")
refused(lambda: v.true_squared_sides(True, 3), "a boolean radius")
saved = v.LIU_CIRCLE_AREA
v.LIU_CIRCLE_AREA = Fraction(314 * 625 + 70, 625)
refused(v.liu_hui, "if the text said 314 70/625 a whole-hu side would reach it")
v.LIU_CIRCLE_AREA = saved
saved = v.LIU_LAST_POLYGON
v.LIU_LAST_POLYGON = 1536
refused(v.liu_hui, "if the text stopped at the 1536-gon it would stop short of the wall")
v.LIU_LAST_POLYGON = saved
saved_lo, saved_hi = v.ZU_LOWER, v.ZU_UPPER
v.ZU_LOWER, v.ZU_UPPER = Fraction(314159, 10 ** 5), Fraction(314160, 10 ** 5)
refused(v.zu_chongzhi, "six-digit bounds are reached far below the wall")
v.ZU_LOWER, v.ZU_UPPER = Fraction(314159265, 10 ** 8), Fraction(314159266, 10 ** 8)
refused(v.zu_chongzhi, "nine-digit bounds lie beyond the wall")
v.ZU_LOWER, v.ZU_UPPER = saved_lo, saved_hi

# Command line: the committed certificate replays, byte for byte, in three interpreter modes.
outputs = set()
for mode in (["-I", "-B"], ["-I", "-O", "-B"], ["-I", "-B", "-W", "error"]):
    proc = subprocess.run([sys.executable, *mode, SCRIPT, "--check"], capture_output=True, text=True, timeout=120, check=False)
    req(proc.returncode == 0 and proc.stderr == "", f"--check under {mode}: rc={proc.returncode} {proc.stderr!r}")
    outputs.add(proc.stdout)
    js = subprocess.run([sys.executable, *mode, SCRIPT, "--json"], capture_output=True, timeout=120, check=False)
    with open(os.path.join(HERE, v.CERT_NAME), "rb") as fh:
        req(js.returncode == 0 and js.stdout == fh.read(), f"--json under {mode} differs from the certificate")
req(len(outputs) == 1 and next(iter(outputs)).startswith("PASS POLYGON_WALL controls=8 "), "one identical PASS line")
bad = subprocess.run([sys.executable, "-I", "-B", SCRIPT, "--nope"], capture_output=True, text=True, timeout=60, check=False)
req(bad.returncode == 2 and bad.stdout == "", "an unknown flag exits with status 2")

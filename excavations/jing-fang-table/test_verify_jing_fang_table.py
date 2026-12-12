#!/usr/bin/env python3
"""Known answers and must-fail controls for verify_jing_fang_table.py. Prints nothing on success.

    python3 -I -B test_verify_jing_fang_table.py
"""
from __future__ import annotations

import copy
import os
import subprocess
import sys
from fractions import Fraction

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import verify_jing_fang_table as v  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "verify_jing_fang_table.py")


def req(cond: bool, label: str) -> None:
    if cond is not True:
        raise SystemExit(f"FAIL {label}")


def refused(rows, label: str) -> None:
    try:
        v.build(rows)
    except v.VerificationError:
        return
    raise SystemExit(f"FAIL control passed that must fail: {label}")


ROWS = v.load_table(os.path.join(HERE, v.DATA_NAME))
by = {r["name"]: r for r in ROWS}

# Known answers, worked by hand.
req(v.BASE == 177147 and v.DIVISOR == 19683, "3^11 and 3^9")
second = by[by[v.FIRST]["generates"]]
req(second["number"] == 118098 and second["string"] == [6, 0, 0], "two thirds of 177,147 is 118,098: six chi")
row = next(r for r in ROWS if r["number"] == 176776)
req(row["string"] == [8, 9, 15973], "1,767,760 = 89 * 19,683 + 15,973")
req(v.string_implied(row) == 176776 and v.pipe_digits(176776) == [8, 9, 8], "176,776 / 19,683 = 8.981...")
req(v.string_implied({"string": [8, 9, 15974]}) is None, "a numerator that is not ten times a whole number")
req(v.rnd(Fraction(7, 2), "nearest") == 4 and v.rnd(Fraction(7, 2), "floor") == 3 and v.rnd(Fraction(7, 2), "ceil") == 4, "rounding")
req(2 ** 84 // 3 ** 42 == 176777, "the 53rd step, exact, cut off")

order = v.chain(ROWS)
common = {20: 109103, 23: 129307, 30: 121089, 57: 139674, 58: 93116}
expected = [common | {44: fenji, step: y}
            for fenji in (106186, 106187) for step, y in ((49, 111866), (50, 149156))]
for weights in ((1, 1), (1, 2), (2, 1)):
    cost, paths = v.minimum_repairs(order, *weights)
    req(len(paths) == 4, "two independent choices")
    for path in paths:
        edits = {i: x for i, x in enumerate(path) if x != order[i]["number"]}
        req(edits in expected and len(path) == 60, "full path of minimum-cost readings")
        req(all(abs(path[i+1] - x*v.ratio(order[i])) < 1 for i, x in enumerate(path[:-1])),
            "strict local error bound")
        req(weights[0]*len(edits) + weights[1]*sum(
            x != v.string_implied(order[i]) for i, x in enumerate(path)) == cost, "rescore path")
    req(len(set(paths)) == 4, "distinct optimal paths")
req(len(v.minimum_repairs(order, 1, 0)[1]) == 24, "number column alone")
variant = [v.string_implied(r) if i in (20, 30, 56, 59) else r["number"] for i, r in enumerate(order)]
req([i for i in range(1, 60) if abs(variant[i] - variant[i-1]*v.ratio(order[i-1])) >= 1]
    == [23, 44, 45, 50, 56, 57, 58], "alternative four-substitution reading")

res = v.build(ROWS)
req(res["string_column_agrees"] == 53 and len(res["string_column_disagrees_at"]) == 7, "string column")
req((res["equal_to_exact_cut_off"], res["equal_to_exact_rounded"]) == (39, 38), "literal readings")
req((res["conventions_declared"], res["best_convention_matches"]) == (41, 45), "family")
req([o["hit"] for o in res["prediction_from_one_number"].values()] == [False, True, False, False], "prediction")
req(len(res["steps_off_by_a_unit_or_more_as_read"]) == 11 and len(res["steps_off_by_a_unit_or_more_after_repair"]) == 7, "steps")
settled = [w for w in res["three_witnesses"] if w["pipe_supports"] == "string"]
req([(w["number"], w["string_implied"], w["exact_cut_off"]) for w in settled] == [(119103, 109103, 109103), (121819, 121089, 121089)],
    "the two entries the pipe column settles")
req(res["single_digit_changes_tried"] == res["single_digit_changes_caught"] == 2728, "single-digit changes")
req(res["remainder_words"]["(none)"] == {"count": 3, "least": "0", "greatest": "0"}, "no word, no remainder")
req(v.nearest_step(Fraction(v.BASE), 53) == 0 and v.nearest_step(Fraction(v.BASE * 2, 3), 53) == 31, "a fifth is 31 of 53 steps")
req(v.nearest_step(Fraction(v.BASE * 2, 3), 12) == 7 and v.nearest_step(Fraction(v.BASE, 2), 12) == 0, "a fifth is 7 of 12 steps")
req(res["equal_steps"] == {"k_th_pitch_on_step_31k_mod_53": True, "distinct_steps_among_first_53": 53,
                           "transmitted_numbers_off_their_step": [settled[0]["name"]], "distinct_steps_with_12": 12}, "equal steps")

# Must-fail controls: a changed table must not pass.
def changed(fn):
    rows = copy.deepcopy(ROWS)
    fn(rows, {r["name"]: r for r in rows})
    return rows

refused(changed(lambda rows, d: d[row["name"]].__setitem__("number", 176777)), "the 53rd pitch given its exact value")
refused(changed(lambda rows, d: d[second["name"]].__setitem__("number", 118099)), "one number off by one")
refused(changed(lambda rows, d: d[row["name"]]["string"].__setitem__(2, 15963)), "one string numerator off by ten")
refused(changed(lambda rows, d: d[row["name"]].__setitem__("days", 7)), "one day too many")
refused(changed(lambda rows, d: d[row["name"]].__setitem__("pipe_mark", "strong")), "an unknown remainder word")
refused(changed(lambda rows, d: d[row["name"]].__setitem__("direction", "up")), "a step taken the wrong way")
refused(changed(lambda rows, d: d[second["name"]].__setitem__("generates", v.FIRST)), "a chain that loops back")
refused(changed(lambda rows, d: rows.pop()), "a missing row")
refused(changed(lambda rows, d: rows[5].__setitem__("name", rows[6]["name"])), "a repeated name")
refused(changed(lambda rows, d: d[row["name"]].__setitem__("number", True)), "a boolean for a number")
refused(changed(lambda rows, d: d[row["name"]]["pipe"].__setitem__(2, 9)), "a pipe digit that turns 'strong' into 'weak'")
repaired = changed(lambda rows, d: [r.__setitem__("number", v.string_implied(r)) for r in rows if v.string_implied(r) is not None])
refused(repaired, "a table with the number column silently repaired")

# Command line: the committed certificate replays byte for byte in three interpreter modes.
outputs = set()
for mode in (["-I", "-B"], ["-I", "-O", "-B"], ["-I", "-B", "-W", "error"]):
    proc = subprocess.run([sys.executable, *mode, SCRIPT, "--check"], capture_output=True, text=True, timeout=120, check=False)
    req(proc.returncode == 0 and proc.stderr == "", f"--check under {mode}: rc={proc.returncode} {proc.stderr!r}")
    outputs.add(proc.stdout)
    js = subprocess.run([sys.executable, *mode, SCRIPT, "--json"], capture_output=True, timeout=120, check=False)
    with open(os.path.join(HERE, v.CERT_NAME), "rb") as fh:
        req(js.returncode == 0 and js.stdout == fh.read(), f"--json under {mode} differs from the certificate")
req(len(outputs) == 1 and next(iter(outputs)).startswith("PASS JING_FANG_TABLE rows=60 "), "one identical PASS line")
bad = subprocess.run([sys.executable, "-I", "-B", SCRIPT, "--nope"], capture_output=True, text=True, timeout=60, check=False)
req(bad.returncode == 2 and bad.stdout == "", "an unknown flag exits with status 2")

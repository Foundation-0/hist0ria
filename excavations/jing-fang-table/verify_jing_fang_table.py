#!/usr/bin/env python3
"""Jing Fang's sixty pitches (1st century BCE), as transmitted in the Later Han treatise.

Each of the sixty entries carries one quantity three times: a whole number, a pipe length
with a word for the remainder, and a string length with a numerator over 19,683. This
program checks the three against each other and against the rule the text states (two
thirds or four thirds of the number before), in whole numbers and exact fractions.

    python3 -I -B verify_jing_fang_table.py --check     recompute and compare with the certificate
    python3 -I -B verify_jing_fang_table.py --json      print the certificate
    python3 -I -B verify_jing_fang_table.py --write     write the certificate file

This program checks arithmetic on a transcription (jing_fang_table.json). It does not
check the transcription against a printed edition.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from fractions import Fraction

SCHEMA = "foundation-0.hist0ria.jing-fang-table.v1"
CERT_NAME = "jing_fang_table_certificate.json"
DATA_NAME = "jing_fang_table.json"
FIRST = "黃鐘"              # the first pitch, Huangzhong
BASE = 3 ** 11                      # its number, 177,147
DIVISOR = 3 ** 9                    # 19,683, "the divisor" in the text
MARKS = ("", "微強", "少強", "強", "半強", "大強", "弱", "微弱")
# The prediction written down before the source was read (transformed-fits, case F6).
PREDICTED = {29: 90816, 52: 132582, 56: 104756, 57: 139675}
CARRY = ("floor", "nearest", "ceil")
SHOW = ("floor", "nearest")


class VerificationError(Exception):
    pass


def req(cond: bool, label: str) -> None:
    if cond is not True:
        raise VerificationError(label)


def is_int(x: object) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def load_table(path: str) -> list[dict]:
    try:
        with open(path, "rb") as fh:
            doc = json.loads(fh.read().decode("utf-8"))
    except (OSError, ValueError) as exc:
        raise VerificationError(f"table file unreadable: {type(exc).__name__}")
    req(isinstance(doc, dict) and isinstance(doc.get("rows"), list), "table file has no rows")
    return doc["rows"]


def validate(rows: list[dict]) -> None:
    req(len(rows) == 60, "the table must have sixty rows")
    req(len({r.get("name") for r in rows}) == 60, "names must be distinct")
    for r in rows:
        req(is_int(r.get("number")) and r["number"] > 0, "number must be a positive whole number")
        req(is_int(r.get("days")) and r["days"] > 0, "days must be a positive whole number")
        req(r.get("direction") in ("down", "up"), "direction must be down or up")
        req(isinstance(r.get("pipe"), list) and len(r["pipe"]) == 3 and all(is_int(v) and 0 <= v for v in r["pipe"]), "pipe")
        req(isinstance(r.get("string"), list) and len(r["string"]) == 3 and all(is_int(v) and 0 <= v for v in r["string"]), "string")
        req(r.get("pipe_mark") in MARKS, "unknown remainder word")


def chain(rows: list[dict]) -> list[dict]:
    by = {r["name"]: r for r in rows}
    req(FIRST in by and by[FIRST]["number"] == BASE, "the first pitch must be 177,147")
    order, cur = [], FIRST
    while cur in by and by[cur] not in order:
        order.append(by[cur])
        cur = by[cur]["generates"]
    req(len(order) == 60, "the text's own generation chain must visit all sixty")
    req(order[-1]["generates"] is None, "the last pitch generates nothing")
    return order


def string_implied(row: dict) -> int | None:
    """The number the string column stands for, or None if that column is not ten times a whole number."""
    chi, cun, rem = row["string"]
    value = DIVISOR * (chi * 10 + cun) + rem
    return value // 10 if value % 10 == 0 and rem < DIVISOR else None


def pipe_digits(number: int) -> list[int]:
    hundredths = number * 100 // DIVISOR
    return [hundredths // 100, hundredths // 10 % 10, hundredths % 10]


def rnd(x: Fraction, mode: str) -> int:
    f = x.numerator // x.denominator
    if mode == "floor" or x == f:
        return f
    if mode == "ceil":
        return f + 1
    return f + 1 if (x - f) * 2 >= 1 else f


def ratio(row: dict) -> Fraction:
    return Fraction(4, 3) if row["direction"] == "up" else Fraction(2, 3)


def minimum_repairs(order: list[dict], number_weight=1, string_weight=1):
    """Minimize column mismatches along the generation chain. Retain every tied predecessor."""
    costs = {BASE: 0}
    layers = []
    for prev, row in zip(order, order[1:]):
        a = {"up": 4, "down": 2}[prev["direction"]]
        n, s = row["number"], string_implied(row)
        req(s is not None, "nonintegral string value in reconstruction")
        parents, best = {}, {}
        for x, cost in costs.items():
            # Exactly the integers y for which |3y - ax| < 3.
            for y in {a*x // 3, (a*x + 2) // 3}:
                total = cost + number_weight * (y != n) + string_weight * (y != s)
                if y not in best or total < best[y]:
                    best[y], parents[y] = total, []
                if total == best[y]:
                    parents[y].append(x)
        layers.append(parents)
        costs = best

    optimum = min(costs.values())
    paths = [(y,) for y, cost in costs.items() if cost == optimum]
    for parents in reversed(layers):
        paths = [(x,) + path for path in paths for x in parents[path[0]]]
    return optimum, sorted(paths)


def exact_values(order: list[dict]) -> list[Fraction]:
    out = [Fraction(BASE)]
    for row in order[:-1]:
        out.append(out[-1] * ratio(row))
    return out


def convention(order: list[dict], places: int, carry: str, show: str) -> list[int]:
    """Carry each value in units of 1/3^places with remainder rule `carry`; show its whole part by `show`."""
    unit = 3 ** places
    v = Fraction(BASE)
    out = [BASE]
    for row in order[:-1]:
        v = Fraction(rnd(v * ratio(row) * unit, carry), unit)
        out.append(rnd(v, show))
    return out


def nearest_step(value: Fraction, divisions: int) -> int:
    """The nearest of `divisions` equal steps of the octave to the pitch BASE / value, by whole-number
    comparison of powers only. Returns 0 to divisions - 1."""
    req(value > 0 and is_int(divisions) and 0 < divisions <= 60, "nearest_step arguments")
    r = Fraction(BASE) / value
    while r >= 2:
        r /= 2
    while r < 1:
        r *= 2
    num, den = r.numerator ** divisions, r.denominator ** divisions
    k = 0
    while num >= 2 ** (k + 1) * den:
        k += 1
    if num * num >= 2 ** (2 * k + 1) * den * den:
        k += 1
    return k % divisions


def build(rows: list[dict]) -> dict:
    validate(rows)
    order = chain(rows)
    numbers = [r["number"] for r in order]
    implied = [string_implied(r) for r in order]
    req(sum(r["days"] for r in rows) == 366, "the days must sum to 366")

    # 1. The string column against the number column.
    disagree = [k for k in range(60) if implied[k] != numbers[k]]
    req(len(disagree) == 7, f"string column disagreements: {len(disagree)}")

    # 2. The literal readings: exact value cut off, or rounded.
    exact = exact_values(order)
    cut = sum(numbers[k] == rnd(exact[k], "floor") for k in range(60))
    near = sum(numbers[k] == rnd(exact[k], "nearest") for k in range(60))
    req((cut, near) == (39, 38), f"literal readings: {cut}, {near}")
    beyond_half = sum(abs(numbers[k] - exact[k]) * 2 > 1 for k in range(60) if k not in disagree)
    req(beyond_half == 17, f"entries more than half a unit from the exact value: {beyond_half}")

    # 3. A declared family of remainder conventions.
    family = {("exact", "-", s): [rnd(x, s) for x in exact] for s in SHOW}
    for places in range(0, 7):
        for carry in CARRY:
            for show in SHOW:
                if places > 0 or show == "floor":
                    family[(places, carry, show)] = convention(order, places, carry, show)
    scores = {key: sum(out[k] in (numbers[k], implied[k]) for k in range(60)) for key, out in family.items()}
    best = max(scores.values())
    req(len(family) == 41 and best == 45, f"family of {len(family)}, best {best}")

    # 4. The prediction written before the source was read.
    outcome = {}
    for step, value in sorted(PREDICTED.items()):
        outcome[str(step)] = {"predicted": value, "number": numbers[step], "string_implied": implied[step],
                              "hit": numbers[step] == value and implied[step] == value}
    req([o["hit"] for o in outcome.values()] == [False, True, False, False], "prediction outcome")

    # 5. Each number against two thirds or four thirds of the transmitted number before it.
    def off_steps(values: list[int]) -> list[int]:
        return [k + 1 for k in range(59) if abs(values[k + 1] - values[k] * ratio(order[k])) >= 1]

    off_as_read = off_steps(numbers)
    # 6. Three witnesses where the columns disagree: number, string, and the pipe's digits.
    votes = []
    repaired = list(numbers)
    for k in disagree:
        row = order[k]
        for_number = pipe_digits(numbers[k]) == row["pipe"]
        for_string = implied[k] is not None and pipe_digits(implied[k]) == row["pipe"]
        near_exact = [v for v in (numbers[k], implied[k]) if v is not None and abs(v - exact[k]) < 1]
        verdict = "string" if (for_string and not for_number) else "number" if (for_number and not for_string) else "undecided"
        if verdict == "string":
            repaired[k] = implied[k]
        votes.append({"step": k, "name": row["name"], "number": numbers[k], "string_implied": implied[k],
                      "exact_cut_off": rnd(exact[k], "floor"), "pipe_agrees_with_number": for_number,
                      "pipe_agrees_with_string": for_string, "within_one_of_exact": near_exact, "pipe_supports": verdict})
    req([v["pipe_supports"] for v in votes].count("string") == 2, "two entries settled for the string column")
    off_repaired = off_steps(repaired)
    req((len(off_as_read), len(off_repaired)) == (11, 7), f"steps off by a unit or more: {len(off_as_read)}, {len(off_repaired)}")

    req(off_repaired == [23, 44, 45, 50, 57, 58, 59], "incoming edges after two substitutions")
    req(numbers[44] == implied[44] == 106188, "the two columns agree at Fenji")
    cost, paths = minimum_repairs(order)
    req(cost == 13 and len(paths) == 4, "four minimum-cost reconstructions")

    # 7. The remainder words, on the rows whose two number columns agree.
    spans: dict[str, list[Fraction]] = {m: [] for m in MARKS}
    for k in range(60):
        if k in disagree:
            continue
        row = order[k]
        stated = row["pipe"][0] * 100 + row["pipe"][1] * 10 + row["pipe"][2]
        spans[row["pipe_mark"]].append(Fraction(numbers[k] * 100, DIVISOR) - stated)
    req(all(d == 0 for d in spans[""]) and len(spans[""]) == 3, "no word means no remainder")
    req(all(d > 0 for m in MARKS[1:6] for d in spans[m]), "the 'strong' words mean the true value is above the digits")
    req(all(d < 0 for m in MARKS[6:] for d in spans[m]), "the 'weak' words mean the true value is below the digits")
    word_table = {m if m else "(none)": {"count": len(v), "least": str(min(v)), "greatest": str(max(v))}
                  for m, v in spans.items()}
    req(max(spans[MARKS[1]]) < Fraction(11, 20) and min(spans[MARKS[5]]) > Fraction(11, 20),
        "'slightly strong' lies below 'greatly strong'")

    # 8. Every single-digit change to a number is caught by the string column.
    mutants = caught = 0
    for k in range(60):
        if k in disagree:
            continue
        digits = str(numbers[k])
        for pos in range(len(digits)):
            for d in "0123456789":
                if d == digits[pos] or (pos == 0 and d == "0"):
                    continue
                mutants += 1
                caught += int(digits[:pos] + d + digits[pos + 1:]) != implied[k]
    req(mutants > 0 and caught == mutants, "a changed digit went unnoticed")

    # 10. Fifty-three equal steps of the octave against twelve.
    steps_exact = [nearest_step(x, 53) for x in exact]
    req(steps_exact == [31 * k % 53 for k in range(60)], "the k-th pitch must land on step 31k mod 53")
    req(len(set(steps_exact[:53])) == 53 and steps_exact[53:] == steps_exact[:7], "53 distinct steps, then 7 repeats")
    off_step = [order[k]["name"] for k in range(60) if nearest_step(Fraction(numbers[k]), 53) != steps_exact[k]]
    req(off_step == [order[20]["name"]] and nearest_step(Fraction(repaired[20]), 53) == steps_exact[20],
        "only the corrupt number leaves its step, and its repair returns to it")
    twelve = len({nearest_step(x, 12) for x in exact})
    req(twelve == 12, "twelve equal steps tell only twelve of the sixty apart")

    # 9. The 53rd step and the comma.
    req(3 ** 53 > 2 ** 84 and order[53]["number"] == 176776 and rnd(exact[53], "floor") == 176777, "the 53rd step")
    return {
        "schema": SCHEMA,
        "rows": 60,
        "days_total": 366,
        "string_column_agrees": 60 - len(disagree),
        "string_column_disagrees_at": [order[k]["name"] for k in disagree],
        "equal_to_exact_cut_off": cut,
        "equal_to_exact_rounded": near,
        "more_than_half_a_unit_from_exact": beyond_half,
        "conventions_declared": len(family),
        "best_convention_matches": best,
        "best_conventions": sorted(str(list(key)) for key, s in scores.items() if s == best),
        "prediction_from_one_number": outcome,
        "steps_off_by_a_unit_or_more_as_read": off_as_read,
        "steps_off_by_a_unit_or_more_after_repair": off_repaired,
        "three_witnesses": votes,
        "remainder_words": word_table,
        "single_digit_changes_tried": mutants,
        "single_digit_changes_caught": caught,
        "step_53": {"number": 176776, "exact_cut_off": 176777, "three_to_53_exceeds_two_to_84": True},
        "equal_steps": {"k_th_pitch_on_step_31k_mod_53": True, "distinct_steps_among_first_53": 53,
                        "transmitted_numbers_off_their_step": off_step, "distinct_steps_with_12": twelve},
        "novelty": "N0",
    }


def canonical(obj) -> bytes:
    return (json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n").encode("ascii")


def build_certificate(here: str) -> dict:
    data_path = os.path.join(here, DATA_NAME)
    payload = build(load_table(data_path))
    with open(data_path, "rb") as fh:
        payload["table_file_sha256"] = hashlib.sha256(fh.read()).hexdigest()
    return {"payload": payload, "payload_sha256": hashlib.sha256(canonical(payload)).hexdigest()}


def main(argv: list[str]) -> int:
    mode = argv[1] if len(argv) > 1 else "--check"
    if len(argv) > 2 or mode not in ("--check", "--json", "--write"):
        sys.stderr.write("usage: verify_jing_fang_table.py [--check | --json | --write]\n")
        return 2
    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(here, CERT_NAME)
    try:
        cert = build_certificate(here)
        blob = canonical(cert)
        if mode == "--json":
            sys.stdout.write(blob.decode("ascii"))
            return 0
        if mode == "--write":
            with open(path, "wb") as fh:
                fh.write(blob)
        else:
            try:
                with open(path, "rb") as fh:
                    committed = fh.read()
            except OSError:
                raise VerificationError("certificate file is missing")
            req(committed == blob, "committed certificate differs from recomputation")
    except VerificationError as exc:
        sys.stderr.write(f"FAIL JING_FANG_TABLE error={exc}\n")
        return 1
    sys.stdout.write(f"PASS JING_FANG_TABLE rows=60 payload_sha256={cert['payload_sha256']}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

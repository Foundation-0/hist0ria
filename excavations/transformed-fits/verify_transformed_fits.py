#!/usr/bin/env python3
"""Transformed fits: before a mismatch between a transmitted number and a computed number is
accepted, search a declared family of transformations for one that makes the two agree, and
record what the search found, including when it found nothing.

Eight cases. Each states the literal claim, shows that it fails, lists every transformation
tried, and counts how the surviving transformation does on controls. Pure standard library,
whole numbers and exact fractions only, no floating point.

    python3 -I -B verify_transformed_fits.py --check     recompute and compare with the certificate
    python3 -I -B verify_transformed_fits.py --json      print the certificate
    python3 -I -B verify_transformed_fits.py --write     write the certificate file

This program checks arithmetic. It does not check what a source says: every transmitted figure
is typed in below and carries a label saying whether it was read from the source this session.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from fractions import Fraction
from itertools import product
from math import gcd, isqrt

SCHEMA = "foundation-0.hist0ria.transformed-fits.v1"
CERT_NAME = "transformed_fits_certificate.json"
PREC_DIGITS = 60
SCALE = 10 ** PREC_DIGITS


class VerificationError(Exception):
    pass


def req(cond: bool, label: str) -> None:
    if cond is not True:
        raise VerificationError(label)


def fstr(q) -> str:
    q = Fraction(q)
    return str(q.numerator) if q.denominator == 1 else f"{q.numerator}/{q.denominator}"


# --------------------------------------------------------------------------- intervals

class Iv:
    """Closed interval [lo, hi] of fixed-point integers at scale SCALE."""

    __slots__ = ("lo", "hi")

    def __init__(self, lo: int, hi: int):
        req(lo <= hi, "interval order")
        self.lo, self.hi = lo, hi

    def __add__(self, o: "Iv") -> "Iv":
        return Iv(self.lo + o.lo, self.hi + o.hi)

    def __sub__(self, o: "Iv") -> "Iv":
        return Iv(self.lo - o.hi, self.hi - o.lo)

    def scale(self, k: int) -> "Iv":
        req(k > 0, "interval scale positive")
        return Iv(self.lo * k, self.hi * k)

    def over(self, k: int) -> "Iv":
        req(k > 0, "interval divisor positive")
        return Iv(self.lo // k, -((-self.hi) // k))


def iv_exact(q) -> Iv:
    q = Fraction(q)
    return Iv((q.numerator * SCALE) // q.denominator, -((-q.numerator * SCALE) // q.denominator))


def iv_mul_pos(a: Iv, b: Iv) -> Iv:
    req(a.lo > 0 and b.lo > 0, "interval product needs positive factors")
    return Iv((a.lo * b.lo) // SCALE, -((-a.hi * b.hi) // SCALE))


def iv_div_pos(a: Iv, b: Iv) -> Iv:
    req(a.lo > 0 and b.lo > 0, "interval quotient needs positive terms")
    return Iv((a.lo * SCALE) // b.hi, -((-a.hi * SCALE) // b.lo))


def iv_sqrt(a: Iv) -> Iv:
    req(a.lo >= 0, "interval sqrt needs non-negative")
    return Iv(isqrt(a.lo * SCALE), isqrt(a.hi * SCALE) + 1)


def certain_floor(a: Iv) -> int:
    """Integer part, refused unless the whole interval has the same one."""
    lo, hi = a.lo // SCALE, a.hi // SCALE
    req(lo == hi, "interval straddles a whole number")
    return lo


def between(a: Iv, lo, hi) -> bool:
    """True only when the whole interval lies strictly between the two fractions."""
    return iv_exact(lo).hi < a.lo and a.hi < iv_exact(hi).lo


def atan_inverse_bracket(x: int, terms: int) -> tuple[Fraction, Fraction]:
    req(terms % 2 == 0, "even number of terms")
    total = Fraction(0)
    for k in range(terms):
        term = Fraction(1, (2 * k + 1) * x ** (2 * k + 1))
        total += term if k % 2 == 0 else -term
    return (total, total + Fraction(1, (2 * terms + 1) * x ** (2 * terms + 1)))


def pi_interval() -> Iv:
    """Machin's formula, bracketed; width below 1e-58."""
    lo5, hi5 = atan_inverse_bracket(5, 46)
    lo239, hi239 = atan_inverse_bracket(239, 14)
    lo, hi = 16 * lo5 - 4 * hi239, 16 * hi5 - 4 * lo239
    out = Iv((lo.numerator * SCALE) // lo.denominator, -((-hi.numerator * SCALE) // hi.denominator))
    req(out.hi - out.lo < SCALE // 10 ** 55, "pi bracket is tight")
    return out


def sexagesimal(q, places: int) -> list[int]:
    """Whole part, then `places` base-60 digits, cut off (not rounded)."""
    q = Fraction(q)
    req(q >= 0, "sexagesimal of a non-negative number")
    whole = q.numerator // q.denominator
    out, rest = [whole], q - whole
    for _ in range(places):
        rest *= 60
        d = rest.numerator // rest.denominator
        out.append(d)
        rest -= d
    return out


def base60(n: int) -> list[int]:
    req(n >= 0, "base 60 of a non-negative whole number")
    out = []
    while n:
        out.append(n % 60)
        n //= 60
    return out[::-1] or [0]


# --------------------------------------------------------------------------- F1 Liu Hui

LIU_HUI_SIDE_48 = Fraction(130806, 100000)     # cun, as transmitted
LIU_HUI_SIDE_96 = Fraction(65438, 100000)
LIU_HUI_AREA_96 = 313 + Fraction(584, 625)
LIU_HUI_AREA_192 = 314 + Fraction(64, 625)
LIU_HUI_ADDED = Fraction(36, 625)
LIU_HUI_RESULT = 314 + Fraction(4, 25)
NULL_DENOMINATOR_LIMIT = 10


def polygon_sides(doublings: int) -> dict[int, Iv]:
    """Side of the regular n-gon in the unit circle, n = 6, 12, 24, ..."""
    sq = Iv(SCALE, SCALE)
    four, two = Iv(4 * SCALE, 4 * SCALE), Iv(2 * SCALE, 2 * SCALE)
    out, n = {}, 6
    for _ in range(doublings + 1):
        out[n] = iv_sqrt(sq)
        sq = two - iv_sqrt(four - sq)
        req(sq.lo > 0, "polygon side stays positive")
        n *= 2
    return out


LIU_HUI_SQUARED_SIDES = {12: 267949193445, 24: 68148349466, 48: 17110278813, 96: 4282154012}
LIU_HUI_QUARTER_SQUARES = {24: 66987298361, 48: 17037087366, 96: 4277569703}
LIU_HUI_AREAS_IN_SQUARE_HU = {96: 3139344000000, 192: 3141024000000}
HU_PER_RADIUS = 10 ** 6                                       # radius 10 cun = 1,000,000 hu


def liu_hui_replay(places: int, mode: str) -> tuple[dict[int, int], dict[int, int]]:
    """His doubling step, in hu: the quarter of the squared side; the long leg by square root, kept to
    `places` decimal places of a hu; the short leg, radius minus long leg; its square; and the new
    squared side as short-leg square plus quarter square. Every remainder is cut off (mode 'floor')
    or rounded (mode 'nearest'). Returns the squared sides and the quarter squares."""
    req(mode in ("floor", "nearest") and places >= 0, "replay arguments")
    unit, radius = 10 ** places, HU_PER_RADIUS

    def cut(num: int, den: int) -> int:
        return num // den if mode == "floor" else (2 * num + den) // (2 * den)

    square, sides, quarters, n = radius * radius, {}, {}, 6
    for _ in range(4):
        quarter = cut(square, 4)
        leg = round_sqrt((radius * radius - quarter) * unit * unit, 1, mode)
        short = radius * unit - leg
        square = cut(short * short, unit * unit) + quarter
        n *= 2
        sides[n], quarters[n] = square, quarter
    return sides, quarters


LIU_HUI_FIGURES = ("side_12", "quarter_24", "side_24", "quarter_48", "side_48", "quarter_96", "side_96")
LIU_HUI_CALIBRATION = ("side_12",)                             # the convention is fixed on this figure alone
LIU_HUI_HELD_OUT = ("side_24", "quarter_48", "side_48", "quarter_96", "side_96")
LIU_HUI_HELD_OUT_INDEPENDENT = ("side_24", "side_48", "side_96")   # each quarter follows from a side


def liu_hui_table(sides: dict[int, int], quarters: dict[int, int]) -> dict[str, int]:
    """The seven figures the text states, by name. The replay also yields the quarter square of
    the hexagon, which the text does not state; it is left out."""
    out = {f"side_{n}": v for n, v in sides.items()}
    out.update({f"quarter_{n}": v for n, v in quarters.items() if n != 12})
    req(sorted(out) == sorted(LIU_HUI_FIGURES), "liu hui table holds the seven figures")
    return out


def liu_hui_search(table: dict[str, int]) -> dict:
    """Fix the remainder convention on the first figure alone, then test the survivors on the five
    figures that follow. Returns the conventions that fit the first figure, those that also fit
    every held-out figure, and the most held-out figures any other convention matches."""
    replays = {(places, mode): liu_hui_table(*liu_hui_replay(places, mode))
               for places in range(0, 6) for mode in ("floor", "nearest")}
    calibrated = [c for c in sorted(replays) if all(replays[c][k] == table[k] for k in LIU_HUI_CALIBRATION)]
    passing = [c for c in calibrated if all(replays[c][k] == table[k] for k in LIU_HUI_HELD_OUT)]
    best_wrong = max(sum(replays[c][k] == table[k] for k in LIU_HUI_HELD_OUT) for c in sorted(replays) if c not in passing)
    return {"conventions": len(replays), "calibrated": calibrated, "passing": passing, "best_wrong": best_wrong}


def liu_hui_null_tables(table: dict[str, int], true_floor: dict[int, int], true_nearest: dict[int, int]) -> list:
    """Tables that should not fit: each held-out figure moved by one unit in its last place, and the
    two literal tables (true squared sides cut off, true squared sides rounded)."""
    out = []
    for key in LIU_HUI_HELD_OUT:
        for step in (-1, 1):
            altered = dict(table)
            altered[key] += step
            out.append(altered)
    for true in (true_floor, true_nearest):
        literal = dict(table)
        for n in (24, 48, 96):
            literal[f"side_{n}"] = true[n]
        literal["quarter_48"], literal["quarter_96"] = true[24] // 4, true[48] // 4
        out.append(literal)
    return out


def round_half_up(q, unit) -> Fraction:
    q, unit = Fraction(q), Fraction(unit)
    return ((q / unit + Fraction(1, 2)).__floor__()) * unit


def proper_fractions(limit: int) -> list[Fraction]:
    seen = []
    for den in range(2, limit + 1):
        for num in range(1, den):
            f = Fraction(num, den)
            if f not in seen:
                seen.append(f)
    return sorted(seen)


def f1_liu_hui() -> dict:
    sides = polygon_sides(4)                                   # 6 .. 96
    # His two areas are exact products of five-place sides: A_2n = n * side_n * radius / 2, radius 10.
    req(48 * LIU_HUI_SIDE_48 * 10 / 2 == LIU_HUI_AREA_96, "f1 96-gon area is 240 times the 48-gon side")
    req(96 * LIU_HUI_SIDE_96 * 10 / 2 == LIU_HUI_AREA_192, "f1 192-gon area is 480 times the 96-gon side")
    for n, side in ((48, LIU_HUI_SIDE_48), (96, LIU_HUI_SIDE_96)):
        true_side = sides[n].scale(10)
        req(certain_floor(true_side.scale(100000)) == side * 100000, "f1 transmitted side is the true side cut at five places")
    difference = LIU_HUI_AREA_192 - LIU_HUI_AREA_96
    req(difference == Fraction(105, 625), "f1 difference of the two areas")
    literal = difference / 3
    req(literal == Fraction(35, 625), "f1 one third of the difference")
    req(literal != LIU_HUI_ADDED, "f1 literal claim fails: one third is not what he added")

    # Replay of his own working figures: which way of keeping remainders gives the four squared sides he states?
    conventions = {}
    for places in range(0, 6):
        for mode in ("floor", "nearest"):
            got, quarters = liu_hui_replay(places, mode)
            conventions[f"{places}_decimal_places_of_a_hu_{mode}"] = (
                got == LIU_HUI_SQUARED_SIDES and all(quarters[n] == v for n, v in LIU_HUI_QUARTER_SQUARES.items()))
    reproducing = sorted(name for name, ok in conventions.items() if ok)
    req(reproducing == ["1_decimal_places_of_a_hu_floor"], "f1 one convention reproduces all seven working figures")
    req(isqrt(LIU_HUI_SQUARED_SIDES[48]) == LIU_HUI_SIDE_48 * 100000 and isqrt(LIU_HUI_SQUARED_SIDES[96]) == LIU_HUI_SIDE_96 * 100000,
        "f1 his sides are the square roots of his squared sides, cut off")
    req(isqrt(LIU_HUI_SQUARED_SIDES[48]) * 24 * HU_PER_RADIUS == LIU_HUI_AREAS_IN_SQUARE_HU[96]
        and isqrt(LIU_HUI_SQUARED_SIDES[96]) * 48 * HU_PER_RADIUS == LIU_HUI_AREAS_IN_SQUARE_HU[192], "f1 his two areas in square hu")
    req(Fraction(LIU_HUI_AREAS_IN_SQUARE_HU[96], 10 ** 10) == LIU_HUI_AREA_96
        and Fraction(LIU_HUI_AREAS_IN_SQUARE_HU[192], 10 ** 10) == LIU_HUI_AREA_192, "f1 his areas divided by ten thousand million")
    true_twelve = certain_floor((Iv(2 * SCALE, 2 * SCALE) - iv_sqrt(Iv(3 * SCALE, 3 * SCALE))).scale(10 ** 12))
    req(true_twelve == 267949192431 and true_twelve != LIU_HUI_SQUARED_SIDES[12], "f1 his 12-gon figure is not the true value cut off")

    # Held-out test: fix the convention on the first figure alone, then test the five figures that follow.
    table = liu_hui_table(LIU_HUI_SQUARED_SIDES, LIU_HUI_QUARTER_SQUARES)
    found = liu_hui_search(table)
    req(found["conventions"] == len(conventions), "f1 the held-out search covers the same conventions")
    req(len(found["calibrated"]) == 4, "f1 four conventions fit the first figure alone")
    req(found["passing"] == [(1, "floor")], "f1 one convention reproduces the five held-out figures")
    req(found["best_wrong"] == 0, "f1 no other convention matches any held-out figure")
    # Null panel: the same search on tables that should not fit.
    sq, true_floor, true_nearest, n = Iv(SCALE, SCALE), {}, {}, 6
    for _ in range(4):
        sq = Iv(2 * SCALE, 2 * SCALE) - iv_sqrt(Iv(4 * SCALE, 4 * SCALE) - sq)
        n *= 2
        true_floor[n] = certain_floor(sq.scale(10 ** 12))
        true_nearest[n] = certain_floor(sq.scale(2 * 10 ** 12) + Iv(SCALE, SCALE)) // 2
    req(true_floor[12] == true_twelve, "f1 the two computations of the true 12-gon figure agree")
    null_tables = liu_hui_null_tables(table, true_floor, true_nearest)
    req(len(null_tables) == 12 and all(null != table for null in null_tables), "f1 twelve null tables, none the transmitted one")
    null_fitted = sum(1 for null in null_tables if liu_hui_search(null)["passing"])
    req(null_fitted == 0, "f1 no null table is fitted by any convention")

    # Transformation A: the result was fixed in decimals, at hundredths of a square cun.
    hundredth = Fraction(1, 100)
    rounded = round_half_up(LIU_HUI_AREA_192 + literal, hundredth)
    req(rounded == LIU_HUI_RESULT, "f1 one-third rule rounded to hundredths is his stated area")
    req(rounded - LIU_HUI_AREA_192 == LIU_HUI_ADDED, "f1 his added term is the rounded result minus the 192-gon")
    req(LIU_HUI_RESULT / 100 == Fraction(3927, 1250), "f1 his ratio 3927/1250")
    hundred_pi = pi_interval().scale(100)
    req(between(hundred_pi, LIU_HUI_RESULT - hundredth / 2, LIU_HUI_RESULT + hundredth / 2),
        "f1 the true circle area rounds to the same hundredth")
    true_96, true_192 = sides[48].scale(2400), sides[96].scale(4800)
    exact_rule = true_192 + (true_192 - true_96).over(3)
    req(between(exact_rule, LIU_HUI_RESULT - hundredth / 2, LIU_HUI_RESULT + hundredth / 2),
        "f1 the one-third rule on untruncated areas rounds to the same hundredth")
    # Control: which other simple fractions of the difference would also round to his result?
    passing = [f for f in proper_fractions(NULL_DENOMINATOR_LIMIT)
               if round_half_up(LIU_HUI_AREA_192 + f * difference, hundredth) == LIU_HUI_RESULT]
    req(passing == [Fraction(1, 3)], "f1 one third is the only simple fraction that gives his result")
    nulls = len(proper_fractions(NULL_DENOMINATOR_LIMIT)) - 1

    # Transformation B: 36 is the nearest 625th to the true gap above his printed 192-gon area.
    gap = (hundred_pi - iv_exact(LIU_HUI_AREA_192)).scale(625)
    req(between(gap, Fraction(71, 2), Fraction(73, 2)), "f1 true gap is between 35.5 and 36.5 parts of 625")

    # Transformation C: a geometric tail whose ratio is taken at the 12-gon stage.
    area = {12: Iv(300 * SCALE, 300 * SCALE), 24: sides[12].scale(600), 48: sides[24].scale(1200),
            96: true_96, 192: true_192}
    tails = {}
    for a, b, c in ((12, 24, 48), (24, 48, 96), (48, 96, 192)):
        d1, d2 = area[b] - area[a], area[c] - area[b]
        tails[a] = iv_div_pos(d2, d1 - d2).scale(105)          # 105 * q / (1 - q), q = d2 / d1
    req(between(tails[12], Fraction(71, 2), Fraction(73, 2)), "f1 tail with the 12-gon ratio rounds to 36")
    req(between(tails[24], 35, Fraction(71, 2)), "f1 tail with the 24-gon ratio rounds to 35")
    req(between(tails[48], 35, Fraction(71, 2)), "f1 tail with the 48-gon ratio rounds to 35")
    return {
        "source": "Liu Hui, commentary on the Nine Chapters, circle-field rule (263 CE)",
        "literal_claim": "the term he added to the 192-gon area is one third of the difference of his two areas",
        "literal_failure": "one third of 105/625 is 35/625; the text adds 36/625",
        "areas_are_exact_products_of_five_place_sides": True,
        "sides_are_true_sides_cut_at_five_places": True,
        "replay_of_his_working_figures": {
            "figures_in_the_text_reproduced": 7,
            "figures_tested": 7,
            "convention": "long leg kept to one decimal place of a hu, every remainder cut off",
            "conventions_tested": len(conventions),
            "conventions_reproducing_all_seven": len(reproducing),
            "conventions_fitting_the_first_figure_alone": len(found["calibrated"]),
            "conventions_reproducing_the_held_out_figures": len(found["passing"]),
            "held_out_figures": len(LIU_HUI_HELD_OUT),
            "held_out_figures_reproduced": sum(1 for k in LIU_HUI_HELD_OUT
                                               if liu_hui_table(*liu_hui_replay(*found["passing"][0]))[k] == table[k]),
            "held_out_figures_not_derived_from_another": len(LIU_HUI_HELD_OUT_INDEPENDENT),
            "most_held_out_figures_matched_by_another_convention": found["best_wrong"],
            "null_tables_tested": len(null_tables),
            "null_tables_fitted": null_fitted,
            "his_12_gon_squared_side": LIU_HUI_SQUARED_SIDES[12],
            "true_12_gon_squared_side_cut_off": true_twelve,
        },
        "transformation_a": {
            "statement": "the one-third rule was applied and the result fixed at hundredths of a square cun",
            "one_third_rule_on_his_figures": fstr(LIU_HUI_AREA_192 + literal),
            "rounded_to_hundredths": fstr(rounded),
            "his_stated_area": fstr(LIU_HUI_RESULT),
            "rounded_minus_192_gon": fstr(rounded - LIU_HUI_AREA_192),
            "transmitted_figures_reproduced": int(rounded == LIU_HUI_RESULT) + int(rounded - LIU_HUI_AREA_192 == LIU_HUI_ADDED),
            "transmitted_figures_tested": 2,
            "transmitted_figures_not_derived_from_another": 1,
            "free_choices": 0,
            "why_no_free_choice": "the rounding unit is the one the stated result 314 4/25 is written in",
            "supporting_checks_passed": 4,
            "supporting_checks_total": 4,
            "other_fractions_with_denominator_up_to_10_tested": nulls,
            "other_fractions_giving_his_result": 0,
        },
        "transformation_b": {
            "statement": "36 is the nearest 625th to the true gap between the circle and his printed 192-gon area",
            "true_gap_in_625ths_lies_between": ["71/2", "73/2"],
        },
        "transformation_c": {
            "statement": "a geometric tail 105*q/(1-q) with the ratio q taken from the 12-, 24- and 48-gon",
            "textual_hook": "one edition reads 'taking the area of the 12-gon as the rate', another 'the 192-gon'",
            "ratio_from_12_24_48_rounds_to": 36,
            "ratio_from_24_48_96_rounds_to": 35,
            "ratio_from_48_96_192_rounds_to": 35,
        },
        "reading": "A and B need no free choice; C needs the ratio to be taken at the first stage only",
        "oracle": "exact (certified intervals at 60 decimal digits)",
    }


# --------------------------------------------------------------------------- F2 Aryabhata

ARYABHATA_TABLE = [225, 449, 671, 890, 1105, 1315, 1520, 1719, 1910, 2093, 2267, 2431, 2585, 2728,
                   2859, 2978, 3084, 3177, 3256, 3321, 3372, 3409, 3431, 3438]
RADIUS = 3438
EXACT_ENTRIES = (8, 24)                                        # 30 and 90 degrees
ROUNDINGS = ("floor", "nearest", "ceil")
DERIVATION_ORDER = (("comp", 8), ("half", 8), ("comp", 4), ("half", 4), ("comp", 2), ("half", 2), ("comp", 1),
                    ("half", 20), ("comp", 10), ("half", 10), ("comp", 5), ("half", 14), ("comp", 7),
                    ("half", 22), ("comp", 11), ("seed", 12), ("half", 12), ("comp", 6), ("half", 6),
                    ("comp", 3), ("half", 18), ("comp", 9))


def unit_sines() -> list[Iv]:
    """sin(k * 3.75 degrees), k = 0 .. 24, by four half-angle steps from cos 60 = 1/2 and then the
    three-term recurrence s(k+1) = 2 c s(k) - s(k-1)."""
    one = Iv(SCALE, SCALE)
    c = Iv(SCALE // 2, SCALE // 2)
    for _ in range(4):
        c = iv_sqrt((one + c).over(2))
    s = iv_sqrt(one - iv_mul_pos(c, c))
    out = [Iv(0, 0), s]
    for _ in range(2, 25):
        out.append(iv_mul_pos(c, out[-1]).scale(2) - out[-2])
    req(all(v.hi - v.lo < SCALE // 10 ** 40 for v in out), "sine brackets are tight")
    req(out[8].lo <= SCALE // 2 <= out[8].hi and out[24].lo <= SCALE <= out[24].hi, "sin 30 and sin 90 are bracketed")
    return out


def round_sqrt(num: int, den: int, mode: str) -> int:
    """sqrt(num/den) rounded down, to nearest, or up."""
    req(num >= 0 and den > 0 and mode in ROUNDINGS, "round_sqrt arguments")
    s = isqrt(num // den)
    exact = (num == s * s * den)
    if mode == "floor":
        return s
    if mode == "ceil":
        return s if exact else s + 1
    return s + 1 if 4 * num >= den * (2 * s + 1) ** 2 else s


def derive_table(formula: str, half_mode: str, comp_mode: str) -> list[int]:
    """The 24 sines from R and R/2 by half-arcs and complements, whole numbers at every step.
    formula a: sin(x/2)^2 = R (R - cos x) / 2;  formula b: sin(x/2)^2 = (sin(x)^2 + (R - cos x)^2) / 4."""
    req(formula in ("a", "b"), "derivation formula")
    r = RADIUS
    t = {24: r, 8: r // 2}
    for op, k in DERIVATION_ORDER:
        if op == "comp":
            t[24 - k] = round_sqrt(r * r - t[k] * t[k], 1, comp_mode)
        elif op == "seed":
            t[12] = round_sqrt(r * r, 2, half_mode)
        else:
            cos = t[24 - k]
            if formula == "a":
                t[k // 2] = round_sqrt(r * (r - cos), 2, half_mode)
            else:
                t[k // 2] = round_sqrt(t[k] * t[k] + (r - cos) ** 2, 4, half_mode)
    req(sorted(t) == list(range(1, 25)), "derivation reaches all 24 entries")
    return [t[k] for k in range(1, 25)]


def literal_rule_variants() -> dict[str, int]:
    """Entries of the table reproduced by difference[n+1] = difference[n] - sine[n]/225 under each
    way of rounding the quotient, with the running sine kept whole or fractional."""
    out = {}
    for state, mode in product(("whole", "fractional"), ROUNDINGS + ("none",)):
        if state == "whole" and mode == "none":
            continue
        s, d, tab = Fraction(225), Fraction(225), [225]
        for _ in range(23):
            quotient = s / 225
            if mode == "floor":
                quotient = Fraction(quotient.__floor__())
            elif mode == "ceil":
                quotient = Fraction(quotient.__ceil__())
            elif mode == "nearest":
                quotient = Fraction((quotient + Fraction(1, 2)).__floor__())
            d -= quotient
            s += d
            tab.append((s + Fraction(1, 2)).__floor__())
        out[f"{state}_state_{mode}_quotient"] = sum(1 for a, b in zip(tab, ARYABHATA_TABLE) if a == b)
    return out


def threshold_window(values: dict[int, Iv], table: dict[int, int]) -> tuple[Fraction, Fraction] | None:
    """Given true values and tabulated whole numbers (each the floor or the floor plus one), return
    the window (lo, hi] of thresholds t such that 'round up exactly when the fraction is at least t'
    reproduces every entry, or None when no threshold does."""
    ups, downs = [], []
    for k, v in values.items():
        base = certain_floor(v)
        frac = Iv(v.lo - base * SCALE, v.hi - base * SCALE)
        if table[k] == base + 1:
            ups.append(frac.lo)
        elif table[k] == base:
            downs.append(frac.hi)
        else:
            return None
    lo = max(downs) if downs else 0
    hi = min(ups) if ups else SCALE
    if lo >= hi:
        return None
    return (Fraction(lo, SCALE), Fraction(hi, SCALE))


def f2_aryabhata() -> dict:
    table = ARYABHATA_TABLE
    sines = [v.scale(RADIUS) for v in unit_sines()]
    free = [k for k in range(1, 25) if k not in EXACT_ENTRIES]
    req(len(free) == 22, "22 entries are not fixed by geometry alone")
    nearest = {k: certain_floor(sines[k] + Iv(SCALE // 2, SCALE // 2)) for k in free}
    literal_misses = [k for k in free if nearest[k] != table[k - 1]]
    req(literal_misses == [6, 7, 16, 17, 18], "f2 literal claim fails at five entries")
    req([table[k - 1] - nearest[k] for k in literal_misses] == [-1, -1, 1, 1, 1], "f2 direction of the five deviations")

    # Above 45 degrees every entry is the true value rounded up.
    upper = list(range(13, 24))
    req(all(certain_floor(sines[k]) + 1 == table[k - 1] for k in upper), "f2 every entry above 45 degrees is rounded up")
    req([k for k in upper if nearest[k] != table[k - 1]] == [16, 17, 18], "f2 nearest fails above 45 degrees at 16, 17, 18")

    # One threshold in the sine / versed-sine chart.
    radius = Iv(RADIUS * SCALE, RADIUS * SCALE)
    chart = {k: (sines[k] if k <= 12 else radius - sines[k]) for k in free}
    chart_table = {k: (table[k - 1] if k <= 12 else RADIUS - table[k - 1]) for k in free}
    window = threshold_window(chart, chart_table)
    req(window is not None, "f2 one threshold reproduces all 22 entries in the sine / versed-sine chart")
    # Vary the chart and its labels together. The data do not select 45 degrees.
    same = [b for b in range(25) if threshold_window(
        {k: sines[k] if k <= b else radius - sines[k] for k in free},
        {k: table[k-1] if k <= b else RADIUS - table[k-1] for k in free}) == window]
    req(same == list(range(7, 14)), "f2 equivalent switches")
    lo, hi = window
    req(Fraction(7021, 10000) < lo < Fraction(7022, 10000) and Fraction(7205, 10000) < hi < Fraction(7206, 10000),
        "f2 threshold window")
    sine_only = threshold_window({k: sines[k] for k in free}, {k: table[k - 1] for k in free})
    req(sine_only is None, "f2 no single threshold works when every entry is treated as a sine")
    # Control: change one entry by one unit, in the direction that keeps it a floor or a floor plus one.
    still_fit = []
    for k in free:
        base = certain_floor(chart[k])
        flipped = dict(chart_table)
        flipped[k] = base if chart_table[k] == base + 1 else base + 1
        if threshold_window(chart, flipped) is not None:
            still_fit.append(k)
    req(still_fit == [3, 18], "f2 only the two entries nearest the threshold can be changed without breaking it")

    # Geometric derivation by half-arcs and complements, 18 procedures.
    truth = [nearest.get(k, table[k - 1]) for k in range(1, 25)]
    scores = {}
    for formula, half_mode, comp_mode in product("ab", ROUNDINGS, ROUNDINGS):
        got = derive_table(formula, half_mode, comp_mode)
        scores[f"{formula}_{half_mode}_{comp_mode}"] = (
            sum(1 for x, y in zip(got, table) if x == y), sum(1 for x, y in zip(got, truth) if x == y),
            [i + 1 for i in range(24) if got[i] != table[i]])
    best = max(scores, key=lambda name: scores[name][0])
    req(best == "b_nearest_ceil" and scores[best][0] == 22 and scores[best][2] == [6, 7],
        "f2 best derivation: half-chord formula, nearest, complements rounded up; misses entries 6 and 7")
    req(sorted(v[0] for v in scores.values())[-2] == 20, "f2 runner-up derivation matches 20")
    req(max(v[1] for v in scores.values()) == 21, "f2 no derivation in the family regenerates the correctly rounded table")

    # The rule itself. Literal reading, every rounding of the quotient.
    variants = literal_rule_variants()
    req(max(variants.values()) == 7, "f2 literal rule regenerates at most 7 entries under every rounding tried")
    # Transformed: the second difference of sines is the sine times 2(1 - cos h), an exact identity.
    checked = 0
    for t in (Fraction(1, 2), Fraction(1, 3), Fraction(2, 5), Fraction(1, 7), Fraction(3, 8), Fraction(1, 30)):
        c, s = (1 - t * t) / (1 + t * t), 2 * t / (1 + t * t)
        seq = [Fraction(0), s]
        for _ in range(23):
            seq.append(2 * c * seq[-1] - seq[-2])
        for n in range(1, 24):
            req(seq[n + 1] - 2 * seq[n] + seq[n - 1] == -2 * (1 - c) * seq[n], "f2 second-difference identity")
            req(seq[n] * seq[n] - seq[n + 1] * seq[n - 1] == s * s, "f2 the recurrence is a rotation: s(n)^2 - s(n+1) s(n-1) = s(1)^2")
            checked += 1
    one = Iv(SCALE, SCALE)
    cos_h = iv_sqrt(one - iv_mul_pos(unit_sines()[1], unit_sines()[1]))
    divisor = iv_div_pos(one, (one - cos_h).scale(2))
    req(between(divisor, 233 + Fraction(31, 60), 233 + Fraction(32, 60)), "f2 exact divisor lies between 233;31 and 233;32")
    wrong_divisors = [d for d in range(229, 239) if between(divisor, d - Fraction(1, 100), d + Fraction(1, 100))]
    req(wrong_divisors == [], "f2 no whole divisor from 229 to 238 is the exact one")
    return {
        "source": "Aryabhata, Aryabhatiya (499 CE): the 24 sines for radius 3438 and the rule for their differences",
        "table_literal_claim": "each entry is the true value rounded to the nearest whole number",
        "table_literal_failure": "entries 6 and 7 are one too small, entries 16, 17 and 18 one too large",
        "table_transformation": {
            "statement": "sines up to 45 degrees and versed sines (radius minus sine) beyond, a fraction "
                         "counted as a unit only when it reaches one threshold",
            "threshold_window": [fstr(Fraction((lo * 10000).__ceil__(), 10000)), fstr(Fraction((hi * 10000).__floor__(), 10000))],
            "entries_reproduced": 22,
            "entries_not_fixed_by_geometry": 22,
            "window_contains_one_half": lo < Fraction(1, 2) <= hi,
            "window_contains_two_thirds": lo < Fraction(2, 3) <= hi,
            "window_contains_seven_tenths": lo < Fraction(7, 10) <= hi,
            "window_contains_43_sixtieths": lo < Fraction(43, 60) <= hi,
            "window_contains_three_quarters": lo < Fraction(3, 4) <= hi,
            "single_threshold_exists_if_all_entries_are_sines": False,
            "one_entry_changes_tested": 22,
            "one_entry_changes_still_fitting": still_fit,
        },
        "upper_half": {
            "entries_13_to_23_all_rounded_up": True,
            "of_which_nearest_rounding_fails": [16, 17, 18],
        },
        "geometric_derivation": {
            "procedures_tested": len(scores),
            "best": "half-chord formula b, half-arcs to nearest, complements rounded up",
            "best_entries_matching": scores[best][0],
            "best_misses": scores[best][2],
            "scores_against_the_table": {k: v[0] for k, v in sorted(scores.items())},
            "best_score_against_the_correctly_rounded_table": max(v[1] for v in scores.values()),
        },
        "rule_literal_claim": "difference[n+1] = difference[n] - sine[n]/225 regenerates the table",
        "rule_entries_matching_by_rounding_variant": dict(sorted(variants.items())),
        "rule_transformation": {
            "statement": "the divisor is 1 / (2 (1 - cos 3.75 degrees)); the rule is then an exact identity",
            "exact_divisor_lies_between_sexagesimal": ["233;31", "233;32"],
            "identity_instances_checked_on_rational_rotations": checked,
            "whole_divisors_229_to_238_equal_to_it": 0,
        },
        "oracle": "exact (certified intervals at 60 decimal digits; exhaustive over the declared procedures)",
    }


# --------------------------------------------------------------------------- F3 Shen Kuo

SHEN_KUO_NOTE_COUNT = 52             # in the small-print note, with a recorded variant reading 43
SHEN_KUO_MAIN_TEXT_COUNT = 43
SHEN_KUO_TRANSMITTED = {             # number of points -> figure as it stands in the text read
    4: 81, 9: 19683, 16: 43046721, 25: 847288609443, 36: 150094635282031926,
    19: 1062261467, 38: 1350851717448287334,
}


def myriads(n: int) -> int:
    """How many times the word for ten thousand is written: the largest m with 10^(4m) <= n."""
    req(n > 0, "myriads of a positive number")
    return (len(str(n)) - 1) // 4


def shortest_addition_chain(target: int) -> int:
    """Fewest multiplications that build x^target from x, each step multiplying two powers already made."""
    req(target >= 1, "addition chain target")
    limit = 0
    while True:
        def extend(chain: list[int]) -> bool:
            if chain[-1] == target:
                return True
            if len(chain) - 1 == limit:
                return False
            for i in range(len(chain) - 1, -1, -1):
                for j in range(i, -1, -1):
                    nxt = chain[i] + chain[j]
                    if chain[-1] < nxt <= target and extend(chain + [nxt]):
                        return True
            return False
        if extend([1]):
            return limit
        limit += 1


def common_leading_digits(a: int, b: int) -> int:
    count = 0
    for x, y in zip(str(a), str(b)):
        if x != y:
            break
        count += 1
    return count


def f3_shen_kuo() -> dict:
    req(myriads(3 ** 361) == SHEN_KUO_MAIN_TEXT_COUNT, "f3 3^361 needs the word written 43 times, as the main text says")
    req(myriads(3 ** 361) != SHEN_KUO_NOTE_COUNT, "f3 literal claim of the note fails")
    exact, off = [], {}
    for points, value in sorted(SHEN_KUO_TRANSMITTED.items()):
        if value == 3 ** points:
            exact.append(points)
        else:
            off[points] = value
    req(exact == [4, 9, 16, 25] and sorted(off) == [19, 36, 38], "f3 four figures are exact and three are not")
    # One row of 19: exactly one numeral character is missing.
    req(3 ** 19 - off[19] == 10 ** 8, "f3 the row figure is short by exactly one hundred million")
    # The other two are even, so they are not a product of position counts, which are all odd.
    req(off[36] % 2 == 0 and off[38] % 2 == 0, "f3 two figures are even")
    req(off[19] ** 2 != off[38] and (3 ** 19) ** 2 == 3 ** 38, "f3 the two-row figure is not the square of the corrupted row figure")
    slips = 0
    for points in (36, 38):
        wrong, right = str(off[points]), str(3 ** points)
        req(len(wrong) == len(right), "f3 same number of digits")
        if sum(1 for x, y in zip(wrong, right) if x != y) <= 2:
            slips += 1
        for other in range(1, 60):
            if off[points] == 3 ** other or off[points] == 2 * 3 ** other:
                slips += 1
    req(slips == 0, "f3 no single-step slip in the declared family explains the two long figures")
    # His quick procedure: square the row, cube, cube, multiply by the row. Six multiplications, five after the squaring.
    row, chain = 3 ** 19, [1, 2, 4, 6, 12, 18, 19]
    req(((row ** 2) ** 3) ** 3 * row == 3 ** 361, "f3 the described procedure gives 3^361")
    req(all(any(chain[k] == chain[i] + chain[j] for i in range(k) for j in range(k)) for k in range(1, len(chain))),
        "f3 his steps form an addition chain")
    req(shortest_addition_chain(19) == len(chain) - 1 == 6, "f3 no shorter chain for 19 exists")
    boards = [side for side in range(2, 26) if myriads(3 ** (side * side)) == SHEN_KUO_NOTE_COUNT]
    rows = [k for k in range(1, 31) if myriads(3 ** (19 * k)) == SHEN_KUO_NOTE_COUNT]
    req(boards == [21] and rows == [23], "f3 only a 21-line board, or 23 rows of 19, gives 52")
    return {
        "source": "Shen Kuo, Dream Pool Essays, chapter 18 (1088), as it stands on Chinese Wikisource",
        "literal_claim": "every figure in the passage is the exact count",
        "figures_checked": len(SHEN_KUO_TRANSMITTED),
        "figures_exact": len(exact),
        "main_text_count_of_myriads": SHEN_KUO_MAIN_TEXT_COUNT,
        "main_text_count_fits_3_to_361": True,
        "note_count_of_myriads": SHEN_KUO_NOTE_COUNT,
        "note_also_says_multiply_by_ten_thousand_this_many_times": 43,
        "row_of_19": {
            "transmitted": off[19], "exact": 3 ** 19,
            "transformation": "one numeral character (a single 'one') is missing; the gap is exactly 10^8",
        },
        "board_of_36_points": {
            "transmitted": str(off[36]), "exact": str(3 ** 36),
            "leading_digits_in_common": common_leading_digits(off[36], 3 ** 36), "digits": len(str(off[36])),
            "transmitted_is_even": True,
        },
        "two_rows_38_points": {
            "transmitted": str(off[38]), "exact": str(3 ** 38),
            "leading_digits_in_common": common_leading_digits(off[38], 3 ** 38), "digits": len(str(off[38])),
            "transmitted_is_even": True,
        },
        "long_figures_explained_by_a_single_step_slip": 0,
        "quick_procedure": {
            "exponents_reached": chain,
            "multiplications": len(chain) - 1,
            "fewest_possible_for_19": shortest_addition_chain(19),
        },
        "fits_the_search_found_for_52": {
            "board_sides_2_to_25": boards,
            "rows_of_19_from_1_to_30": rows,
            "status": "ruled out by the text itself: it names 361 points, and the same note says 43 multiplications",
        },
        "verdict": "the row figure is a one-character slip; the two long figures are corrupt in their tails with no "
                   "single-step explanation; 52 is a slip the note itself contradicts",
        "oracle": "exact",
    }


# --------------------------------------------------------------------------- F4 Plutarch

PLUTARCH_FIRST = 103049
PLUTARCH_FIRST_VARIANT = 101049
PLUTARCH_SECOND = 310952


def little_schroeder(count: int) -> list[int]:
    s = [0, 1, 1]
    for n in range(3, count + 1):
        s.append(((6 * n - 9) * s[n - 1] - (n - 3) * s[n - 2]) // n)
    return s


def bracket_trees(leaves: tuple) -> list:
    """All bracketings of a row of leaves, as nested tuples; a group has two or more members."""
    if len(leaves) == 1:
        return [leaves[0]]
    out = []

    def split(rest: tuple, parts: list) -> None:
        if not rest:
            if len(parts) >= 2:
                out.append(tuple(parts))
            return
        for cut in range(1, len(rest) + 1):
            if cut == len(rest) and not parts:
                continue
            for sub in bracket_trees(rest[:cut]):
                split(rest[cut:], parts + [sub])

    split(leaves, [])
    return out


def negation_has_one_operand(tree) -> bool:
    """The first leaf (the negation sign) sits in a group of exactly two members."""
    while isinstance(tree, tuple):
        if tree[0] == "N":
            return len(tree) == 2
        tree = tree[0]
    return False


def left_path_total(n: int, s: list[int]) -> int:
    """Sum, over all bracketings of n letters, of the number of constituents that begin the string."""
    forests = {}

    def forest(total: int, parts: int) -> int:
        if parts == 0:
            return 1 if total == 0 else 0
        key = (total, parts)
        if key not in forests:
            forests[key] = sum(s[a] * forest(total - a, parts - 1) for a in range(1, total - parts + 2))
        return forests[key]

    path = {1: 1}
    for m in range(2, n + 1):
        tot = 0
        for parts in range(2, m + 1):
            tot += forest(m, parts)
            for a in range(1, m - parts + 2):
                tot += path[a] * forest(m - a, parts - 1)
        path[m] = tot
    return path[n]


def greek_one_letter_neighbours(value: int) -> set[int]:
    """Numbers obtained by replacing one alphabetic numeral letter with another of the same rank.
    Myriads are a multiplier written with its own letters; a zero has no letter."""
    out = set()
    digits = []
    weight, rest = 1, value
    while rest:
        digits.append((rest % 10, weight))
        rest //= 10
        weight *= 10
    for digit, weight in digits:
        if digit:
            for other in range(1, 10):
                if other != digit:
                    out.add(value + (other - digit) * weight)
    return out


def f4_plutarch() -> dict:
    s = little_schroeder(12)
    req(s[10] == PLUTARCH_FIRST, "f4 first number is the tenth little Schroeder number")
    model = (s[10] + s[11]) // 2
    req(model == 310954 and model != PLUTARCH_SECOND, "f4 literal claim fails by two")
    # The model on its own terms: bracketings of NOT x1 .. x10 where the negation has one operand.
    for n in range(1, 7):
        letters = ("N",) + tuple(f"x{i}" for i in range(1, n + 1))
        brute = sum(1 for t in bracket_trees(letters) if negation_has_one_operand(t))
        req(2 * brute == s[n] + s[n + 1], "f4 brute-force count equals half the sum of two Schroeder numbers")
        req(brute == left_path_total(n, s), "f4 same count as constituents that begin the string")
    req(left_path_total(10, s) == model, "f4 the model at ten letters, by a second method")
    family = {
        "negation_on_a_constituent_that_begins_the_string": model,
        "all_bracketings_of_eleven_letters": s[11],
        "negation_on_the_whole_only": s[10],
        "negation_on_the_whole_or_the_first_letter": 2 * s[10],
        "beginning_constituents_other_than_the_whole": model - s[10],
        "eleventh_minus_tenth_schroeder": s[11] - s[10],
        "three_times_the_tenth": 3 * s[10],
        "large_schroeder_number": 2 * s[11],
        "tenth_plus_eleventh": s[10] + s[11],
        "twice_the_eleventh_minus_the_tenth": 2 * s[11] - s[10],
        "eleventh_minus_twice_the_tenth": s[11] - 2 * s[10],
    }
    neighbours = greek_one_letter_neighbours(PLUTARCH_SECOND)
    req(len(neighbours) == 40, "f4 one-letter neighbours of the transmitted number")
    within = sorted(name for name, value in family.items() if value in neighbours)
    req(within == ["negation_on_a_constituent_that_begins_the_string"], "f4 only the model is one letter away")
    req(PLUTARCH_FIRST_VARIANT in greek_one_letter_neighbours(PLUTARCH_FIRST), "f4 the attested variant of the first number is one letter away")
    req(PLUTARCH_FIRST - PLUTARCH_FIRST_VARIANT == 2000 and model - PLUTARCH_SECOND == 2, "f4 both gaps are two units of one rank")
    # Second candidate: the string with no brackets has two readings under the model; leave both out.
    flat = ("N",) + tuple(f"x{i}" for i in range(1, 5))
    flat_readings = [t for t in bracket_trees(flat) if negation_has_one_operand(t)
                     and (t == (("N", "x1"), "x2", "x3", "x4") or t == ("N", ("x1", "x2", "x3", "x4")))]
    req(len(flat_readings) == 2, "f4 the unbracketed string has exactly two readings")
    req(model - 2 == PLUTARCH_SECOND, "f4 the model without those two readings is the transmitted number")
    return {
        "source": "Plutarch, Table-Talk VIII.9 and On Stoic Self-Contradictions 29, reporting Hipparchus",
        "literal_claim": "the second number is half the sum of the tenth and eleventh little Schroeder numbers",
        "literal_failure": "that is 310954; the transmitted number is 310952",
        "model_on_its_own_terms": "bracketings of a negation sign followed by ten letters in which the negation governs "
                                  "exactly one constituent; equal to the number of constituents that begin the string",
        "model_checked_by_brute_force_up_to_letters": 6,
        "candidate_a": {
            "statement": "a copyist read the numeral letter for 4 as short for the word two (Netz, reported by Acerbi 2003)",
            "prior_work": "this is the published explanation; nothing here is new",
            "one_letter_neighbours_of_the_transmitted_number": len(neighbours),
            "other_counting_rules_tested": len(family) - 1,
            "other_counting_rules_one_letter_away": 0,
            "attested_variant_of_the_first_number": PLUTARCH_FIRST_VARIANT,
            "attested_variant_is_one_letter_away": True,
            "both_gaps_are_two_units_of_one_rank": True,
        },
        "candidate_b": {
            "statement": "the string with no brackets at all was left out: under the model it has two readings",
            "prior_work": "Acerbi considers and rejects removing two cases: Stoic logic does not allow it",
            "model_minus_two": model - 2,
            "equals_the_transmitted_number": True,
            "counting_the_two_readings_once_gives": model - 1,
            "that_value_is_also_one_letter_from_the_transmitted_number": (model - 1) in neighbours,
        },
        "verdict": "neither candidate is certified here; candidate A is the published explanation, candidate B fits exactly but is rejected in the literature",
        "both_numbers_are_written_out_in_words_in_the_edition_read": True,
        "oracle": "exact",
    }


# --------------------------------------------------------------------------- F5 Plimpton 322

PLIMPTON_GENERATORS = ((12, 5, 1), (64, 27, 1), (75, 32, 1), (125, 54, 1), (9, 4, 1), (20, 9, 1), (54, 25, 1),
                       (32, 15, 1), (25, 12, 1), (81, 40, 1), (2, 1, 15), (48, 25, 1), (15, 8, 1), (50, 27, 1),
                       (9, 5, 1))
PLIMPTON_TABLET_SHORT = (119, 3367, 4601, 12709, 65, 319, 2291, 799, 541, 4961, 45, 1679, 25921, 1771, 56)
PLIMPTON_TABLET_DIAGONAL = (169, 11521, 6649, 18541, 97, 481, 3541, 1249, 769, 8161, 75, 2929, 289, 3229, 53)
PLIMPTON_TABLET_FIRST_COLUMN = {2: (1, 56, 56, 58, 14, 56, 15), 8: (1, 41, 33, 59, 3, 45)}


def slip_types(wrong: int, right: int) -> list[str]:
    out = []
    if wrong == right * right:
        out.append("square")
    if 2 * wrong == right:
        out.append("half")
    if wrong == 2 * right:
        out.append("double")
    a, b = base60(wrong), base60(right)
    if len(a) == len(b):
        diffs = [(x, y) for x, y in zip(a, b) if x != y]
        if len(diffs) == 1 and abs(diffs[0][0] - diffs[0][1]) in (1, 10):
            out.append("one_wedge")
    return out


def merged_digits(right: tuple, wrong: tuple) -> bool:
    """wrong is right with two neighbouring base-60 digits added into one place."""
    if len(wrong) != len(right) - 1:
        return False
    return any(right[:i] + (right[i] + right[i + 1],) + right[i + 2:] == wrong for i in range(len(right) - 1))


def f5_plimpton() -> dict:
    cells, slips = 0, {}
    for row, (p, q, k) in enumerate(PLIMPTON_GENERATORS, start=1):
        req(p > q > 0 and gcd(p, q) == 1, "f5 generator pair")
        short, long_, diagonal = k * (p * p - q * q), k * 2 * p * q, k * (p * p + q * q)
        req(short * short + long_ * long_ == diagonal * diagonal, "f5 right triangle")
        for name, expected, tablet in (("short_side", short, PLIMPTON_TABLET_SHORT[row - 1]),
                                       ("diagonal", diagonal, PLIMPTON_TABLET_DIAGONAL[row - 1])):
            cells += 1
            if tablet != expected:
                slips[f"row_{row}_{name}"] = {"tablet": base60(tablet), "expected": base60(expected),
                                              "slip": slip_types(tablet, expected)}
        if row in PLIMPTON_TABLET_FIRST_COLUMN:
            ratio = Fraction(diagonal, long_) ** 2
            digits = tuple(sexagesimal(ratio, 8))
            while digits[-1] == 0:
                digits = digits[:-1]
            req(sum(Fraction(d, 60 ** i) for i, d in enumerate(digits)) == ratio, "f5 first column terminates")
            tablet_digits = PLIMPTON_TABLET_FIRST_COLUMN[row]
            req(merged_digits(digits, tablet_digits), "f5 first-column slip is two places written as one")
            slips[f"row_{row}_first_column"] = {"tablet": list(tablet_digits), "expected": list(digits),
                                                "slip": ["two_places_merged"]}
    req(sorted(slips) == ["row_13_short_side", "row_15_diagonal", "row_2_diagonal", "row_2_first_column",
                          "row_8_first_column", "row_9_short_side"], "f5 the six known discrepancies and no others")
    req(slips["row_9_short_side"]["slip"] == ["one_wedge"] and slips["row_13_short_side"]["slip"] == ["square"]
        and slips["row_15_diagonal"]["slip"] == ["half"], "f5 three slips are simple transformations")
    # Row 2, diagonal: search sums, differences and products of the row's own quantities.
    p, q = 64, 27
    quantities = [p, q, p * p, q * q, p * q, 2 * p * q, p * p - q * q, p * p + q * q, p + q, p - q,
                  (p + q) ** 2, (p - q) ** 2]
    wrong, hits = PLIMPTON_TABLET_DIAGONAL[1], 0
    for a, b in product(quantities, repeat=2):
        for value in (a + b, a - b, a * b):
            for shift in (1, 60, 3600):
                if value == wrong * shift or value * shift == wrong:
                    hits += 1
    for a, b, c in product(quantities, repeat=3):
        for sb, sc in product((1, -1), repeat=2):
            if a + sb * b + sc * c == wrong:
                hits += 1
    req(slips["row_2_diagonal"]["slip"] == [] and hits == 0, "f5 the row 2 diagonal is not explained by the declared family")
    return {
        "source": "Plimpton 322 (Old Babylonian tablet), columns for the short side and the diagonal",
        "literal_claim": "every cell is the value given by the generating pair",
        "cells_checked": cells,
        "cells_differing": 4,
        "first_column_cells_checked": len(PLIMPTON_TABLET_FIRST_COLUMN),
        "discrepancies": dict(sorted(slips.items())),
        "explained_by_a_single_step_transformation": 5,
        "unexplained_by_the_declared_family": ["row_2_diagonal"],
        "row_2_arithmetic_combinations_hitting_the_tablet_value": hits,
        "oracle": "exact",
    }


# --------------------------------------------------------------------------- F6 Jing Fang

JING_FANG_BASE = 3 ** 11
JING_FANG_TRANSMITTED_STEP_53 = 176776


def fifths_chain(steps: int, unit: int, mode: str) -> list[Fraction]:
    """Lengths after each step of two thirds (or four thirds, to stay within the octave), kept as
    whole multiples of 1/unit and cut off or rounded at every step; unit 0 keeps exact fractions."""
    req(mode in ("exact", "floor", "nearest"), "chain mode")
    v, out = Fraction(JING_FANG_BASE), [Fraction(JING_FANG_BASE)]
    for _ in range(steps):
        nxt = v * Fraction(2, 3)
        if nxt < Fraction(JING_FANG_BASE, 2):
            nxt = v * Fraction(4, 3)
        if mode == "floor":
            nxt = Fraction((nxt * unit).__floor__(), unit)
        elif mode == "nearest":
            nxt = Fraction((nxt * unit + Fraction(1, 2)).__floor__(), unit)
        v = nxt
        out.append(v)
    return out


def f6_jing_fang() -> dict:
    req(JING_FANG_BASE == 177147, "f6 base length")
    exact = fifths_chain(59, 1, "exact")
    req(exact[53] == Fraction(2 ** 84, 3 ** 42), "f6 exact length after 53 steps")
    req(exact[12] == Fraction(2 ** 19, 3) and exact[11] == 2 ** 17, "f6 the twelfth pitch is 131072, the thirteenth 174762 and two thirds")
    req(exact[53].__floor__() == 176777 and exact[53].__floor__() != JING_FANG_TRANSMITTED_STEP_53, "f6 literal claim fails by one unit")
    req(3 ** 53 > 2 ** 84 and Fraction(3 ** 53, 2 ** 84) < Fraction(1003, 1000), "f6 the comma of 53 fifths")
    hits = []
    for power in range(0, 8):
        for mode in ("floor", "nearest"):
            if fifths_chain(53, 3 ** power, mode)[53].__floor__() == JING_FANG_TRANSMITTED_STEP_53:
                hits.append(f"units_of_one_over_3^{power}_{mode}")
    for places in range(0, 5):
        for mode in ("floor", "nearest"):
            if fifths_chain(53, 10 ** places, mode)[53].__floor__() == JING_FANG_TRANSMITTED_STEP_53:
                hits.append(f"decimal_places_{places}_{mode}")
    req(hits == ["units_of_one_over_3^3_floor"], "f6 one convention in the family gives the transmitted figure")
    candidate = fifths_chain(59, 27, "floor")
    differing = [n for n in range(1, 60) if candidate[n].__floor__() != exact[n].__floor__()]
    return {
        "source": "Jing Fang (1st century BCE), sixty pitches on the base 177147, as reported in the Hou Han shu",
        "literal_claim": "the length after 53 steps is the exact value 2^84 / 3^42",
        "literal_failure": "the exact value is 176777 and a fraction; the figure recalled for the text is 176776",
        "conventions_tested": 26,
        "conventions_giving_the_transmitted_figure": hits,
        "candidate": "lengths kept in 27ths and cut off at every step",
        "prediction": {
            "statement": "if the candidate is right, the whole-number parts of these steps are one less than the exact values",
            "steps_where_candidate_and_exact_differ": differing,
            "candidate_whole_parts_at_those_steps": [candidate[n].__floor__() for n in differing],
        },
        "verdict": "not certified here: one convention out of 26 fits one number; the other 59 transmitted lengths can test it",
        "oracle": "exact",
    }


# --------------------------------------------------------------------------- F7 Jupiter

def f7_jupiter() -> dict:
    v1, v2, days = Fraction(1, 5), Fraction(19, 120), 60
    slope = (v1 - v2) / days
    total = days * (v1 + v2) / 2
    req(total == Fraction(43, 4), "f7 total displacement 10;45 degrees")
    vc_squared = v1 * v1 - slope * total
    req(vc_squared == Fraction(937, 28800), "f7 square of the crossing velocity")
    # The crossing velocity is irrational: bracket it with whole-number square roots.
    places = 12
    root = isqrt(vc_squared.numerator * 60 ** (2 * places) // vc_squared.denominator)
    lo, hi = Fraction(root, 60 ** places), Fraction(root + 1, 60 ** places)
    req(lo * lo <= vc_squared < hi * hi, "f7 bracket of the crossing velocity")
    t_lo, t_hi = (v1 - hi) / slope, (v1 - lo) / slope
    exact_digits = sexagesimal(t_lo, 6)
    req(exact_digits == sexagesimal(t_hi, 6) and exact_digits == [28, 15, 42, 0, 44, 58, 33], "f7 certified crossing time")
    cut = Fraction(isqrt(vc_squared.numerator * 60 ** 10 // vc_squared.denominator), 60 ** 5)
    req(sexagesimal(cut, 5) == [0, 10, 49, 20, 44, 58], "f7 crossing velocity cut at five places")
    from_cut = (v1 - cut) / slope
    req(from_cut == 28 + Fraction(15, 60) + Fraction(42, 3600) + Fraction(48, 60 ** 4), "f7 crossing time from the cut velocity")
    req(sexagesimal(days - from_cut, 4) == [31, 44, 17, 59, 12], "f7 the remaining time from the cut velocity")
    # Control: cut the velocity at any other number of places and the printed digits do not come out.
    other_cuts = []
    for p in (1, 2, 3, 4, 6, 7, 8, 9, 10, 11):
        other = Fraction(isqrt(vc_squared.numerator * 60 ** (2 * p) // vc_squared.denominator), 60 ** p)
        if sexagesimal((v1 - other) / slope, 4) == [28, 15, 42, 0, 48]:
            other_cuts.append(p)
    req(other_cuts == [], "f7 no other cut gives the printed digits")
    return {
        "source": "Ossendrijver, Science 351 (2016), modern values printed for the Babylonian trapezoid procedure",
        "literal_claim": "the printed crossing time 28;15,42,0,48 is the exact crossing time",
        "literal_failure": "the exact crossing time is 28;15,42,0,44,58,33,...",
        "transformation": "the crossing velocity was cut at five sexagesimal places, 0;10,49,20,44,58, before the time was formed",
        "time_from_cut_velocity": [28, 15, 42, 0, 48],
        "remaining_time_from_cut_velocity": [31, 44, 17, 59, 12],
        "cut_place_is_the_one_the_paper_prints_for_the_velocity": True,
        "other_cut_places_tested": 10,
        "other_cut_places_giving_the_printed_digits": 0,
        "exact_time_whole_part_and_six_places": exact_digits,
        "oracle": "exact",
    }


# --------------------------------------------------------------------------- F8 radius ratios

INCENTRE_LATTICES_ROWS = {2: Fraction(1547, 10000), 3: Fraction(2247, 10000), 4: Fraction(2649, 10000)}
INCENTRE_LATTICES_SQUARE = Fraction(4142, 10000)


def f8_radius_ratios() -> dict:
    """Closes a lead left open in the first package: the hole radius given by the tangent-sphere
    quadratic form for n+1 equal spheres, (n+1)(r+1)^2 = 2n, against the simplex rows printed in
    incentre-lattices research/2-chemistry.md."""
    matched = {}
    for n, printed in INCENTRE_LATTICES_ROWS.items():
        r = iv_sqrt(iv_exact(Fraction(2 * n, n + 1))) - Iv(SCALE, SCALE)
        req(between(r, printed - Fraction(1, 20000), printed + Fraction(1, 20000)), "f8 simplex hole ratio matches the printed row")
        matched[str(n)] = fstr(printed)
    for n in range(2, 200):
        req(2 - Fraction(2 * n, n + 1) == Fraction(2, n + 1), "f8 (r+1)^2 falls short of 2 by exactly 2/(n+1)")
    root2_minus_1 = iv_sqrt(Iv(2 * SCALE, 2 * SCALE)) - Iv(SCALE, SCALE)
    req(between(root2_minus_1, INCENTRE_LATTICES_SQUARE - Fraction(1, 20000), INCENTRE_LATTICES_SQUARE + Fraction(1, 20000)),
        "f8 the limit is the square and cube row")
    cube_equal = [n for n in range(2, 200) if isqrt(n) ** 2 == n and isqrt(n) - 1 == 1]
    checkerboard_equal = [n for n in range(2, 200) if n % 2 == 0 and isqrt(n // 2) ** 2 == n // 2 and isqrt(n // 2) - 1 == 1]
    req(cube_equal == [4] and checkerboard_equal == [8], "f8 hole equals ball only at n = 4 (cube) and n = 8 (checkerboard)")
    return {
        "source": "Descartes / Soddy-Gosset quadratic form at n+1 equal spheres, against incentre-lattices",
        "simplex_hole_ratio": "(n+1)(r+1)^2 = 2n",
        "rows_matched_in_incentre_lattices_table": matched,
        "gap_to_the_limit": "(r+1)^2 = 2 - 2/(n+1), so r tends to sqrt(2) - 1",
        "limit_matches_the_square_and_cube_row": fstr(INCENTRE_LATTICES_SQUARE),
        "cube_family_hole_equals_ball_only_at_dimension": cube_equal,
        "checkerboard_family_hole_equals_ball_only_at_dimension": checkerboard_equal,
        "oracle": "exact",
    }


# --------------------------------------------------------------------------- Law 2b records

def law2b_records(cases: dict) -> dict:
    """Records in the form taken by aletheia.gates_v2.certify_transformational_steelman. Every count
    is read from the cases computed above. run_law2b_gate.py feeds them to the gate."""
    f1, f2, f7 = cases["F1_liu_hui_added_term"], cases["F2_aryabhata_sine_table"], cases["F7_jupiter_crossing_time"]
    replay = f1["replay_of_his_working_figures"]

    def rescue(**kw):
        base = {"proposed_verdict": "TRANSFORMED_EXACT", "literal_failed": True, "fixed_globally": True,
                "residual_gap": "0", "max_residual_gap": "0", "relabelled_as_literal": False,
                "surviving_obstruction": None, "obstruction_survives_all_searched": False, "max_null_rate": "1/10"}
        base.update(kw)
        return base

    return {
        "F1_liu_hui_added_term": rescue(
            literal_failure_witness="one third of 105/625 is 35/625 but the text adds 36/625",
            families_searched=["T2_AFFINE_BREGMAN", "T3_METRIC_CHART", "T7_ORDER_DOMAIN_RESIDUAL"],
            transform_family="T3_METRIC_CHART",
            preserved_invariant_core="one-third extrapolation from the 96-gon and 192-gon areas",
            modified_hypotheses=("result quoted to the nearest hundredth, the unit the stated result is written in; "
                                 "36/625 is that result minus the 192-gon area; the added term and the stated area "
                                 "are tied by the text's own sum and count as one constraint"),
            transform_rank=1, transform_dof=f1["transformation_a"]["free_choices"],
            held_out_constraints=f1["transformation_a"]["transmitted_figures_not_derived_from_another"],
            target_pass_count=f1["transformation_a"]["transmitted_figures_reproduced"],
            target_total_count=f1["transformation_a"]["transmitted_figures_tested"],
            null_false_passes=f1["transformation_a"]["other_fractions_giving_his_result"],
            null_total=f1["transformation_a"]["other_fractions_with_denominator_up_to_10_tested"]),
        "F1_liu_hui_working_figures": rescue(
            literal_failure_witness="his squared side of the 12-gon is 267949193445 but the true value cut off is 267949192431",
            families_searched=["T7_ORDER_DOMAIN_RESIDUAL"],
            transform_family="T7_ORDER_DOMAIN_RESIDUAL",
            preserved_invariant_core="his doubling step: quarter square, long leg, short leg, new squared side",
            modified_hypotheses=("long leg kept to one decimal place of a hu and every remainder cut off; the convention "
                                 "is fixed on the first figure and tested on the five that follow, of which three "
                                 "are not derived from another"),
            transform_rank=1, transform_dof=2, held_out_constraints=replay["held_out_figures_not_derived_from_another"],
            target_pass_count=replay["held_out_figures_reproduced"], target_total_count=replay["held_out_figures"],
            null_false_passes=replay["null_tables_fitted"], null_total=replay["null_tables_tested"]),
        "F2_aryabhata_table": rescue(
            literal_failure_witness="entries 6 and 7 are one below and entries 16, 17, 18 one above the nearest whole number",
            families_searched=["T3_METRIC_CHART", "T6_SUBSPACE_PROJECTION", "T7_ORDER_DOMAIN_RESIDUAL"],
            transform_family="T7_ORDER_DOMAIN_RESIDUAL",
            preserved_invariant_core="each entry is the floor of the true value or one more",
            modified_hypotheses=("sines to 45 degrees and versed sines beyond; one rounding threshold between 0.7022 and 0.7205 "
                                 "instead of one half; the constraints counted are the entries forced by the other 21 "
                                 "when left out, which leaves aside the two that set the ends of the threshold window"),
            transform_rank=1, transform_dof=2,
            held_out_constraints=(f2["table_transformation"]["entries_not_fixed_by_geometry"]
                                  - len(f2["table_transformation"]["one_entry_changes_still_fitting"])),
            target_pass_count=f2["table_transformation"]["entries_reproduced"],
            target_total_count=f2["table_transformation"]["entries_not_fixed_by_geometry"],
            null_false_passes=len(f2["table_transformation"]["one_entry_changes_still_fitting"]),
            null_total=f2["table_transformation"]["one_entry_changes_tested"]),
        "F2_aryabhata_rule": rescue(
            literal_failure_witness="with divisor 225 the rule regenerates at most 7 of the 24 entries under every rounding tried",
            families_searched=["T1_GAUGE_SIMILARITY", "T2_AFFINE_BREGMAN", "T7_ORDER_DOMAIN_RESIDUAL"],
            transform_family="T1_GAUGE_SIMILARITY",
            preserved_invariant_core="the second difference of the sines is proportional to the sine itself",
            modified_hypotheses="constant of proportion 2(1 - cos h), divisor between 233;31 and 233;32, in place of 1/225",
            transform_rank=1, transform_dof=0, held_out_constraints=f2["rule_transformation"]["identity_instances_checked_on_rational_rotations"],
            target_pass_count=f2["rule_transformation"]["identity_instances_checked_on_rational_rotations"],
            target_total_count=f2["rule_transformation"]["identity_instances_checked_on_rational_rotations"],
            null_false_passes=f2["rule_transformation"]["whole_divisors_229_to_238_equal_to_it"], null_total=10),
        "F7_jupiter_crossing_time": rescue(
            literal_failure_witness="exact crossing time is 28;15,42,0,44,58 but the printed value is 28;15,42,0,48",
            families_searched=["T7_ORDER_DOMAIN_RESIDUAL"],
            transform_family="T7_ORDER_DOMAIN_RESIDUAL",
            preserved_invariant_core="crossing time 1440 (v1 - vc) from the trapezoid procedure",
            modified_hypotheses="crossing velocity cut at the five sexagesimal places the paper prints, before the time is formed",
            transform_rank=1, transform_dof=0, held_out_constraints=1,
            target_pass_count=1, target_total_count=1,
            null_false_passes=f7["other_cut_places_giving_the_printed_digits"], null_total=f7["other_cut_places_tested"]),
    }


# --------------------------------------------------------------------------- certificate

CASES = (
    ("F1_liu_hui_added_term", f1_liu_hui),
    ("F2_aryabhata_sine_table", f2_aryabhata),
    ("F3_shen_kuo_go_count", f3_shen_kuo),
    ("F4_plutarch_second_number", f4_plutarch),
    ("F5_plimpton_322_slips", f5_plimpton),
    ("F6_jing_fang_53_steps", f6_jing_fang),
    ("F7_jupiter_crossing_time", f7_jupiter),
    ("F8_radius_ratio_lead_closed", f8_radius_ratios),
)

TRANSMITTED_FIGURES = {
    "F1": "read from Chinese Wikisource by a fact-checking agent this session",
    "F2": "the 24 sines read from a secondary source this session; the reading of the rule is recalled",
    "F3": "read from Chinese Wikisource by a fact-checking agent this session",
    "F4": "Greek read from the Perseus text by a fact-checking agent this session",
    "F5": "recalled; not read from a transliteration this session",
    "F6": "recalled; not read from the Hou Han shu this session",
    "F7": "read from the paper by a fact-checking agent in an earlier session",
    "F8": "read from the incentre-lattices repository this session",
}


def canonical(obj) -> bytes:
    return (json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n").encode("ascii")


def no_floats(obj) -> None:
    if isinstance(obj, float):
        raise VerificationError("float in certificate")
    if isinstance(obj, dict):
        for v in obj.values():
            no_floats(v)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            no_floats(v)


def build_certificate() -> dict:
    cases = {name: fn() for name, fn in CASES}
    payload = {
        "schema": SCHEMA,
        "arithmetic": "python integers and fractions.Fraction only",
        "novelty": "N0 by default; prior work on each fit was not searched unless the report says so",
        "this_program_checks": "arithmetic only; what each source says is typed in and labelled below",
        "transmitted_figures": TRANSMITTED_FIGURES,
        "case_count": len(cases),
        "cases": cases,
        "law2b_records": law2b_records(cases),
        "law2b_not_submitted": {
            "F3_shen_kuo_go_count": "the fits found for 52 are ruled out by the text itself; the one-character slip needs no gate",
            "F4_plutarch_second_number": "each candidate explains one number and nothing else in the text can test it",
            "F5_plimpton_322_slips": "five slips are single-step and need no gate; the sixth has no candidate",
            "F6_jing_fang_53_steps": "one convention out of 26 fits one recalled number",
        },
    }
    no_floats(payload)
    return {"payload": payload, "payload_sha256": hashlib.sha256(canonical(payload)).hexdigest()}


def main(argv: list[str]) -> int:
    mode = argv[1] if len(argv) > 1 else "--check"
    if len(argv) > 2 or mode not in ("--check", "--json", "--write"):
        sys.stderr.write("usage: verify_transformed_fits.py [--check | --json | --write]\n")
        return 2
    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(here, CERT_NAME)
    try:
        cert = build_certificate()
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
        sys.stderr.write(f"FAIL TRANSFORMED_FITS error={exc}\n")
        return 1
    sys.stdout.write(f"PASS TRANSFORMED_FITS cases={cert['payload']['case_count']} payload_sha256={cert['payload_sha256']}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

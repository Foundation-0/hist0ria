#!/usr/bin/env python3
"""The polygon wall: where a fixed working unit stops the doubling of inscribed polygons.

Liu Hui (263) and Zu Chongzhi (5th century) both state the unit they worked in. Liu Hui's
commentary also states his squared sides in whole units, "remainders discarded". In such an
accumulator the amount each doubling adds to the squared side shrinks sixteenfold per step,
and once it is below one unit it is discarded: the chord then halves exactly and the
perimeter stops growing. This program locates that point for both stated units, in whole
numbers and exact fractions, and compares it with the last polygon each text reaches.

    python3 -I -B verify_polygon_wall.py --check     recompute and compare with the certificate
    python3 -I -B verify_polygon_wall.py --json      print the certificate
    python3 -I -B verify_polygon_wall.py --write     write the certificate file

This program checks arithmetic. It does not check what a source says: the transmitted
figures are typed in below from the editions named in the README.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from fractions import Fraction
from math import isqrt

SCHEMA = "foundation-0.hist0ria.polygon-wall.v1"
CERT_NAME = "polygon_wall_certificate.json"
SCALE = 10 ** 60                    # reference precision for the true squared sides

# Transmitted figures. Liu Hui: commentary on the Nine Chapters, circle-field rule.
LIU_RADIUS = 10 ** 6                # one chi, in hu
LIU_SIDES = {48: 130806, 96: 65438}                 # hu, "remainders discarded"
LIU_AREAS_625 = {96: 313 * 625 + 584, 192: 314 * 625 + 64}   # square cun, in 625ths
LIU_CIRCLE_AREA = Fraction(314 * 25 + 4, 25)        # 314 4/25 square cun
LIU_LAST_POLYGON = 3072             # "find the side of the 1536-gon, get the area of the 3072-gon"
HU2_PER_CUN2 = 10 ** 10
# Zu Chongzhi: Book of Sui, chapter 16. "Taking the diameter as one hundred million."
ZU_RADIUS = 5 * 10 ** 7
ZU_LOWER = Fraction(31415926, 10 ** 7)
ZU_UPPER = Fraction(31415927, 10 ** 7)

CONVENTIONS = tuple((p, m) for p in range(0, 6) for m in ("floor", "nearest"))
WORKING_CONVENTION = (1, "floor")   # the one that reproduces Liu Hui's seven working figures


class VerificationError(Exception):
    pass


def req(cond: bool, label: str) -> None:
    if cond is not True:
        raise VerificationError(label)


def polygons(kmax: int) -> list[int]:
    return [6 * 2 ** k for k in range(0, kmax + 1)]


def true_squared_sides(radius: int, kmax: int) -> dict[int, tuple[Fraction, Fraction]]:
    """Squared side of the inscribed n-gon, n = 6 * 2^k, as exact lower and upper bounds."""
    req(isinstance(radius, int) and not isinstance(radius, bool) and radius > 0, "radius must be a positive whole number")
    out: dict[int, tuple[Fraction, Fraction]] = {}
    lo = hi = radius * radius * SCALE * SCALE
    for n in polygons(kmax):
        out[n] = (Fraction(lo, SCALE * SCALE), Fraction(hi, SCALE * SCALE))
        req(out[n][1] - out[n][0] < Fraction(1, 10 ** 30), "reference bracket too wide")
        # m_2n = 2 r^2 - r * sqrt(4 r^2 - m_n)
        root_lo = isqrt(4 * radius * radius * SCALE * SCALE - hi)
        root_hi = isqrt(4 * radius * radius * SCALE * SCALE - lo) + 1
        lo, hi = (2 * radius * radius * SCALE * SCALE - radius * SCALE * root_hi,
                  2 * radius * radius * SCALE * SCALE - radius * SCALE * root_lo)
    return out


def true_increment(radius: int, n: int, true: dict[int, tuple[Fraction, Fraction]]) -> tuple[Fraction, Fraction]:
    """What doubling the n-gon adds to a quarter of its squared side: the squared short leg."""
    lo, hi = true[2 * n]
    qlo, qhi = true[n][0] / 4, true[n][1] / 4
    return (lo - qhi, hi - qlo)


def replay(radius: int, places: int, mode: str, kmax: int) -> list[dict[str, int]]:
    """Liu Hui's step: quarter the squared side; long leg by square root, kept to `places`
    decimal places of a unit; subtract from the radius; square; add the quarter back."""
    req((places, mode) in CONVENTIONS, "unknown convention")
    unit = 10 ** places

    def cut(num: int, den: int) -> int:
        return num // den if mode == "floor" else (2 * num + den) // (2 * den)

    def root(value: int) -> int:
        r = isqrt(value)
        return r if mode == "floor" or value - r * r <= r else r + 1

    rows = []
    square = radius * radius
    for n in polygons(kmax)[1:]:
        quarter = cut(square, 4)
        short = radius * unit - root((radius * radius - quarter) * unit * unit)
        increment = cut(short * short, unit * unit)
        square = quarter + increment
        rows.append({"n": n, "squared_side": square, "increment": increment})
    return rows


def first_absorbed(radius: int, places: int, mode: str) -> int:
    """The first polygon whose short-leg contribution rounds to zero."""
    for row in replay(radius, places, mode, 30):
        if row["increment"] == 0:
            return row["n"]
    raise VerificationError("no absorbed increment within 30 doublings")


def last_resolved(radius: int, kmax: int = 30) -> int:
    """The last polygon 2n whose true increment is at least one unit, from the exact reference."""
    true = true_squared_sides(radius, kmax)
    last = 0
    passed = False
    for n in polygons(kmax - 1):
        lo, hi = true_increment(radius, n, true)
        req(not (lo < 1 <= hi), "increment too close to one unit to decide")
        if lo >= 1:
            req(last in (0, n), "increments are not decreasing")
            last = 2 * n
        else:
            passed = True
    req(last > 0, "no polygon resolved")
    req(passed, "the wall was not reached within the doublings tried")
    return last


def liu_hui(radius: int = LIU_RADIUS) -> dict:
    rows = {r["n"]: r for r in replay(radius, *WORKING_CONVENTION, 12)}
    true = true_squared_sides(radius, 12)
    sides = {n: isqrt(rows[n]["squared_side"]) for n in (48, 96, 1536)}
    for n, stated in LIU_SIDES.items():
        req(sides[n] == stated, f"side of the {n}-gon is not the stated one")
    areas = {}
    for n in (48, 96, 192, 384, 768, 1536):
        area = Fraction(isqrt(rows[n]["squared_side"]) * radius * (n // 2), HU2_PER_CUN2)
        areas[2 * n] = area
    for two_n, stated in LIU_AREAS_625.items():
        req(areas[two_n] == Fraction(stated, 625), f"area of the {two_n}-gon is not the stated one")
    differences = [rows[n]["squared_side"] - int(true[n][0]) for n in polygons(9)[1:]]
    # The 3072-gon check. One hu of side is 768 * 10^6 hu^2 = 48/625 square cun of area.
    per_hu = Fraction(radius * 768, HU2_PER_CUN2)
    whole = [s * per_hu for s in (sides[1536], sides[1536] + 1)]
    half_step = Fraction(1, 50)                        # half of 1/25 square cun
    req(all(abs(a - LIU_CIRCLE_AREA) > half_step for a in whole), "a whole-hu side reaches 314 4/25")
    tenth = Fraction(isqrt(rows[1536]["squared_side"] * 100), 10)
    req(abs(tenth * per_hu - LIU_CIRCLE_AREA) < Fraction(1, 200), "a tenth-of-hu side misses 314 4/25")
    peak = max(areas.values())
    req(areas[3072] < peak and areas[3072] == Fraction(314 * 625 + 70, 625), "area of the 3072-gon under whole-hu sides")
    absorbed = sorted({first_absorbed(radius, p, m) for p, m in CONVENTIONS if p >= 1})
    req(absorbed == [2 * LIU_LAST_POLYGON], "the first absorbed increment is not at the 6144-gon")
    req(last_resolved(radius) == LIU_LAST_POLYGON, "the last resolved polygon is not the 3072-gon")
    return {
        "radius_hu": radius,
        "working_convention": list(WORKING_CONVENTION),
        "increments_hu2": {str(n): rows[n]["increment"] for n in (768, 1536, 3072, 6144)},
        "replay_minus_true_hu2": differences,
        "areas_625ths": {str(k): str(v * 625) for k, v in sorted(areas.items())},
        "area_3072_whole_hu_side_625ths": [str(a * 625) for a in whole],
        "area_3072_tenth_hu_side": str(tenth * per_hu),
        "first_absorbed_polygon_conventions_with_a_decimal_place": absorbed,
        "last_resolved_polygon": LIU_LAST_POLYGON,
        "last_polygon_in_text": LIU_LAST_POLYGON,
    }


def zu_chongzhi(radius: int = ZU_RADIUS) -> dict:
    true = true_squared_sides(radius, 14)

    def area_ratio(two_n: int) -> tuple[Fraction, Fraction]:
        """Area of the 2n-gon over r^2 = n * side_n / (2 r), bounded by integer square roots."""
        n = two_n // 2
        lo, hi = true[n]
        s_lo = Fraction(isqrt(int(lo * SCALE)), isqrt(SCALE))
        s_hi = Fraction(isqrt(int(hi * SCALE)) + 1, isqrt(SCALE))
        return (n * s_lo / (2 * radius), n * s_hi / (2 * radius))

    lower_first = next((t for t in polygons(13)[1:] if area_ratio(t)[0] >= ZU_LOWER), None)
    req(lower_first is not None, "no polygon tried reaches the lower bound")
    req(area_ratio(lower_first // 2)[1] < ZU_LOWER, "lower bound already reached one polygon earlier")
    # Liu Hui's inequality: S_2n < S < S_2n + (S_2n - S_n).
    upper_first = next((t for t in polygons(14)[2:]
                        if 2 * area_ratio(t)[1] - area_ratio(t // 2)[0] <= ZU_UPPER), None)
    req(upper_first is not None, "no polygon tried closes the upper bound")
    req(2 * area_ratio(upper_first // 2)[0] - area_ratio(upper_first // 4)[1] > ZU_UPPER,
        "upper bound already reached one polygon earlier")
    largest_side = max(lower_first, upper_first) // 2
    absorbed = sorted({first_absorbed(radius, p, m) for p, m in CONVENTIONS if p >= 1})
    resolved = last_resolved(radius)
    req(absorbed == [2 * resolved], "the first absorbed increment does not follow the last resolved polygon")
    req(resolved == largest_side, "the last resolved polygon is not the largest side his bounds need")
    return {
        "radius_units": radius,
        "first_polygon_area_reaching_lower_bound": lower_first,
        "first_polygon_area_closing_upper_bound": upper_first,
        "largest_side_needed": largest_side,
        "first_absorbed_polygon_conventions_with_a_decimal_place": absorbed,
        "last_resolved_polygon": resolved,
    }


def check_scale(n: int, radius: int) -> None:
    req(Fraction(n * n, 4) < Fraction(98696, 10000) * radius / 2, "wall below the law")
    req(Fraction(98697, 10000) * radius / 2 < n * n, "wall above the law")


def scaling_law() -> dict:
    """Last resolved polygon against the radius: each hundredfold radius adds three or four doublings,
    and the last resolved n always lies in the octave below pi * sqrt(r / 2) doubled."""
    table = {}
    for exponent in range(4, 17, 2):
        radius = 10 ** exponent
        n = last_resolved(radius, 40)
        # pi * sqrt(r/2) lies in [n/2, n): equivalently n^2 / 4 <= pi^2 r / 2 < n^2, with 9.8696 < pi^2 < 9.8697
        check_scale(n, radius)
        table[f"10^{exponent}"] = n
    two53 = last_resolved(2 ** 53, 40)
    req(two53 == 6 * 2 ** 26, "wall for a radius of 2^53 units")
    check_scale(two53, 2 ** 53)
    table["2^53"] = two53
    return table


def must_fail_controls() -> list[str]:
    def refused(fn, label: str) -> str:
        try:
            fn()
        except VerificationError:
            return label
        raise VerificationError(f"control passed that must fail: {label}")

    def side_off() -> None:
        LIU_SIDES[96] += 1
        try:
            liu_hui()
        finally:
            LIU_SIDES[96] -= 1

    def area_off() -> None:
        LIU_AREAS_625[192] += 1
        try:
            liu_hui()
        finally:
            LIU_AREAS_625[192] -= 1

    return [
        refused(lambda: liu_hui(10 ** 7), "liu hui with a radius of 10^7 hu"),
        refused(lambda: liu_hui(10 ** 5), "liu hui with a radius of 10^5 hu"),
        refused(side_off, "stated side of the 96-gon off by one hu"),
        refused(area_off, "stated area of the 192-gon off by 1/625"),
        refused(lambda: zu_chongzhi(5 * 10 ** 6), "zu chongzhi with a diameter of 10^7"),
        refused(lambda: zu_chongzhi(5 * 10 ** 8), "zu chongzhi with a diameter of 10^9"),
        refused(lambda: replay(LIU_RADIUS, 6, "floor", 3), "a convention outside the declared family"),
        refused(lambda: true_squared_sides(0, 3), "a zero radius"),
    ]


def canonical(obj) -> bytes:
    return (json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n").encode("ascii")


def build_certificate() -> dict:
    payload = {
        "schema": SCHEMA,
        "liu_hui": liu_hui(),
        "zu_chongzhi": zu_chongzhi(),
        "last_resolved_polygon_by_radius": scaling_law(),
        "must_fail_controls": must_fail_controls(),
        "novelty": "N0",
    }
    return {"payload": payload, "payload_sha256": hashlib.sha256(canonical(payload)).hexdigest()}


def main(argv: list[str]) -> int:
    mode = argv[1] if len(argv) > 1 else "--check"
    if len(argv) > 2 or mode not in ("--check", "--json", "--write"):
        sys.stderr.write("usage: verify_polygon_wall.py [--check | --json | --write]\n")
        return 2
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), CERT_NAME)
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
        sys.stderr.write(f"FAIL POLYGON_WALL error={exc}\n")
        return 1
    sys.stdout.write(f"PASS POLYGON_WALL controls={len(cert['payload']['must_fail_controls'])} payload_sha256={cert['payload_sha256']}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

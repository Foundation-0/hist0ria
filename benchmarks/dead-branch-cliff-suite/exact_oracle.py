#!/usr/bin/env python3
"""Pure-integer and exact-rational oracle for the dead-branch cliff suite.

Implements four classical exact-operator algorithms using only Python's
arbitrary-precision integers and fractions.Fraction (zero floating-point
arithmetic on any exact trust path, zero bare asserts):

  1. Sharaf al-Din al-Tusi (al-Mu'adalat, c. 1200):
     Exact cubic maximum discriminant 4*b^3 - 27*d^2 for x^3 + d = b*x.
  2. Ibn al-Haytham (Kitab al-Manazir, c. 1021, Book V):
     Exact spherical-mirror reflection quartic Sturm real-root count near
     caustic tangency.
  3. Jamshid al-Kashi (Risalat al-Watar wa'l-Jayb, 1427):
     Exact base-60 fixed-point contraction x_{n+1} = (s + 4*x_n^3)/3
     certifying sin(1 deg) to 60^-12 and N=1,000 targets to 60^-10.
  4. Abu al-Rayhan al-Biruni (al-Qanun al-Mas'udi, c. 1030, Treatise III):
     Exact nonagon chord cubic x^3 - 3*x + 1 = 0 Sturm isolation to 60^-12
     and exact integer chord-bisection stability at small angles.
"""

from __future__ import annotations

import argparse
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import sys
from typing import Any


POW60_5 = 60 ** 5
POW60_10 = 60 ** 10
POW60_12 = 60 ** 12
POW60_15 = 60 ** 15
POW10_24 = 10 ** 24

# Historical 1427 value of 60 * sin(1 deg) in base 60:
# 1; 2, 49, 43, 11, 14, 44, 16, 26, 17 (unit radius: 0; 1, 2, 49, ..., 17)
KASHI_1427_UNIT_DIGITS_10 = [1, 2, 49, 43, 11, 14, 44, 16, 26, 17]


def require(cond: bool, code: str, msg: str) -> None:
    if not cond:
        raise RuntimeError(f"{code}: {msg}")


def isqrt_bounds(n: int) -> tuple[int, int]:
    require(n >= 0, "ISQRT_NEG", f"negative radicand {n}")
    r = math.isqrt(n)
    return (r, r) if r * r == n else (r, r + 1)


def sign_int(x: int) -> int:
    return 1 if x > 0 else (-1 if x < 0 else 0)


def sign_frac(x: Fraction) -> int:
    return 1 if x.numerator > 0 else (-1 if x.numerator < 0 else 0)


def exact_round_div(num: int, den: int) -> int:
    """Round exact rational num/den to nearest integer (ties to even)."""
    require(den > 0, "ROUND_DEN", "denominator must be positive")
    q, r = divmod(num, den)
    twice_r = 2 * r
    if twice_r > den:
        return q + 1
    if twice_r < den:
        return q
    return q + 1 if (q & 1) else q


def to_base60_digits(scaled: int, places: int) -> list[int]:
    require(scaled >= 0, "BASE60_NEG", "negative base-60 value")
    digs: list[int] = []
    v = scaled
    for _ in range(places):
        v, rem = divmod(v, 60)
        digs.append(rem)
    require(v == 0, "BASE60_OVERFLOW", f"integer part {v} nonzero for unit value")
    digs.reverse()
    return digs


def format_scaled_decimal(num: int, den: int, digits: int = 22) -> str:
    """Exact decimal expansion of 0 <= num/den < 1 with zero float ops."""
    require(0 <= num < den, "DEC_RANGE", "expected 0 <= num < den")
    scaled = (num * (10 ** digits)) // den
    return "0." + str(scaled).zfill(digits)


def ieee754_hex_to_fraction(hex_u64: str) -> Fraction | None:
    """Decode an IEEE-754 binary64 bit pattern (16 hex digits) to exact Fraction.

    Returns None for NaN or +/-Infinity. Uses pure integer bit operations.
    """
    u = int(hex_u64, 16)
    require(0 <= u < (1 << 64), "IEEE754_RANGE", f"invalid u64 hex {hex_u64}")
    sign = -1 if ((u >> 63) & 1) else 1
    exp = (u >> 52) & 0x7FF
    frac = u & ((1 << 52) - 1)
    if exp == 0x7FF:
        return None
    if exp == 0:
        if frac == 0:
            return Fraction(0, 1)
        # Subnormal: (-1)^s * frac * 2^-1074
        return Fraction(sign * frac, 1 << 1074)
    mant = (1 << 52) | frac
    shift = exp - 1023 - 52
    if shift >= 0:
        return Fraction(sign * (mant << shift), 1)
    return Fraction(sign * mant, 1 << (-shift))


def exact_log10_upper_bound_sci(num: int, den: int) -> str:
    """Format a positive rational 0 < num/den <= 1 as 'd.ddde-kkk' with zero floats."""
    require(num > 0 and den > 0, "SCI_POS", "expected positive rational")
    if num >= den:
        return "1.000e+00"
    # Find smallest k >= 1 such that num * 10^k >= den.
    # Use bit-length estimate to avoid slow loops on 10^-300.
    bit_diff = den.bit_length() - num.bit_length()
    k = max(1, (bit_diff * 30103) // 100000)
    p10 = 10 ** k
    while num * p10 < den:
        k += 1
        p10 *= 10
    while k > 1 and num * (p10 // 10) >= den:
        k -= 1
        p10 //= 10
    # 4 significant digits rounded upward so reported p-value is conservative.
    scaled = (num * p10 * 1000 + den - 1) // den
    if scaled >= 10000:
        scaled = (scaled + 9) // 10
        k -= 1
    lead = scaled // 1000
    frac = scaled % 1000
    return f"{lead}.{frac:03d}e-{k:03d}" if k >= 100 else f"{lead}.{frac:03d}e-{k:02d}"


def exact_mcnemar_one_sided_rational(n_oracle_fail: int, n_base_fail: int) -> tuple[int, int]:
    """Exact one-sided paired McNemar binomial p-value for discordant pairs.

    Under H0 (equal failure rates on paired inputs), discordant pairs follow
    Binomial(n_disc, 1/2). Returns exact rational (num, den) = P(X >= n_base_fail).
    """
    n_disc = n_oracle_fail + n_base_fail
    if n_disc == 0:
        return (1, 1)
    num = sum(math.comb(n_disc, k) for k in range(n_base_fail, n_disc + 1))
    den = 1 << n_disc
    g = math.gcd(num, den)
    return (num // g, den // g)


def exact_fisher_two_sided_zero_oracle(n_total: int, base_fail: int) -> tuple[int, int]:
    """Exact two-sided Fisher's exact test p-value for 2x2 table:
       [[0, n_total], [base_fail, n_total - base_fail]].
    """
    if base_fail == 0:
        return (1, 1)
    require(0 < base_fail <= n_total, "FISHER_BOUNDS", "invalid failure count")
    # For row sums (N, N) and col sums (k, 2N - k), extreme tails are a=0 and a=k,
    # both having identical hypergeometric probability C(N, 0)*C(N, k) / C(2N, k).
    num = 2 * math.comb(n_total, base_fail)
    den = math.comb(2 * n_total, base_fail)
    if num >= den:
        return (1, 1)
    g = math.gcd(num, den)
    return (num // g, den // g)


def holm_bonferroni_exact(named_pvals: list[tuple[str, tuple[int, int]]]) -> dict[str, dict[str, Any]]:
    """Exact rational Holm-Bonferroni step-down adjustment (zero floats)."""
    m = len(named_pvals)
    indexed = sorted(
        [(name, Fraction(num, den)) for name, (num, den) in named_pvals],
        key=lambda item: (item[1], item[0]),
    )
    out: dict[str, dict[str, Any]] = {}
    running_max = Fraction(0, 1)
    for rank, (name, p_raw) in enumerate(indexed):
        mult = m - rank
        p_adj = min(Fraction(1, 1), p_raw * mult)
        if p_adj > running_max:
            running_max = p_adj
        out[name] = {
            "raw_p_sci": exact_log10_upper_bound_sci(p_raw.numerator, p_raw.denominator),
            "holm_p_sci": exact_log10_upper_bound_sci(running_max.numerator, running_max.denominator),
            "holm_multiplier": mult,
            "reject_alpha_1e30": running_max < Fraction(1, 10 ** 30),
        }
    return out


# =============================================================================
# Family 1: Sharaf al-Din al-Tusi (al-Mu'adalat, c. 1200)
# x^3 + d = b*x, Delta = 4*b^3 - 27*d^2
# =============================================================================

def tusi_exact_class(b: int, d: int) -> int:
    """Exact classification of positive real roots of x^3 + d = b*x (b > 0, d > 0).

    Returns:
       1 -> Delta > 0 (two distinct positive real roots)
       0 -> Delta == 0 (one double positive real root at x = sqrt(b/3))
      -1 -> Delta < 0 (zero positive real roots)
    """
    require(b > 0 and d > 0, "TUSI_DOMAIN", "require b > 0, d > 0")
    delta = 4 * b * b * b - 27 * d * d
    return sign_int(delta)


def generate_tusi_instances() -> tuple[list[tuple[int, int]], list[tuple[int, int]]]:
    """Deterministic generator: 1,000 near-cliff + 250 well-conditioned controls.

    Every (b, d) satisfies 0 < b, d < 2^53 (exact IEEE-754 binary64 integers).
    """
    cliff: list[tuple[int, int]] = []
    # 100 exact fold tangencies: b = 3*k^2, d = 2*k^3 (2*k^3 < 2^53).
    k = 100_003
    for _ in range(100):
        b = 3 * k * k
        d = 2 * k * k * k
        require(b < (1 << 53) and d < (1 << 53), "TUSI_B64", "exact fold exceeds 2^53")
        cliff.append((b, d))
        k += 401

    # 450 tight Delta > 0 + 450 tight Delta < 0 with b % 3 != 0 and |Delta|*2^51 < 4*b^3.
    pos_cnt = 0
    neg_cnt = 0
    b = 70_000_000_001
    while pos_cnt < 450 or neg_cnt < 450:
        if b % 3 != 0:
            num = 4 * b * b * b
            d0 = math.isqrt(num // 27)
            for d in (d0, d0 + 1):
                delta = num - 27 * d * d
                if abs(delta) * (1 << 51) < num:
                    require(b < (1 << 53) and d < (1 << 53), "TUSI_B64", "cliff exceeds 2^53")
                    if delta > 0 and pos_cnt < 450:
                        cliff.append((b, d))
                        pos_cnt += 1
                    elif delta < 0 and neg_cnt < 450:
                        cliff.append((b, d))
                        neg_cnt += 1
        b += 137

    controls: list[tuple[int, int]] = []
    for i in range(125):
        kc = 100 + 7 * i
        controls.append((3 * kc * kc, kc * kc * kc))          # Delta/(4b^3) = +3/4
        controls.append((3 * kc * kc, 3 * kc * kc * kc))      # Delta/(4b^3) = -5/4

    require(len(cliff) == 1000 and len(controls) == 250, "TUSI_LEN", "count mismatch")
    return cliff, controls


# =============================================================================
# Family 2: Ibn al-Haytham (Kitab al-Manazir, c. 1021, Book V)
# Concave spherical mirror caustic: Weierstrass quartic Q(t) = 0
# =============================================================================

def haytham_caustic_point(r: Fraction, t0: Fraction) -> tuple[Fraction, Fraction] | None:
    """Solve Q(t0) = 0 and Q'(t0) = 0 linearly for the exact rational caustic point B*."""
    f_a = (4 * r + 2) * (t0 ** 3) + (2 - 4 * r) * t0
    f_b = (r + 1) * (t0 ** 4) - 6 * r * (t0 ** 2) + (r - 1)
    f_c = 2 * r * ((t0 ** 3) + t0)
    df_a = 3 * (4 * r + 2) * (t0 ** 2) + (2 - 4 * r)
    df_b = 4 * (r + 1) * (t0 ** 3) - 12 * r * t0
    df_c = 2 * r * (3 * (t0 ** 2) + 1)
    det = f_a * df_b - f_b * df_a
    if det == 0:
        return None
    bx = (-f_c * df_b + f_b * df_c) / det
    by = (-f_a * df_c + f_c * df_a) / det
    return bx, by


def haytham_quartic_coeffs(ax_n: int, bx_n: int, by_n: int, shift_a: int, shift_b: int) -> list[int]:
    """Exact integer coefficients [c4, c3, c2, c1, c0] of Weierstrass quartic Q(t)
    for A = (ax_n / 2^shift_a, 0) and B = (bx_n / 2^shift_b, by_n / 2^shift_b),
    cleared by 2^(shift_a + shift_b).
    """
    s_i = ax_n * by_n
    c_i = ax_n * bx_n
    u_i = (ax_n << shift_b) + (bx_n << shift_a)
    v_i = by_n << shift_a
    return [
        s_i + v_i,
        4 * c_i + 2 * u_i,
        -6 * s_i,
        2 * u_i - 4 * c_i,
        s_i - v_i,
    ]


def poly_trim_frac(p: list[Fraction]) -> list[Fraction]:
    i = 0
    while i < len(p) - 1 and p[i] == 0:
        i += 1
    return p[i:]


def poly_deriv_frac(p: list[Fraction]) -> list[Fraction]:
    deg = len(p) - 1
    if deg <= 0:
        return [Fraction(0)]
    return [p[i] * (deg - i) for i in range(deg)]


def poly_rem_frac(a: list[Fraction], b: list[Fraction]) -> list[Fraction]:
    a = poly_trim_frac(list(a))
    b = poly_trim_frac(b)
    db = len(b) - 1
    require(b[0] != 0, "STURM_DIVZERO", "zero leading divisor")
    while len(a) - 1 >= db and not (len(a) == 1 and a[0] == 0):
        q = a[0] / b[0]
        for i in range(len(b)):
            a[i] -= q * b[i]
        a = poly_trim_frac(a)
    return a


def sturm_sign_variations(signs: list[int]) -> int:
    nz = [s for s in signs if s != 0]
    return sum(1 for i in range(len(nz) - 1) if nz[i] * nz[i + 1] < 0)


def sturm_distinct_real_roots(coeffs: list[int]) -> int:
    """Exact distinct real root count of integer polynomial via rational Sturm sequence."""
    p0 = poly_trim_frac([Fraction(c) for c in coeffs])
    require(len(p0) >= 2 and p0[0] != 0, "STURM_DEG", "expected non-constant polynomial")
    seq: list[list[Fraction]] = [p0, poly_deriv_frac(p0)]
    while len(seq[-1]) > 1:
        r = poly_rem_frac(seq[-2], seq[-1])
        if len(r) == 1 and r[0] == 0:
            break
        seq.append([-x for x in r])
    signs_neg = [sign_frac(p[0]) * ((-1) ** (len(p) - 1)) for p in seq]
    signs_pos = [sign_frac(p[0]) for p in seq]
    return sturm_sign_variations(signs_neg) - sturm_sign_variations(signs_pos)


def haytham_quartic_disc(c: list[int]) -> int:
    a, b, cc, d, e = c
    return (
        256 * a**3 * e**3
        - 192 * a**2 * b * d * e**2
        - 128 * a**2 * cc**2 * e**2
        + 144 * a**2 * cc * d**2 * e
        - 27 * a**2 * d**4
        + 144 * a * b**2 * cc * e**2
        - 6 * a * b**2 * d**2 * e
        - 80 * a * b * cc**2 * d * e
        + 18 * a * b * cc * d**3
        + 16 * a * cc**4 * e
        - 4 * a * cc**3 * d**2
        - 27 * b**4 * e**2
        + 18 * b**3 * cc * d * e
        - 4 * b**3 * d**3
        - 4 * b**2 * cc**3 * e
        + b**2 * cc**2 * d**2
    )


def generate_haytham_instances() -> tuple[
    list[tuple[int, int, int, int, int]],
    list[tuple[int, int, int, int, int]],
]:
    """Deterministic generator: 1,000 near-caustic straddling pairs (500 2-root, 500 4-root)
    + 250 well-conditioned controls (125 4-root deep interior, 125 2-root outside caustic).

    Every instance (ax_n, bx_n, by_n, shift_a, shift_b) represents exact binary64 dyadics
    strictly inside the unit disk (|A| < 1, |B| < 1) with Q leading coeff c4 != 0.
    """
    shift_a = 8
    shift_b = 53
    cliff: list[tuple[int, int, int, int, int]] = []
    pair_count = 0
    idx = 0
    while pair_count < 500:
        ax_n = 160 + (idx % 64)
        t_num = 10 + (idx // 64) * 3 + (idx % 7)
        idx += 1
        r = Fraction(ax_n, 1 << shift_a)
        t0 = Fraction(t_num, 32)
        pt = haytham_caustic_point(r, t0)
        if pt is None:
            continue
        bx_f, by_f = pt
        if bx_f * bx_f + by_f * by_f >= Fraction(92, 100):
            continue
        bx_n = exact_round_div(bx_f.numerator << shift_b, bx_f.denominator)
        by_n0 = exact_round_div(by_f.numerator << shift_b, by_f.denominator)
        if abs(bx_n) >= (1 << 53) or abs(by_n0) + 4 >= (1 << 53):
            continue
        # Search for adjacent dyadic integers (by_lo, by_lo + 1) straddling the caustic.
        found_pair = None
        for d_off in (-2, -1, 0, 1):
            y1 = by_n0 + d_off
            y2 = y1 + 1
            if bx_n * bx_n + y1 * y1 >= (1 << (2 * shift_b)):
                continue
            if bx_n * bx_n + y2 * y2 >= (1 << (2 * shift_b)):
                continue
            c1 = haytham_quartic_coeffs(ax_n, bx_n, y1, shift_a, shift_b)
            c2 = haytham_quartic_coeffs(ax_n, bx_n, y2, shift_a, shift_b)
            if c1[0] == 0 or c2[0] == 0:
                continue
            if haytham_quartic_disc(c1) == 0 or haytham_quartic_disc(c2) == 0:
                continue
            r1 = sturm_distinct_real_roots(c1)
            r2 = sturm_distinct_real_roots(c2)
            if {r1, r2} == {2, 4}:
                found_pair = (
                    (ax_n, bx_n, y1, shift_a, shift_b),
                    (ax_n, bx_n, y2, shift_a, shift_b),
                )
                break
        if found_pair is not None:
            cliff.append(found_pair[0])
            cliff.append(found_pair[1])
            pair_count += 1

    controls: list[tuple[int, int, int, int, int]] = []
    # 125 deep-interior 4-image controls (opposite side of mirror, well inside caustic)
    # 125 well-outside-caustic 2-image controls (same quadrant, well outside caustic)
    c4_cnt = 0
    c2_cnt = 0
    for i in range(600):
        ax_n = 160 + (i % 48)
        if c4_cnt < 125:
            bx_n = -(144 + (i % 48))
            by_n = 4 + ((i * 5) % 24)
            if bx_n * bx_n + by_n * by_n < (240 * 240):
                c = haytham_quartic_coeffs(ax_n, bx_n, by_n, 8, 8)
                if c[0] != 0 and sturm_distinct_real_roots(c) == 4:
                    controls.append((ax_n, bx_n, by_n, 8, 8))
                    c4_cnt += 1
        if c2_cnt < 125:
            bx_n = 112 + (i % 48)
            by_n = 96 + ((i * 7) % 48)
            if bx_n * bx_n + by_n * by_n < (240 * 240):
                c = haytham_quartic_coeffs(ax_n, bx_n, by_n, 8, 8)
                if c[0] != 0 and sturm_distinct_real_roots(c) == 2:
                    controls.append((ax_n, bx_n, by_n, 8, 8))
                    c2_cnt += 1
        if c4_cnt == 125 and c2_cnt == 125:
            break

    require(len(cliff) == 1000 and len(controls) == 250, "HAYTHAM_LEN", "count mismatch")
    return cliff, controls


# =============================================================================
# Family 3: Jamshid al-Kashi (Risalat al-Watar wa'l-Jayb, 1427)
# Exact base-60 fixed-point contraction x_{n+1} = (s + 4*x_n^3) / 3
# =============================================================================

def kashi_contract_interval(s_lo: int, s_hi: int, m_grid: int, steps: int = 12) -> tuple[int, int]:
    """Exact monotone enclosure of the unique root x in [0, 1/16] of 3*x - 4*x^3 = s
    on integer grid m_grid, given s_lo/m_grid <= s <= s_hi/m_grid and s_hi <= m_grid/8.
    """
    require(0 <= s_lo <= s_hi and 8 * s_hi <= m_grid, "KASHI_RANGE", "s out of contraction domain")
    x_lo = 0
    x_hi = m_grid // 16
    m2 = m_grid * m_grid
    for _ in range(steps):
        # Monotone increasing on [0, 1/16]: lower rounds down, upper rounds up.
        x_lo = (s_lo + (4 * x_lo * x_lo * x_lo) // m2) // 3
        cube_hi = (4 * x_hi * x_hi * x_hi + m2 - 1) // m2
        x_hi = (s_hi + cube_hi + 2) // 3
    require(0 <= x_lo <= x_hi <= m_grid // 16, "KASHI_INV", "interval escaped")
    return x_lo, x_hi


def certify_kashi_sin_1deg() -> dict[str, Any]:
    """Certify sin(1 deg) to 60^-12 via exact integer isqrt of sin(3 deg) and
    al-Kashi's exact monotone contraction on grid M = 60^15.
    """
    m = POW60_15
    m2 = m * m
    s5_lo, s5_hi = isqrt_bounds(5 * m2)
    s6_lo, s6_hi = isqrt_bounds(6 * m2)
    s2_lo, s2_hi = isqrt_bounds(2 * m2)
    a_lo, _ = isqrt_bounds(10 * m2 + 2 * m * s5_lo)
    _, a_hi = isqrt_bounds(10 * m2 + 2 * m * s5_hi)

    t1_lo = (s5_lo - m) * (s6_lo + s2_lo)
    t1_hi = (s5_hi - m) * (s6_hi + s2_hi)
    t2_lo = a_lo * (s6_lo - s2_hi)
    t2_hi = a_hi * (s6_hi - s2_lo)
    sin3_lo = (t1_lo - t2_hi) // (16 * m)
    sin3_hi = (t1_hi - t2_lo + 16 * m - 1) // (16 * m)

    x_lo, x_hi = kashi_contract_interval(sin3_lo, sin3_hi, m, steps=10)
    q12_lo = (x_lo * POW60_12) // m
    q12_hi = (x_hi * POW60_12) // m
    require(q12_lo == q12_hi, "KASHI_SIN1_CERT", "sin(1 deg) 60^-12 digits did not agree")
    digits_12 = to_base60_digits(q12_lo, 12)

    # Historical comparison against al-Kashi's 1427 10-place value (unit radius):
    hist_num = 0
    for d in KASHI_1427_UNIT_DIGITS_10:
        hist_num = hist_num * 60 + d
    hist_scaled_m = hist_num * (60 ** 5)  # since 60^15 / 60^10 = 60^5
    hist_err_lo = x_lo - hist_scaled_m
    hist_err_hi = x_hi - hist_scaled_m
    require(hist_err_lo > 0 and hist_err_hi < 2 * (60 ** 5), "KASHI_HIST_ERR", "unexpected 1427 diff")

    return {
        "grid": "60^15",
        "x_lo_m": str(x_lo),
        "x_hi_m": str(x_hi),
        "width_m": x_hi - x_lo,
        "certified_unit_base60_12": digits_12,
        "certified_radius60_base60_11": [digits_12[0], digits_12[1:]],
        "certified_decimal_21": format_scaled_decimal(x_lo, m, 21),
        "historical_1427_unit_base60_10": KASHI_1427_UNIT_DIGITS_10,
        "historical_1427_diff_in_60_neg15": [hist_err_lo, hist_err_hi],
    }


def generate_kashi_instances() -> tuple[list[tuple[int, int]], list[tuple[int, int]]]:
    """Deterministic generator: 1,000 near-cliff + 250 coarse controls.

    Inputs are exact binary64 dyadics s = m * 2^-56 with 2^50 <= m < 2^53.
    """
    cliff: list[tuple[int, int]] = []
    for i in range(1000):
        m = (1 << 50) + i * 7_000_000_000_003
        require((1 << 50) <= m < (1 << 53), "KASHI_M_B64", "m out of 53-bit range")
        cliff.append((m, 56))
    controls: list[tuple[int, int]] = []
    for i in range(250):
        m = (1 << 50) + i * 25_000_000_000_007
        require((1 << 50) <= m < (1 << 53), "KASHI_M_B64", "control m out of 53-bit range")
        controls.append((m, 56))
    return cliff, controls


def kashi_exact_interval_for_dyadic(m_val: int, shift: int) -> tuple[int, int]:
    """Exact [x_lo, x_hi] on grid M = 60^15 for s = m_val / 2^shift."""
    s_num = m_val * POW60_15
    s_lo = s_num >> shift
    s_hi = (s_num + (1 << shift) - 1) >> shift
    return kashi_contract_interval(s_lo, s_hi, POW60_15, steps=12)


# =============================================================================
# Family 4: Abu al-Rayhan al-Biruni (al-Qanun al-Mas'udi, c. 1030, Treatise III)
# Exact nonagon chord cubic x^3 - 3*x + 1 = 0 and chord-bisection stability
# =============================================================================

def certify_biruni_nonagon() -> dict[str, Any]:
    """Certify x^3 - 3*x + 1 = 0 via exact Sturm root count and exact integer
    bisection of the middle root x1 = 2*sin(10 deg) = crd_1(20 deg) to 60^-12.
    """
    coeffs = [1, 0, -3, 1]
    n_roots = sturm_distinct_real_roots(coeffs)
    require(n_roots == 3, "BIRUNI_STURM", f"expected 3 real roots, got {n_roots}")

    # Verify exact integer sign changes on (-2, -1), (0, 1), (1, 2):
    def p_eval(num: int, den: int) -> int:
        # Sign of (num/den)^3 - 3*(num/den) + 1 = (num^3 - 3*num*den^2 + den^3) / den^3
        return num * num * num - 3 * num * den * den + den * den * den

    require(p_eval(-2, 1) < 0 < p_eval(-1, 1), "BIRUNI_B0", "bracket (-2,-1) failed")
    require(p_eval(0, 1) > 0 > p_eval(1, 1), "BIRUNI_B1", "bracket (0,1) failed")
    require(p_eval(1, 1) < 0 < p_eval(2, 1), "BIRUNI_B2", "bracket (1,2) failed")

    # Bisect x1 in (0, 1) where P(lo) > 0 > P(hi) down to 2^-80 (< 60^-13).
    lo_n = 0
    hi_n = 1
    den = 1
    for _ in range(80):
        lo_n *= 2
        hi_n *= 2
        den *= 2
        mid_n = (lo_n + hi_n) // 2
        v = p_eval(mid_n, den)
        if v > 0:
            lo_n = mid_n
        else:
            hi_n = mid_n

    # Certify exact 60^-12 enclosure:
    q12_lo = (lo_n * POW60_12) // den
    q12_hi = (hi_n * POW60_12) // den
    require(q12_lo == q12_hi, "BIRUNI_CERT12", "nonagon chord 60^-12 digits did not agree")
    # Also certify on grid 60^15 for C11 parity:
    lo_m = (lo_n * POW60_15) // den
    hi_m = (hi_n * POW60_15 + den - 1) // den
    require(p_eval(lo_m, POW60_15) > 0 > p_eval(hi_m, POW60_15), "BIRUNI_M_SIGN", "grid sign fail")
    digits_12 = to_base60_digits(q12_lo, 12)
    return {
        "cubic": "x^3 - 3*x + 1 = 0",
        "tusi_specialization": {"b": 3, "d": 1, "discriminant": 81},
        "sturm_real_roots": n_roots,
        "brackets": [[-2, -1], [0, 1], [1, 2]],
        "x1_lo_m": str(lo_m),
        "x1_hi_m": str(hi_m),
        "certified_unit_base60_12": digits_12,
        "certified_decimal_21": format_scaled_decimal(lo_n, den, 21),
    }


def generate_biruni_instances() -> tuple[list[tuple[int, int]], list[tuple[int, int]]]:
    """Deterministic generator: 1,000 small-angle Pythagorean pairs (p, q) with
    q/p in [5e4, 2e8] + 250 moderate-angle controls with q/p in [2, 10].

    Exact trig values: cos(theta) = (q^2 - p^2)/(q^2 + p^2),
    sin(theta) = 2*p*q/(q^2 + p^2), sin(theta/2) = p / sqrt(p^2 + q^2).
    """
    cliff: list[tuple[int, int]] = []
    # Pure integer geometric progression spanning 50,000 to ~200,000,000 without floats:
    # Multiply by 100833 / 100000 per step: (1.00833)^999 ~ 3994.3 -> 50000 * 3994.3 ~ 1.997e8.
    scale_num = 50_000 * (10 ** 12)
    for i in range(1000):
        p = 17 + (i % 97)
        scale = scale_num // (10 ** 12)
        q = p * scale + (i % 13) + 1
        cliff.append((p, q))
        scale_num = (scale_num * 100_833) // 100_000

    controls: list[tuple[int, int]] = []
    for i in range(250):
        p = 17 + (i % 53)
        q = p * (2 + (i % 9)) + (i % 7) + 1
        controls.append((p, q))

    return cliff, controls


def biruni_exact_half_sine_scaled(p: int, q: int) -> tuple[int, int]:
    """Exact integer interval [lo, hi] at scale 10^24 for sin(theta/2) = p / sqrt(p^2 + q^2)."""
    h = p * p + q * q
    # floor(p * 10^24 / sqrt(h)) = isqrt( (p^2 * 10^48) // h )
    num = p * p * POW10_24 * POW10_24
    q_fl = num // h
    r_fl = math.isqrt(q_fl)
    # Check exactness: r^2 * h == num iff exact
    if r_fl * r_fl * h == num:
        return r_fl, r_fl
    # Check if (r_fl + 1)^2 * h <= num (impossible since r_fl = isqrt(num // h))
    return r_fl, r_fl + 1


# =============================================================================
# Canonical stream generation & exact evaluation (for zero-share C11 parity)
# =============================================================================

def build_canonical_inputs() -> dict[str, Any]:
    tusi_cliff, tusi_ctrl = generate_tusi_instances()
    haytham_cliff, haytham_ctrl = generate_haytham_instances()
    kashi_cliff, kashi_ctrl = generate_kashi_instances()
    biruni_cliff, biruni_ctrl = generate_biruni_instances()
    return {
        "tusi_cliff": tusi_cliff,
        "tusi_ctrl": tusi_ctrl,
        "haytham_cliff": haytham_cliff,
        "haytham_ctrl": haytham_ctrl,
        "kashi_cliff": kashi_cliff,
        "kashi_ctrl": kashi_ctrl,
        "biruni_cliff": biruni_cliff,
        "biruni_ctrl": biruni_ctrl,
    }


def serialize_input_stream(data: dict[str, Any]) -> str:
    lines: list[str] = ["CERT_KASHI_SIN1", "CERT_BIRUNI_NONAGON"]
    for idx, (b, d) in enumerate(data["tusi_cliff"]):
        lines.append(f"TC {idx} {b} {d}")
    for idx, (b, d) in enumerate(data["tusi_ctrl"]):
        lines.append(f"TX {idx} {b} {d}")
    for idx, (ax, bx, by, sa, sb) in enumerate(data["haytham_cliff"]):
        lines.append(f"HC {idx} {ax} {bx} {by} {sa} {sb}")
    for idx, (ax, bx, by, sa, sb) in enumerate(data["haytham_ctrl"]):
        lines.append(f"HX {idx} {ax} {bx} {by} {sa} {sb}")
    for idx, (m, sh) in enumerate(data["kashi_cliff"]):
        lines.append(f"KC {idx} {m} {sh}")
    for idx, (m, sh) in enumerate(data["kashi_ctrl"]):
        lines.append(f"KX {idx} {m} {sh}")
    for idx, (p, q) in enumerate(data["biruni_cliff"]):
        lines.append(f"BC {idx} {p} {q}")
    for idx, (p, q) in enumerate(data["biruni_ctrl"]):
        lines.append(f"BX {idx} {p} {q}")
    return "\n".join(lines) + "\n"


def run_exact_stream_python(data: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    kashi_cert = certify_kashi_sin_1deg()
    biruni_cert = certify_biruni_nonagon()
    lines: list[str] = [
        f"CERT_KASHI_SIN1 {kashi_cert['x_lo_m']} {kashi_cert['x_hi_m']}",
        f"CERT_BIRUNI_NONAGON {biruni_cert['sturm_real_roots']} {biruni_cert['x1_lo_m']} {biruni_cert['x1_hi_m']}",
    ]
    tusi_cliff_classes: list[int] = []
    for idx, (b, d) in enumerate(data["tusi_cliff"]):
        cls = tusi_exact_class(b, d)
        tusi_cliff_classes.append(cls)
        lines.append(f"TC {idx} {cls}")

    tusi_ctrl_classes: list[int] = []
    for idx, (b, d) in enumerate(data["tusi_ctrl"]):
        cls = tusi_exact_class(b, d)
        tusi_ctrl_classes.append(cls)
        lines.append(f"TX {idx} {cls}")

    haytham_cliff_roots: list[int] = []
    for idx, (ax, bx, by, sa, sb) in enumerate(data["haytham_cliff"]):
        rc = sturm_distinct_real_roots(haytham_quartic_coeffs(ax, bx, by, sa, sb))
        haytham_cliff_roots.append(rc)
        lines.append(f"HC {idx} {rc}")

    haytham_ctrl_roots: list[int] = []
    for idx, (ax, bx, by, sa, sb) in enumerate(data["haytham_ctrl"]):
        rc = sturm_distinct_real_roots(haytham_quartic_coeffs(ax, bx, by, sa, sb))
        haytham_ctrl_roots.append(rc)
        lines.append(f"HX {idx} {rc}")

    kashi_cliff_iv: list[tuple[int, int]] = []
    for idx, (m, sh) in enumerate(data["kashi_cliff"]):
        lo, hi = kashi_exact_interval_for_dyadic(m, sh)
        kashi_cliff_iv.append((lo, hi))
        lines.append(f"KC {idx} {lo} {hi}")

    kashi_ctrl_iv: list[tuple[int, int]] = []
    for idx, (m, sh) in enumerate(data["kashi_ctrl"]):
        lo, hi = kashi_exact_interval_for_dyadic(m, sh)
        kashi_ctrl_iv.append((lo, hi))
        lines.append(f"KX {idx} {lo} {hi}")

    biruni_cliff_iv: list[tuple[int, int]] = []
    for idx, (p, q) in enumerate(data["biruni_cliff"]):
        lo, hi = biruni_exact_half_sine_scaled(p, q)
        biruni_cliff_iv.append((lo, hi))
        lines.append(f"BC {idx} {lo} {hi}")

    biruni_ctrl_iv: list[tuple[int, int]] = []
    for idx, (p, q) in enumerate(data["biruni_ctrl"]):
        lo, hi = biruni_exact_half_sine_scaled(p, q)
        biruni_ctrl_iv.append((lo, hi))
        lines.append(f"BX {idx} {lo} {hi}")

    stream = "\n".join(lines) + "\n"
    exact_state = {
        "kashi_cert": kashi_cert,
        "biruni_cert": biruni_cert,
        "tusi_cliff_classes": tusi_cliff_classes,
        "tusi_ctrl_classes": tusi_ctrl_classes,
        "haytham_cliff_roots": haytham_cliff_roots,
        "haytham_ctrl_roots": haytham_ctrl_roots,
        "kashi_cliff_iv": kashi_cliff_iv,
        "kashi_ctrl_iv": kashi_ctrl_iv,
        "biruni_cliff_iv": biruni_cliff_iv,
        "biruni_ctrl_iv": biruni_ctrl_iv,
    }
    return stream, exact_state


def score_binary64_stream(b64_stream: str, exact_state: dict[str, Any]) -> dict[str, Any]:
    """Score C11 binary64_engine output stream using 100% exact rational arithmetic."""
    lines = [ln.strip() for ln in b64_stream.splitlines() if ln.strip()]
    expected_total = 2 + 2 * (1000 + 250) * 2
    # Actually 4 families * (1000 + 250) = 5000 instance lines + 2 header lines = 5002
    require(len(lines) == 5002, "B64_LINES", f"expected 5002 lines, got {len(lines)}")
    require(lines[0] == "CERT_KASHI_SIN1 OK", "B64_HDR0", f"bad hdr0 {lines[0]}")
    require(lines[1] == "CERT_BIRUNI_NONAGON OK", "B64_HDR1", f"bad hdr1 {lines[1]}")

    # Counters
    tusi = {
        "cliff_n": 1000,
        "cliff_nondeg_n": 900,
        "exact_flips": 0,
        "cardano_flips": 0,
        "cardano_nondeg_flips": 0,
        "expanded_flips": 0,
        "expanded_nondeg_flips": 0,
        "companion_qr_flips": 0,
        "companion_qr_nondeg_flips": 0,
        "ctrl_n": 250,
        "ctrl_cardano_flips": 0,
        "ctrl_expanded_flips": 0,
        "ctrl_companion_qr_flips": 0,
    }
    haytham = {
        "cliff_n": 1000,
        "exact_flips": 0,
        "companion_qr_flips": 0,
        "float_disc_flips": 0,
        "ctrl_n": 250,
        "ctrl_companion_qr_flips": 0,
        "ctrl_float_disc_flips": 0,
    }
    kashi = {
        "cliff_n": 1000,
        "exact_fails": 0,
        "b64_iter_fails": 0,
        "b64_trig_fails": 0,
        "ctrl_n": 250,
        "ctrl_b64_iter_fails": 0,
        "ctrl_b64_trig_fails": 0,
    }
    biruni = {
        "cliff_n": 1000,
        "exact_fails": 0,
        "naive_rel_gt_1e6": 0,
        "naive_total_zero_collapses": 0,
        "rationalized_rel_gt_1e12": 0,
        "ctrl_n": 250,
        "ctrl_naive_rel_gt_1e6": 0,
        "ctrl_rationalized_rel_gt_1e12": 0,
    }

    tol_kashi_cliff = Fraction(1, 2 * POW60_10)
    tol_kashi_ctrl = Fraction(1, 2 * POW60_5)
    tol_biruni_naive = Fraction(1, 10 ** 6)
    tol_biruni_rat = Fraction(1, 10 ** 12)

    for ln in lines[2:]:
        parts = ln.split()
        tag = parts[0]
        idx = int(parts[1])
        if tag == "TC":
            exact_cls = exact_state["tusi_cliff_classes"][idx]
            c_card, c_exp, c_qr = int(parts[2]), int(parts[3]), int(parts[4])
            if c_card != exact_cls:
                tusi["cardano_flips"] += 1
                if exact_cls != 0:
                    tusi["cardano_nondeg_flips"] += 1
            if c_exp != exact_cls:
                tusi["expanded_flips"] += 1
                if exact_cls != 0:
                    tusi["expanded_nondeg_flips"] += 1
            if c_qr != exact_cls:
                tusi["companion_qr_flips"] += 1
                if exact_cls != 0:
                    tusi["companion_qr_nondeg_flips"] += 1
        elif tag == "TX":
            exact_cls = exact_state["tusi_ctrl_classes"][idx]
            c_card, c_exp, c_qr = int(parts[2]), int(parts[3]), int(parts[4])
            if c_card != exact_cls:
                tusi["ctrl_cardano_flips"] += 1
            if c_exp != exact_cls:
                tusi["ctrl_expanded_flips"] += 1
            if c_qr != exact_cls:
                tusi["ctrl_companion_qr_flips"] += 1
        elif tag == "HC":
            exact_rc = exact_state["haytham_cliff_roots"][idx]
            rc_qr, rc_disc = int(parts[2]), int(parts[3])
            if rc_qr != exact_rc:
                haytham["companion_qr_flips"] += 1
            if rc_disc != exact_rc:
                haytham["float_disc_flips"] += 1
        elif tag == "HX":
            exact_rc = exact_state["haytham_ctrl_roots"][idx]
            rc_qr, rc_disc = int(parts[2]), int(parts[3])
            if rc_qr != exact_rc:
                haytham["ctrl_companion_qr_flips"] += 1
            if rc_disc != exact_rc:
                haytham["ctrl_float_disc_flips"] += 1
        elif tag in ("KC", "KX"):
            is_cliff = tag == "KC"
            lo_m, hi_m = (
                exact_state["kashi_cliff_iv"][idx]
                if is_cliff
                else exact_state["kashi_ctrl_iv"][idx]
            )
            tol = tol_kashi_cliff if is_cliff else tol_kashi_ctrl
            # Verify exact oracle enclosure is strictly tighter than half-ULP tolerance:
            if is_cliff and Fraction(hi_m - lo_m, POW60_15) >= tol:
                kashi["exact_fails"] += 1
            x_lo_f = Fraction(lo_m, POW60_15)
            x_hi_f = Fraction(hi_m, POW60_15)
            val_iter = ieee754_hex_to_fraction(parts[2])
            val_trig = ieee754_hex_to_fraction(parts[3])
            iter_bad = val_iter is None or val_iter < x_lo_f - tol or val_iter > x_hi_f + tol
            trig_bad = val_trig is None or val_trig < x_lo_f - tol or val_trig > x_hi_f + tol
            if is_cliff:
                if iter_bad:
                    kashi["b64_iter_fails"] += 1
                if trig_bad:
                    kashi["b64_trig_fails"] += 1
            else:
                if iter_bad:
                    kashi["ctrl_b64_iter_fails"] += 1
                if trig_bad:
                    kashi["ctrl_b64_trig_fails"] += 1
        elif tag in ("BC", "BX"):
            is_cliff = tag == "BC"
            lo_s, hi_s = (
                exact_state["biruni_cliff_iv"][idx]
                if is_cliff
                else exact_state["biruni_ctrl_iv"][idx]
            )
            e_lo = Fraction(lo_s, POW10_24)
            e_hi = Fraction(hi_s, POW10_24)
            v_naive = ieee754_hex_to_fraction(parts[2])
            v_rat = ieee754_hex_to_fraction(parts[3])
            # Exact conservative relative error check:
            # rel_err > tol iff |v - exact| > tol * exact.
            # Since exact in [e_lo, e_hi], v fails if v < e_lo*(1 - tol) or v > e_hi*(1 + tol).
            naive_bad = (
                v_naive is None
                or v_naive < e_lo * (1 - tol_biruni_naive)
                or v_naive > e_hi * (1 + tol_biruni_naive)
            )
            rat_bad = (
                v_rat is None
                or v_rat < e_lo * (1 - tol_biruni_rat)
                or v_rat > e_hi * (1 + tol_biruni_rat)
            )
            if is_cliff:
                if v_naive == 0:
                    biruni["naive_total_zero_collapses"] += 1
                if naive_bad:
                    biruni["naive_rel_gt_1e6"] += 1
                if rat_bad:
                    biruni["rationalized_rel_gt_1e12"] += 1
            else:
                if naive_bad:
                    biruni["ctrl_naive_rel_gt_1e6"] += 1
                if rat_bad:
                    biruni["ctrl_rationalized_rel_gt_1e12"] += 1
        else:
            require(False, "B64_TAG", f"unknown record tag {tag}")

    # Exact Holm-Bonferroni across the 7 IEEE-754 algebraic primary comparisons
    # (libm trig is scored separately so platform-invariant certificates stay byte-locked).
    primary_pvals = [
        ("tusi_cardano", exact_mcnemar_one_sided_rational(0, tusi["cardano_flips"])),
        ("tusi_expanded", exact_mcnemar_one_sided_rational(0, tusi["expanded_flips"])),
        ("tusi_companion_qr", exact_mcnemar_one_sided_rational(0, tusi["companion_qr_flips"])),
        ("haytham_companion_qr", exact_mcnemar_one_sided_rational(0, haytham["companion_qr_flips"])),
        ("haytham_float_disc", exact_mcnemar_one_sided_rational(0, haytham["float_disc_flips"])),
        ("kashi_b64_iter", exact_mcnemar_one_sided_rational(0, kashi["b64_iter_fails"])),
        ("biruni_naive_half_angle", exact_mcnemar_one_sided_rational(0, biruni["naive_rel_gt_1e6"])),
    ]
    fisher_pvals = [
        ("tusi_cardano", exact_fisher_two_sided_zero_oracle(1000, tusi["cardano_flips"])),
        ("tusi_expanded", exact_fisher_two_sided_zero_oracle(1000, tusi["expanded_flips"])),
        ("tusi_companion_qr", exact_fisher_two_sided_zero_oracle(1000, tusi["companion_qr_flips"])),
        ("haytham_companion_qr", exact_fisher_two_sided_zero_oracle(1000, haytham["companion_qr_flips"])),
        ("haytham_float_disc", exact_fisher_two_sided_zero_oracle(1000, haytham["float_disc_flips"])),
        ("kashi_b64_iter", exact_fisher_two_sided_zero_oracle(1000, kashi["b64_iter_fails"])),
        ("biruni_naive_half_angle", exact_fisher_two_sided_zero_oracle(1000, biruni["naive_rel_gt_1e6"])),
    ]
    libm_trig_p = exact_mcnemar_one_sided_rational(0, kashi["b64_trig_fails"])

    return {
        "tusi": tusi,
        "haytham": haytham,
        "kashi": kashi,
        "biruni": biruni,
        "exact_mcnemar_holm_7": holm_bonferroni_exact(primary_pvals),
        "exact_fisher_holm_7": holm_bonferroni_exact(fisher_pvals),
        "libm_kashi_trig_mcnemar_p_sci": exact_log10_upper_bound_sci(libm_trig_p[0], libm_trig_p[1]),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Pure-integer exact oracle for dead-branch cliff suite")
    parser.add_argument("--emit-inputs", action="store_true", help="Write canonical input stream to stdout")
    parser.add_argument("--emit-exact", action="store_true", help="Write canonical exact stream to stdout")
    parser.add_argument("--summary-json", action="store_true", help="Write exact oracle summary JSON to stdout")
    args = parser.parse_args(argv)

    data = build_canonical_inputs()
    in_stream = serialize_input_stream(data)
    if args.emit_inputs:
        sys.stdout.write(in_stream)
        return 0

    ex_stream, ex_state = run_exact_stream_python(data)
    if args.emit_exact:
        sys.stdout.write(ex_stream)
        return 0

    summary = {
        "inputs_sha256": hashlib.sha256(in_stream.encode("ascii")).hexdigest(),
        "exact_stream_sha256": hashlib.sha256(ex_stream.encode("ascii")).hexdigest(),
        "counts": {
            "tusi_cliff": len(data["tusi_cliff"]),
            "tusi_ctrl": len(data["tusi_ctrl"]),
            "haytham_cliff": len(data["haytham_cliff"]),
            "haytham_ctrl": len(data["haytham_ctrl"]),
            "kashi_cliff": len(data["kashi_cliff"]),
            "kashi_ctrl": len(data["kashi_ctrl"]),
            "biruni_cliff": len(data["biruni_cliff"]),
            "biruni_ctrl": len(data["biruni_ctrl"]),
            "total_near_cliff": 4000,
            "total_controls": 1000,
        },
        "kashi_sin_1deg_cert": ex_state["kashi_cert"],
        "biruni_nonagon_cert": ex_state["biruni_cert"],
    }
    sys.stdout.write(json.dumps(summary, sort_keys=True, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

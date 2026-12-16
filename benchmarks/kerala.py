"""Check a Kerala end correction and its modern extension to the atan kernel."""

import json
from fractions import Fraction as Q
from math import inf, isqrt, nextafter

GRID = 256
SCALE = 1 << 64
RHO = Q(isqrt(2 * SCALE**2) - SCALE, SCALE)


def series(k):
    return tuple(Q((-1)**j, 2 * j + 1) for j in range(k))


def correction(k):
    return Q(k * k + 1, 4 * k**3 + 5 * k)


def chebyshev():
    # Convert T1, T3, T5, T7 into coefficients of x, x³, x⁵, x⁷.
    a, b, c, d = (2 * (-1)**j * RHO**(2 * j + 1) / (2 * j + 1) for j in range(4))
    power = (a - 3 * b + 5 * c - 7 * d, 4 * b - 20 * c + 56 * d, 16 * c - 112 * d, 64 * d)
    return tuple(Q(round(v * 2**52), 2**52) for v in power)


TABLES = {
    **{f"raw{k}": series(k) for k in (3, 4, 6, 12, 96)},
    "kerala": series(3) + (-correction(3),),
    "pade": (Q(35, 3), Q(55, 9), Q(10)),
    "chebyshev": chebyshev(),
}


def evaluate(name, coefficients, x):
    t = x * x
    if name == "pade":
        a, b, c = coefficients
        return x * (a + b * t) / (a + t * (c + t))
    y = coefficients[-1]
    for j in range(len(coefficients) - 2, -1, -1):
        y = coefficients[j] + t * y
    return x * y


def small_atan(x):
    """Bracket atan(x) by adjacent alternating sums for |x| <= 1/2."""
    x = Q(x)
    if abs(x) > Q(1, 2):
        raise ValueError("argument too large for short oracle series")
    total, term, ratio = Q(0), x, -x * x
    for j in range(48):
        total += term / (2 * j + 1)
        term *= ratio
    other = total + term / 97
    return min(total, other), max(total, other)


HALF = small_atan(Q(1, 2))


def oracle(x):
    x = Q(x)
    if not 0 <= x <= 1:
        raise ValueError("atan kernel domain is [0,1]")
    if x <= Q(1, 3):
        return small_atan(x)
    lo, hi = small_atan((2 * x - 1) / (2 + x))
    return HALF[0] + lo, HALF[1] + hi


def error(y, target):
    lo, hi = target
    y = Q(y)  # Retain every bit of a binary64 output.
    return max(lo - y, y - hi, Q(0)), max(abs(lo - y), abs(y - hi))


def outward(bounds):
    lo, hi = bounds
    return [max(0.0, nextafter(float(lo), -inf)), nextafter(float(hi), inf)]


def measure(name, coeffs, grid, cast):
    table = tuple(map(cast, coeffs))
    errors = [error(evaluate(name, table, cast(x)), target) for x, target in grid]
    peak = max(range(len(grid)), key=lambda i: errors[i][0])
    if any(hi >= errors[peak][0] for i, (_, hi) in enumerate(errors) if i != peak):
        raise ArithmeticError("grid maximum is unresolved")
    return {
        "argmax": str(grid[peak][0]),
        "max_abs": outward(errors[peak]),
        "atan_1_abs": outward(errors[-1]),
        "pi_abs": outward([4 * v for v in errors[-1]]),
    }


def obstruction():
    # For P(t)/Q(t) times x, clear (1 + t) Q(t)² in the error derivative.
    # A polynomial of degree <= 4 is determined by these five exact checks.
    a, b, c = TABLES["pade"]
    for t in range(5):
        p, q = a + b * t, a + t * (c + t)
        num = (p + 2 * t * b) * q - 2 * t * p * (c + 2 * t)
        if 9 * ((1 + t) * num - q * q) != -64 * t**4:
            raise ArithmeticError("Padé derivative identity failed")
    pade = error(evaluate("pade", TABLES["pade"], Q(1)), oracle(1))
    upper = RHO + Q(1, SCALE)
    tail = 2 * upper**9 / (9 * (1 - upper**2))
    cheb = tail + Q(8, SCALE) + Q(4, 2**53)
    x = Q(7, 8)
    witness = error(evaluate("kerala", TABLES["kerala"], x), oracle(x))
    # The extension's signed error peaks at sqrt(53/70) and |error'| < 1.
    root = Q(isqrt(53 * SCALE**2 // 70), SCALE)
    lo, hi = error(evaluate("kerala", TABLES["kerala"], root), oracle(root))
    end = error(evaluate("kerala", TABLES["kerala"], Q(1)), oracle(1))
    if end[1] >= lo or max(cheb, pade[1]) >= witness[0]:
        raise ArithmeticError("continuous error separation unproved")
    return {
        "witness_x": str(x),
        "kerala_at_witness_abs": outward(witness),
        "kerala_max_abs": outward((lo, hi + Q(1, SCALE))),
        "pade_max_abs": outward(pade),
        "chebyshev_max_abs_upper": nextafter(float(cheb), inf),
    }


def run():
    grid = [(Q(i, GRID), oracle(Q(i, GRID))) for i in range(GRID + 1)]
    methods = {}
    for name, coeffs in TABLES.items():
        count = len(coeffs)
        methods[name] = {
            "flops": 8 if name == "pade" else 2 * count,
            "divisions": int(name == "pade"),
            "coefficient_bytes": 8 * count,
            "rational": measure(name, coeffs, grid, Q),
            "float64": measure(name, coeffs, grid, float),
        }
    controls = ("pade", "chebyshev")
    precisions = ("rational", "float64")
    corrected = methods["kerala"]
    if any(methods[name][cost] > corrected[cost]
           for name in controls for cost in ("flops", "coefficient_bytes")):
        raise ArithmeticError("unmatched cost")
    separated = all(methods[name][kind]["max_abs"][1] < corrected[kind]["max_abs"][0]
                    for name in controls for kind in precisions)
    return {
        "grid_points": len(grid),
        "kerala_at_one": str(evaluate("kerala", TABLES["kerala"], Q(1))),
        "methods": methods,
        "continuous_rational": obstruction(),
        "endpoint_wins": all(corrected[kind]["atan_1_abs"][1] < row[kind]["atan_1_abs"][0]
                             for name, row in methods.items() if name != "kerala"
                             for kind in precisions),
        "verdict": "OBSTRUCTION" if separated else "UNRESOLVED",
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))

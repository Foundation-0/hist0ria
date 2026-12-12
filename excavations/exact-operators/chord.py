"""Small-root certificates for 3x - 4x³ = s, using rational arithmetic only."""
from fractions import Fraction as Q
from math import factorial, isqrt
from pathlib import Path
import re


def triple(x):
    return 3*x - 4*x**3


def iterate(s, limit, steps, root=None):
    """Return the last lower iterate and a geometric majorant of its tail."""
    s, limit = Q(s), Q(limit)
    if not 0 < limit < Q(1, 2) or not 0 <= s <= triple(limit) or steps < 1:
        raise ValueError("expected a closed contracting interval and positive step count")
    if root is not None and (not 0 <= root <= limit or triple(root) != s):
        raise ValueError("incorrect small-root witness")
    q = 4*limit**2
    x = s/3
    change = 4*x**3/3
    error = change/(1-q)
    for _ in range(steps):
        y = (s + 4*x**3)/3
        if not x <= y <= limit or y-x > change:
            raise ArithmeticError("monotonicity or step bound failed")
        change *= q
        error *= q
        if root is not None and not 0 <= root-y <= error:
            raise ArithmeticError("root outside geometric bound")
        x = y
    return x, error


def radical(x):
    k = 10**31
    a = isqrt(x*k*k // 1)
    if not a*a <= x*k*k < (a+1)**2:
        raise ArithmeticError("square-root bracket failed")
    return Q(a, k), Q(a+1, k)


def sine_three():
    """Enclose sin(18° - 15°) by positive radical products."""
    a, b = radical(5)
    c, d = radical(6)
    e, f = radical(2)
    lo = ((a-1)*(c+e) - radical(10+2*b)[1]*(d-e))/16
    hi = ((b-1)*(d+f) - radical(10+2*a)[0]*(c-f))/16
    k = 10**28
    return Q((lo*k)//1, k), Q((hi*k)//1 + 1, k)


def digits(lo, hi, places):
    """Extract base-sixty digits directly by signs of the increasing cubic."""
    prefix, scale, result = 0, 1, []
    for _ in range(places):
        prefix *= 60
        scale *= 60
        digit = 0
        while digit < 59 and triple(Q(prefix+digit+1, scale)) <= lo:
            digit += 1
        prefix += digit
        if not 0 <= Q(prefix, scale) < Q(prefix+1, scale) <= Q(1, 2):
            raise ArithmeticError("left the small-root branch")
        if not triple(Q(prefix, scale)) <= lo <= hi < triple(Q(prefix+1, scale)):
            raise ArithmeticError("unresolved sexagesimal digit")
        result.append(digit)
    return result


SOURCE = Path(__file__).resolve().parents[2] / "benchmarks" / "exact-operators" / "chord.c"


def atan(d):
    """Enclose atan(1/d), d >= 2, by adjacent partial sums."""
    total = sum(Q((-1)**j, (2*j+1)*d**(2*j+1)) for j in range(40))
    return total, total + Q(1, 81*d**81)


def constants(source):
    """Check C literals by exact rounding, without running any C code."""
    a, b = atan(5)
    c, d = atan(239)
    lo, hi = 16*a - 4*d, 16*b - 4*c
    if round(lo*2**62) != round(hi*2**62):
        raise ArithmeticError("ambiguous pi constant")
    scalars = {key: int(n, 0) for key, n in re.findall(
        r"^#define (\w+) U?INT(?:32|64)_C\((0x[\da-f]+|\d+)\)$", source, re.M)}
    expected = {"PI62": round(lo*2**62), "THIRD": (2**65 + 1)//3,
                "DIRECT_SCALE": round(Q(2**64, 25)), "TRIPLE_SCALE": round(Q(3*2**64, 25))}
    for j in range(3, 14, 2):
        expected[f"FACT_{j}"] = round(Q(2**62, factorial(j)))
    for bits in (30, 62):
        scale = 2**bits
        body = source.partition(f"atan{bits}[] = {{")[2].partition("}")[0]
        entries = [int(s.strip()) for s in body.split(",")]
        if len(entries) != bits+1:
            raise ArithmeticError("incorrect CORDIC table size")
        square = Q(scale**2)
        for j, entry in enumerate(entries):
            left, right = atan(2**j) if j else (lo/4, hi/4)
            if not round(scale*left) == entry == round(scale*right):
                raise ArithmeticError("incorrect CORDIC angle")
            square *= Q(4**j, 4**j+1)
        floor = isqrt(square//1)
        expected[f"GAIN_{bits}"] = floor + (4*square > (2*floor+1)**2)
    if any(scalars.get(key) != value for key, value in expected.items()):
        raise ArithmeticError("incorrect C scalar constant")
    return hi


def fixed_bounds(steps):
    """Worst-case Q2.62 errors in units of U, independent of the timing grid."""
    unit, half = Q(1, 2**62), Q(1, 2)
    hi = constants(SOURCE.read_text(encoding="utf-8"))
    m = Q(17, 250)
    q = 4*m*m
    local = (2*m + half + 1)/3
    if (Q(1, 5) + 4*m**3)/3 + local*unit > m:
        raise ArithmeticError("rounded recurrence can leave the interval")
    cubic = q**steps*m/unit + local/(1-q)

    # Bound the argument error, then Horner error at that rounded argument.
    small = Q(1, 5)
    arg = half + Q(3, 25)*half + Q(11, 7)/8
    if (hi+half*unit)/2 >= Q(11, 7) or Q(3, 25)*hi/2 + arg*unit >= small:
        raise ArithmeticError("small-angle reduction failed")
    z = small**2 + half*unit
    horner = half
    for j in range(11, 2, -2):
        horner = 1 + z*horner + half/factorial(j+2)
    taylor = small**15/factorial(15)/unit
    sine = arg + taylor + half + (small*z + half*unit)*horner + (1+small)*half/6
    root = cubic + sine/(3*(1-q))

    # Two applications of P_5, local rounding bounded by (18*x + 1/2) U.
    def reconstruct(e):
        return 5*(5*e + 18*m + half) + 18*5*m + half

    if cubic >= Q(557, 1000) or reconstruct(root) >= 41 or reconstruct(sine) >= 50:
        raise ArithmeticError("Q2.62 bound failed")
    return {"unit": str(unit), "steps": steps, "given_abs_lt_units": "557/1000",
            "angle_abs_lt_units": 41, "polynomial_abs_lt_units": 50}


def payload():
    witnesses = []
    for root in (Q(1, 100), Q(1, 20), Q(1, 5), Q(1, 3)):
        s = triple(root)
        _, error = iterate(s, root, 6, root)
        witnesses.append({"s": str(s), "root": str(root), "q": str(4*root**2),
                          "error_bound": str(error)})
    lo, hi = sine_three()
    limit = Q(1, 50)
    left, _ = iterate(lo, limit, 6)
    right, error = iterate(hi, limit, 6)
    k = 10**20
    lower = Q((left*k)//1, k)
    upper = lower + Q(1, k)
    if not (left <= right <= right+error < upper and
            triple(lower) <= lo <= hi < triple(upper)):
        raise ArithmeticError("failed one-degree enclosure")
    return {
        "steps_after_s_over_3": 6,
        "rational_targets": witnesses,
        "fixed_bounds": fixed_bounds(12),
        "sin_3_deg": [str(lo), str(hi)],
        "q_at_limit_1_over_50": str(4*limit**2),
        "sin_1_deg": [str(lower), str(upper)],
        "sin_1_deg_times_10_pow_20_floor": int(lower*k),
        "sin_1_deg_base_60_truncated": digits(lo, hi, 10),
    }


def self_test():
    for s, limit, root in ((Q(1), Q(1, 2), None), (Q(1, 2), Q(1, 10), None),
                           (Q(1, 10), Q(1, 5), Q(1, 20))):
        try:
            iterate(s, limit, 3, root)
        except ValueError:
            continue
        raise ArithmeticError("accepted invalid cubic witness")
    try:
        digits(Q(1, 20), Q(1, 10), 1)
    except ArithmeticError:
        pass
    else:
        raise ArithmeticError("accepted unresolved digit")
    try:
        fixed_bounds(8)
    except ArithmeticError:
        pass
    else:
        raise ArithmeticError("accepted insufficient step count")
    try:
        source = SOURCE.read_text(encoding="utf-8")
        constants(source.replace("915017067148291", "915017067148292"))
    except ArithmeticError:
        pass
    else:
        raise ArithmeticError("accepted corrupt sine coefficient")
    if payload()["sin_1_deg_times_10_pow_20_floor"] != 1745240643728351281:
        raise ArithmeticError("incorrect one-degree sine")

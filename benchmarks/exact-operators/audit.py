"""Check native witnesses with integers and Fractions, without loading C kernels."""

from fractions import Fraction as Q
from math import factorial
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "excavations" / "exact-operators"))
import mirror
import tails


def require(test, label):
    if not test:
        raise ArithmeticError(label)


# Dyadic interval arithmetic. An integer y represents y * 2^-144.
D = 1 << 144


def sine(t):
    """Enclose sin(t / 2^50) by 25 Taylor terms evaluated inside out."""
    require(abs(t) * 7 <= 22 << 50, "angle outside Taylor bound")
    y = D
    square = t*t
    for j in range(48, 0, -2):
        y = D - (y*square // (j*(j+1) << 100))
    # The 23 inner factors have magnitude < 1/2, the last < 2.
    # At most 5 grid units before multiplying by x, then < 21.
    # Add the omitted term, rounded outwards.
    return (t*y) >> 50, TAYLOR_RADIUS


TAYLOR_RADIUS = 21 + (D * 22**51 // (factorial(51) * 7**51)) + 1


def small_root(s, proposed):
    """One integer Newton step, then *prove* the bracket by cubic signs."""
    x, target = proposed << 82, s << 82
    require(0 < x < D//10 and 0 < 5*target <= D, "small branch")

    def f(v):
        return (3*v - target)*D**2 - 4*v**3

    x -= f(x) // (3*D**2 - 12*x*x)
    radius = 1 << 30
    require(0 <= x-radius and x+radius < D//10 and f(x-radius) < 0 < f(x+radius),
            "unproved cubic bracket")
    return x, radius


def bits(value):
    """Round a nonzero normal dyadic to IEEE binary64, ties to even."""
    shift = abs(value).bit_length() - 53
    require(shift > 0, "unsupported small value")
    q, r = divmod(abs(value), 1 << shift)
    half = 1 << (shift-1)
    q += r > half or (r == half and q % 2)
    return ((value < 0) << 63) + ((shift+52-144+1022) << 52) + q


def decode(raw):
    exponent = (raw >> 52) & 2047
    require(0 <= raw < 1 << 64 and 931 <= exponent <= 1023, "unexpected float exponent")
    y = ((raw & ((1 << 52)-1)) + (1 << 52)) << (exponent - 931)
    return -y if raw >> 63 else y


def audit_chord(lines):
    methods = ("cubic", "polynomial", "CORDIC32", "CORDIC64", "libm", "libmvec", "given", "asin_sin")
    unit = D >> 62
    limits = {"cubic": 41*unit, "polynomial": 50*unit, "given": (557*unit)//1000,
              "CORDIC32": D >> 24, "CORDIC64": D >> 55, "libm": D >> 52,
              "libmvec": D >> 49, "asin_sin": D >> 53}
    maxima = {name: (0, 0) for name in methods}
    require(len(lines) == 100001, "incomplete sine grid")
    for i, line in enumerate(lines):
        idx, t, y, s, x, poly, c32, c64, fp_angle, fp_root, vec = map(int, line.split())
        require(idx == i, "wrong sine index")
        if i < 100000:
            p = (i*65537) % 100000
            a = (2*p + 1 - 100000) * 3537118876014220
            require(t == (abs(a)//100000)*(1 if a > 0 else -1)
                    and s == (((2*p+1) << 50)//1000000) << 12, "wrong sine inputs")
        else:
            require((t, s, x) == (19650660422301, 241356997666611639, 80485018754732517),
                    "degree fixture")
        for subset, values, (centre, radius) in (
                (methods[:6], (y << 82, poly << 82, c32 << 114, c64 << 82, decode(fp_angle), decode(vec)),
                 sine(t)),
                (methods[6:], (x << 82, decode(fp_root)), small_root(s, x))):
            reference = bits(centre-radius)
            require(bits(centre+radius) == reference, "ambiguous binary64 rounding")
            for name, v in zip(subset, values, strict=True):
                err = abs(v-centre) + radius
                require(err < limits[name], f"{name} inaccurate at {i}")
                if i < 100000:
                    worst, ulps = maxima[name]
                    maxima[name] = max(worst, err), max(ulps, abs(bits(v)-reference))
    return {name: {"abs_upper_e-24": -((-e * 10**24)//D), "max_ulp": u}
            for name, (e, u) in maxima.items()}


def audit_mirror(lines):
    require(len(lines) == len(mirror.GROUPS)*mirror.SIZE, "incomplete ray grid")
    solvers = ("exact", "Ferrari", "Newton", "QR", "filtered")
    wrong = dict.fromkeys(solvers, 0)
    signs, flips = [0, 0], [0, 0]
    unit = 1 << 55
    for i, line in enumerate(lines):
        row = line.split()
        require(len(row) == 23, "mirror record size")
        nums = list(map(int, row[:16]))
        h, r, a, b = mirror.scene(i)
        aa, bb = mirror.rotate(r, a), mirror.rotate(r, b)
        require(tuple(map(Q, row[16:20])) == aa + bb, f"ray coordinates at {i}")
        require(tuple(nums[14:16]) == mirror.rounded_signs(h, aa, bb),
                f"rounded sign replay at {i}")
        sign, cells = mirror.isolate(i)
        require(nums[:2] == [i, sign], f"exact centre sign at {i}")
        for j in range(2):
            signs[j] += nums[14+j] != sign
            flips[j] += nums[14+j]*sign < 0
        counts = nums[2:6] + [int(row[20])]
        roots = nums[6:14] + list(map(int, row[21:]))
        for j, name in enumerate(solvers):
            n = counts[j]
            pair = roots[2*j:2*j+2]
            require(0 <= n <= 2 and pair[n:] == [-1]*(2-n)
                    and pair[:n] == sorted(set(pair[:n])), "invalid root list")
            require(all(abs(t - int(h*unit)) <= unit//4096 for t in pair[:n]), "outside aperture")
            wrong[name] += n != len(cells)
            if name in ("exact", "filtered"):
                require(n == len(cells), f"{name} root count at {i}")
                for t, (lo, hi) in zip(pair, cells):
                    # A 2^-60 interval must fit in the rounding cell at 2^-55.
                    require(t*32-16 <= lo <= hi <= t*32+16, f"{name} root at {i}")
    return {"wrong_counts": wrong, "wrong_signs_input_and_coefficients": signs,
            "strict_flips_input_and_coefficients": flips}


def audit_tails(lines):
    require(len(lines) == 20, "incomplete correction and rotation witnesses")
    for i, line in enumerate(lines[:17]):
        tag, index, *row = line.split()
        require(tag == "atan" and int(index) == i, "atan grid order")
        x = Q(i, 16)
        t = x*x
        expected = [sum(c*x**(2*j+1) for j, c in enumerate(poly))
                    for poly in tails.coefficients()]
        expected.extend(x*(a+b*t)/(d+t*(c+t)) for a, b, c, d in tails.rational_coefficients())
        for value, target in zip(row, expected, strict=True):
            require(abs(Q(int(value), 1 << 63) - target) <= Q(1, 1 << 50), "atan kernel")
    for k, line in zip((1, 2, 10000), lines[17:], strict=True):
        tag, index, a, b, d = line.split()
        require(tag == "rotate" and int(index) == k, "rotation step")
        pair = tails.power((76443, 16124), k)
        require(pair == (int(a, 16), int(b, 16)) and int(d, 16) == 78125**k,
                "rotation differs from exact complex power")
    return {"atan_rows": 17, "steps_checked": [1, 2, 10000]}

"""Isolate reflection points in the *local* frame, independently of the C quartic."""

from fractions import Fraction as Q
from hashlib import sha256
from math import ceil, floor, lcm

WIDTH = Q(1, 4096)
SCALE = 1 << 60
GROUPS = ("grazing", "pair", "contact", "empty")
SIZE = 2500


def require(ok, why):
    if not ok:
        raise ArithmeticError(why)


def sign(x):
    return (x > 0) - (x < 0)


def cubic_count(a, b):
    """Distinct positive solutions of b*x - x**3 = a for a,b > 0."""
    require(a > 0 and b > 0, "positive cubic data required")
    return 1 + sign(4 * b**3 - 27 * a**2)


def scene(i):
    family, j = divmod(i, SIZE)
    h = Q(512 + j, 8192)
    if family == 0:
        w = Q(10000 + j, 10**11)
        return h, h + Q(1, 10000), (1 + w, Q(1)), (1 + 2*w, Q(-2))
    d = Q((2 - family) * (1 + j % 25), 2 ** (44 + j // 250))
    return h, h, (Q(3, 5), Q(2, 5)), (Q(1, 3) - d, -Q(2, 3) - d/4)


def rotate(r, point):
    c, s = (1 - r*r)/(1 + r*r), 2*r/(1 + r*r)
    x, y = point
    return c*x - s*y, s*x + c*y


def polynomial(a, b):
    # Expand cos(2φ), sin(2φ), sin φ, cos φ with u = tan(φ/2).
    # The positive denominator is (1+u²)². Clear all remaining fractions.
    x, y = a
    z, w = b
    c, d = x*w + y*z, y*w - x*z
    coeff = (c - y - w, 4*d + 2*(x+z), -6*c, 2*(x+z) - 4*d, c + y + w)
    scale = lcm(*(v.denominator for v in coeff))
    return tuple(int(v * scale) for v in coeff)


def isolate(i):
    """Return F(h)'s sign and enclosing grid cells of width at most 2^-60."""
    h, r, a, b = scene(i)
    p, q = r.as_integer_ratio()
    c0, c1, c2, c3, c4 = polynomial(a, b)

    def at(k):
        # Undo the rotation, u=(t-r)/(1+r*t), t=k/SCALE. No rounding.
        n, m = q*k - p*SCALE, q*SCALE + p*k
        return c0*m**4 + c1*n*m**3 + c2*n**2*m**2 + c3*n**3*m + c4*n**4

    middle = int(h*SCALE)
    delta = int(WIDTH*SCALE)
    left, right = middle - delta, middle + delta
    # The aperture maps inside |u| < 1/1024. Bound all nonconstant
    # terms of G' (grazing) or G'' (fold) by their triangle inequality.
    k = 1024
    require(0 < h-WIDTH and abs(h-r)+WIDTH < Q(1, k), "local chart")
    if i < SIZE:
        require(c0 == 0 and -c1*k**3 > 2*abs(c2)*k*k + 3*abs(c3)*k + 4*abs(c4),
                "strictly decreasing crossing")
        require(a[0] > 1 and b[0] > 1 and left < r*SCALE < right,
                "exterior reflecting side")
        j = r*SCALE
        return sign(at(middle)), [(floor(j), ceil(j))]

    require(all(x*x + y*y < 1 for x, y in (a, b)), "interior reflecting side")
    require(r == h and c1 == 0 and 2*c2*k*k > 6*abs(c3)*k + 12*abs(c4),
            "strictly convex with minimum at centre")
    require(at(left) > 0 and at(right) > 0, "both sides of fold in aperture")
    if c0 >= 0:
        return sign(c0), [] if c0 else [(middle, middle)]

    cells = []
    for end in (left, right):
        inner, outer = middle, end
        while abs(outer - inner) > 1:
            mid = (inner + outer) // 2
            if at(mid) < 0:
                inner = mid
            else:
                outer = mid
        cells.append((min(inner, outer), max(inner, outer)))
    return -1, cells


def payload():
    evidence = sha256()
    counts = []
    for family, name in enumerate(GROUPS):
        roots = 0
        for i in range(SIZE*family, SIZE*(family+1)):
            s, cells = isolate(i)
            require((s, len(cells)) == ((1, 1), (-1, 2), (0, 1), (1, 0))[family],
                    f"unexpected {name} classification at {i}")
            roots += len(cells)
            # Unambiguous ordered integers, one LF-terminated record per scene.
            evidence.update((" ".join(map(str, [i, s, *(v for pair in cells for v in pair)]))
                             + "\n").encode("ascii"))
        counts.append(roots)
    cubic = [cubic_count(2 + Q(j, 2**80), Q(3)) for j in (-1, 0, 1)]
    require(cubic == [2, 1, 0], "cubic maximum")
    return {"cases_per_family": SIZE, "distinct_roots": dict(zip(GROUPS, counts)),
            "cell_denominator": SCALE, "signs_and_cells_sha256": evidence.hexdigest(),
            "cubic_b3_a2_plus_minus_2^-80": cubic}


def round64(x):
    """Round the mirror's normal-sized rationals to 53 bits, ties to even."""
    if not x:
        return Q(0)
    n, d = abs(x).as_integer_ratio()
    shift = 53 + d.bit_length() - n.bit_length()
    # In this experiment |x| < 64 and no subnormal intermediates occur.
    require(1 <= shift <= 1075, "mirror rounding range")
    if n << shift >= d << 53:
        shift -= 1
    mantissa, rem = divmod(n << shift, d)
    if 2*rem > d or (2*rem == d and mantissa % 2):
        mantissa += 1
    require(shift <= 1074, "mirror subnormal")
    return Q(mantissa if x > 0 else -mantissa, 1 << shift)


def rounded_signs(h, global_a, global_b):
    """Replay both non-fused binary64 sign paths with dyadic fractions."""
    def evaluate(x, y, z, w, rnd):
        # Re and Im of (x+iy)(z+iw). Powers of two scale exactly.
        real = rnd(rnd(x*z) - rnd(y*w))
        imag = rnd(rnd(x*w) + rnd(y*z))
        sx, sy = rnd(x+z), rnd(y+w)
        coeff = (imag+sy, 2*sx+4*real, -6*imag, 2*sx-4*real, imag-sy)
        out = round64(coeff[0])
        for v in coeff[1:]:
            out = round64(round64(out*h) + round64(v))
        return sign(out)

    exact = global_a + global_b
    return (evaluate(*map(round64, exact), round64),
            evaluate(*exact, lambda x: x))

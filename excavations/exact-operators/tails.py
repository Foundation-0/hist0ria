"""Exact end corrections, odd minimax comparison and regular rotations."""

from fractions import Fraction as Q
from functools import cache
from math import gcd, isqrt


def require(ok, message):
    if not ok:
        raise ArithmeticError(message)


def corrections(n):
    if n < 1:
        raise ValueError("positive truncation index required")
    return Q(1, 4*n), Q(n, 4*n*n + 1), Q(n*n + 1, 4*n**3 + 5*n)


def defect(n):
    m = n + 1
    return (Q(-1, 4*n*m*(2*n + 1)),
            Q(4, (2*n + 1)*(4*n*n + 1)*(4*m*m + 1)),
            Q(-9, n*m*(2*n + 1)*(4*n*n + 5)*(4*m*m + 5)))


def check_identity(rule):
    # Clearing denominators gives a polynomial of degree at most six.
    for n in range(1, 8):
        difference = tuple(Q(1, 2*n + 1) - a - b
                           for a, b in zip(rule(n), rule(n + 1)))
        require(difference == defect(n), "false successive-sum identity")


def small_atan(x, terms=40):
    x = Q(x)
    require(abs(x) <= Q(1, 2), "series argument too large")
    total, power = Q(), x
    for j in range(terms):
        total += power / (2*j + 1)
        power *= -x*x
    return tuple(sorted((total, total + power/(2*terms + 1))))


HALF = small_atan(Q(1, 2), 88)


def atan_bounds(x):
    x = Q(x)
    require(0 <= x <= 1, "atan domain")
    a, b = small_atan((2*x - 1)/(2 + x))
    return a + HALF[0], b + HALF[1]


def order_checks():
    check_identity(corrections)
    orders = [3, 5, 7]
    # 1/D_j is a polynomial, so its pth difference is p! times
    # its leading coefficient. Half the reciprocal gives the limit.
    limits = []
    for j, p in enumerate(orders):
        values = [1/defect(n)[j] for n in range(1, p + 2)]
        factorial = 1
        for k in range(1, p + 1):
            values = [b - a for a, b in zip(values, values[1:])]
            factorial *= k
        limits.append(factorial/(2*values[0]))
    require(limits == [Q(-1, 16), Q(1, 16), Q(-9, 64)], "wrong leading terms")
    rows = []
    for n in (2, 3, 8, 16, 32, 64):
        endpoint, interior = [], []
        for x, target in ((Q(1), endpoint), (Q(1, 2), interior)):
            lo, hi = atan_bounds(x)
            partial = sum((-1)**j*x**(2*j + 1)/(2*j + 1) for j in range(n))
            scale = (-1)**n*x**(2*n + 1)
            a, b = sorted(((lo - partial)/scale, (hi - partial)/scale))
            for j, r in enumerate(corrections(n)):
                if x == 1:
                    d, e = defect(n)[j], defect(n + 1)[j]
                    lower, upper = sorted((d/2, d - e/2))
                    factor = n**orders[j]
                else:
                    lower = 1/((2*n + 1)*(1 + x*x)) - r
                    upper = lower + 2*x*x/((2*n + 1)*(2*n + 3)*(1 + x*x))
                    factor = n
                require(lower <= a-r <= b-r <= upper, "tail bound failed")
                scaled = (a-r)*factor*10**9 // 1
                require(scaled == (b-r)*factor*10**9 // 1, "unresolved billionth")
                target.append(scaled)
        rows.append({"n": n, "at_one": endpoint, "at_half": interior})
    t = Q(1, 2)**2
    return {"endpoint_orders": orders, "scaled_error_floor_e9": rows,
            "endpoint_limits": list(map(str, limits)), "half_limit": str((1-t)/(4*(1+t)))}


def exchange(nodes, previous=None):
    """Solve the five alternating constraints in Q on the current nodes."""
    rows = []
    for i, x in enumerate(nodes):
        y = atan_bounds(x)[0]
        y = Q(round(y*2**72), 2**72)
        if previous is None:
            rows.append([x, x**3, x**5, x**7, Q((-1)**i), y])
        else:
            # Freeze the denominator only in the alternating error term.
            t = x*x
            q = previous[3] + t*(previous[2] + t)
            rows.append([x, x*t, -y*t, -y, (-1)**i*q, y*t*t])
    for j in range(5):
        pivot = rows[j][j]
        rows[j] = [v/pivot for v in rows[j]]
        for i in range(5):
            if i != j:
                rows[i] = [a - rows[i][j]*b for a, b in zip(rows[i], rows[j])]
    scale = 2**(52 if previous is None else 48)
    return tuple(Q(round(row[-1]*scale), scale) for row in rows[:4])


def extrema(coeffs, rational=False):
    """Four sign changes exhaust the derivative numerator in t=x²."""
    a, b, c, d = coeffs

    def derivative(x):
        t = x*x
        if rational:
            q = d + t*(c + t)
            return (1 + t)*((a + 3*b*t)*q - 2*t*(a + b*t)*(c + 2*t)) - q*q
        return (1 + t)*(a + t*(3*b + t*(5*c + t*7*d))) - 1

    roots = []
    for i in range(32):
        lo, hi = Q(i, 32), Q(i + 1, 32)
        if derivative(lo)*derivative(hi) >= 0:
            continue
        for _ in range(40):
            mid = (lo + hi)/2
            if derivative(lo)*derivative(mid) <= 0:
                hi = mid
            else:
                lo = mid
        roots.append(lo)
    require(len(roots) == 4, "incomplete alternation")
    return roots + [Q(1)]


@cache
def coefficients():
    base = (Q(1), Q(-1, 3), Q(1, 5))
    # Odd Chebyshev truncation, rounded after conversion to power basis.
    r = Q(isqrt(2 << 128), 1 << 64) - 1
    a, b, c, d = (2*(-1)**j*r**(2*j + 1)/(2*j + 1) for j in range(4))
    cheb = tuple(Q(round(z*2**52), 2**52) for z in
                 (a-3*b+5*c-7*d, 4*b-20*c+56*d, 16*c-112*d, 64*d))
    nodes = extrema(cheb)
    for _ in range(4):
        remez = exchange(nodes)
        nodes = extrema(remez)
    return [base + (-r,) for r in (Q(1, 7), *corrections(3))] + [cheb, remez]


@cache
def rational_coefficients():
    pade = (Q(35, 3), Q(55, 9), Q(10), Q(35, 3))
    nodes = extrema(coefficients()[-1])
    approx = pade
    for _ in range(5):
        approx = exchange(nodes, approx)
        nodes = extrema(approx, rational=True)
    return [pade, approx]


def interval_check():
    def error(coeffs, x, rational=False):
        if rational:
            a, b, c, d = coeffs
            p = x*(a + b*x*x)/(d + x*x*(c + x*x))
        else:
            p = sum(v*x**(2*j + 1) for j, v in enumerate(coeffs))
        lo, hi = atan_bounds(x)
        return p - hi, p - lo

    table = coefficients()
    witness = Q(7, 8)
    misses = []
    for c in table[1:4]:
        lo, hi = error(c, witness)
        require(lo > Q(27, 10000), "weak obstruction witness")
        misses.append([lo*10**9 // 1, -((-hi)*10**9 // 1)])
    endpoint = sum(table[3])
    require(endpoint == Q(161, 205), "wrong endpoint")
    require(error(table[3], Q(1))[0] > -Q(33, 10**6), "endpoint too low")
    require(error(table[3], Q(1))[1] < Q(33, 10**6), "endpoint too high")
    pade, ratio = rational_coefficients()
    # The Padé error decreases by the derivative identity below.
    a, b, c, d = pade
    for t in range(5):
        q = d + t*(c + t)
        num = (a + 3*b*t)*q - 2*t*(a + b*t)*(c + 2*t)
        require(9*((1 + t)*num - q*q) == -64*t**4, "Padé derivative identity")
    padelo, padehi = error(pade, Q(1), True)
    require(-Q(11, 10000) < padelo < padehi < -Q(1, 1000), "Padé bound")
    bounds = {"pade_upper_e9": -(padelo*10**9 // 1)}
    for name, coeffs in zip(("chebyshev", "remez", "rational_remez"), [*table[-2:], ratio]):
        rational = name == "rational_remez"
        if rational:
            a, b, c, d = coeffs
            require(min(coeffs) > 0, "denominator certificate")
            slope = 1 + (a + 3*b)/d + 2*(a + b)*(c + 2)/d**2
        else:
            slope = 1 + sum((2*j + 1)*abs(v) for j, v in enumerate(coeffs))
        peaks = [error(coeffs, x, rational) for x in extrema(coeffs, rational)]
        upper = max(abs(v) for pair in peaks for v in pair) + slope/2**45
        require(upper < Q(1, 10000), "modern interval bound failed")
        if rational:
            require(upper < -error(table[3], Q(1))[1], "rational endpoint gate")
        else:
            require(peaks[-1][1] < -Q(33, 10**6), "polynomial endpoint gate")
        if name != "chebyshev":
            require(all(hi < 0 < lo2 or hi2 < 0 < lo
                        for (lo, hi), (lo2, hi2) in zip(peaks, peaks[1:])),
                    "missing alternation")
            lower = min(abs(v) for pair in peaks for v in pair)
            require(upper - lower < Q(1, 10**9), "minimax gap too large")
            bounds[name + "_lower_e9"] = lower*10**9 // 1
        bounds[name + "_upper_e9"] = -((-upper)*10**9 // 1)
    return {"coefficients": [list(map(str, c)) for c in table],
            "ratios": [list(map(str, c)) for c in rational_coefficients()],
            "third_at_one": str(endpoint), "witness": str(witness),
            "witness_errors_e9": misses, **bounds}


def multiply(z, w):
    a, b = z
    c, d = w
    return a*c - b*d, a*d + b*c


def power(z, n):
    answer = (1, 0)
    while n:
        if n & 1:
            answer = multiply(z, answer)
        z = multiply(z, z)
        n >>= 1
    return answer


def check_unit(a, b, d):
    require(d > 0 and a*a + b*b == d*d and gcd(a, b) == 1, "invalid primitive rotation")


def lattice():
    quadrant = set()
    for k in range(8):
        m, n = power((2, 1), k)
        a, b, d = m*m - n*n, 2*m*n, m*m + n*n
        check_unit(a, b, d)
        require(d == 5**k, "unexpected denominator")
        for side in (b, -b):
            x, y = Q(a, d), Q(side, d)
            while x <= 0 or y < 0:
                x, y = -y, x
            quadrant.add((x, y))
    require(len(quadrant) == 15, "lost a direction")
    exhaustive = set()
    for k in range(8):
        h = 5**k
        for u in range(1, h + 1):
            v = isqrt(h*h - u*u)
            if u*u + v*v == h*h and gcd(u, v) == 1:
                exhaustive.add((Q(u, h), Q(v, h)))
    require(quadrant == exhaustive, "incomplete denominator search")
    points = sorted(quadrant, key=lambda z: z[1]) + [(Q(0), Q(1))]
    cosine = min(x*u + y*v for (x, y), (u, v) in zip(points, points[1:]))
    require(cosine < 1 - Q(22, 210)**2/2, "uniform coverage comparison")
    require((a, b, d) == (76443, 16124, 78125), "wrong chain seed")
    u, v = power((a, b), 10000)
    denominator = d**10000
    check_unit(u, v, denominator)
    return {"directions": 4*len(quadrant), "max_gap_cos": str(cosine),
            "chain_seed": [a, b, d], "steps": 10000,
            "reduced_denominator_bits": denominator.bit_length(),
            "norm_squared": str(Q(u*u + v*v, denominator**2))}


def payload():
    return {"tail": order_checks(), "atan": interval_check(), "lattice": lattice()}


def self_test():
    for control in (lambda: check_identity(lambda n: corrections(n + 1)),
                    lambda: check_unit(76443, 16125, 78125),
                    lambda: check_unit(6, 8, 10),
                    lambda: extrema((Q(1), Q(), Q(), Q()))):
        try:
            control()
        except ArithmeticError:
            continue
        raise ArithmeticError("negative control accepted")

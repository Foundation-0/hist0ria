"""Projective charts versus packed uniform grids. All verdicts use exact rationals."""

import json
from array import array
from fractions import Fraction as Q
from itertools import permutations
from math import prod

BUDGETS = (4096, 16384, 32768)
LAWS = ("radiation", "velocity", "pressure")
# Row coordinates multiply H on the right. The last homogeneous coordinate changes.
IDENTITY = ((1, 0, 0), (0, 1, 0), (0, 0, 1))
H = ((1, 0, 1), (0, 1, 1), (0, 0, 1))


def transform(row, matrix):
    return tuple(sum(a*b for a, b in zip(row, col)) for col in zip(*matrix))


def cross(a, b):
    x, y, z = a
    u, v, w = b
    return y*w - z*v, z*u - x*w, x*v - y*u


def determinant(rows):
    return sum(x*y for x, y in zip(cross(*rows[:2]), rows[2]))


def readout(a, b, matrix=H):
    """Intersect the transformed line through A,B with C(w) = (1,w,0) H."""
    line = cross(transform(a, matrix), transform(b, matrix))
    constant, slope = (sum(c*t for c, t in zip(row, line)) for row in matrix[:2])
    if not slope:
        raise ArithmeticError("singular chart")
    return -constant / slope


def law(name, x, y):
    """Independent formulas on the unit square, usable with Fraction or binary64."""
    if name == "radiation":
        return x**4 - y**4
    if name == "velocity":
        d = (1+x)*(1+y)
        return (d*d-1)/(d*d+1)
    if name == "pressure":
        volume = x + Q(5, 4)
        return (y + Q(1, 2))/(volume-1) - 1/volume**2
    if name == "control":
        u, v = 2*x, 2*y
        s = u+v
        return s - s*(s-1)*(s-2)/2 + 11*u*(u-1)*v*(v-1)/4
    raise ValueError(name)


def profile(name, x):
    if name == "radiation":
        return x**4
    if name == "velocity":
        d = 1+x
        return (d*d-1)/(d*d+1)
    if name == "pressure":
        gap = x + Q(1, 4)
        return -gap/(1+gap)**2
    raise ValueError(name)


def rows(name, x, y, f, g):
    if name == "radiation":
        return (1, f, 1), (0, g, 1)
    if name == "velocity":
        return (f, 1, 1+f), (1, 1, 1-g)
    if name == "pressure":
        return (x + Q(1, 4), f, 1), (0, -y - Q(1, 2), 1)
    raise ValueError(name)


def obstruction():
    """A rank-four minor and a Pappus incidence witness on the same control."""
    grid = (Q(0), Q(1, 4), Q(1, 2), Q(1))
    sample = [[law("control", x, y) for y in grid] for x in grid]
    minor = sum((-1)**sum(i > j for k, i in enumerate(p) for j in p[k+1:]) *
                prod(row[j] for row, j in zip(sample, p)) for p in permutations(range(4)))
    if minor != Q(81, 256):
        raise ArithmeticError("control lost its rank-four minor")

    # A_i B_j C_k is a line exactly when the sampled output is k.
    t = [[sample[i][j] for j in (0, 2, 3)] for i in (0, 2, 3)]
    if t != [[0, 1, 2], [1, 2, 0], [2, 0, 3]]:
        raise ArithmeticError("incidence pattern changed")
    # Base lines A0 B0 C0 and A1 B1 C2. Find the other intersections
    # by matching the cross pairs, independently of the missing entry.
    c = t[0][1]
    a = next(i for i in range(3) if t[i][0] == t[1][1] and t[i][1] == t[0][0])
    b = next(j for j in range(3) if t[0][j] == t[1][1] and t[1][j] == t[0][0])
    if c != t[1][0] or t[a][b] == c:
        raise ArithmeticError("no separating Pappus triple")
    return {"minor": str(minor), "forced": [a, b, int(c)], "actual": int(t[a][b])}


def spline(values):
    """Cardinal cubic B-spline coefficients with not-a-knot boundaries."""
    n = len(values)
    if n < 4:
        raise ValueError("need four samples")
    # At i=1, n-2, equality of adjacent cubics fixes the coefficient directly.
    c = list(values)
    c[1] = (8*values[1]-values[0]-values[2])/6
    c[-2] = (8*values[-2]-values[-1]-values[-3])/6
    # Thomas elimination of c[i-1]+4c[i]+c[i+1]=6*values[i].
    upper = [0.0] * n
    for i in range(2, n-2):
        upper[i] = 1/(4-upper[i-1])
        c[i] = (6*values[i]-c[i-1])*upper[i]
    for i in range(n-3, 1, -1):
        c[i] -= upper[i]*c[i+1]
    c[0] = 6*values[1]-4*c[1]-c[2]
    c[-1] = 6*values[-2]-4*c[-2]-c[-3]
    return c


def weights(x, n, cubic):
    z = x*(n-1)
    if not cubic or n == 2:
        i = min(int(z), n-2)
        return i, (1-(z-i), z-i)
    # Extend the first and last interior cubics through the end intervals.
    i = max(1, min(int(z), n-3))
    t = z-i
    return i-1, ((1-t)**3/6, (4-6*t*t+3*t**3)/6,
                 (1+3*t+3*t*t-3*t**3)/6, t**3/6)


def combine(data, x, n):
    i, w = weights(x, n, True)
    return sum(a*data[i+j] for j, a in enumerate(w))


def chart(name, count, matrix=H):
    # Two identical nonlinear graduations share one coefficient table.
    data = array("d", spline([float(profile(name, Q(i, count-1))) for i in range(count)]))

    def evaluate(x, y):
        f = combine(data, x, count)
        g = None if name == "pressure" else combine(data, y, count)
        return readout(*rows(name, x, y, f, g), matrix)

    return data, evaluate


def grid_table(name, nx, ny, cubic):
    # Only the packed tensor of samples or coefficients survives construction.
    data = array("d")
    for j in range(ny):
        line = [float(law(name, Q(i, nx-1), Q(j, ny-1))) for i in range(nx)]
        data.extend(spline(line) if cubic else line)
    if cubic and ny > 2:
        for i in range(nx):
            data[i::nx] = array("d", spline(data[i::nx]))

    def evaluate(x, y):
        i, wx = weights(x, nx, cubic)
        j, wy = weights(y, ny, cubic)
        return sum(b * sum(a*data[(j+s)*nx+i+r] for r, a in enumerate(wx))
                   for s, b in enumerate(wy))

    return data, evaluate


def points():
    """4096 offset Hammersley pairs plus boundary and corner probes."""
    for i in range(4096):
        j = int(f"{i:012b}"[::-1], 2)
        yield Q(2*i+1, 8192), Q(2*j+1, 8192)
    for i in range(128):
        t = Q(i, 128)
        yield t, Q(0)
        yield Q(1), t
        yield 1-t, Q(1)
        yield Q(0), 1-t


def score(table, budget, queries):
    data, evaluate = table
    if data.itemsize*len(data) != budget:
        raise ArithmeticError("different table budgets")
    return accuracy(evaluate, queries)


def accuracy(evaluate, queries):
    error, worst = max((abs(Q(evaluate(x, y))-target), (x, y)) for x, y, target in queries)
    return error, {"max_abs": float(error), "exact": str(error), "at": worst}


def compare(name, queries, budget):
    count = budget//8
    nx = 1 << ((count.bit_length()-1)//2)
    ny = count//nx
    sizes = {(nx, ny), (ny, nx)}
    if name == "pressure":
        sizes.add((count//2, 2))  # affine temperature axis
    records = {}
    best = None
    for nx, ny in sorted(sizes):
        for cubic in (False, True):
            label = ("cubic" if cubic else "linear") + f"_{nx}x{ny}"
            error, records[label] = score(grid_table(name, nx, ny, cubic), budget, queries)
            best = min(best, (error, label)) if best else (error, label)
    result = {"law": name, "bytes": budget, "grids": records, "best_grid": best[1]}
    if name != "control":
        e, result["chart"] = score(chart(name, count), budget, queries)
        _, result["identity_chart"] = score(chart(name, count, IDENTITY), budget, queries)
        result["ratio"] = float(best[0]/e) if e else None
        result["pass"] = best[0] > 0 and best[0] >= 5*e
    return result


def run():
    proof = obstruction()
    cases, direct = [], {}
    for name in (*LAWS, "control"):
        queries = [(float(x), float(y), law(name, x, y)) for x, y in points()]
        _, direct[name] = accuracy(lambda x, y: law(name, x, y), queries)
        cases.extend(compare(name, queries, b) for b in BUDGETS)
    passed = all(c["pass"] for c in cases if c["law"] != "control")
    return {"points": len(queries), "direct": direct, "cases": cases, "obstruction": proof,
            "verdict": "WIN" if passed else "FAIL"}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))

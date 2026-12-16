"""Fit continued fractions and piecewise polynomials, then compare C11 evaluators."""

from decimal import Decimal as D, localcontext
from functools import cache
from fractions import Fraction as F
from math import cos, isfinite, pi
import os
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from support import compile_c


FUNCTIONS = ("tanh", "erf", "gelu")
METHODS = ("nested", "pade", "horner", "estrin", "libm")
PI = D("3.141592653589793238462643383279502884197169399375105820974944592307816406286")
SAMPLES = 64
BINS = 16


def scaled_erf(x):
    """Return exp(x²) erf(x)/x via the positive Kummer series."""
    term = total = D(1)
    k = 1
    while True:
        term *= 2 * x * x / (2*k+1)
        k += 1
        if total + term == total:
            return 2*total / PI.sqrt()
        total += term


def mills(x):
    return ((x*x/2).exp() - x/D(2).sqrt()*scaled_erf(x/D(2).sqrt()))/2


def targets(x):
    e = (2*x).exp()
    return ((e-1)/(e+1)/x if x else D(1), scaled_erf(x)/((x*x).exp()),
            mills(x)/((x*x/2).exp()))


def thiele(n):
    """Successively remove one outer level of the interpolant."""
    nodes = [F(8*i*i, n*n) for i in range(n+1)]
    with localcontext() as ctx:
        ctx.prec = 70
        values = [mills(D(x.numerator)/x.denominator) for x in nodes]
        b = []
        for i, a in enumerate(nodes):
            b.append(F(values[0]))
            values = [D((x-a).numerator)/(x-a).denominator / (v-values[0])
                      for x, v in zip(nodes[i+1:], values[1:])]
    return nodes, b


def collapse(layers):
    """P/Q for b(t) + a(t)/(...) via exact bottom-up continuants."""
    p, q = [F(1)], [F(0)]
    for b0, b1, a0, a1 in reversed(layers):
        r = [F(0)]*(max(len(p),len(q))+1)
        for poly, u, v in ((p, b0, b1), (q, a0, a1)):
            for i, c in enumerate(poly):
                r[i] += u*c
                r[i+1] += v*c
        while len(r) > 1 and r[-1] == 0:
            r.pop()
        p, q = r, p
    return p, q


def fractions(bits):
    # Number of partial denominators, followed by the Thiele order.
    n, g, l, s, h = (12, 12, 16, 4, 8) if bits == 32 else (17, 22, 30, 12, 16)
    nodes, b = thiele(h)
    yield nodes[:-1]
    yield b
    yield from collapse([(2*i+1, 0, 0, 1) for i in range(n)])
    yield from collapse([(1, 0, 0, -1)] +
                        [(F(2*i+1, 2), 0, 0, (-1)**(i+1)*F(i+1, 2)) for i in range(1, g+1)])
    for count in (l, s):
        yield from collapse([(1-i%2, i%2, F(i+1, 2), 0) for i in range(count)])
    yield from collapse([(bi, 0, -x, 1) for x, bi in zip(nodes, b)])


def polynomial(p, x):
    y = p[-1]
    for a in reversed(p[:-1]):
        y = a + x*y
    return y


def interpolate(xs, ys):
    """Newton divided differences to ascending monomial coefficients."""
    p = [ys[0]]
    for i in range(1, len(xs)):
        ys = [(b-a)/(xs[j+i]-xs[j]) for j, (a, b) in enumerate(zip(ys, ys[1:]))]
        p.append(ys[0])
    for i in reversed(range(len(xs)-1)):
        for j in range(i, len(xs)-1):
            p[j] -= xs[i]*p[j+1]
    return p


def remez(y, degree):
    """Discrete minimax exchange on a dyadic grid, checking alternation."""
    x = [D(i)*2/SAMPLES-1 for i in range(SAMPLES+1)]
    refs = [round((1-cos(pi*i/(degree+1)))*SAMPLES/2) for i in range(degree+2)]
    for _ in range(64):
        nodes = [x[i] for i in refs]
        data = [y[i] for i in refs]
        signs = [D((-1)**i) for i in range(len(nodes))]
        # Cancel the degree d+1 term to find the ripple height.
        p, q = interpolate(nodes, data), interpolate(nodes, signs)
        ripple = p[-1]/q[-1]
        coeff = [a-ripple*b for a, b in zip(p[:-1], q[:-1])]
        err = [v-polynomial(coeff, t) for v, t in zip(y, x)]
        j = max(range(len(err)), key=lambda i: abs(err[i]))
        if abs(err[j]) <= abs(ripple)*D("1.000000000001"):
            return coeff
        # Simultaneously exchange extrema in the current alternating runs.
        new = []
        for i, e in enumerate(err):
            if e:
                if not new or e*err[new[-1]] < 0:
                    new.append(i)
                elif abs(e) > abs(err[new[-1]]):
                    new[-1] = i
        if len(new) < len(refs):
            raise ArithmeticError("lost alternating signs")
        while len(new) > len(refs):
            new.pop(0 if abs(err[new[0]]) < abs(err[new[-1]]) else -1)
        refs = new
    raise ArithmeticError("Remez exchange failed")


@cache
def coefficients():
    with localcontext() as ctx:
        ctx.prec = 54
        samples = [targets(D(i)/(2*SAMPLES)) for i in range(BINS*SAMPLES+1)]
        result = []
        for bits, degree in ((32, 7), (64, 11)):
            for row in fractions(bits):
                result.append(row)
            for values in zip(*samples):
                for k in range(BINS):
                    result.append(remez(values[k*SAMPLES:(k+1)*SAMPLES+1], degree))
    return "".join(" ".join(format(float(a), ".17g") for a in row)+"\n" for row in result)


TARGETS = {32: 1e-6, 64: 1e-12}


def measure(quick=False):
    args = [compile_c("activations")]
    if quick:
        args.append("--check")
    data = subprocess.check_output(args, text=True, input=coefficients())
    rows = {}
    for line in data.splitlines():
        bits, func, method, tail, err, ulp, ns = line.split()
        t, e, u = float(ns), float(err), int(ulp)
        if not (isfinite(e) and e >= 0 and isfinite(t) and (t > 0 or quick) and u >= 0):
            raise ValueError("invalid activation measurement")
        domain = {"0": "all", "1": "tail"}[tail]
        key = f"{func} {bits} {domain}"
        rows.setdefault(key, {})[method] = {"max_abs": e, "max_ulp": u, "ns": t}
    expected = {f"{f} {b} {d}" for f in FUNCTIONS for b in TARGETS for d in ("all", "tail")}
    if set(rows) != expected or any(set(row) != set(METHODS) for row in rows.values()):
        raise ValueError("incomplete activation measurements")
    oracle = "128-bit MPFR" if os.environ.get("MPFR") == "1" else "long double libm"
    return {"oracle": oracle, "rows": rows}


def gate(row, bits):
    times = {m: v["ns"] for m, v in row.items() if v["max_abs"] <= TARGETS[bits]}
    for m in ("nested", "pade"):
        if m in times and all(k in times and times[m] <= 0.95*times[k]
                              for k in METHODS if k != m):
            return "WIN " + ("nested" if m == "nested" else "Padé")
    return "OBSTRUCTION"


def report(result):
    lines = ["## Continued fractions for activations", "",
             f"Against {result['oracle']}. Each cell gives maximum absolute error / "
             "maximum ULP distance / ns per element / million elements per second. "
             "The [gate](activations.md) covers all inputs or the tails alone.", "",
             "| Function, bits, region | Nested | Padé | Horner | Estrin | libm | CF verdict |",
             "|---|---|---|---|---|---|---|"]
    for key, row in result["rows"].items():
        cells = [key]
        for m in METHODS:
            v = row[m]
            cells.append(f"{v['max_abs']:.3g} / {v['max_ulp']} / {v['ns']:.3f} / "
                         f"{1000/v['ns']:.1f}")
        cells.append(gate(row, int(key.split()[1])))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


if __name__ == "__main__":
    print(report(measure()))

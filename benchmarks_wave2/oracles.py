"""Independent exact witnesses for the implicit laws. All arithmetic is rational."""

from fractions import Fraction as Q
from itertools import product
from math import isqrt


def determinant(rows):
    if len(rows) == 1:
        return rows[0][0]
    return sum((-1)**i * value * determinant([r[:i] + r[i+1:] for r in rows[1:]])
               for i, value in enumerate(rows[0]))


def control(x, y):
    u, v = 2*x, 2*y
    s = u + v
    return (1 + (x*y)**3)/8, s + Q(3, 2)*u*v*(2*u*v - 3*s + 4)


def verify_structure():
    # Multiaffine in a, b, p, q, hence the vertices prove the whole identity.
    for a, b, p, q in product((0, 1), repeat=4):
        rows = [(1, a, 0), (0, b, 1), (p, q, 1)]
        mapped = [(x, y, x+y+z) for x, y, z in rows]
        if determinant(rows) != a*p+b-q or determinant(mapped) != a*p+b-q:
            raise ArithmeticError("projective incidence changed")

    # (p, 1, -q), rescaling q by pi for Kepler and log(2) for Shockley.
    samples = (
        [(t, 1, -Q(1, 10**(t//2))) for t in (4, 6, 8)],
        [(0, 1, 0), (1, 1, -Q(1, 2)), (0, 1, -1)],
        [(2**k-1, 1, -k) for k in (1, 2, 3)],
    )
    if any(determinant(rows) == 0 for rows in samples):
        raise ArithmeticError("dependent output functions")

    def slice_value(x, y):
        a, b = control(x, y)
        return Q(1, 2) + a - b  # sin(pi/2) = 1

    grid = [Q(i, 3) for i in range(4)]
    minor = determinant([[slice_value(x, y) for y in grid] for x in grid])
    if minor == 0:
        raise ArithmeticError("the coupled residual lost its fourth dimension")

    # Each integer b is the unique root because sin(pi*b) = 0 and a <= 1/4.
    roots = [[control(Q(i, 2), Q(j, 2))[1] for j in range(3)] for i in range(3)]
    if roots != [[0, 1, 2], [1, 2, 0], [2, 0, 4]]:
        raise ArithmeticError("missing Pappus obstruction")
    return minor


def atan_reciprocal(n):
    # The first omitted term bounds the error.
    return sum(Q((-1)**i, (2*i+1)*n**(2*i+1)) for i in range(28))


PI = 16*atan_reciprocal(5) - 4*atan_reciprocal(239)  # Machin, error < 1e-38


def sine(x):
    if abs(x) > 16:
        raise ValueError("sine outside witness range")
    term = result = x
    for i in range(1, 42):
        term *= -x*x / (2*i*(2*i+1))
        result += term
    return result  # error <= 16^85/85! < 1e-25


def log_reduced(x):
    # 2 atanh((x-1)/(x+1)) on [1,2]. Tail <= 9/(4*57*3^57).
    z = (x-1)/(x+1)
    return 2*sum(z**i / i for i in range(1, 57, 2))


LN2 = log_reduced(Q(2))


def log(x):
    k = x.numerator.bit_length() - x.denominator.bit_length()
    if x < Q(2)**k:
        k -= 1
    if abs(k) > 32:
        raise ValueError("log outside witness range")
    return log_reduced(x / Q(2)**k) + k*LN2


def residual(law, x, y, root):
    """Increasing residual with absolute evaluation error below 1e-22 on probes."""
    if law == "colebrook":
        t = Q(isqrt((10**60 * root.denominator) // root.numerator), 10**30)
        return -t*log(Q(10)) - 2*log(y*Q(10, 37) + Q(251, 100)*t/x)
    if law == "kepler":
        return root - x*sine(root) - y
    if law == "shockley":
        return log(1 + root) + x*root - y
    if law == "control":
        a, b = control(x, y)
        # Limit the denominator before taking powers. Sine is 1-Lipschitz.
        angle = Q(round(PI*root*10**30), 10**30)
        return root + a*sine(angle) - b
    raise ValueError(law)


def certify_probe(line):
    law, first, second, answer = line.split()
    x, y = (Q(float(value)) for value in (first, second))  # exact binary64
    root = Q(answer)
    radius = Q(1, 10**16)
    slack = Q(1, 10**22)
    if (residual(law, x, y, root - radius) >= -slack or
            residual(law, x, y, root + radius) <= slack):
        raise ArithmeticError(f"reference root failed sign check: {line}")
    return law

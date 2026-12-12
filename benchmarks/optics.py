"""Two-reflection ray quadrature with an integer oracle for angular bin masses."""

import json
from fractions import Fraction
from math import asin, inf, isqrt, nextafter, pi, sin, sqrt

RAYS, BINS = 128, 16
UNIT = 1 << 48  # One projected disk, in fixed-point area units.
PERCENT = range(95, 106)


def fold(n):
    """Return sin²(i*) and cos(2i* − 6r*) for rational index n."""
    t = 9 - n * n
    return t / 8, 1 - t**3 * (n * n - 1) / (32 * n**6)


def channel(a, b, n, origin, scale):
    """Exactly floor(scale * (cos(2i − 6r) − origin)) at sin²(i) = a/b."""
    # Snell's law gives sin²(r) = c/d. Expand cos(2i)cos(6r) + sin(2i)sin(6r).
    c, d = a * n.denominator**2, b * n.numerator**2
    u, v = 3 * d - 4 * c, d - 4 * c
    den = b * d**3
    base = (b - 2 * a) * (d**3 - 2 * c * u**2)
    radicand = a * (b - a) * c * (d - c)
    f = scale * origin.denominator
    square = (4 * u * v * f)**2 * radicand
    # floor(-sqrt(s)) = -ceil(sqrt(s)), including at perfect squares.
    root = -1 - isqrt(square - 1) if u * v < 0 and square else isqrt(square)
    num = f * base - scale * origin.numerator * den + root
    return num // (den * origin.denominator)


def angular_cells(turn, adaptive):
    """Yield the ray coordinate and cell area in projected disk units."""
    angle = asin(sqrt(turn))
    split = round(RAYS * angle / (pi / 2))

    def area(j):
        if not adaptive:
            i = (pi / 2) * j / RAYS
        elif j < split:
            i = angle * (1 - (1 - j / split)**2)
        else:
            i = angle + (pi / 2 - angle) * ((j - split) / (RAYS - split))**2
        return round(UNIT * sin(i)**2)

    left = 0
    for j in range(RAYS):
        right = area(j + 1)
        yield area(j + 0.5), right - left
        left = right


def histograms(cells, detector):
    """Trace each ray at all slopes, retaining its variance for independent jitter."""
    bins = [[0] * BINS for _ in PERCENT]
    variance = 0
    for x, weight in cells:
        counts = [0] * BINS
        for row, slope in zip(bins, PERCENT, strict=True):
            # tan(i') = slope / 100 * tan(i), applied after choosing the rays.
            a = x * slope**2
            k = detector(a, a + 10000 * (UNIT - x))
            if 0 <= k < BINS:
                row[k] += weight
                counts[k] += 1
        # Sum Bernoulli variances, retaining the common denominator len(PERCENT)².
        variance += weight**2 * sum(c * (len(PERCENT) - c) for c in counts)
    return bins, variance


def crossings(turn, detector):
    """Bracket each sublevel interval in actual sin²(i) to one area unit."""
    mid = int(UNIT * turn)
    lowest = detector(turn.numerator, turn.denominator)
    if any(detector(x, UNIT) != lowest for x in (mid, mid + 1)):
        raise ArithmeticError("A channel edge straddles the fold bracket")

    def boundary(outside, inside, threshold):
        if detector(outside, UNIT) < threshold:
            return outside, outside
        while abs(inside - outside) > 1:
            x = (outside + inside) // 2
            if detector(x, UNIT) < threshold:
                inside = x
            else:
                outside = x
        return min(inside, outside), max(inside, outside)

    for k in range(1, BINS + 1):
        if k <= lowest:
            yield None
        else:
            yield boundary(0, mid, k), boundary(UNIT, mid + 1, k)


def reference(edges, slope):
    """Invert the slope perturbation and difference cumulative area intervals."""

    def inverse(x, upper):
        num = 10000 * UNIT * x
        den = 10000 * x + slope**2 * (UNIT - x)
        return (num + (den - 1 if upper else 0)) // den

    prev_lo = prev_hi = 0
    for edge in edges:
        if edge is None:
            lo = hi = 0
        else:
            (a, b), (c, d) = edge
            lo = inverse(c, False) - inverse(b, True)
            hi = inverse(d, True) - inverse(a, False)
        yield max(0, lo - prev_hi), hi - prev_lo
        prev_lo, prev_hi = lo, hi


def error_bounds(bins, truth, variance=0):
    lo = hi = variance
    for y, (a, b) in zip(bins, truth, strict=True):
        lo += max(a - y, y - b, 0)**2
        hi += max(abs(y - a), abs(y - b))**2
    return lo, hi


def compare(errors, reduce, count):
    """Compare rational bounds by cross multiplication before rounding for display."""

    def aggregate(method, bound):
        return reduce(pair[method][bound] for pair in errors)

    u_lo, u_hi = aggregate(0, 0), aggregate(0, 1)
    a_lo, a_hi = aggregate(1, 0), aggregate(1, 1)
    denom = count * BINS * UNIT**2
    return {
        "uniform_mse": [nextafter(u_lo / denom, -inf), nextafter(u_hi / denom, inf)],
        "adaptive_mse": [nextafter(a_lo / denom, -inf), nextafter(a_hi / denom, inf)],
        "reduction_pct": nextafter(100 * (u_lo - a_hi) / u_lo, -inf),
        "pass": 100 * a_hi <= 85 * u_lo,
    }


def sweep(local):
    drift, jitter = [], []
    for p in PERCENT:
        n = Fraction(p, 75)  # 4/3 times p percent
        turn, center = fold(n)
        origin, scale = (center, 1024) if local else (Fraction(-1), 8)

        def detector(a, b):
            return channel(a, b, n, origin, scale)

        edges = list(crossings(turn, detector))
        truth = [list(reference(edges, s)) for s in PERCENT]
        # Sum over slopes, deferring division until after squaring the bias.
        pooled = [tuple(map(sum, zip(*rows))) for rows in zip(*truth)]
        errors, independent = [], []
        for adaptive in (False, True):
            bins, variance = histograms(angular_cells(turn, adaptive), detector)
            errors.append([error_bounds(h, t) for h, t in zip(bins, truth, strict=True)])
            independent.append(error_bounds(map(sum, zip(*bins)), pooled, variance))
        drift.extend(zip(*errors))
        jitter.append(independent)

    index = list(PERCENT).index(98)
    return {
        "minus_two_percent": compare([drift[index*(len(PERCENT)+1)]], sum, 1),
        "sweep_points_passing": sum(100 * a[1] <= 85 * u[0] for u, a in drift),
        "mean": compare(drift, sum, len(drift)),
        "worst": compare(drift, max, 1),
        "independent_ray_jitter": compare(jitter, sum, len(jitter) * len(PERCENT)**2),
    }


def run():
    local = sweep(True)
    passed = all(local[k]["pass"] for k in ("mean", "worst", "independent_ray_jitter"))
    return {
        "rays": RAYS,
        "bins": BINS,
        "sweep_points": len(PERCENT)**2,
        "fold_window": local,
        "full_field_control": sweep(False),
        "verdict": "WIN" if passed else "FAIL",
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))

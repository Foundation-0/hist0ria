"""Validate exact stereographic identities and compare three gridded operators."""

import math
import sys
from fractions import Fraction as Q
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from support import run_c

POINTS = {4: 480, 16: 2040, 32: 4050}
OPERATORS = ("harmonics", "Laplacian", "kernel", "K−1", "quadrature")
COUNTS = (169*1026, 169*1026, 3*1026, 1024, 172)


def geometry(u, v, sign):
    """Inverse stereographic map, the two tangent vectors and metric scale."""
    q = 1+u*u+v*v
    x = (2*u/q, 2*v/q, sign*(2-q)/q)
    du = (2*(q-2*u*u)/q**2, -4*u*v/q**2, -4*sign*u/q**2)
    dv = (-4*u*v/q**2, 2*(q-2*v*v)/q**2, -4*sign*v/q**2)
    return x, du, dv, 2/q


def verify_geometry():
    def dot(x, y):
        return sum(a*b for a, b in zip(x, y))

    for i, j in ((0, 0), (3, -4), (1, 2), (-5, -2)):
        u, v = Q(i, 5), Q(j, 5)
        for s in (-1, 1):
            point, du, dv, scale = geometry(u, v, s)
            x, y, z = point
            if dot(point, point) != 1 or (x/(1+s*z), y/(1+s*z)) != (u, v):
                raise ArithmeticError("inverse stereographic map failed")
            if (dot(du, du), dot(du, dv), dot(dv, dv)) != (scale**2, 0, scale**2):
                raise ArithmeticError("nonconformal metric")
            if u or v:
                # Conjugate the opposite chart to give both the same orientation.
                a, b = x/(1-s*z), -y/(1-s*z)
                if (u*a-v*b, u*b+v*a) != (1, 0) or geometry(a, -b, -s)[0] != point:
                    raise ArithmeticError("Möbius transition failed")


def parse(text):
    results = {(k, zone, op): {} for k in POINTS for zone in (0, 1)
               for op in range(len(OPERATORS)-zone)}
    for line in text.splitlines():
        k, n, chart, zone, op, count, peak, rms = line.split()
        k, n, chart, zone, op, count = map(int, (k, n, chart, zone, op, count))
        row = results[k, zone, op]
        peak, rms = float(peak), float(rms)
        if (chart not in range(3) or chart in row or n != POINTS[k] or n*8 > k*1024
                or count != COUNTS[op] or not (0 <= rms <= peak < math.inf)
                or (rms == 0) != (op == 3 and chart == 0)):
            raise ValueError(f"invalid spherical measurement {line}")
        row[chart] = peak, rms
    if any(len(row) != 3 for row in results.values()):
        raise ValueError("incomplete spherical comparison")
    return results


def gate(row):
    return all(a < b for chart in (1, 2) for a, b in zip(row[0], row[chart]))


def report(results):
    def pair(values):
        return " / ".join(f"{v:.5g}" if math.isfinite(v) else "∞" for v in values)

    print("## Spherical queries\n")
    print("Cells give maximum / RMS error. E/S and C/S divide each baseline error by "
          "the stereographic error. WIN requires both ratios above one on both measures. "
          "K−1 excludes the two exact poles, where E is singular.\n")
    print("| KiB | Zone | Field | Stereo | Equirectangular | Cube | E/S | C/S | Verdict |")
    print("|---"*9 + "|")
    for (k, zone, op), row in results.items():
        if op == 3 and k != 4:  # Continuous distortion is grid-independent.
            continue
        parts = ["all" if op == 3 else str(k), "polar" if zone else "global", OPERATORS[op]]
        parts.extend(pair(row[chart]) for chart in range(3))
        for chart in (1, 2):
            parts.append(pair(b/a if a else math.inf for a, b in zip(row[0], row[chart])))
        parts.append("WIN" if gate(row) else "OBSTRUCTION")
        print("| " + " | ".join(parts) + " |")


if __name__ == "__main__":
    verify_geometry()
    report(parse(run_c("sphere")))

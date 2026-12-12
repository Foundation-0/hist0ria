#!/usr/bin/env python3
"""Other Houses of Wisdom: exact witnesses from sources not yet in the Foundation-0 web.

Pure Python 3 standard library (int, fractions.Fraction). No floats, no bare
assert statements, no network, no file reads except the committed certificate
in --check mode. Every check either passes or raises VerificationError.

Usage:
    python3 -I -B verify_other_houses.py            # same as --check
    python3 -I -B verify_other_houses.py --check    # recompute, compare with committed JSON byte-for-byte
    python3 -I -B verify_other_houses.py --json     # print canonical certificate
    python3 -I -B verify_other_houses.py --write    # write certificate next to this file

Scope: this verifier checks arithmetic only. It does not check the historical
attributions; those are listed with their evidence status in REPORT.md.
Novelty label for every witness: N0 (known mathematics, re-verified).
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from fractions import Fraction
from math import comb, gcd, isqrt, perm

SCHEMA = "foundation-0.other-houses.v1"
CERT_NAME = "other_houses_certificate.json"
APOLLONIAN_BOUND = 100000
PREC_DIGITS = 110
SCALE = 10 ** PREC_DIGITS


class VerificationError(Exception):
    """Raised when any exact check fails."""


def req(cond: bool, label: str) -> None:
    if cond is not True:
        raise VerificationError(label)


def fstr(q: Fraction | int) -> str:
    q = Fraction(q)
    return str(q.numerator) if q.denominator == 1 else f"{q.numerator}/{q.denominator}"


# ---------------------------------------------------------------------------
# W01  Hipparchus (2nd c. BCE) / Schroeder / Kirkman-Cayley
# ---------------------------------------------------------------------------

def little_schroeder_recurrence(count: int) -> list[int]:
    """s(1), s(2), ... by the three-term recurrence (n+1) s(n+1) = 3(2n-1) s(n) - (n-2) s(n-1)."""
    s = [0, 1, 1]
    for n in range(2, count):
        num = 3 * (2 * n - 1) * s[n] - (n - 2) * s[n - 1]
        req(num % (n + 1) == 0, "w01 recurrence divisibility")
        s.append(num // (n + 1))
    return s


def bracketings_by_tree_count(limit: int) -> list[int]:
    """Number of ways to bracket a string of n letters: plane trees with n leaves, every
    internal node having at least two children. Independent of the recurrence above."""
    br = [0, 1]
    # forests[m][p] = number of ordered forests with m leaves in exactly p trees
    for n in range(2, limit + 1):
        ways = [[0] * (n + 1) for _ in range(n + 1)]
        ways[0][0] = 1
        for m in range(1, n + 1):
            for p in range(1, m + 1):
                tot = 0
                for first in range(1, m - (p - 1) + 1):
                    if first < n:
                        tot += br[first] * ways[m - first][p - 1]
                ways[m][p] = tot
        br.append(sum(ways[n][p] for p in range(2, n + 1)))
    return br


def kirkman_cayley(sides: int, diagonals: int) -> int:
    """Dissections of a convex polygon with `sides` sides by `diagonals` non-crossing diagonals."""
    num = comb(sides - 3, diagonals) * comb(sides + diagonals - 1, diagonals)
    req(num % (diagonals + 1) == 0, "w01 kirkman-cayley divisibility")
    return num // (diagonals + 1)


def catalan(n: int) -> int:
    return comb(2 * n, n) // (n + 1)


def w01_hipparchus() -> dict:
    s = little_schroeder_recurrence(13)
    br = bracketings_by_tree_count(11)
    req(br[1:12] == s[1:12], "w01 recurrence vs tree count")
    f_vector_11gon = [kirkman_cayley(11, k) for k in range(0, 9)]
    req(sum(f_vector_11gon) == s[10], "w01 kirkman-cayley sum")
    req(f_vector_11gon[-1] == catalan(9), "w01 triangulations are Catalan")
    req(s[10] == 103049, "w01 Hipparchus first number")
    second = Fraction(s[10] + s[11], 2)
    req(second == 310954, "w01 second number value")
    # Bridge instance: math0 results/oeis-a281000 statement (1), sum_k T(n-k,k) = s(n+1) with
    # s(0)=1 indexing (A001003), T(n,k) = C(2n+1,2k+1) * Cat(n-k). At n = 8 it gives 103049.
    a001003 = [1] + s[2:]  # a(0)=1, a(1)=1, a(2)=3, ...
    inst = []
    for n in range(0, 10):
        tot = sum(comb(2 * (n - k) + 1, 2 * k + 1) * catalan(n - 2 * k) for k in range(0, n // 2 + 1))
        req(tot == a001003[n + 1], "w01 math0 a281000 identity instance")
        inst.append(tot)
    req(inst[8] == 103049, "w01 math0 instance equals Hipparchus number")
    return {
        "source": "Hipparchus, reported by Plutarch; identified by Hough and Stanley (1997)",
        "little_schroeder_1_to_11": s[1:12],
        "methods_agreeing": ["three_term_recurrence", "plane_tree_count", "kirkman_cayley_face_sum"],
        "bracketings_of_10_letters": s[10],
        "faces_by_dimension_of_dissections_of_11_gon": f_vector_11gon,
        "triangulations_of_11_gon": f_vector_11gon[-1],
        "second_number_computed": fstr(second),
        "second_number_transmitted": 310952,
        "second_number_residual": fstr(second - 310952),
        "math0_a281000_statement1_instances_n0_to_9": inst,
        "math0_a281000_instance_n8_equals_103049": True,
        "oracle": "exact",
    }


# ---------------------------------------------------------------------------
# W02  Wasan: the Japanese theorem for cyclic polygons
# ---------------------------------------------------------------------------

HALF_TANGENTS = [Fraction(1, 7), Fraction(1, 5), Fraction(1, 3), Fraction(2, 5), Fraction(1, 2),
                 Fraction(2, 3), Fraction(3, 4), Fraction(1, 1), Fraction(4, 3), Fraction(3, 2), Fraction(2, 1)]


def half_angle(t: Fraction) -> tuple[Fraction, Fraction]:
    """(cos a, sin a) with tan(a/2) = t: a rational point on the unit circle."""
    d = 1 + t * t
    return ((1 - t * t) / d, 2 * t / d)


def chord(h1: tuple[Fraction, Fraction], h2: tuple[Fraction, Fraction]) -> Fraction:
    """Chord between the points at angles 2a and 2b on the unit circle: 2|sin(a-b)|, rational."""
    return 2 * abs(h1[1] * h2[0] - h1[0] * h2[1])


def inradius(hs: list, i: int, j: int, k: int) -> Fraction:
    a, b, c = chord(hs[j], hs[k]), chord(hs[i], hs[k]), chord(hs[i], hs[j])
    area = a * b * c / 4  # circumradius 1
    return 2 * area / (a + b + c)


def triangulations(i: int, j: int):
    if j - i < 2:
        yield ()
        return
    for k in range(i + 1, j):
        for left in triangulations(i, k):
            for right in triangulations(k, j):
                yield ((i, k, j),) + left + right


def vertex(h: tuple[Fraction, Fraction]) -> tuple[Fraction, Fraction]:
    c, s = h
    return (c * c - s * s, 2 * s * c)


def incentre(hs: list, i: int, j: int, k: int) -> tuple[Fraction, Fraction]:
    a, b, c = chord(hs[j], hs[k]), chord(hs[i], hs[k]), chord(hs[i], hs[j])
    pi_, pj, pk = vertex(hs[i]), vertex(hs[j]), vertex(hs[k])
    p = a + b + c
    return ((a * pi_[0] + b * pj[0] + c * pk[0]) / p, (a * pi_[1] + b * pj[1] + c * pk[1]) / p)


def w02_japanese_theorem() -> dict:
    rows = []
    for n in range(4, 12):
        hs = [half_angle(t) for t in HALF_TANGENTS[:n]]
        for a, b in zip(hs, hs[1:]):
            req(a[0] > b[0], "w02 vertices in increasing angular order")
        sums: set[Fraction] = set()
        sq_sums: set[Fraction] = set()
        count = 0
        for tri in triangulations(0, n - 1):
            count += 1
            radii = [inradius(hs, *t) for t in tri]
            sums.add(sum(radii))
            sq_sums.add(sum(r * r for r in radii))
        req(count == catalan(n - 2), "w02 triangulation count is Catalan")
        req(len(sums) == 1, "w02 inradius sum is the same for every triangulation")
        total = next(iter(sums))
        # Carnot telescoping: sum of inradii = sum over polygon sides of the signed distance
        # from the circumcentre, minus (n-2) circumradii. Interior diagonals cancel in pairs.
        boundary = Fraction(0)
        for a, b in zip(hs, hs[1:]):
            boundary += a[0] * b[0] + a[1] * b[1]            # cos(a_next - a_this)
        boundary -= hs[0][0] * hs[-1][0] + hs[0][1] * hs[-1][1]  # closing side
        req(total == boundary - (n - 2), "w02 boundary formula")
        if n >= 5:
            req(len(sq_sums) > 1, "w02 negative control: squared inradii must depend on the triangulation")
        rows.append({"sides": n, "triangulations": count, "distinct_inradius_sums": len(sums),
                     "inradius_sum": fstr(total), "distinct_sums_of_squared_inradii": len(sq_sums)})
    # Cyclic quadrilaterals: the four incentres form a rectangle.
    rect = 0
    for start in range(0, 8):
        hs = [half_angle(t) for t in HALF_TANGENTS[start:start + 4]]
        i1, i2, i3, i4 = incentre(hs, 0, 1, 2), incentre(hs, 1, 2, 3), incentre(hs, 2, 3, 0), incentre(hs, 3, 0, 1)
        e1 = (i2[0] - i1[0], i2[1] - i1[1])
        e2 = (i3[0] - i2[0], i3[1] - i2[1])
        e3 = (i4[0] - i3[0], i4[1] - i3[1])
        req(e1[0] * e2[0] + e1[1] * e2[1] == 0, "w02 rectangle right angle 1")
        req(e2[0] * e3[0] + e2[1] * e3[1] == 0, "w02 rectangle right angle 2")
        req(i1[0] + i3[0] == i2[0] + i4[0] and i1[1] + i3[1] == i2[1] + i4[1], "w02 rectangle parallelogram")
        req(e1 != (0, 0) and e2 != (0, 0), "w02 rectangle non-degenerate")
        rect += 1
    return {
        "source": "Japanese temple geometry: the quadrilateral case is on a sangaku of 1800; the polygon form was reported by Mikami (1905)",
        "rational_cyclic_polygons": rows,
        "largest_case": "11-gon: 4862 triangulations, the vertices of the associahedron whose faces W01 counts",
        "boundary_formula_verified": True,
        "cyclic_quadrilaterals_with_rectangle_of_incentres": rect,
        "negative_control": "sum of squared inradii takes more than one value for every polygon with 5 or more sides",
        "oracle": "exact (exhaustive over all triangulations of the listed polygons)",
    }


# ---------------------------------------------------------------------------
# W03  Nine Chapters 9 (gougu) inscribed circle, evaluated on the incentre drawing
# ---------------------------------------------------------------------------

class Qs2:
    """x + y*sqrt(2) with rational x, y."""

    __slots__ = ("x", "y")

    def __init__(self, x, y=0):
        self.x, self.y = Fraction(x), Fraction(y)

    def __add__(self, o):
        return Qs2(self.x + o.x, self.y + o.y)

    def __sub__(self, o):
        return Qs2(self.x - o.x, self.y - o.y)

    def __mul__(self, o):
        return Qs2(self.x * o.x + 2 * self.y * o.y, self.x * o.y + self.y * o.x)

    def __eq__(self, o):
        return isinstance(o, Qs2) and self.x == o.x and self.y == o.y

    def __hash__(self):
        return hash((self.x, self.y))

    def pair(self) -> list[str]:
        return [fstr(self.x), fstr(self.y)]


def w03_gougu_incircle() -> dict:
    triples = 0
    for m in range(2, 40):
        for n in range(1, m):
            if (m - n) % 2 == 1 and gcd(m, n) == 1:
                a, b, c = m * m - n * n, 2 * m * n, m * m + n * n
                req(Fraction(2 * a * b, a + b + c) == a + b - c, "w03 two forms of the diameter agree")
                triples += 1
    req(Fraction(2 * 8 * 15, 8 + 15 + 17) == 6, "w03 Nine Chapters example 8, 15 -> 6")
    # Incentre-lattices drawing: square of side 2, both diagonals. Each of the four triangles has
    # hypotenuse 2 and legs sqrt(2).
    leg, hyp = Qs2(0, 1), Qs2(2, 0)
    diameter = leg + leg - hyp                      # a + b - c
    req(diameter * (leg + leg + hyp) == Qs2(2) * leg * leg, "w03 d (a+b+c) = 2ab in Q(sqrt 2)")
    r = Qs2(diameter.x / 2, diameter.y / 2)
    req(r == Qs2(-1, 1), "w03 inradius is sqrt(2) - 1")
    t_star = Qs2(1) - r                             # centre to incentre, in units of the half side
    req(t_star == Qs2(2, -1), "w03 dot parameter is 2 - sqrt(2)")
    return {
        "source": "Nine Chapters on the Mathematical Art, chapter 9; commentary of Liu Hui (263 CE)",
        "primitive_pythagorean_triples_checked": triples,
        "example_8_15_17_diameter": 6,
        "incentre_drawing_inradius_qs2": r.pair(),
        "incentre_drawing_dot_parameter_qs2": t_star.pair(),
        "bridge": "incentre-lattices research/1-mechanics.md: dots at t* = 2 - sqrt(2) for cube side 2",
        "oracle": "exact",
    }


# ---------------------------------------------------------------------------
# W04  Descartes / Yamaji / Soddy / Gosset: the tangent-sphere quadratic form
# ---------------------------------------------------------------------------

def congruence_inertia(matrix: list[list[Fraction]]) -> tuple[int, int, int]:
    """Diagonalise a symmetric rational matrix by congruence, P^T M P = diag(d), verify it, and
    return (positive, negative, zero)."""
    n = len(matrix)
    m = [[Fraction(x) for x in row] for row in matrix]
    p = [[Fraction(int(i == j)) for j in range(n)] for i in range(n)]

    def add_col(dst: int, src: int, f: Fraction) -> None:
        for r in range(n):
            m[r][dst] += f * m[r][src]
        for c in range(n):
            m[dst][c] += f * m[src][c]
        for r in range(n):
            p[r][dst] += f * p[r][src]

    def swap(i: int, j: int) -> None:
        if i == j:
            return
        for r in range(n):
            m[r][i], m[r][j] = m[r][j], m[r][i]
        m[i], m[j] = m[j], m[i]
        for r in range(n):
            p[r][i], p[r][j] = p[r][j], p[r][i]

    for k in range(n):
        if m[k][k] == 0:
            piv = next((j for j in range(k + 1, n) if m[j][j] != 0), None)
            if piv is not None:
                swap(k, piv)
            else:
                off = next((j for j in range(k + 1, n) if m[k][j] != 0), None)
                if off is not None:
                    add_col(k, off, Fraction(1))
        if m[k][k] == 0:
            continue
        for j in range(k + 1, n):
            if m[k][j] != 0:
                add_col(j, k, -m[k][j] / m[k][k])
    d = [m[i][i] for i in range(n)]
    # Independent re-check: P^T M P == diag(d), and P invertible.
    orig = [[Fraction(x) for x in row] for row in matrix]
    for i in range(n):
        for j in range(n):
            val = sum(p[a][i] * orig[a][b] * p[b][j] for a in range(n) for b in range(n))
            req(val == (d[i] if i == j else 0), "w04 congruence certificate")
    req(rank(p) == n, "w04 congruence matrix invertible")
    return (sum(1 for x in d if x > 0), sum(1 for x in d if x < 0), sum(1 for x in d if x == 0))


def rank(matrix: list[list[Fraction]]) -> int:
    m = [row[:] for row in matrix]
    rows, cols, r = len(m), len(m[0]), 0
    for c in range(cols):
        piv = next((i for i in range(r, rows) if m[i][c] != 0), None)
        if piv is None:
            continue
        m[r], m[piv] = m[piv], m[r]
        for i in range(r + 1, rows):
            if m[i][c] != 0:
                f = m[i][c] / m[r][c]
                m[i] = [x - f * y for x, y in zip(m[i], m[r])]
        r += 1
    return r


ROOT_QUADRUPLES = [(-1, 2, 2, 3), (-2, 3, 6, 7), (-3, 4, 12, 13), (-3, 5, 8, 8),
                   (-4, 5, 20, 21), (-4, 8, 9, 9), (-5, 7, 18, 18), (-6, 11, 14, 15)]


def apollonian_curvatures(root: tuple[int, int, int, int], bound: int) -> set[int]:
    out = set(root)
    stack = [root]
    while stack:
        a, b, c, d = stack.pop()
        s = a + b + c + d
        na = 2 * (s - a) - a
        if a < na <= bound:
            out.add(na)
            stack.append((na, b, c, d))
        nb = 2 * (s - b) - b
        if b < nb <= bound:
            out.add(nb)
            stack.append((a, nb, c, d))
        nc = 2 * (s - c) - c
        if c < nc <= bound:
            out.add(nc)
            stack.append((a, b, nc, d))
        nd = 2 * (s - d) - d
        if d < nd <= bound:
            out.add(nd)
            stack.append((a, b, c, nd))
    return out


def mat_mul(a: list[list[Fraction]], b: list[list[Fraction]]) -> list[list[Fraction]]:
    return [[sum(a[i][k] * b[k][j] for k in range(len(b))) for j in range(len(b[0]))] for i in range(len(a))]


def w04_descartes_soddy() -> dict:
    # (i) Inertia of n*sum(k^2) - (sum k)^2 on n+2 curvatures: n+1 positive, 1 negative.
    inertia = {}
    for n in range(2, 9):
        size = n + 2
        g = [[Fraction(n * int(i == j) - 1) for j in range(size)] for i in range(size)]
        pos, neg, zero = congruence_inertia(g)
        req((pos, neg, zero) == (n + 1, 1, 0), "w04 inertia")
        inertia[str(n)] = {"positive": pos, "negative": neg, "zero": zero}
    # (ii) Apollonian reflections preserve the form (n = 2) and are involutions.
    g2 = [[Fraction(2 * int(i == j) - 1) for j in range(4)] for i in range(4)]
    ident = [[Fraction(int(i == j)) for j in range(4)] for i in range(4)]
    for i in range(4):
        s = [[Fraction(int(r == c)) for c in range(4)] for r in range(4)]
        s[i] = [Fraction(-1 if c == i else 2) for c in range(4)]
        st = [[s[c][r] for c in range(4)] for r in range(4)]
        req(mat_mul(mat_mul(st, g2), s) == g2, "w04 reflection preserves the form")
        req(mat_mul(s, s) == ident, "w04 reflection is an involution")
    # (iii) Curvatures in eight packings, exhaustively up to the bound.
    packings = []
    for root in ROOT_QUADRUPLES:
        req(2 * sum(x * x for x in root) == sum(root) ** 2, "w04 root quadruple satisfies Descartes")
        curv = apollonian_curvatures(root, APOLLONIAN_BOUND)
        residues = sorted({c % 24 for c in curv})
        req(len(residues) in (6, 8), "w04 six or eight residue classes modulo 24")
        fam = {}
        for mult in (1, 2, 3, 6):
            ks = [k for k in range(1, isqrt(APOLLONIAN_BOUND // mult) + 1) if (mult * k * k) % 24 in residues]
            hits = sum(1 for k in ks if mult * k * k in curv)
            fam[str(mult)] = {"admissible": len(ks), "present": hits}
        admissible = sum(1 for v in range(1, APOLLONIAN_BOUND + 1) if v % 24 in residues)
        present = sum(1 for v in curv if v > 0)
        packings.append({"root": list(root), "residues_mod_24": residues,
                         "admissible_integers": admissible, "present": present,
                         "absent": admissible - present, "family_m_times_square": fam})
    by_root = {tuple(p["root"]): p for p in packings}
    req(by_root[(-3, 5, 8, 8)]["family_m_times_square"]["1"]["present"] == 0
        and by_root[(-3, 5, 8, 8)]["family_m_times_square"]["1"]["admissible"] > 0,
        "w04 no square curvature in (-3,5,8,8) up to the bound")
    # (iv) Soddy-Gosset for a simplex hole is the identity (n+1)(r+1)^2 = 2n, as polynomials in k = 1/r.
    holes = {}
    for n in range(2, 13):
        # (n+1+k)^2 - n(n+1+k^2) = -[(n-1)k^2 - 2(n+1)k - (n+1)]; multiply by r^2: (n+1)(r+1)^2 - 2n = 0.
        lhs = [(n + 1) ** 2 - n * (n + 1), 2 * (n + 1), 1 - n]          # coefficients of 1, k, k^2
        rhs = [-(-(n + 1)), -(-2 * (n + 1)), -(n - 1)]
        req(lhs == rhs, "w04 Soddy-Gosset expansion")
        # reversed coefficients give the polynomial in r: (1-n) + 2(n+1) r + (n+1) r^2 = (n+1)(r+1)^2 - 2n
        req([lhs[2], lhs[1], lhs[0]] == [(n + 1) - 2 * n, 2 * (n + 1), n + 1], "w04 hole identity")
        holes[str(n)] = fstr(Fraction(2 * n, n + 1))
    req(holes["2"] == "4/3" and holes["3"] == "3/2", "w04 triangular and tetrahedral holes")
    # (v) The chain of spheres around n fixed mutually tangent spheres in dimension n obeys
    # k[i+1] + k[i-1] = (2/(n-1)) (S + k[i]). The step matrix has finite order only for n = 3.
    finite_order_dims = []
    for n in range(2, 2001):
        trace = Fraction(2, n - 1)
        if trace.denominator == 1:       # a rational sum of two roots of unity must be an integer
            finite_order_dims.append(n)
    req(finite_order_dims == [2, 3], "w04 integer trace only in dimensions 2 and 3")
    m3 = [[Fraction(1), Fraction(-1)], [Fraction(1), Fraction(0)]]
    m2 = [[Fraction(2), Fraction(-1)], [Fraction(1), Fraction(0)]]
    id2 = [[Fraction(1), Fraction(0)], [Fraction(0), Fraction(1)]]
    power, order3 = m3, 1
    while power != id2:
        power = mat_mul(power, m3)
        order3 += 1
        req(order3 <= 6, "w04 order of the 3D step matrix")
    req(order3 == 6, "w04 hexlet period is six")
    power = m2
    for k in range(1, 50):
        req(power == [[Fraction(k + 1), Fraction(-k)], [Fraction(k), Fraction(1 - k)]], "w04 2D step matrix is unipotent")
        power = mat_mul(power, m2)
    # An integer hexlet: fixed spheres with curvatures (-1, 2, 3), chain 2, 3, 5, 6, 5, 3.
    fixed = (-1, 2, 3)
    chain = [2, 3]
    for _ in range(8):
        chain.append(sum(fixed) + chain[-1] - chain[-2])
    req(chain[:6] == [2, 3, 5, 6, 5, 3] and chain[6:8] == [2, 3], "w04 integer hexlet closes after six")
    for i in range(6):
        five = fixed + (chain[i], chain[i + 1])
        req(sum(five) ** 2 == 3 * sum(x * x for x in five), "w04 hexlet neighbours satisfy Soddy-Gosset")
        req(chain[i] + chain[i + 3] == 2 * sum(fixed), "w04 opposite hexlet curvatures have constant sum")
    return {
        "source": "Descartes (1643); Yamaji Nushizumi and sangaku tablets; Soddy (1936); Gosset (1937)",
        "inertia_of_form_by_dimension": inertia,
        "apollonian_reflections_preserve_form": True,
        "curvature_bound": APOLLONIAN_BOUND,
        "packings": packings,
        "simplex_hole_identity_(r+1)^2": holes,
        "dimensions_2_to_2000_with_integer_step_trace": finite_order_dims,
        "hexlet_step_matrix_order_in_3d": order3,
        "integer_hexlet": {"fixed_curvatures": list(fixed), "chain": chain[:6]},
        "oracle": "exact; packing counts are exhaustive up to the stated bound only",
    }


# ---------------------------------------------------------------------------
# W05  Liu Hui (263) and Seki Takakazu (c. 1680): accelerating the polygon sequence
# ---------------------------------------------------------------------------

class Iv:
    """Closed interval [lo, hi] of fixed-point integers at scale SCALE."""

    __slots__ = ("lo", "hi")

    def __init__(self, lo: int, hi: int):
        req(lo <= hi, "interval order")
        self.lo, self.hi = lo, hi

    def __add__(self, o: "Iv") -> "Iv":
        return Iv(self.lo + o.lo, self.hi + o.hi)

    def __sub__(self, o: "Iv") -> "Iv":
        return Iv(self.lo - o.hi, self.hi - o.lo)

    def scale(self, k: int) -> "Iv":
        req(k > 0, "interval scale positive")
        return Iv(self.lo * k, self.hi * k)

    def halve(self) -> "Iv":
        return Iv(self.lo // 2, -((-self.hi) // 2))


def iv_mul_pos(a: Iv, b: Iv) -> Iv:
    req(a.lo > 0 and b.lo > 0, "interval product needs positive factors")
    return Iv((a.lo * b.lo) // SCALE, -((-a.hi * b.hi) // SCALE))


def iv_div_pos(a: Iv, b: Iv) -> Iv:
    req(a.lo > 0 and b.lo > 0, "interval quotient needs positive terms")
    return Iv((a.lo * SCALE) // b.hi, -((-a.hi * SCALE) // b.lo))


def iv_sqrt(a: Iv) -> Iv:
    req(a.lo >= 0, "interval sqrt needs non-negative")
    return Iv(isqrt(a.lo * SCALE), isqrt(a.hi * SCALE) + 1)


def half_perimeters(start_sides: int, start_side_sq: int, doublings: int) -> dict[int, Iv]:
    """Half-perimeter n*s_n/2 of the regular n-gon inscribed in the unit circle, as rigorous
    intervals, by s_2n^2 = 2 - sqrt(4 - s_n^2)."""
    sq = Iv(start_side_sq * SCALE, start_side_sq * SCALE)
    n = start_sides
    out = {}
    four, two = Iv(4 * SCALE, 4 * SCALE), Iv(2 * SCALE, 2 * SCALE)
    for _ in range(doublings + 1):
        side = iv_sqrt(sq)
        out[n] = side.scale(n).halve()
        sq = two - iv_sqrt(four - sq)
        req(sq.lo > 0, "polygon side stays positive")
        n *= 2
    return out


def atan_inverse_bracket(x: int, terms: int) -> tuple[Fraction, Fraction]:
    """Bracket of arctan(1/x) from the alternating series; `terms` even."""
    req(terms % 2 == 0, "even number of terms")
    total = Fraction(0)
    for k in range(terms):
        term = Fraction(1, (2 * k + 1) * x ** (2 * k + 1))
        total += term if k % 2 == 0 else -term
    nxt = Fraction(1, (2 * terms + 1) * x ** (2 * terms + 1))
    return (total, total + nxt)


def pi_interval() -> Iv:
    lo5, hi5 = atan_inverse_bracket(5, 84)
    lo239, hi239 = atan_inverse_bracket(239, 26)
    lo = 16 * lo5 - 4 * hi239
    hi = 16 * hi5 - 4 * lo239
    return Iv((lo.numerator * SCALE) // lo.denominator, -((-hi.numerator * SCALE) // hi.denominator))


def aitken(a: Iv, b: Iv, c: Iv) -> Iv:
    """Seki's rule b + (b-a)(c-b) / ((b-a) - (c-b)), the delta-squared extrapolation."""
    d1, d2 = b - a, c - b
    return b + iv_div_pos(iv_mul_pos(d1, d2), d1 - d2)


def error_exponents(value: Iv, target: Iv) -> list[int]:
    """[g, h]: the distance between value and target is certified below 10^-g and above 10^-h."""
    upper = max(abs(value.hi - target.lo), abs(target.hi - value.lo))
    if value.hi < target.lo:
        lower = target.lo - value.hi
    elif target.hi < value.lo:
        lower = value.lo - target.hi
    else:
        lower = 0
    g = 0
    while upper * 10 ** (g + 1) < SCALE:
        g += 1
    req(lower > 0, "value interval must be separated from the target")
    h = 0
    while lower * 10 ** h < SCALE:
        h += 1
    return [g, h]


def w05_acceleration() -> dict:
    pi_iv = pi_interval()
    req(pi_iv.hi - pi_iv.lo < 10 ** (PREC_DIGITS - 100), "w05 pi bracket narrower than 1e-100")
    hexa = half_perimeters(6, 1, 28)        # 6, 12, ..., 3 * 2^28 sides
    square = half_perimeters(4, 2, 15)      # 4, 8, ..., 2^17 sides
    # --- Liu Hui: areas of the 96- and 192-gon in a circle of radius 10 are 100 * (half-perimeter
    # of the 48- and 96-gon in the unit circle).
    a96, a192 = hexa[48].scale(100), hexa[96].scale(100)
    liu96, liu192 = Fraction(313 * 625 + 584, 625), Fraction(314 * 625 + 64, 625)

    def frac_iv(q: Fraction) -> Iv:
        return Iv((q.numerator * SCALE) // q.denominator, -((-q.numerator * SCALE) // q.denominator))

    def floor_625ths(iv: Iv) -> int:
        lo_units, hi_units = (iv.lo * 625) // SCALE, (iv.hi * 625) // SCALE
        req(lo_units == hi_units, "w05 625ths floor is unambiguous")
        return lo_units

    req(floor_625ths(a96) == 313 * 625 + 584, "w05 Liu Hui 96-gon value is the area truncated to 625ths")
    req(floor_625ths(a192) == 314 * 625 + 64, "w05 Liu Hui 192-gon value is the area truncated to 625ths")
    diff = liu192 - liu96
    req(diff == Fraction(105, 625), "w05 Liu Hui difference is 105/625")
    liu_final = liu192 + Fraction(36, 625)
    req(liu_final == Fraction(31416, 100) and liu_final / 100 == Fraction(3927, 1250), "w05 Liu Hui 3927/1250")
    richardson_text = liu192 + diff / 3
    req(richardson_text == Fraction(314 * 625 + 99, 625), "w05 one-third rule on his own figures gives 314 99/625")
    richardson_exact = (a192.scale(4) - a96)
    richardson_exact = Iv(richardson_exact.lo // 3, -((-richardson_exact.hi) // 3))
    hundred_pi = pi_iv.scale(100)
    # --- Seki: delta-squared on the 2^15, 2^16, 2^17-gons.
    seki_raw = square[2 ** 17]
    seki_acc = aitken(square[2 ** 15], square[2 ** 16], square[2 ** 17])
    # --- Transfer: the same rule on al-Kashi's own sequence, 3*2^26, 3*2^27, 3*2^28 sides.
    kashi_raw = hexa[3 * 2 ** 28]
    kashi_acc = aitken(hexa[3 * 2 ** 26], hexa[3 * 2 ** 27], hexa[3 * 2 ** 28])
    # --- Kernel: the rule is exact on s + c*q^n, and equals the one-third rule exactly when q = 1/4.
    kernel = 0
    for s in (Fraction(3), Fraction(-7, 5)):
        for c in (Fraction(1, 2), Fraction(-4, 3)):
            for q in (Fraction(1, 4), Fraction(1, 3), Fraction(-2, 5), Fraction(9, 10)):
                x = [s + c * q ** n for n in range(3)]
                d1, d2 = x[1] - x[0], x[2] - x[1]
                req(x[1] + d1 * d2 / (d1 - d2) == s, "w05 delta-squared exact on geometric error")
                third = x[2] + (x[2] - x[1]) / 3
                req((third == s) is (q == Fraction(1, 4)), "w05 one-third rule exact iff ratio is 1/4")
                kernel += 1
    return {
        "source": "Liu Hui, commentary on the Nine Chapters (263 CE); Seki Takakazu, Katsuyo Sanpo (1712)",
        "pi_reference": "Machin series bracket, width below 1e-100, computed in this module",
        "liu_hui_areas_are_truncations_to_625ths": True,
        "liu_hui_difference": "105/625",
        "liu_hui_added": "36/625",
        "one_third_of_difference": "35/625",
        "liu_hui_result": "3927/1250",
        "error_exponents_note": "[g, h] means the error is certified below 10^-g and above 10^-h",
        "error_192_gon_area_at_radius_10_against_100_pi": error_exponents(a192, hundred_pi),
        "error_one_third_rule_on_exact_areas_at_radius_10_against_100_pi": error_exponents(richardson_exact, hundred_pi),
        "error_liu_hui_3927_over_1250": error_exponents(frac_iv(Fraction(3927, 1250)), pi_iv),
        "error_2^17_gon": error_exponents(seki_raw, pi_iv),
        "error_seki_rule_on_2^15_2^16_2^17": error_exponents(seki_acc, pi_iv),
        "error_3x2^28_gon": error_exponents(kashi_raw, pi_iv),
        "error_seki_rule_on_3x2^26_27_28": error_exponents(kashi_acc, pi_iv),
        "kernel_cases_checked": kernel,
        "oracle": "exact (certified intervals at 110 decimal digits)",
    }


# ---------------------------------------------------------------------------
# W06  Dignaga's wheel of reasons (hetucakra), c. 500 CE
# ---------------------------------------------------------------------------

def presence(present: int, absent: int) -> str:
    if present == 0:
        return "none"
    return "all" if absent == 0 else "some"


WHEEL_ROWS = ("all", "none", "some")       # reason present in ... of the similar cases
WHEEL_COLS = ("all", "none", "some")       # reason present in ... of the dissimilar cases


def w06_hetucakra() -> dict:
    counts = {str(i): 0 for i in range(1, 10)}
    verdict_by_cell: dict[int, set[str]] = {i: set() for i in range(1, 10)}
    total = 0
    limit = 6
    for tp in range(0, limit + 1):                 # similar case, reason present
        for fn in range(0, limit + 1 - tp):        # similar case, reason absent
            for fp in range(0, limit + 1 - tp - fn):       # dissimilar case, reason present
                for tn in range(0, limit + 1 - tp - fn - fp):   # dissimilar case, reason absent
                    if tp + fn == 0 or fp + tn == 0:
                        continue                    # both example classes must be non-empty
                    cell = 3 * WHEEL_ROWS.index(presence(tp, fn)) + WHEEL_COLS.index(presence(fp, tn)) + 1
                    if fp == 0 and tp > 0:
                        verdict = "valid"
                    elif tp == 0 and fp > 0:
                        verdict = "contradictory"
                    else:
                        verdict = "inconclusive"
                    verdict_by_cell[cell].add(verdict)
                    counts[str(cell)] += 1
                    total += 1
    table = {}
    for cell in range(1, 10):
        req(len(verdict_by_cell[cell]) == 1, "w06 each wheel cell has one verdict")
        table[str(cell)] = next(iter(verdict_by_cell[cell]))
    req([c for c in range(1, 10) if table[str(c)] == "valid"] == [2, 8], "w06 valid cells are 2 and 8")
    req([c for c in range(1, 10) if table[str(c)] == "contradictory"] == [4, 6], "w06 contradictory cells are 4 and 6")
    req(sum(1 for c in range(1, 10) if table[str(c)] == "inconclusive") == 5, "w06 five inconclusive cells")
    req(all(v > 0 for v in counts.values()), "w06 every cell is realised")
    return {
        "source": "Dignaga, Hetucakra (wheel of reasons)",
        "rows_similar_cases": list(WHEEL_ROWS),
        "columns_dissimilar_cases": list(WHEEL_COLS),
        "cell_verdicts": table,
        "count_vectors_checked": total,
        "rule_checked": "valid iff no dissimilar case shows the reason and at least one similar case does; "
                        "contradictory iff no similar case shows it and at least one dissimilar case does",
        "bridge_status": "structural reading of Aletheia Gates 3 and 6; not run against Aletheia code",
        "oracle": "exact (exhaustive over all example counts with at most 6 examples)",
    }


# ---------------------------------------------------------------------------
# W07  Peirce (1880) / Sheffer (1913) / Post (1941): which connectives generate everything
# ---------------------------------------------------------------------------

def compose(f: int, g: int, h: int) -> int:
    """Truth table (bit p for input p in 0..3, p = 2x + y) of f(g(x,y), h(x,y))."""
    out = 0
    for p in range(4):
        q = 2 * ((g >> p) & 1) + ((h >> p) & 1)
        out |= ((f >> q) & 1) << p
    return out


PROJ_X, PROJ_Y = 0b1100, 0b1010


def close_set(mask: int) -> int:
    members = [f for f in range(16) if (mask >> f) & 1]
    changed = True
    while changed:
        changed = False
        for f in members[:]:
            for g in members[:]:
                for h in members[:]:
                    r = compose(f, g, h)
                    if not (mask >> r) & 1:
                        mask |= 1 << r
                        members.append(r)
                        changed = True
    return mask


def post_classes() -> dict[str, int]:
    t0 = t1 = mono = dual = aff = 0
    for f in range(16):
        b = [(f >> p) & 1 for p in range(4)]        # b[0]=f(0,0), b[1]=f(0,1), b[2]=f(1,0), b[3]=f(1,1)
        if b[0] == 0:
            t0 |= 1 << f
        if b[3] == 1:
            t1 |= 1 << f
        if b[0] <= b[1] and b[0] <= b[2] and b[1] <= b[3] and b[2] <= b[3]:
            mono |= 1 << f
        if b[3] == 1 - b[0] and b[2] == 1 - b[1]:
            dual |= 1 << f
        if (b[0] ^ b[1] ^ b[2] ^ b[3]) == 0:
            aff |= 1 << f
    return {"zero_preserving": t0, "one_preserving": t1, "monotone": mono, "self_dual": dual, "affine": aff}


def moebius_degree(table: int, variables: int) -> int:
    """Algebraic degree of a Boolean function from its truth table, by the binary Moebius transform."""
    size = 1 << variables
    coeff = [(table >> i) & 1 for i in range(size)]
    step = 1
    while step < size:
        for i in range(size):
            if i & step:
                coeff[i] ^= coeff[i ^ step]
        step <<= 1
    return max((bin(i).count("1") for i in range(size) if coeff[i]), default=-1)


def w07_post_peirce() -> dict:
    classes = post_classes()
    base = (1 << PROJ_X) | (1 << PROJ_Y)
    memo: dict[tuple[int, int], int] = {}
    closure = [0] * 65536
    closure[0] = close_set(base)
    complete = 0
    agree = 0
    for mask in range(1, 65536):
        low = mask & (-mask)
        f = low.bit_length() - 1
        prev = closure[mask ^ low]
        key = (prev, f)
        if key not in memo:
            memo[key] = close_set(prev | (1 << f))
        closure[mask] = memo[key]
        is_complete = closure[mask] == 0xFFFF
        post = all((mask & ~cls) != 0 for cls in classes.values())
        req(is_complete is post, "w07 Post's criterion agrees with brute-force closure")
        agree += 1
        complete += int(is_complete)
    sole = [f for f in range(16) if closure[1 << f] == 0xFFFF]
    req(sole == [0b0001, 0b0111], "w07 only NOR and NAND are sufficient alone")
    and_, xor_, one_ = 0b1000, 0b0110, 0b1111
    and_xor = closure[(1 << and_) | (1 << xor_)]
    req(and_xor == classes["zero_preserving"], "w07 AND with XOR generates exactly the zero-preserving functions")
    req(closure[(1 << and_) | (1 << xor_) | (1 << one_)] == 0xFFFF, "w07 AND, XOR and the constant 1 are complete")
    # Affine functions of four variables: degree at most one. They are the 32 words of RM(1,4).
    weights: dict[int, int] = {}
    affine4 = 0
    for table in range(65536):
        if moebius_degree(table, 4) <= 1:
            affine4 += 1
            w = bin(table).count("1")
            weights[w] = weights.get(w, 0) + 1
    req(affine4 == 32 and weights == {0: 1, 8: 30, 16: 1}, "w07 affine functions of 4 variables are RM(1,4)")
    return {
        "source": "C. S. Peirce (1880 manuscript, printed 1933); E. Stamm (1911); H. Sheffer (1913); E. Post (1941)",
        "subsets_of_binary_connectives_checked": agree,
        "functionally_complete_subsets": complete,
        "distinct_closed_sets_of_binary_functions": len(set(closure)),
        "sole_sufficient_connectives": ["NOR", "NAND"],
        "closure_of_AND_XOR_size": bin(and_xor).count("1"),
        "affine_functions_of_4_variables": affine4,
        "affine_weight_distribution": {str(k): v for k, v in sorted(weights.items())},
        "bridge": "cave-expedition historical-operators certificate: bamana_rm14_codewords = 32, "
                  "weight enumerator 1 + 30 x^8 + x^16",
        "oracle": "exact (exhaustive over all 65,536 subsets and all 65,536 four-variable functions)",
    }


# ---------------------------------------------------------------------------
# W08  Babylonian Jupiter tablets; Merton College; Oresme
# ---------------------------------------------------------------------------

def sexagesimal(q: Fraction, places: int) -> list[int]:
    whole = q.numerator // q.denominator
    frac = q - whole
    out = [whole]
    for _ in range(places):
        frac *= 60
        d = frac.numerator // frac.denominator
        out.append(d)
        frac -= d
    return out


def w08_time_velocity() -> dict:
    v0, v1, days = Fraction(12, 60), Fraction(9, 60) + Fraction(30, 3600), 60
    total = (v0 + v1) / 2 * days
    req(total == Fraction(10) + Fraction(45, 60), "w08 trapezoid area is 10;45 degrees")
    # Under uniform change of velocity, v^2 is linear in distance, so at half the distance
    # v_c^2 = (v0^2 + v1^2) / 2.
    vc_sq = (v0 * v0 + v1 * v1) / 2
    accel = (v1 - v0) / days
    # check: distance from v0 to v_c is (v_c^2 - v0^2) / (2 accel) = total / 2
    req((vc_sq - v0 * v0) / (2 * accel) == total / 2, "w08 half-distance identity")
    big = 60 ** 10
    vc_floor = Fraction(isqrt((vc_sq.numerator * big * big) // vc_sq.denominator), big)
    vc_ceil = vc_floor + Fraction(1, big)
    req(vc_floor * vc_floor <= vc_sq < vc_ceil * vc_ceil, "w08 square-root bracket")
    tc_hi = (v0 - vc_floor) / (v0 - v1) * days
    tc_lo = (v0 - vc_ceil) / (v0 - v1) * days
    digits_lo, digits_hi = sexagesimal(tc_lo, 5), sexagesimal(tc_hi, 5)
    req(digits_lo == digits_hi, "w08 crossing time digits are certified")
    # Merton rule and Oresme's odd numbers, for linear velocity from rest: distances in successive
    # equal times are as 1 : 3 : 5 : 7.
    for a in (Fraction(1, 3), Fraction(5, 2)):
        dist = [a * t * t / 2 for t in range(0, 6)]
        steps = [dist[i + 1] - dist[i] for i in range(5)]
        req([s / steps[0] for s in steps] == [1, 3, 5, 7, 9], "w08 odd-number rule")
        for t0 in range(0, 4):
            for t1 in range(t0 + 1, 6):
                mean_speed = (a * t0 + a * t1) / 2
                req(dist[t1] - dist[t0] == mean_speed * (t1 - t0), "w08 mean-speed rule")
    # Swineshead / Oresme: 1/2 + 2/4 + 3/8 + ... = 2, with exact remainder (N + 2) / 2^N.
    partial = Fraction(0)
    for n in range(1, 61):
        partial += Fraction(n, 2 ** n)
        req(2 - partial == Fraction(n + 2, 2 ** n), "w08 series remainder")
    return {
        "source": "Babylonian tablets on Jupiter (Ossendrijver 2016); Merton College calculators; Nicole Oresme",
        "velocities_degrees_per_day": [fstr(v0), fstr(v1)],
        "days": days,
        "displacement_degrees": fstr(total),
        "half_distance_velocity_squared": fstr(vc_sq),
        "half_distance_time_days_sexagesimal": digits_lo,
        "mean_speed_rule_verified": True,
        "series_sum_n_over_2^n": "2",
        "bridge_status": "no Foundation-0 artifact is linked; recorded as a portal",
        "oracle": "exact",
    }


# ---------------------------------------------------------------------------
# W09 - W14  Short exact witnesses
# ---------------------------------------------------------------------------

def integer_root(n: int, k: int) -> int:
    lo, hi = 0, 1
    while hi ** k <= n:
        hi *= 2
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if mid ** k <= n:
            lo = mid
        else:
            hi = mid
    return lo


def w09_shen_kuo() -> dict:
    states = 3 ** 361
    req(10 ** 172 <= states < 10 ** 173, "w09 order of magnitude")
    fitting = [c for c in range(1, 80) if (10 ** 4) ** c <= states < (10 ** 4) ** (c + 1)]
    req(fitting == [43], "w09 forty-three myriads is the only count that fits")
    req((10 ** 4) ** 52 > states, "w09 fifty-two myriads exceeds the count")
    excess = 0
    while states * 10 ** (excess + 1) <= (10 ** 4) ** 52:
        excess += 1
    return {
        "source": "Shen Kuo, Dream Pool Essays (1088)",
        "board_points": 361,
        "decimal_digits_of_3^361": len(str(states)),
        "count_of_myriads_that_fits_3^361": 43,
        "count_in_transmitted_editions": 52,
        "orders_of_magnitude_by_which_52_myriads_exceeds_3^361": excess,
        "bridge_status": "typed as a state-count upper bound; no Foundation-0 artifact is linked",
        "oracle": "exact",
    }


def w10_zhu_zaiyu() -> dict:
    x = integer_root(2 * 10 ** (24 * 12), 12)
    req(x ** 12 <= 2 * 10 ** 288 < (x + 1) ** 12, "w10 twelfth-root bracket")
    req(x == 1059463094359295264561825, "w10 twenty-five digits")
    # Bridge to the al-Farabi / 53-tone checks in continuum and cave-expedition: both equal fifths
    # are flat of 3/2, and the 53-tone fifth is the closer one because 7*53 < 31*12.
    req(3 ** 12 > 2 ** 19, "w10 twelve-tone fifth is flat of 3/2")
    req(3 ** 53 > 2 ** 84, "w10 fifty-three-tone fifth is flat of 3/2")
    req(7 * 53 < 31 * 12, "w10 fifty-three-tone fifth is the sharper of the two")
    return {
        "source": "Zhu Zaiyu, Lulu jingyi (1595/96)",
        "floor_of_10^24_times_twelfth_root_of_2": str(x),
        "pythagorean_comma": f"{3 ** 12}/{2 ** 19}",
        "fifth_comparison": "7*53 = 371 < 372 = 31*12",
        "bridge": "continuum periodic-table-invariants Class A (3^53 > 2^84)",
        "oracle": "exact",
    }


def w11_khalil() -> dict:
    parts = [perm(28, k) for k in range(2, 6)]
    req(parts == [756, 19656, 491400, 11793600], "w11 arrangements")
    req(sum(parts) == 12305412, "w11 total")
    return {
        "source": "al-Khalil ibn Ahmad (8th century)",
        "arrangements_of_2_3_4_5_letters_from_28": parts,
        "total": sum(parts),
        "bridge_status": "denominators for a root-inventory study in bayt-al-hikma; no occupancy is computed here",
        "oracle": "exact",
    }


def poly_mul(a: list[Fraction], b: list[Fraction]) -> list[Fraction]:
    out = [Fraction(0)] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            out[i + j] += x * y
    return out


def w12_sharaf_al_din() -> dict:
    checked = 0
    for a in (Fraction(1), Fraction(3), Fraction(7, 2), Fraction(10)):
        # 4a^3/27 - x^2 (a - x) = (x - 2a/3)^2 (x + a/3), as polynomials in x
        lhs = [4 * a ** 3 / 27, Fraction(0), -a, Fraction(1)]
        sq = poly_mul([-2 * a / 3, Fraction(1)], [-2 * a / 3, Fraction(1)])
        rhs = poly_mul(sq, [a / 3, Fraction(1)])
        req(lhs == rhs, "w12 maximum identity")
        for c_num in range(0, 12):
            c = Fraction(c_num, 4) * a ** 3 / 5
            disc = c * (4 * a ** 3 - 27 * c)      # discriminant of x^3 - a x^2 + c
            req((disc >= 0) is (c <= 4 * a ** 3 / 27), "w12 discriminant sign matches the bound")
            checked += 1
    return {
        "source": "Sharaf al-Din al-Tusi (d. c. 1213)",
        "identity": "4a^3/27 - x^2(a - x) = (x - 2a/3)^2 (x + a/3)",
        "discriminant_cases_checked": checked,
        "bridge": "bayt-al-hikma heritage-exact-operators (Khayyam cubics)",
        "oracle": "exact",
    }


def w13_divided_line() -> dict:
    checked = 0
    for num in range(1, 13):
        for den in range(1, 13):
            r = Fraction(num, den)                  # ratio of the larger part to the smaller
            whole = Fraction(1)
            first, second = whole * r / (1 + r), whole / (1 + r)
            a, b = first * r / (1 + r), first / (1 + r)
            c, d = second * r / (1 + r), second / (1 + r)
            req(b == c == r / (1 + r) ** 2, "w13 middle segments are equal")
            req(a + b + c + d == whole, "w13 segments make the whole")
            checked += 1
    return {
        "source": "Plato, Republic 509d-511e",
        "ratios_checked": checked,
        "result": "the two middle segments are equal for every ratio",
        "bridge_status": "thematic anchor for cave-expedition; no Foundation-0 artifact is linked",
        "oracle": "exact",
    }


ARYABHATA_TABLE = [225, 449, 671, 890, 1105, 1315, 1520, 1719, 1910, 2093, 2267, 2431, 2585, 2728,
                   2859, 2978, 3084, 3177, 3256, 3321, 3372, 3409, 3431, 3438]


def round_half_up(q: Fraction) -> int:
    return (2 * q.numerator + q.denominator) // (2 * q.denominator)


def cumulative_sines(divisor: Fraction) -> list[Fraction]:
    s, d = [Fraction(225)], Fraction(225)
    for _ in range(23):
        d -= s[-1] / divisor
        s.append(s[-1] + d)
    return s


def continuous_misses():
    """Monotonicity in D is proved in REPORT.md. Test the four closed intervals exactly."""
    endpoints = [Fraction(q) for q in ("200", "232.4", "233", "233.1", "260")]
    tables = [list(map(round_half_up, cumulative_sines(q))) for q in endpoints]
    forced = [[i for i, (a, b, t) in enumerate(zip(left, right, ARYABHATA_TABLE), 1)
               if a > t or b < t] for left, right in zip(tables, tables[1:])]
    witness = cumulative_sines(Fraction(1166, 5))
    misses = [i for i, (s, t) in enumerate(zip(witness, ARYABHATA_TABLE), 1) if round_half_up(s) != t]
    return forced, misses


def hayashi():
    """Exact state, then round the differences, then reconcile the two anchors."""
    from itertools import accumulate
    s = cumulative_sines(Fraction(3438, 225) ** 2)
    differences = [b - a for a, b in zip([0] + s, s)]
    rounded = list(map(round_half_up, differences))
    before = list(accumulate(rounded))
    first = next(i for i, d in enumerate(differences) if rounded[i] > d)
    rounded[first] -= 1
    return before, first + 1, list(accumulate(rounded))


def w14_aryabhata() -> dict:
    # Preserve the original half-unit scan in the archived certificate.
    forced, misses = continuous_misses()
    req(min(map(len, forced)) == len(misses) == 11, "w14 continuous minimum")
    before, adjusted, after = hayashi()
    req((before[7], before[23], adjusted) == (1720, 3439, 6), "w14 Hayashi anchors")
    req(after == ARYABHATA_TABLE, "w14 adjusted differences")
    literal = cumulative_sines(Fraction(225))
    literal_dev = [round_half_up(v) - t for v, t in zip(literal, ARYABHATA_TABLE)]
    best = None
    for twice in range(400, 521):
        divisor = Fraction(twice, 2)
        miss = sum(1 for v, t in zip(cumulative_sines(divisor), ARYABHATA_TABLE) if round_half_up(v) != t)
        if best is None or miss < best[0]:
            best = (miss, divisor)
    req(best is not None and best[0] > 0, "w14 no divisor in the scan reproduces the table")
    return {
        "source": "Aryabhata, Aryabhatiya (499 CE): 24 sines, radius 3438",
        "rule_tested": "difference[n+1] = difference[n] - sine[n] / 225, exact fractions, rounded at the end",
        "entries_matching_table": sum(1 for x in literal_dev if x == 0),
        "first_mismatch_entry": next(i + 1 for i, x in enumerate(literal_dev) if x != 0),
        "deviation_at_entry_24": literal_dev[-1],
        "best_single_divisor_in_200_to_260": {"divisor": fstr(best[1]), "entries_not_matching": best[0]},
        "finding": "the recursion as read here does not regenerate the table for any single divisor scanned",
        "bridge_status": "none; recorded as an open own-terms question",
        "oracle": "exact",
    }


WITNESSES = (
    ("W01_hipparchus_schroeder", w01_hipparchus),
    ("W02_japanese_theorem", w02_japanese_theorem),
    ("W03_gougu_incircle", w03_gougu_incircle),
    ("W04_descartes_soddy_gosset", w04_descartes_soddy),
    ("W05_liu_hui_seki_acceleration", w05_acceleration),
    ("W06_dignaga_hetucakra", w06_hetucakra),
    ("W07_peirce_post_connectives", w07_post_peirce),
    ("W08_babylon_merton_oresme", w08_time_velocity),
    ("W09_shen_kuo_go", w09_shen_kuo),
    ("W10_zhu_zaiyu_root", w10_zhu_zaiyu),
    ("W11_khalil_root_space", w11_khalil),
    ("W12_sharaf_al_din_cubic", w12_sharaf_al_din),
    ("W13_plato_divided_line", w13_divided_line),
    ("W14_aryabhata_sine_rule", w14_aryabhata),
)


def canonical(obj) -> bytes:
    return (json.dumps(obj, sort_keys=True, ensure_ascii=True, separators=(",", ":")) + "\n").encode("ascii")


def no_floats(obj) -> None:
    if isinstance(obj, float):
        raise VerificationError("float in certificate")
    if isinstance(obj, dict):
        for k, v in obj.items():
            req(isinstance(k, str), "certificate keys are strings")
            no_floats(v)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            no_floats(v)


def build_certificate() -> dict:
    witnesses = {name: fn() for name, fn in WITNESSES}
    payload = {
        "schema": SCHEMA,
        "arithmetic": "python int and fractions.Fraction only",
        "novelty": "N0 for every witness",
        "attributions_checked_by_this_program": False,
        "witness_count": len(witnesses),
        "witnesses": witnesses,
    }
    no_floats(payload)
    digest = hashlib.sha256(canonical(payload)).hexdigest()
    return {"payload": payload, "payload_sha256": digest}


def main(argv: list[str]) -> int:
    mode = argv[1] if len(argv) > 1 else "--check"
    if len(argv) > 2 or mode not in ("--check", "--json", "--write"):
        sys.stderr.write("usage: verify_other_houses.py [--check | --json | --write]\n")
        return 2
    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(here, CERT_NAME)
    try:
        cert = build_certificate()
        data = canonical(cert)
        if mode == "--json":
            sys.stdout.write(data.decode("ascii"))
            return 0
        if mode == "--write":
            with open(path, "wb") as fh:
                fh.write(data)
            sys.stdout.write(f"WROTE {CERT_NAME} payload_sha256={cert['payload_sha256']}\n")
            return 0
        with open(path, "rb") as fh:
            on_disk = fh.read()
        if on_disk != data:
            raise VerificationError("committed certificate differs from recomputation")
    except (VerificationError, OSError, ValueError, KeyError, TypeError, ArithmeticError) as exc:
        sys.stderr.write(f"FAIL OTHER_HOUSES error={type(exc).__name__}: {exc}\n")
        return 1
    sys.stdout.write(f"PASS OTHER_HOUSES witnesses={cert['payload']['witness_count']} "
                     f"payload_sha256={cert['payload_sha256']}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

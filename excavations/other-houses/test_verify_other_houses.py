#!/usr/bin/env python3
"""Known-answer checks and must-fail controls for verify_other_houses.py.

Prints nothing and exits 0 when every check passes. Any failure prints one line
per failed check to stderr and exits 1. No bare assert statements, so the checks
stay active under python3 -O.

    python3 -I -B test_verify_other_houses.py
    python3 -I -O -B test_verify_other_houses.py
    python3 -I -B -W error test_verify_other_houses.py
"""
from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
VERIFIER = os.path.join(HERE, "verify_other_houses.py")
CERT = os.path.join(HERE, "other_houses_certificate.json")

_spec = importlib.util.spec_from_file_location("verify_other_houses", VERIFIER)
mod = importlib.util.module_from_spec(_spec)
sys.modules["verify_other_houses"] = mod
_spec.loader.exec_module(mod)

FAILURES: list[str] = []


def check(cond: bool, label: str) -> None:
    if cond is not True:
        FAILURES.append(label)


def must_fail(label: str, fn) -> None:
    """The call must raise VerificationError; anything else is a failed control."""
    try:
        fn()
    except mod.VerificationError:
        return
    except Exception as exc:  # a crash is not a refusal
        FAILURES.append(f"{label}: raised {type(exc).__name__} instead of VerificationError")
        return
    FAILURES.append(f"{label}: accepted a broken input")


class patched:
    def __init__(self, name: str, value):
        self.name, self.value = name, value

    def __enter__(self):
        self.old = getattr(mod, self.name)
        setattr(mod, self.name, self.value)

    def __exit__(self, *exc):
        setattr(mod, self.name, self.old)
        return False


def with_patch(name: str, value, fn):
    def run():
        with patched(name, value):
            fn()
    return run


def known_answers() -> None:
    forced, misses = mod.continuous_misses()
    check(forced == [list(range(14, 25)), list(range(5, 11)) + [18, 21, 22, 23, 24],
                     list(range(5, 14)) + [22, 23, 24], list(range(5, 16))], "continuous cover")
    check(misses == list(range(5, 16)), "D = 1166/5")
    before, position, after = mod.hayashi()
    check(position == 6 and after == mod.ARYABHATA_TABLE, "all 24 Hayashi values")
    check(before == [t + (k >= 6) for k, t in enumerate(after, 1)], "unadjusted differences")
    alternate = [s - (k >= 8) for k, s in enumerate(before, 1)]
    check(alternate[7:] == after[7:] and alternate != after, "anchors alone allow K8")
    check(mod.little_schroeder_recurrence(6)[1:6] == [1, 1, 3, 11, 45], "schroeder small values")
    check(mod.bracketings_by_tree_count(5)[1:6] == [1, 1, 3, 11, 45], "tree count small values")
    check([mod.kirkman_cayley(5, k) for k in range(3)] == [1, 5, 5], "pentagon dissections")
    check([mod.catalan(n) for n in range(6)] == [1, 1, 2, 5, 14, 42], "catalan")
    one, zero = Fraction(1), Fraction(0)
    check(mod.congruence_inertia([[one, zero, zero], [zero, -one, zero], [zero, zero, zero]]) == (1, 1, 1),
          "inertia of diag(1,-1,0)")
    check(mod.congruence_inertia([[zero, one], [one, zero]]) == (1, 1, 0), "inertia of the hyperbolic plane")
    check(mod.integer_root(10 ** 12, 3) == 10 ** 4, "integer cube root")
    check(mod.integer_root(10 ** 12 - 1, 3) == 10 ** 4 - 1, "integer cube root floor")
    check(mod.sexagesimal(Fraction(43, 4), 2) == [10, 45, 0], "sexagesimal 10;45")
    check(mod.moebius_degree(0b0110, 2) == 1, "xor has degree 1")
    check(mod.moebius_degree(0b1000, 2) == 2, "and has degree 2")
    check(mod.moebius_degree(0, 2) == -1, "zero function has no monomial")
    nand, proj_x = 0b0111, mod.PROJ_X
    check(mod.compose(nand, proj_x, proj_x) == 0b0011, "nand(x,x) is not x")
    check(mod.round_half_up(Fraction(5, 2)) == 3 and mod.round_half_up(Fraction(7, 3)) == 2, "rounding")
    check(mod.presence(0, 3) == "none" and mod.presence(2, 0) == "all" and mod.presence(1, 1) == "some", "presence")
    q = mod.Qs2(0, 1)
    check(q * q == mod.Qs2(2, 0), "sqrt(2) squared")
    curv = mod.apollonian_curvatures((-1, 2, 2, 3), 40)
    check(sorted(c for c in curv if c > 0) == [2, 3, 6, 11, 14, 15, 18, 23, 26, 27, 30, 35, 38, 39],
          "first curvatures of the (-1,2,2,3) packing")
    for root in mod.ROOT_QUADRUPLES:
        check(mod.apollonian_curvatures(root, 2000) == _curvatures_breadth_first(root, 2000),
              f"curvature enumerator agrees with breadth-first search for {root}")
    lo, hi = mod.atan_inverse_bracket(1, 4)
    check(lo == Fraction(76, 105) and lo < hi, "arctan bracket for x = 1")


def _curvatures_breadth_first(root, bound: int) -> set[int]:
    """Second enumerator sharing no code with the verifier's: breadth-first over every quadruple
    reachable by any reflection, with no monotone pruning."""
    seen = {tuple(sorted(root))}
    frontier = [tuple(root)]
    out = set(root)
    while frontier:
        nxt = []
        for q in frontier:
            total = sum(q)
            for i in range(4):
                nq = list(q)
                nq[i] = 2 * (total - q[i]) - q[i]
                key = tuple(sorted(nq))
                if max(nq) <= bound and key not in seen:
                    seen.add(key)
                    nxt.append(tuple(nq))
                    out.update(nq)
        frontier = nxt
    return out


def must_fail_controls() -> None:
    must_fail("req refuses False", lambda: mod.req(False, "x"))
    must_fail("req refuses a truthy non-bool", lambda: mod.req(1, "x"))
    must_fail("no_floats refuses a float", lambda: mod.no_floats({"a": [1, 0.5]}))
    must_fail("interval order", lambda: mod.Iv(2, 1))
    # W01: a wrong Catalan function must be caught by the face-count cross-check.
    must_fail("w01 wrong catalan", with_patch("catalan", lambda n: 1, mod.w01_hipparchus))
    # W02: vertices out of cyclic order.
    swapped = list(mod.HALF_TANGENTS)
    swapped[1], swapped[2] = swapped[2], swapped[1]
    must_fail("w02 polygon out of order", with_patch("HALF_TANGENTS", swapped, mod.w02_japanese_theorem))
    # W02: a functional that is not invariant must be reported as such.
    real_inradius = mod.inradius

    def squared(hs, i, j, k):
        r = real_inradius(hs, i, j, k)
        return r * r
    must_fail("w02 squared inradii are not invariant", with_patch("inradius", squared, mod.w02_japanese_theorem))
    # W04: a quadruple that does not satisfy Descartes' relation.
    must_fail("w04 non-Descartes quadruple",
              with_patch("ROOT_QUADRUPLES", [(-1, 2, 2, 4)], mod.w04_descartes_soddy))
    # W04: with a bound too small to contain any admissible square, the 'no squares' claim is vacuous.
    must_fail("w04 vacuous bound", with_patch("APOLLONIAN_BOUND", 30, mod.w04_descartes_soddy))
    # W05: too little working precision.
    must_fail("w05 precision too low", with_patch("SCALE", 10 ** 20, mod.w05_acceleration))
    # W06: a different row order moves the valid cells.
    must_fail("w06 wheel rows reordered", with_patch("WHEEL_ROWS", ("none", "all", "some"), mod.w06_hetucakra))
    # W07: a wrong composition rule breaks agreement with Post's criterion.
    must_fail("w07 wrong composition", with_patch("compose", lambda f, g, h: f, mod.w07_post_peirce))
    # W10: an off-by-one root.
    real_root = mod.integer_root
    must_fail("w10 root off by one", with_patch("integer_root", lambda n, k: real_root(n, k) + 1, mod.w10_zhu_zaiyu))
    # W14: if the literal rule did regenerate the table, the stated finding would be false.
    literal = [mod.round_half_up(v) for v in _literal_rule()]
    must_fail("w14 table equal to the rule's own output", with_patch("ARYABHATA_TABLE", literal, mod.w14_aryabhata))


def _literal_rule() -> list[Fraction]:
    s, d = [Fraction(225)], Fraction(225)
    for _ in range(23):
        d = d - s[-1] / 225
        s.append(s[-1] + d)
    return s


def run(args: list[str], cwd: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-I", "-B"] + args, cwd=cwd, capture_output=True, text=True, timeout=600)


def certificate_controls() -> None:
    cert = mod.build_certificate()
    again = mod.build_certificate()
    check(mod.canonical(cert) == mod.canonical(again), "certificate is deterministic")
    with open(CERT, "rb") as fh:
        check(fh.read() == mod.canonical(cert), "committed certificate matches recomputation")
    tmp = tempfile.mkdtemp(prefix="other-houses-test-")
    try:
        copy = os.path.join(tmp, "verify_other_houses.py")
        shutil.copyfile(VERIFIER, copy)
        res = run(["verify_other_houses.py", "--check"], tmp)
        check(res.returncode == 1 and res.stderr.startswith("FAIL OTHER_HOUSES"), "missing certificate is refused")
        with open(CERT, "r", encoding="ascii") as fh:
            data = json.load(fh)
        # (a) change one witness value and leave the digest alone
        data["payload"]["witnesses"]["W01_hipparchus_schroeder"]["bracketings_of_10_letters"] = 103050
        with open(os.path.join(tmp, mod.CERT_NAME), "wb") as fh:
            fh.write(mod.canonical(data))
        res = run(["verify_other_houses.py", "--check"], tmp)
        check(res.returncode == 1 and "FAIL" in res.stderr and res.stdout == "", "edited value is refused")
        # (b) re-hash the forged payload so the digest is self-consistent
        import hashlib
        data["payload_sha256"] = hashlib.sha256(mod.canonical(data["payload"])).hexdigest()
        with open(os.path.join(tmp, mod.CERT_NAME), "wb") as fh:
            fh.write(mod.canonical(data))
        res = run(["verify_other_houses.py", "--check"], tmp)
        check(res.returncode == 1 and "FAIL" in res.stderr, "re-hashed forgery is refused")
        # (c) trailing whitespace only
        with open(os.path.join(tmp, mod.CERT_NAME), "wb") as fh:
            fh.write(mod.canonical(cert) + b"\n")
        res = run(["verify_other_houses.py", "--check"], tmp)
        check(res.returncode == 1, "extra trailing newline is refused")
        # (d) the true certificate is accepted in the copy
        shutil.copyfile(CERT, os.path.join(tmp, mod.CERT_NAME))
        res = run(["verify_other_houses.py", "--check"], tmp)
        check(res.returncode == 0 and res.stdout.startswith("PASS OTHER_HOUSES"), "true certificate is accepted")
        res = run(["verify_other_houses.py", "--nonsense"], tmp)
        check(res.returncode == 2, "unknown flag is refused")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main() -> int:
    known_answers()
    must_fail_controls()
    certificate_controls()
    for line in FAILURES:
        sys.stderr.write(f"FAIL {line}\n")
    return 1 if FAILURES else 0


if __name__ == "__main__":
    sys.exit(main())

"""Known results, must-fail arithmetic controls and certificate integrity."""

import ast
from fractions import Fraction as Q
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import verify_exact_operators as study
import chord
import mirror
import tails

BENCH = HERE.parents[1] / "benchmarks" / "exact-operators"
sys.path.insert(0, str(BENCH))
import audit


def expect(ok, why):
    if not ok:
        raise RuntimeError(why)


def rejects(error, fn, *args):
    try:
        fn(*args)
    except error:
        return
    raise RuntimeError(f"{fn.__name__} accepted a negative control")


def check_mirror():
    for i, expected in ((0, 1), (2500, 2), (5000, 1), (7500, 0)):
        sign, cells = mirror.isolate(i)
        expect(len(cells) == expected, "local root count")
        h, r, a, b = mirror.scene(i)
        x, y = mirror.rotate(h, (Q(1), Q(0)))
        expect(x*x + y*y == 1, "Pythagorean circle")
        ax, ay = mirror.rotate(r, a)
        bx, by = mirror.rotate(r, b)
        direct = ((ax*x+ay*y-1)*(by*x-bx*y) + (bx*x+by*y-1)*(ay*x-ax*y))
        expect(mirror.sign(direct) == sign, "physical sign")
    rejects(ArithmeticError, mirror.cubic_count, -1, 3)
    expect(mirror.round64(Q(1) + Q(1, 2**53)) == 1, "round to even from above")
    expect(mirror.round64(Q(1) + Q(3, 2**53)) == 1 + Q(1, 2**51), "round to even from below")
    original = mirror.scene
    try:
        # Change the observer so the quoted stationary point disappears.
        h, r, a, (x, y) = original(5000)
        mirror.scene = lambda _: (h, r, a, (x, y + Q(1, 2**81)))
        rejects(ArithmeticError, mirror.isolate, 5000)
    finally:
        mirror.scene = original


def main():
    for src in (*HERE.glob("*.py"), BENCH / "audit.py"):
        for node in ast.walk(ast.parse(src.read_bytes())):
            expect(not isinstance(node, ast.Assert), "optimisation-sensitive check")
            if isinstance(node, ast.Constant):
                expect(not isinstance(node.value, float), "floating literal in verifier")
    chord.self_test()
    tails.self_test()
    check_mirror()
    rejects(ArithmeticError, audit.small_root, 2**59, 1)
    rejects(ArithmeticError, audit.audit_mirror, [])
    rejects(ArithmeticError, audit.audit_chord, [])
    rejects(ArithmeticError, audit.audit_tails, [])
    expect(audit.bits(audit.D + (audit.D >> 53)) == 0x3FF0000000000000,
           "round halfway to even")
    expect(audit.decode(0xBFE0000000000000) == -audit.D//2, "decode -1/2")
    blob = study.certificate()
    obj = json.loads(blob)
    payload = obj["payload"]
    expect(sha256(study.canonical(payload)).hexdigest() == obj["payload_sha256"], "payload hash")
    expect(payload["chord"]["sin_1_deg_base_60_truncated"] ==
           [1, 2, 49, 43, 11, 14, 44, 16, 26, 18], "sexagesimal digits")
    for field, centre in (("sin_1_deg", 80485018754732517), ("sin_3_deg", 241356997666611639)):
        expect(all(round(Q(x)*2**62) == centre for x in payload["chord"][field]),
               "one-degree fixture rounding")
    expect(payload["mirror"]["distinct_roots"] ==
           {"grazing": 2500, "pair": 5000, "contact": 2500, "empty": 0}, "reflection counts")
    last = payload["corrections_and_rotations"]
    expect(last["atan"]["third_at_one"] == "161/205", "third correction")
    expect(last["lattice"]["reduced_denominator_bits"] == 162535, "size obstruction")
    payload["mirror"]["distinct_roots"]["empty"] += 1
    obj["payload_sha256"] = sha256(study.canonical(payload)).hexdigest()
    rejects(ValueError, study.check, study.canonical(obj), blob)
    rejects(ValueError, study.check, blob.rstrip(), blob)


if __name__ == "__main__":
    main()

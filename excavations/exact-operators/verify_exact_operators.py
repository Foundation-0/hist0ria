"""Recompute the canonical, timing-independent exact-operator certificate."""

import argparse
import hashlib
import json
from fractions import Fraction as Q
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import chord
import mirror
import tails

CERT = HERE / "exact_operators_certificate.json"


def transmission(result):
    """Test the reported last digit both directly and via the rounded chord."""
    lo, hi = map(Q, result["sin_1_deg"])
    scale = 60**10
    printed = 0
    for d in (1, 2, 49, 43, 11, 14, 44, 16, 26, 17):
        printed = 60*printed + d
    # A radius-60 chord written with nine fractional places has this
    # same scale after normalisation. Its last digit is 33 in Azarian.
    chord_units = 0
    for d in (2, 5, 39, 26, 22, 29, 28, 32, 52, 33):
        chord_units = 60*chord_units + d
    if (chord_units + 1)//2 != printed:
        raise ArithmeticError("halving the transmitted chord")
    values = {}
    for name, convert in (("floor", lambda x: x//1), ("nearest", round),
                          ("ceiling", lambda x: -((-x)//1))):
        for k in (1, 2):
            a = convert(k*lo*scale)
            if a != convert(k*hi*scale):
                raise ArithmeticError("unresolved rounding")
            values[f"{name}_x{k}"] = a % 60
            if a == (printed if k == 1 else chord_units):
                raise ArithmeticError("unexpected direct agreement")
    return {"reported_sine_last": printed % 60, "reported_chord_last": chord_units % 60,
            "true_last_digits": values, "half_chord_ties_up_last": (chord_units+1)//2 % 60}


def canonical(doc):
    return (json.dumps(doc, sort_keys=True, separators=(",", ":"), allow_nan=False)
            + "\n").encode("ascii")


def certificate():
    sine = chord.payload()
    payload = {"schema": "foundation-0.hist0ria.exact-operators.v1", "novelty": "N0",
               "chord": sine, "transmission": transmission(sine),
               "mirror": mirror.payload(), "corrections_and_rotations": tails.payload()}
    return canonical({"payload": payload,
                      "payload_sha256": hashlib.sha256(canonical(payload)).hexdigest()})


def check(actual, expected):
    if actual != expected:
        raise ValueError("certificate differs from recomputation")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    for name in ("check", "json", "write"):
        group.add_argument("--" + name, action="store_true")
    args = parser.parse_args()
    blob = certificate()
    if args.json:
        sys.stdout.buffer.write(blob)
        return
    if args.write:
        CERT.write_bytes(blob)
    else:
        check(CERT.read_bytes(), blob)
    print("PASS exact-operators payload_sha256=" + json.loads(blob)["payload_sha256"])


if __name__ == "__main__":
    main()

"""Check chart identities, verify reference probes and compare C11 readouts."""

import math
import sys
from collections import Counter
from pathlib import Path
from typing import NamedTuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
from oracles import certify_probe, verify_structure
from support import run_c

LAWS = ("colebrook", "kepler", "shockley", "control")
BUDGETS = (4, 16, 32)
TARGETS = (6, 9, 12)
CHARTS = tuple(f"pgl{k}" for k in TARGETS)
GRIDS = ("bilinear", "bicubic")
SOLVERS = tuple(f"newton{k}" for k in TARGETS)


class Reading(NamedTuple):
    error: float
    ns: float


def parse(text):
    results = {(law, size): {} for law in LAWS for size in BUDGETS}
    for line in text.splitlines():
        law, size, name, payload, err, ns = line.split()
        size = int(size)
        row = results[law, size]
        value = Reading(float(err), float(ns))
        expected = 0 if name in SOLVERS else size * 1024
        if (name in row or int(payload) != expected or
                not (0 <= value.error < math.inf and 0 < value.ns < math.inf)):
            raise ValueError(f"invalid measurement: {line}")
        row[name] = value
    for (law, size), row in results.items():
        if row.keys() != set(GRIDS + SOLVERS + (() if law == "control" else CHARTS)):
            raise ValueError(f"missing or unexpected method for {law} at {size} KiB")
        for name, k in zip(SOLVERS, TARGETS):
            if row[name].error > 10**-k:
                raise ArithmeticError(f"{law} {name} missed its target")
    return results


def gate(row, k, *, raw=False):
    """Can the fastest qualifying chart win on accuracy and matched latency?"""
    charts = [row[m] for m in CHARTS if m in row and row[m].error <= 10**-k]
    if not charts:
        return False
    best = min(charts, key=lambda value: value.ns)
    alternatives = [row[m].ns for m in GRIDS + SOLVERS
                    if row[m].error <= 10**-k or (raw and m in GRIDS)]
    return (best.error < min(row[m].error for m in GRIDS) and
            best.ns <= 0.95 * min(alternatives))


def run(quick=False):
    verify_structure()
    probes = Counter(map(certify_probe, run_c("laws", "--oracle").splitlines()))
    if probes != Counter({law: 8 for law in LAWS}):
        raise ArithmeticError("incomplete reference probes")
    return parse(run_c("laws", *(["--check"] if quick else [])))


def report(results):
    print("## Implicit laws\n")
    print("Each cell gives maximum absolute error / C11 ns per query. "
          "W and O denote WIN and OBSTRUCTION at 1e−6, 1e−9 and 1e−12 in order. "
          "Matched uses only alternatives reaching the target. Raw includes both "
          "grids regardless of accuracy. The last column requires all three matched wins.\n")
    methods = CHARTS + GRIDS + SOLVERS
    print("| Law | KiB | " + " | ".join(methods) + " | Matched | Raw | Verdict |")
    print("|" + "---|" * (len(methods)+5))
    for (law, size), row in results.items():
        cells = [f"{row[m].error:.5g} / {row[m].ns:.2f}" if m in row else "—"
                 for m in methods]
        gates = "".join("W" if gate(row, k) else "O" for k in TARGETS)
        raw = "".join("W" if gate(row, k, raw=True) else "O" for k in TARGETS)
        verdict = "WIN" if gates == "WWW" else "OBSTRUCTION"
        print(f"| {law} | {size} | " + " | ".join(cells) + f" | {gates} | {raw} | {verdict} |")


if __name__ == "__main__":
    report(run())

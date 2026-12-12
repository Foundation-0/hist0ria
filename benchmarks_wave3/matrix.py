"""Offline interval schedules, conditioned fixtures and LAPACK oracles."""

import math
import statistics
import subprocess
import sys
from pathlib import Path
from time import perf_counter_ns

sys.path.insert(0, str(Path(__file__).resolve().parent))
from support import compile_c

import numpy as np


TARGETS = (1e-2, 1e-3, 1e-6, 1e-12)
SIZES = (64, 128, 256)
KAPPAS = (10, 100, 1000, 10000, 100000, 1000000)
TASKS = ("polar", "white")
# Each stored checkpoint is [step, products, Cholesky, QR, error, distance, ms].
STEP, PRODUCTS, CHOL, QR, ERROR, DISTANCE, TIME = range(7)


def quintic(lo, hi):
    """Exchange the two interior extrema until the four errors alternate."""
    if not 0 < lo <= hi:
        raise ValueError("positive spectral bounds required")
    if lo/hi >= 1 - 5e-6:
        return (15/8/hi, -10/8/hi**3, 3/8/hi**5), 1e-15
    q, r = (3*lo+hi)/4, (lo+3*hi)/4
    for _ in range(20):
        x = np.array([lo, q, r, hi])
        system = np.column_stack((x, x**3, x**5, [1, -1, 1, -1]))
        a, b, c, e = np.linalg.solve(system, np.ones(4))
        s = math.sqrt(9*b*b - 20*a*c)
        q, r = math.sqrt((-3*b-s)/(10*c)), math.sqrt((-3*b+s)/(10*c))
        extrema = np.array([q, r])
        errors = 1-extrema*(a+extrema**2*(b+c*extrema**2))
        if max(abs(errors - [-e, e])) < 2e-14:
            return (a, b, c), abs(e)
    raise ArithmeticError("quintic exchange did not converge")


def schedule(ell):
    """One spare cleanup iteration beyond the predicted precision floor."""
    x = ell
    steps = 0
    while x < 1-1e-14 and steps < 47:
        x *= (3-x*x)/2
        steps += 1
    lo, hi = ell, 1
    pe = []
    for _ in range(47):
        coeff, error = quintic(lo, hi)
        pe.append(coeff)
        if error < 1e-14:
            pe.append((15/8, -10/8, 3/8))
            return steps+1, np.asarray(pe, dtype=np.float64)
        lo, hi = 1-error, 1+error
    raise ArithmeticError("unresolved interval")


def fixture(task, n, kappa):
    if task not in TASKS or n < 2 or kappa <= 1:
        raise ValueError("invalid spectrum")
    rng = np.random.default_rng(1877+n)
    if task == "polar":
        left, right = (np.linalg.qr(rng.standard_normal((n, n)))[0] for _ in range(2))
        return (left * np.geomspace(1, 1/kappa, n)) @ right.T
    samples = rng.standard_normal((4*n, n))
    axis = rng.standard_normal(n)
    axis /= np.linalg.norm(axis)
    samples += (math.sqrt(2*kappa)-1) * np.outer(samples @ axis, axis)
    w = samples.T @ samples / (4*n)
    bounds = np.linalg.eigvalsh(w)
    ridge = (bounds[-1] - kappa*bounds[0]) / (kappa-1)
    if ridge < 0:
        raise ArithmeticError("spike too small")
    return (w + ridge*np.eye(n)) / (bounds[-1]+ridge)


def oracle(task, matrix):
    if task == "polar":
        u, _, vt = np.linalg.svd(matrix, full_matrices=False)
        return u @ vt
    eig, q = np.linalg.eigh(matrix)
    if eig[0] <= 0:
        raise ValueError("expected a positive definite matrix")
    return (q / np.sqrt(eig)) @ q.T


def trace(task, matrix, ref, ell):
    steps, pe = schedule(ell)
    data = matrix.tobytes(order="F") + ref.tobytes(order="F") + pe.tobytes()
    output = subprocess.check_output([compile_c("matrix"), task, str(len(matrix)),
                                      str(ell), str(steps), str(len(pe))], input=data)
    rows = {}
    for line in output.decode().splitlines():
        method, *values = line.split()
        row = [*map(int, values[:4]), *map(float, values[4:])]
        rows.setdefault(method, []).append(row)
    return rows


def first_hits(rows):
    indices = {len(rows)-1}
    for eps in TARGETS:
        for i, row in enumerate(rows):
            if row[ERROR] < eps:
                indices.add(i)
                break
    return [rows[i] for i in sorted(indices)]


def measure_case(task, n, kappa):
    matrix = fixture(task, n, kappa)
    ell = 1/kappa if task == "polar" else 1/math.sqrt(kappa)
    ref = oracle(task, matrix)
    times = []
    for _ in range(3):
        start = perf_counter_ns()
        oracle(task, matrix)
        times.append((perf_counter_ns()-start)/1e6)
    methods = trace(task, matrix, ref, ell)
    for method in ("NS", "PE"):
        methods[method] = first_hits(methods[method])
    return dict(task=task, n=n, k=kappa, oracle_ms=statistics.median(times), methods=methods)


def measure():
    return [measure_case(task, n, k) for task in TASKS for n in SIZES for k in KAPPAS]


def phase(case, eps):
    choices = {}
    for name, rows in case["methods"].items():
        for row in rows:
            if row[ERROR] < eps:
                choices[name] = row
                break
    zolo = min((name for name in choices if name.startswith("Z")),
               key=lambda name: choices[name][TIME], default=None)
    times = {name: choices[name][TIME] for name in ("NS", "PE") if name in choices}
    times["S" if case["task"] == "polar" else "E"] = case["oracle_ms"]
    best = min(times, key=times.get)
    winner = zolo if zolo and choices[zolo][TIME] < times[best] else best
    win = winner == zolo and choices[zolo][TIME] <= 0.95*times[best]
    return choices, zolo, winner, win


def crossings(cases, eps):
    pair, all_methods = [], []
    for case in cases:
        choices, z, _, win = phase(case, eps)
        if z and choices[z][TIME] < case["oracle_ms"] and (
                "NS" not in choices or choices[z][TIME] < choices["NS"][TIME]):
            pair.append(case["k"])
        if win:
            all_methods.append(case["k"])
    return pair, all_methods


def report(cases):
    lines = ["## Polar factor and inverse square root", "",
             "Each set lists **all** sampled log₁₀ κ values in ascending order. "
             "The first entry gives the first observed crossing. "
             "Left of the slash, Z beats cubic Newton–Schulz and the oracle in raw time. "
             "Right of the slash, Z beats both and Polar Express by at least 5% (WIN). "
             "A dash means no such crossing (OBSTRUCTION).", "",
             "| Task | n | 1e−2 | 1e−3 | 1e−6 | 1e−12 |",
             "|---|---|---|---|---|---|"]
    for task in TASKS:
        for n in SIZES:
            group = [c for c in cases if c["task"] == task and c["n"] == n]
            if [c["k"] for c in group] != list(KAPPAS):
                raise ValueError("incomplete matrix sweep")
            cells = [task, str(n)]
            for eps in TARGETS:
                cells.append(" / ".join(",".join(str(int(math.log10(k))) for k in hits)
                                        or "–" for hits in crossings(group, eps)))
            lines.append("| " + " | ".join(cells) + " |")
    lines.extend(["",
             "Cells give the first qualifying step and cumulative ms for NS and PE, "
             "then the fastest qualifying Z degree, step and ms. The final code "
             "gives the raw winner. S and E mean SVD and eigh. **Bold Z** clears "
             "the 5% WIN gate. A dash means no recorded hit. "
             "[Definitions and operation counts](matrix.md)."])
    for task, title in zip(TASKS, ("Polar factor", "Inverse square root")):
        lines += ["", f"### {title}", "",
                  "| n | κ | Oracle ms | 1e−2 | 1e−3 | 1e−6 | 1e−12 |",
                  "|---|---|---|---|---|---|---|"]
        for case in cases:
            if case["task"] != task:
                continue
            row = [str(case["n"]), str(case["k"]), f'{case["oracle_ms"]:.3f}']
            for eps in TARGETS:
                choices, zolo, winner, win = phase(case, eps)
                def checkpoint(name):
                    if name not in choices:
                        return "–"
                    v = choices[name]
                    return f"{v[STEP]}/{v[TIME]:.3f}"
                z = f"{zolo}×{checkpoint(zolo)}" if zolo else "–"
                code = f"**{winner}**" if win else winner
                row.append(f'{checkpoint("NS")} {checkpoint("PE")} {z} → {code}')
            lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines)

"""Check decimal table entries and score binary C11 reductions."""

import math
import sys
from fractions import Fraction
from pathlib import Path
from statistics import median

sys.path.insert(0, str(Path(__file__).resolve().parent))
from support import run_c

LENGTHS = ("64", "512", "2048")
BASE = ("FP32", "poly", "FP16", "BF16", "scaled", "logFP32")
LNS = tuple(f"L{w}-{b}" for w in (16, 32) for b in (4, 8, 16))
PATHS = ("viterbi", "forward")
FIELDS = dict.fromkeys(LENGTHS, ("kl", "mass", "attention", "ns"))
FIELDS.update(dict.fromkeys(PATHS, ("error", "zeros", "ns")))
FIELDS.update(gemv=("error", "ns"), tail=("log100", "log700", "error", "ns"))


def log_interval(m, n):
    """Enclose ln(m/n) for m >= n with an atanh series and geometric tail."""
    x = Fraction(m-n, m+n)
    lo = sum(2*x**k/k for k in range(1, 32, 2))
    return lo, lo + 2*x**33/(33*(1-x*x))


def verify_row(a, b, c):
    """Gauss's integer A and five-place B, C in units of the last place."""
    lower, upper = log_interval(10**a+1, 10**a)
    bounds = [3*x+y for x, y in zip(log_interval(2, 1), log_interval(5, 4))]
    if (c != 100000*a+b or (2*b-1)*bounds[1] >= 200000*lower or
            (2*b+1)*bounds[0] <= 200000*upper):
        raise ArithmeticError("bad five-place table entry")


def parse(text, quick=False):
    data = {}
    name = None
    for line in text.splitlines():
        kind, *values = line.split()
        if kind == "method":
            name, size = values
            expected = int(name.split("-")[1])*1024 if name in LNS else 0
            if name in data or name not in BASE + LNS or int(size) != expected:
                raise ValueError(f"invalid method or table size in {line}")
            data[name] = {"bytes": int(size)}
            continue
        if kind == "row":
            kind = values.pop(0)
        if name is None or kind in data[name] or kind not in FIELDS:
            raise ValueError(f"invalid record in {line}")
        row = {}
        for key, value in zip(FIELDS[kind], values, strict=True):
            x = float(value)
            if key == "ns" and (x < 0 or not quick and x == 0):
                raise ValueError("invalid duration")
            if ((key.startswith("log") and x == -math.inf) or
                    (key == "error" and kind != "gemv" and x == math.inf)):
                x = None  # A zero probability makes the log error infinite.
            elif not math.isfinite(x) or (x < 0 and not key.startswith("log")):
                raise ValueError(f"invalid value in {line}")
            row[key] = x
        data[name][kind] = row
    if data.keys() != set(BASE + LNS):
        raise ValueError("missing methods")
    for name, row in data.items():
        expected = {"bytes", *PATHS}
        if name != "scaled":
            expected.add("tail")
        if name not in ("scaled", "logFP32"):
            expected.update(LENGTHS)
            if name == "poly":
                expected.difference_update(PATHS)
            else:
                expected.add("gemv")
        if row.keys() != expected:
            raise ValueError(f"incomplete records for {name}")
    return data


def measure(quick=False):
    for entry in ((0, 30103, 30103), (3, 43, 300043), (4, 4, 400004), (5, 0, 500000)):
        verify_row(*entry)
    data = parse(run_c("lns", *(["--check"] if quick else [])), quick)
    # Viterbi has no additions. Its timings at different budgets are replicates.
    for width in ("L16", "L32"):
        trials = [data[m]["viterbi"] for m in LNS if m.startswith(width)]
        ns = median(trial["ns"] for trial in trials)
        for trial in trials:
            trial["ns"] = ns
    return data


def qualifies(kind, x):
    if kind in LENGTHS:
        return x["kl"] <= 1e-6 and max(x["mass"], x["attention"]) <= 1e-4
    return x["error"] is not None and x["error"] <= (1e-4 if kind == "gemv" else 1e-3)


def gate(data, method, kind):
    x = data[method][kind]
    rivals = [data[m][kind]["ns"] for m in BASE
              if kind in data[m] and qualifies(kind, data[m][kind])]
    return bool(rivals) and qualifies(kind, x) and x["ns"] <= 0.95*min(rivals)


def report(data):
    lines = ["## Gauss addition logarithms", "",
             "Softmax cells give maximum KL in nats / ns per element. "
             "Mass and attention are worst absolute errors across lengths. "
             "GEMV gives normalized dot error / ns per term. L16 and L32 suffixes give KiB.", "",
             "| Method | 64 | 512 | 2048 | Mass | Attention | Signed GEMV |",
             "|---|---|---|---|---|---|---|"]

    def reading(x, key="error"):
        value = "∞" if x[key] is None else f"{x[key]:.3g}"
        return f"{value} / {x['ns']:.3f}"

    for name, row in data.items():
        if "64" in row:
            cells = [reading(row[k], "kl") for k in LENGTHS]
            cells += [f"{max(row[k][x] for k in LENGTHS):.3g}" for x in ("mass", "attention")]
            cells.append(reading(row["gemv"]) if "gemv" in row else "—")
            lines.append("| " + " | ".join([name] + cells) + " |")
    lines.extend(["", "Extreme rows and paths give maximum log error in nats / ns per "
                  "element or transition. The first row probes show log probabilities. "
                  "−∞ marks a probability rounded to zero. W/O means WIN/OBSTRUCTION "
                  "at matched accuracy for 64, 512, 2048, GEMV, extreme rows, Viterbi "
                  "and forward, in that order. [Decision rules](lns.md).", "",
                  "| Method | −100 | −700 | Extreme rows | Viterbi | Forward | W/O |",
                  "|---|---|---|---|---|---|---|"])
    for name, row in data.items():
        cells = ["—", "—"]
        if "tail" in row:
            cells = ["−∞" if row["tail"][k] is None else f"{row['tail'][k]:.8g}"
                     for k in ("log100", "log700")]
        cells += [reading(row[k]) if k in row else "—" for k in ("tail", *PATHS)]
        verdict = "".join("W" if gate(data, name, k) else "O"
                          for k in (*LENGTHS, "gemv", "tail", *PATHS)) if name in LNS else "—"
        lines.append("| " + " | ".join([name, *cells, verdict]) + " |")
    return "\n".join(lines)


if __name__ == "__main__":
    print(report(measure()))

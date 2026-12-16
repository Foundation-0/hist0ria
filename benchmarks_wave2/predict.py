"""Cross-check packed C streams, measure the Python codec and report the +3 dB gate."""

from fractions import Fraction
from math import cos, erf, exp, floor, inf, isclose, isfinite, log10, pi, sin, sqrt
from pathlib import Path
from statistics import median
import sys
from time import process_time_ns

sys.path.insert(0, str(Path(__file__).resolve().parent))
from support import run_c

D = 32
METHODS = ("RTN", "Had", "AR1", "RoPE", "LPC2", "LPC4", "Delta", "Open")
PHASES = [[(cos(lag * 10000**(-2*i/D)), sin(lag * 10000**(-2*i/D)))
           for i in range(D//2)] for lag in range(1, 5)]


def floor_mse(rho, bits):
    """Gaussian lower bound with exact past revealed to both ends."""
    return (1 - rho**2) * Fraction(1, 4**bits)


def gaussian_error(bits, step):
    """Integrate E[(X-Q(X))²] over both half-lines, including saturation tails."""
    def density(x):
        return exp(-x*x/2) / sqrt(2*pi)

    error = 1.0
    levels = 1 << (bits-1)
    for i in range(levels):
        lo, hi = i*step, (i+1)*step if i+1 < levels else inf
        q = (i+0.5)*step
        error += q*q * (erf(hi/sqrt(2)) - erf(lo/sqrt(2)))
        error -= 4*q * (density(lo) - density(hi))
    return error


def modeled_crossover(c):
    gain = 10**0.3
    return sqrt((gain - 1) / (gain - c))


def hadamard(row):
    v = list(row)
    h = 1
    while h < D:
        for j in range(0, D, 2*h):
            for i in range(j, j+h):
                v[i], v[i+h] = v[i] + v[i+h], v[i] - v[i+h]
        h *= 2
    return [x / sqrt(D) for x in v]


def forecast(history, t, weights, rope):
    v = [0.0] * D
    if t < len(weights):
        return v
    for lag, w in enumerate(weights):
        past = history[t-lag-1]
        for j in range(0, D, 2):
            c, s = PHASES[lag][j//2] if rope else (1, 0)
            v[j] += w * (c * past[j] - s * past[j+1])
            v[j+1] += w * (s * past[j] + c * past[j+1])
    return v


def codec(source, method, bits, cold, step, weights, rotary=True):
    """Python reference for the RoPE fixture. Pack one whole row as an integer."""
    half = 1 << (bits-1)
    payload, decoded = bytearray(), []
    for t, row in enumerate(source):
        width = cold if t < len(weights) else step
        pred = forecast(decoded, t, weights, rotary and method != "AR1")
        enc = forecast(source, t, weights, rotary) if method == "Open" else pred
        residual = [x - y for x, y in zip(row, enc)]
        if method == "Had":
            residual = hadamard(residual)
        word = 0
        for x in reversed(residual):
            q = min(half-1, max(-half, floor(x/width))) + half
            word = (word << bits) | q
        block = word.to_bytes(bits*D//8, "little")
        payload.extend(block)
        word = int.from_bytes(block, "little")
        values = []
        for _ in row:
            word, q = divmod(word, 2*half)
            values.append((q - half + 0.5) * width)
        if method == "Had":
            values = hadamard(values)
        decoded.append([x + y for x, y in zip(pred, values)])
    return payload, decoded


def check_fixture(repeats=1):
    """Compare every symbol and component, including the cold start and long lags."""
    lines = iter(run_c("predict", "--fixture").splitlines())
    source = [list(map(float, next(lines).split())) for _ in range(32)]
    results = {}
    for bits in (2, 3, 4):
        for method in METHODS:
            name, b, c_ns, cold, step, *coeff = next(lines).split()
            if (name, int(b)) != (method, bits):
                raise ValueError("unexpected fixture order")
            args = (source, method, bits, float(cold), float(step), list(map(float, coeff)))
            timings = []
            for _ in range(repeats):
                start = process_time_ns()
                codes, values = codec(*args)
                timings.append((process_time_ns() - start) / (D * len(source)))
            if len(codes) * 8 != bits * D * len(source) or codes.hex() != next(lines):
                raise ArithmeticError(f"{name} {bits}b payload changed")
            for row in values:
                expected = map(float, next(lines).split())
                if any(not isclose(a, b, rel_tol=0, abs_tol=1e-12)
                       for a, b in zip(row, expected, strict=True)):
                    raise ArithmeticError(f"{name} {bits}b decoder mismatch")
            results[bits, name] = (float(c_ns), median(timings), args[3:])
    return results


def crossover(ratios):
    """Compare binary64 error sums exactly before converting gains to dB."""
    passed = [ratio**10 >= 1000 for ratio in ratios]
    for h, win in enumerate(passed):
        if win:
            return h, passed[h+1:].count(False)
    return None, 0


def measurements(*args):
    rows = {}
    for line in run_c("predict", *args).splitlines():
        h, rope, bits, name, *fields = line.split()
        signal, error, logit, ns = map(float, fields)
        if not all(map(isfinite, (signal, error, logit, ns))) or min(signal, error) <= 0:
            raise ArithmeticError("invalid stream metrics")
        key = int(h), int(rope), int(bits), name
        rows[key] = 10*log10(signal/error), sqrt(error/signal), logit, ns, Fraction(error)
    for b in (2, 3, 4):
        for name in ("AR1", "LPC2", "LPC4"):
            if rows[0, 0, b, name][:3] != rows[0, 0, b, "RTN"][:3]:
                raise ArithmeticError("a zero predictor must reproduce direct rounding")
    return rows


def report(rows, fixture):
    print("## Predictive coding\n")
    print("Each cell gives SNR in dB / relative L2 / logit RMSE / C ns per element.\n")
    print("| Stream | ρ | Bits | " + " | ".join(METHODS) + " |")
    print("|---" * (3 + len(METHODS)) + "|")
    for h in (0, 50, 85, 95, 99):
        for rope in range(1 + bool(h)):
            stream = "RoPE" if rope else "AR" if h else "White"
            for b in (2, 3, 4):
                cells = []
                for method in METHODS:
                    if method == "RoPE" and not rope:
                        cells.append("—")
                        continue
                    snr, rel, logit, ns, _ = rows[h, rope, b, method]
                    cells.append(f"{snr:.3f}/{rel:.5f}/{logit:.5f}/{ns:.2f}")
                print(f"| {stream} | {h/100:.2f} | {b} | " + " | ".join(cells) + " |")

    print("\nFirst sampled +3 dB gain over both baselines on the hundredth grid.\n")
    print("| Predictor | Bits | ρ* | Previous gain (dB) | Gain (dB) | Later misses | Verdict |")
    print("|---|---|---|---|---|---|---|")
    for rope, method in enumerate(("AR1", "RoPE")):
        for b in (2, 3, 4):
            ratios = []
            for h in range(100):
                key = h, rope if h else 0, b
                pred = rows[*key, method if h else "AR1"][-1]
                ratios.append(min(rows[*key, base][-1] for base in ("RTN", "Had")) / pred)
            h, misses = crossover(ratios)
            if h is None:
                print(f"| {method} | {b} | — | — | — | — | OBSTRUCTION |")
            else:
                verdict = "WIN" if misses == 0 else "OBSTRUCTION"
                print(f"| {method} | {b} | {h/100:.2f} | {10*log10(ratios[h-1]):.4f} | "
                      f"{10*log10(ratios[h]):.4f} | {misses} | {verdict} |")
    print("\nWhite control — OBSTRUCTION. AR1, LPC2 and LPC4 reproduce RTN exactly.\n")
    print("| Bits | White Gaussian MSE floor | Uniform Gaussian MSE c | Model ρ* |")
    print("|---|---|---|---|")
    for b in (2, 3, 4):
        c = gaussian_error(b, fixture[b, "RTN"][2][0])
        print(f"| {b} | {floor_mse(0, b)} | {c:.9f} | {modeled_crossover(c):.6f} |")
    print()
    print("C / Python ns per element on identical 32-token RoPE fixtures at ρ = 0.95.\n")
    print("| Bits | " + " | ".join(METHODS) + " |")
    print("|---" * (1 + len(METHODS)) + "|")
    for b in (2, 3, 4):
        cells = ["%.2f/%.1f" % fixture[b, name][:2] for name in METHODS]
        print(f"| {b} | " + " | ".join(cells) + " |")


if __name__ == "__main__":
    report(measurements(), check_fixture(repeats=3))

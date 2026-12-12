"""Exact signed GEMM. Compare binary and byte-residue arithmetic on one CPU."""

import ctypes as ct
import json
import math
import random
import statistics
import subprocess
import tempfile
from contextlib import contextmanager
from pathlib import Path
from time import process_time_ns

MODULI = {
    64: (254, 253, 251, 249, 247, 245, 241, 239),
    128: (251, 241, 239, 233, 229, 227, 223, 211, 199,
          197, 193, 191, 181, 179, 173, 167, 29),
}
DEPTHS = (6, 24, 96, 384)
MODES = ("binary", "encode", "multiply", "crt", "complete")


def dot_witness(value, k, limit):
    """Realize any |value| <= (k-1)*limit**2 as a length-k signed dot."""
    full, tail = divmod(abs(value), limit**2)
    if full == k-1 and tail == 0:
        full, tail = k-2, limit**2
    if full > k-2:
        raise ValueError("outside guaranteed interval")
    q, r = divmod(tail, limit)
    a = [limit] * (full + 1) + [1] + [0] * (k-full-2)
    b = [limit] * full + [q, r] + [0] * (k-full-2)
    return a, [-v for v in b] if value < 0 else b


def certificate(bits, k):
    """Prove native and CRT range, accumulator safety and minimum lane count."""
    mod = MODULI[bits]
    limit = (1 << (bits//2 - 2 - DEPTHS.index(k))) - 1
    bound = k * limit**2
    modulus = math.prod(mod)
    if any(not 2 <= m <= 255 or math.gcd(m, modulus // m) != 1 for m in mod):
        raise ValueError("need pairwise coprime byte moduli")
    if len(mod) != {64: 8, 128: 17}[bits]:
        raise ValueError("unsupported native width")
    if 2*bound >= modulus or modulus >= 2**bits:
        raise OverflowError("unsafe CRT or native width")
    if k * (max(mod) - 1)**2 >= 2**32:
        raise OverflowError("unsafe lane accumulator")
    # Distinct moduli with byte residues are at most 256, 255, ...
    capacity = math.perm(256, len(mod)-1)
    reachable = 2 * (k-1) * limit**2 + 1
    if capacity >= reachable:
        raise ArithmeticError("minimum lane count unproved")
    truncated = modulus // mod[-1]
    left = -(truncated // 2)
    return dict(bits=bits, k=k, limit=limit, lanes=len(mod), modulus=modulus,
                bound=bound, reachable=reachable, fewer_lane_ceiling=capacity,
                alias=[left, left + truncated])


class Word(ct.Structure):
    _fields_ = [("lo", ct.c_uint64), ("hi", ct.c_uint64)]

    def signed(self):
        value = (self.hi << 64) | self.lo
        return value - (1 << 128) if self.hi >> 63 else value


Bytes = ct.POINTER(ct.c_uint8)


class Job(ct.Structure):
    _fields_ = [
        ("n", ct.c_uint), ("k", ct.c_uint), ("lanes", ct.c_uint),
        ("inputs", ct.POINTER(ct.c_int64)), ("mod", Bytes), ("inverse", Bytes),
        ("plan", ct.POINTER(Word)), ("packed", Bytes), ("residue", Bytes),
        ("output", ct.POINTER(Word)),
    ]


def workload(bits, k, n=32):
    if not 4 <= n <= 128:
        raise ValueError("unsupported matrix size")
    proof = certificate(bits, k)
    limit, mod, m = proof["limit"], MODULI[bits], proof["modulus"]
    rng = random.Random(1000*bits + k)
    a, bt = [], []
    for rows in (a, bt):
        rows.extend([[limit]*k, [-limit]*k])
        rows.extend([rng.randint(-limit, limit) for _ in range(k)]
                    for _ in range(n-4))
    for value in proof["alias"]:
        x, y = dot_witness(value, k, limit)
        a.append(x)
        bt.append(y)
    oracle = [sum(x*y for x, y in zip(row, col)) for row in a for col in bt]
    divisors = [m // p for p in mod]
    inverses = [pow(d, -1, p) for d, p in zip(divisors, mod)]
    plan = [Word(x & (2**64-1), x >> 64) for x in (m, m//2, *divisors)]
    lanes = len(mod)
    lane = ct.c_uint8 * lanes
    job = Job(n, k, lanes,
              (ct.c_int64 * (2*n*k))(*(x for row in a + bt for x in row)),
              lane(*mod), lane(*inverses), (Word * len(plan))(*plan),
              (ct.c_uint8 * (lanes*2*n*k))(), (ct.c_uint8 * (lanes*n*n))(), (Word * (n*n))())
    return job, oracle


@contextmanager
def compiled(*flags):
    with tempfile.TemporaryDirectory() as folder:
        lib = Path(folder) / "rns.so"
        subprocess.run(["cc", "-std=c11", "-O3", "-Wall", "-Wextra", "-pedantic",
                        "-fPIC", "-shared", *flags, str(Path(__file__).with_suffix(".c")),
                        "-o", str(lib)], check=True)
        repeat = ct.CDLL(str(lib)).repeat
        repeat.argtypes = (ct.POINTER(Job), ct.c_uint, ct.c_uint)
        repeat.restype = None
        yield repeat


def verify(repeat, job, oracle):
    for mode in ("binary", "complete"):
        ct.memset(job.output, 0, len(oracle) * ct.sizeof(Word))
        repeat(job, MODES.index(mode), 1)
        for i, expected in enumerate(oracle):
            if job.output[i].signed() != expected:
                raise ArithmeticError(f"{mode} differs at output {i}")
    for q, value in enumerate(oracle):
        for l in range(job.lanes):
            if job.residue[q*job.lanes+l] != value % job.mod[l]:
                raise ArithmeticError(f"wrong residue at output {q}, lane {l}")


def measure(repeat, job):
    def elapsed(mode, count):
        start = process_time_ns()
        repeat(job, mode, count)
        return process_time_ns() - start

    samples = {name: [] for name in MODES}
    counts = [max(1, min(2000, 2_000_000 // max(1, elapsed(i, 2))))
              for i in range(len(MODES))]
    for trial in range(7):
        for step in range(len(MODES)):
            i = (trial + step) % len(MODES)
            samples[MODES[i]].append(elapsed(i, counts[i]) / counts[i])
    med = {name: round(statistics.median(times)) for name, times in samples.items()}
    ratios = [b/r for b, r in zip(samples["binary"], samples["complete"])]
    rates = {name: job.n**2 * job.k * 1e9 / med[name]
             for name in ("binary", "complete")}
    scratch = job.lanes * (2*job.n*job.k + job.n**2)
    return dict(median_ns=med, mac_per_s=rates, scratch_bytes=scratch,
                speedup=statistics.median(ratios),
                speedup_range=[min(ratios), max(ratios)],
                crt_over_multiply=med["crt"] / med["multiply"])


def run():
    cases = []
    with compiled() as repeat:
        for bits in MODULI:
            for k in DEPTHS:
                job, oracle = workload(bits, k)
                verify(repeat, job, oracle)
                result = measure(repeat, job)
                cases.append(dict(certificate(bits, k), n=job.n, **result))
    return dict(cases=cases, mismatches=0,
                verdict="WIN" if all(c["speedup"] >= 4 for c in cases) else "OBSTRUCTION")


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))

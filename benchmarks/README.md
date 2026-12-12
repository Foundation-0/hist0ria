# Dead-Branch-to-Silicon benchmarks

Can a technique from an older computational practice beat a current
baseline under the same constraint? These three experiments separate
historical evidence from the modern implementation and compare the
answers against integer or rational oracles.

| Experiment | Gate | Result on one CPU | Verdict |
|---|---|---|---|
| [1. D’Ocagne and Massau](nomography.md) | At least 5× lower maximum error at equal table bytes and a control that rules out global alignment | At least 2,181× against the best tested grid in all nine cases. A rank-four minor and a Pappus contradiction exclude a single chart for the control. | **WIN** against grids. Direct formulas are more accurate. |
| [2. Svoboda and Valach](rns.md) | Exact GEMM at 4× binary throughput including conversion and reconstruction | 8,192 exact outputs, 0.02237× to 0.25427× throughput. Complete signed coverage provably needs at least 8 or 17 byte lanes for the chosen bounds. | **OBSTRUCTION** to dropping a lane. The speed loss is empirical. |
| [3a. Kerala end correction](kerala.md) | Lower maximum atan error than matched Padé and Chebyshev kernels | At π/4 the corrected three terms give 161/205. Over [0,1] the modern extension misses by 0.00352095 at its peak. The two controls stay below 0.0011 and 0.0001. | **OBSTRUCTION** for the extension. The endpoint result survives. |
| [3b. Al-Fārisī and the secondary bow](optics.md) | Reduce mean, worst and independent-jitter MSE by at least 15% at 128 rays | At the fold the reductions are 61.15%, 72.72% and 46.99% across ±5% index and slope perturbations. Full-field mean error rises 78.92%. | **WIN** for the narrow detector only. |

The comparisons answer different questions. The first measures accuracy
per table byte, the second measures exact outputs per second, and the
third measures accuracy per operation or per ray. The two parts of
experiment 3 have separate verdicts. The historical sources support
the starting mechanisms. The projective control, byte lanes, extension
to the atan kernel and adaptive sampling rule are modern choices.

The [exact operators study](../excavations/exact-operators/REPORT.md)
adds three [C11 experiments](exact-operators/) with independent rational
checks. Its runner uses GMP and LAPACK. The commands below run the
original comparisons.

## Reproduce the comparisons

Run from the repository root on Linux with Python 3.14 and a C11 compiler
named `cc`. No packages or external datasets are needed.

```bash
export CUDA_VISIBLE_DEVICES="" WEIGHTS=0
for mode in "-I -B" "-I -O -B" "-I -B -W error"; do
  python3 $mode -m unittest discover -s benchmarks
  timeout 60s python3 $mode benchmarks/run.py
done
```

The runner pins itself to the first permitted logical CPU. It prints JSON
with individual errors and witnesses, per-phase timings, machine information
and verdicts. A failed oracle or an unresolved gate stops the run. The
compiler writes to a temporary directory. Run each study file separately
to inspect a single result.

The tables report the first mode on an Intel Core i9-11900H with 48 KiB
L1 data cache per core, CPython 3.14.8 and GCC 16.2.1 at `-O3`. All three
modes together took 17.23 seconds including tests and compilation under
a 1,400,000 KiB virtual memory ceiling per process. The largest runner
peak was 20,548 KiB and the largest child peak was 48,868 KiB. All
non-timing results and verdicts agreed. Expect timings to vary by CPU,
compiler and load. No result here measures GPU performance.

# Three historical methods in ML kernels

**Computed.** On one i9-11900H core, the most consistent speedup came
from collapsing Lambert's fraction for tanh into a quotient. Zolotarev
maps were more competitive for whitening than for the polar factor.
A log code preserved tiny weights, but the best use of its integer
arithmetic here was a maximum over paths, which needs no addition table.

| Experiment | WIN on this run | OBSTRUCTION |
|---|---|---|
| [Zolotarev, 1877](matrix.md) | At κ = 1,000 and tolerance 10⁻³, two degree-four polar steps took 1.683 ms at n = 128. Polar Express took 2.093, SVD 2.250 and Newton–Schulz 3.977 ms. Whitening at n = 128 and κ = 10,000 needed a single degree-ten step for 10⁻³. | Z beat all three controls by 5% in 5 of 72 polar cells and 32 of 72 whitening cells. It never won the polar comparison at 10⁻⁶ or 10⁻¹². |
| [Gauss, 1812](lns.md) | LNS32 Viterbi took 0.544 ns per edge against 0.697 for log FP32. It retained scores below 10⁻³⁰⁰ with peak log error 4.62 × 10⁻⁶ nats. | Every table lost on ordinary softmax, extreme log rows, forward sums and signed GEMV. At 16 KiB the forward sum beat log FP32 but rescaled FP32 was faster still. |
| [Lambert, Gauss and Thiele](activations.md) | Collapsed tanh took 0.595 ns per FP32 input and 1.762 ns per FP64 input. It also won on both tails. | Nested divisions lost throughout. Piecewise Estrin was fastest on full-range erf and GELU in both precisions. |

[Full measurements](RESULTS.md) list every sampled crossover, including
later reversals. [JSON](results.json) includes the operation counts,
errors, table bytes and timings. Each comparison first checks accuracy.
WIN then requires at least 5% less time than the competing methods
specified in each report. That margin is a guard against small timing
differences. It carries no statistical guarantee. Absolute errors and
ULP distances answer different questions. For example, the FP64
tanh quotient meets 10⁻¹² but reaches 700 ULP.

## Reproduce

Use Python 3.14, a C11 compiler, libm and a CPU with IEEE binary32
and binary64. Install the two CPU wheels in a virtual environment.
The OpenBLAS wheel supplies CBLAS and LAPACKE. A system installation
with those headers and libraries can also be used with NumPy alone.
All fixtures and coefficients are generated locally.

```bash
export CUDA_VISIBLE_DEVICES="" PYTHONDONTWRITEBYTECODE=1 WEIGHTS=0
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2
python3 -m pip install --only-binary=:all: -r benchmarks_wave3/requirements.txt
for mode in "-I -B" "-I -O -B" "-I -B -W error"; do
  python3 $mode -m unittest discover -s benchmarks_wave3
  python3 $mode benchmarks_wave3/run.py --check
done
python3 -I -B benchmarks_wave3/run.py
SANITIZE=1 python3 -I -B -W error benchmarks_wave3/run.py >/dev/null
```

The runner compiles in a temporary directory with
`-std=c11 -O3 -Wall -Wextra -Werror -pedantic`. It honors `CC`,
sets CPU affinity where available and keeps BLAS single-threaded.
The default uses long double libm for activation references.
The recorded build used the following command with MPFR development
headers and the native CPU target for hardware FMA and vectorization.

```bash
NATIVE=1 MPFR=1 python3 -I -B -W error benchmarks_wave3/run.py --save
```

Without `--save`, timing prints a fresh report to stdout.
`--check` rebuilds the Markdown from the committed measurements and
compares it byte for byte. CI checks the arithmetic separately using
small fixtures, exact witnesses and must-fail controls. Timing varies
with compiler, BLAS, frequency and concurrent load. The published
sample ran separately from the regression tests.

**Scope.** The reports identify the original pages consulted and the
modern changes to each algorithm. Connections to Muon, whitening and
attention describe individual operations on synthetic inputs. No
training run or model weights are involved. These benchmarks are
machine-authored and await human review. No priority claim is made.

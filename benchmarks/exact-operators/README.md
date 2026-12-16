# Replaying the exact operator comparisons

[Findings and source notes](../../excavations/exact-operators/REPORT.md)
cover the three experiments. The [certificate](../../excavations/exact-operators/exact_operators_certificate.json)
is independent of the native timings.

## Requirements

The exact checks need Python 3.11 or later with the standard library and
the checked-in sources. The runner targets x86-64 Linux, GCC with 128-bit
integer support, glibc with [two-lane vector sine](https://sources.debian.org/src/glibc/2.42-16/sysdeps/x86_64/fpu/svml_d_sin2_core.S),
GMP and LP64 LAPACK with BLAS. On Ubuntu the native development packages
are `build-essential libgmp-dev liblapack-dev libblas-dev`.

From the repository root, run

```bash
set -euo pipefail
export CUDA_VISIBLE_DEVICES="" WEIGHTS=0
src=excavations/exact-operators
runner=benchmarks/exact-operators/run.py
for mode in "-I -B" "-I -O -B" "-I -B -W error"; do
  read -ra flags <<< "$mode"
  python3 "${flags[@]}" "$src/verify_exact_operators.py" --check
  python3 "${flags[@]}" "$src/verify_exact_operators.py" --json | cmp - "$src/exact_operators_certificate.json"
  python3 "${flags[@]}" "$src/test_verify_exact_operators.py"
  python3 "${flags[@]}" "$runner"
done
python3 -I -B -W error "$runner" --sanitize
```

The verifier's `--write` regenerates the certificate after an intentional
change. The payload hash covers compact JSON with sorted keys, ASCII
escaping and a final LF. The tests include changed digits, a displaced
stationary point, altered correction and rotation data, and a false
payload with a freshly computed hash. A successful test file is silent.

## Measurement

The [runner](run.py) fixes CPU affinity to the first allowed logical CPU,
sets single-threaded BLAS and builds into a temporary directory. Select
a processor with `taskset -c 4` before the Python command if that CPU
is available. Each kernel warms up once, then reports the median of five
batches. The default clock is `CLOCK_MONOTONIC`. On a host that permits a
pinned hardware counter, also run

```bash
python3 -I -B benchmarks/exact-operators/run.py --cycles
```

This counts user-mode CPU cycles for the calling thread with
`perf_event_open`. Failure to obtain or read the counter stops the run.
The cycles and elapsed times come from separate executions. Scheduling,
frequency, cache state, library dispatch and competing workloads affect
them. The tables describe batch throughput. In the rotation test each
step depends on the preceding one.

Flags are `-std=c11 -O3 -Wall -Wextra -Werror -ffp-contract=off` with POSIX
clock support. The sanitised run also enables ASan and UBSan with recovery
disabled. It exercises both the timing and dump paths. Its timings have
no role in the comparison. The runner reports its own and its largest
child's peak resident set and checks their sum against 800 MiB. The C
programs run sequentially.

## What the checks cover

[The native audit](audit.py) processes integer records from a separate
untimed execution of each binary. Python never links the kernels. The audit
uses integers and fractions, including when it decodes a binary64 result.

* **Sine.** All 100,000 input pairs and a separate one-degree fixture.
  A 25-term Taylor sum for the signed angle uses a grid of $2^{-144}$.
  In the nested evaluation the first 23 error multipliers are below
  $1/2$ and the last below two. Each division discards less than one
  grid unit. After multiplication by the argument the rounding error is
  below 21 units. Add $(22/7)^{51}/51!$ outwards for the omitted tail.
  For the supplied sine an integer Newton step proposes an interval.
  Opposite exact cubic signs and monotonicity certify it independently
  of the seed. Both ends of every interval round to the same binary64
  value. The maximum error uses the farther endpoint and rounds upwards
  in units of $10^{-24}$. The C long-double diagnostics can differ in
  their final digits.
* **Mirror.** All 10,000 pairs of rational input points, local centre
  signs, independent 53-bit rounding replays, root counts and returned
  locations. Both integer-backed outputs must enclose each certified
  root within half a grid step. Floating controls can miss roots, which
  the runner counts. See the [record format](../../excavations/exact-operators/mirror.md).
* **Series and rotations.** Seventeen dyadic arguments per kernel check
  compiled values against the independent rational coefficients.
  The continuous approximation proofs use exact arithmetic. The C
  error scan uses 65,537 arguments and extended-precision `atanl`.
  Exact rotation numerators and denominators at steps 1, 2 and 10,000
  must agree with independent complex exponentiation. The norm identity
  applies to every step.

Neither elapsed time nor a specific floating-point failure count is
a CI threshold.

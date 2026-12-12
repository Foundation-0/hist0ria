# How many byte residues does an exact matrix product need?

Valach’s 1955 paper on residue codes and the joint Svoboda–Valach paper on
circuits are listed in [Garner’s 1959 references 6 and 7](https://ftpmirror.your.org/pub/misc/bitsavers/pdf/afips/1959-03_%2315.pdf#page=154).
[Czech Technical University’s account](https://intranet.fel.cvut.cz/cz/elektra/vzpominame/Svoboda_Antonin)
places residue arithmetic in EPOS. The earlier SAPO checked three arithmetic
units by majority vote. The byte moduli, matrix sizes and CPU implementation
here are modern choices.

Run `python3 -I -B benchmarks/rns.py` from the repository root on Linux
with a C11 compiler. The driver builds a temporary shared library with
`cc -std=c11 -O3`. Both contenders see the same row-major A and transposed B,
one CPU thread, preallocated buffers and a common output of two 64-bit limbs.
The binary baseline uses signed 64-bit or 128-bit accumulation as needed.
Where the compiler lacks 128-bit integers, the wide path uses four 32-bit
partial products. The tests exercise both paths.

## An exact obstruction to dropping a lane

Each of the 32 × 32 outputs sums K signed products. For K = 6, 24, 96, 384
the operand magnitude limit L starts at 2³⁰ − 1 or 2⁶² − 1 and loses one
bit per step. This keeps the worst-case result at 64 or 128 signed bits.
The bound B = K L² holds for every partial sum. Every workload includes
both ±B alongside deterministic random values and an alias pair.

The product M of the coprime moduli must exceed 2B to decode the entire
interval [−B,B]. The eight moduli used for 64 bits give
M = 13999266705215721930. The seventeen for 128 bits give
M = 323217897398331873296242753195734730507. Both products fit the
corresponding unsigned native width. A lane accumulates at most
K (max modulus − 1)² in a 32-bit unsigned word before reducing.

**Eight and seventeen lanes are minimal for lossless decoding of all dots
under these operand bounds using fixed byte-residue moduli.** Every integer
through (K−1)L² in magnitude is attainable. Fill at most K−2 products
with L², then express the remaining value as Lq + 1r with q,r ≤ L.
Flip one vector’s signs for negative results. Even allowing modulus 256,
any d distinct byte-residue moduli have product at most
256 × 255 × … × (257−d). For d = 7 and d = 16 respectively, this is
strictly smaller than 2(K−1)L² + 1 in every case. Two attainable results
must collide. The benchmark exhibits two diagonal entries differing by
exactly the product of all but the last modulus. Dropping that lane makes
their residues identical.

For residue r modulo p, put D = M/p. The CRT term
D · ((r · D⁻¹) mod p) has residue r there and zero in all other lanes.
To add a term t modulo M without overflowing, subtract M−t whenever the
running sum is at least M−t. Subtract M from the final result if it exceeds
⌊M/2⌋. Python integers check all 8,192 outputs of each implementation and
every residue before timing. A mismatch aborts the run even under `-O`.

## What the timing includes

The driver warms both kernels, then rotates measurement order over seven
rounds. Each sample uses process CPU time for a calibrated batch of calls.
The JSON reports median nanoseconds per matrix, logical multiply-adds per
second, the median paired speed ratio and its observed range. The gate
requires at least 4× binary throughput **including** conversion, multiplication
and CRT at both widths and every depth. Compilation, matrix generation,
allocation, fixed CRT constants and oracle checks are outside the timer.

The common memory budget includes 16 n K input bytes, 16 n² output bytes,
a small plan and (2 n K + n²) × lanes bytes of scratch, at most 435,200
scratch bytes here. Only the residue path needs the scratch. Its three
separately measured phases reuse those buffers. Their medians need not
sum to the independently measured full time. Compare `crt_over_multiply`
with one to locate a crossover in the sampled depths. CRT costs one pass
per output and lane regardless of depth. Conversion performs a signed
remainder per input and lane, so it can dominate even after CRT becomes
cheap relative to the dot products. The lane lower bound is exact. Timing
conclusions apply to these kernels and this machine.

## Measured crossover

The table gives median CPU nanoseconds per matrix from the first isolated
run on the machine described in the [comparison summary](README.md).
The speed column is the paired ratio of residue to binary throughput.

| Bits | K | Binary | Encode | Multiply | CRT | Complete | Speed | CRT / multiply |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 64 | 6 | 2,871 | 7,359 | 26,829 | 11,800 | 46,517 | 0.06171× | 0.440 |
| 64 | 24 | 9,115 | 28,739 | 49,468 | 11,517 | 89,745 | 0.10155× | 0.233 |
| 64 | 96 | 43,670 | 117,613 | 47,528 | 11,788 | 176,866 | 0.24733× | 0.248 |
| 64 | 384 | 154,771 | 448,876 | 146,910 | 11,342 | 607,200 | 0.25427× | 0.077 |
| 128 | 6 | 3,858 | 15,266 | 56,071 | 98,598 | 172,538 | 0.02237× | 1.758 |
| 128 | 24 | 13,746 | 60,954 | 105,964 | 96,370 | 263,444 | 0.05208× | 0.909 |
| 128 | 96 | 61,615 | 238,975 | 98,974 | 96,035 | 440,888 | 0.14134× | 0.970 |
| 128 | 384 | 227,630 | 953,766 | 315,742 | 101,558 | 1,366,806 | 0.16546× | 0.322 |

At 128 bits the first sampled change from CRT costing more than the
residue dot products to costing less is between K = 6 and K = 24.
There is no such crossing at 64 bits on this grid. Encoding is the
largest phase at K = 384 in both widths. The best complete 64-bit
case reaches 648 million logical multiply-adds per second versus
2.54 billion for binary. At 128 bits those rates are 288 million
versus 1.73 billion. The end-to-end speed gate fails at every depth.
The range proof does not preclude faster implementations.

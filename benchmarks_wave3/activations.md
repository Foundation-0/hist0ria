# What does the division chain cost?

**Computed.** In the [measurements](RESULTS.md), collapsing Lambert's
fraction into two polynomials and a division won for tanh in both
precisions. The absolute error gate hides a cost for GELU. Near the
negative end of the interval the function is tiny. A small absolute
error in its polynomial can span millions of binary64 numbers.

## From the sources to the kernels

**Source-checked.** These are the sections used. The changes of variable,
cutoffs, precision choices and application to activations are modern.

* J. H. Lambert's [Berlin memoir, p. 288, §35](https://www.kuttaka.org/~JHL/L1768b.pdf#page=24)
  (volume for 1761, printed 1768) treats the tangent of a ratio. Take
  the denominator of the ratio to be one, set its numerator to $ix$
  and use $\tan(ix)=i\tanh x$. The successive subtractions of the
  squared numerator become additions. For $z=x^2$ we get

  $$\tanh x=\frac{x}{1+\frac{z}{3+\frac{z}{5+\cdots}}}.$$

* C. F. Gauss's [1812 Disquisitiones, §§12–13, (25) and (30)](https://la.wikisource.org/wiki/Disquisitiones_generales_circa_seriem_infinitam_...)
  expand a quotient of hypergeometric series. In (30) take
  $\gamma=3/2$ and argument $z/\alpha$, then send $\alpha$ to
  infinity. Termwise the series becomes $M(1,3/2,z)$ because
  $(\alpha)_k/\alpha^k$ tends to one for each fixed $k$.
  Clearing the successive factors $3/2,5/2,7/2,\dots$ from the
  continued fraction and using [DLMF 7.11.4](https://dlmf.nist.gov/7.11.E4)
  gives the central kernel

  $$\operatorname{erf}(x)=\frac{2xe^{-z}}{\sqrt\pi}
    \left(1-\frac{z}{3/2+\frac{z}{5/2-\frac{3z/2}{7/2+\cdots}}}\right)^{-1}.$$

  The small outer denominator eventually amplifies rounding. For
  $a=|x|$ beyond the central interval use odd symmetry and the Laplace
  tail [DLMF 7.9.1](https://dlmf.nist.gov/7.9.E1),

  $$\operatorname{erfc}(a)=\frac{e^{-z}}{\sqrt\pi}
    \left(a+\frac{1/2}{a+\frac{1}{a+\frac{3/2}{a+\cdots}}}\right)^{-1}.$$

  Factoring out $a$ changes the successive partial denominators
  to $1,z,1,z,\dots$. The kernel returns signed $1-\operatorname{erfc}(a)$.
  Tail errors measure erf itself. Rounding it to one can mask errors
  in the complement. Successive positive-fraction truncations can
  alternate about the limit.

* T. N. Thiele's [Interpolationsrechnung, §§39–40, (170)–(171)](https://archive.org/details/interpolationsre00thieuoft/page/132/mode/2up)
  (Teubner, 1909, digitized text) eliminates successive reciprocal
  differences to interpolate through a table. For
  [GELU](https://arxiv.org/abs/1606.08415) write
  $Q(a)=\tfrac12\operatorname{erfc}(a/\sqrt2)$ and
  $x\Phi(x)=\max(0,x)-aQ(a)$. Interpolate the slowly varying
  $R(a)=e^{z/2}Q(a)$ at $u_j=8(j/h)^2$, $0\le j\le h$.
  Start with $R_0=R$ and take $b_i=R_i(u_i)$, then transform the
  remaining samples by $R_{i+1}(t)=(t-u_i)/(R_i(t)-b_i)$.
  Solving back gives $b_0+(a-u_0)/(b_1+(a-u_1)/(b_2+\cdots))$.
  The samples and differences use 70 decimal digits. Both rational
  forms pay for restoring $e^{-z/2}$.

## Matching the work

The two rational evaluators use the very same truncations.

| Precision | Lambert denominators | Gauss inner denominators | Laplace denominators below 3 / from 3 | Thiele order |
|---|---|---|---|---|
| FP32 | 12 | 12 for $a<1.5$ | 16 / 4 | 8 |
| FP64 | 17 | 22 for $a<2$ | 30 / 12 | 16 |

Nested evaluation starts at the bottom. For the column headed Padé,
[Python](activations.py) instead starts from $(P,Q)=(1,0)$ and replaces
it by $(bP+cQ,P)$ for each layer $b+c/(P/Q)$, including the terminal
denominator. Exact rational polynomial arithmetic precedes coefficient
rounding. For example three Lambert denominators give
$x(15+z)/(15+6z)$. C uses Horner on numerator and denominator and one
final division. The Thiele quotient is a multipoint interpolant.
Only the series-based convergents have the usual Padé interpretation.

Horner and Estrin share a division-free, piecewise polynomial baseline.
For each half-unit bin $k=0,\dots,15$ they use $t=4a-(2k+1)$.
They fit $\tanh(a)/a$, $\operatorname{erf}(a)/a$ (with their limits at
zero), or $Q(a)$, then restore the outer factors. Per function this
costs 512 bytes for degree 7 in FP32 or 1,536 bytes for degree 11
in FP64. A discrete Remez exchange uses 65 equally spaced points per
bin and 54 decimal digits. Interpolate both the target and alternating
signs at $d+2$ nodes. Subtracting the ratio of their leading
coefficients times the second interpolant cancels degree $d+1$,
leaving equal alternating errors. Replace the nodes with alternating
extrema until the peak error is within a factor $1+10^{-12}$ of that
ripple. This matches a sampled minimax problem before rounding.
The libm controls use tanh, erf and $x\operatorname{erfc}(-x/\sqrt2)/2$
in the target precision.

## Timing and decision

[C](activations.c) shuffles 8,193 shared binary32 inputs on $[-8,8]$
(seed 1909, quarter-step jitter except at half-unit boundaries).
The tail pass reuses precisely the subset $3\le |x|\le8$.
Each kernel writes a full output array. The median of five process
CPU times covers at least 131,072 elements per trial after an accuracy
pass. Input generation, fitting and reference scoring stay outside.
Batch loops permit vectorization. The result measures throughput,
including range selection, coefficient loads and any exponentials.
It cannot isolate instruction latency.

With `MPFR=1`, the reference uses 128-bit MPFR and rounds directly to
each format for the integer distance between ordered floating-point
encodings, identifying signed zeros. Absolute errors use the long
double projection. The default uses long double libm for portability.
All maxima are sample maxima. The 513-point tests make no speed claim.

WIN requires all five methods to meet maximum absolute error at most
$10^{-6}$ or $10^{-12}$ respectively, and a fraction evaluator to take
at least 5% less time than **each** of the other four methods.
OBSTRUCTION covers every other outcome, independently for the full
interval and the tails.

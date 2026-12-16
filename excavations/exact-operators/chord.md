# Trisecting a sine

**Reading.** The input to the historical calculation is a known sine of a
triple angle. The radian interface, binary products and reconstruction by
quintupling twice are modern choices. The [report](REPORT.md) discusses
the historical evidence and gives the measurements.

## Exact small root

**Computed.** Write $T(x)=3x-4x^3$ and $F_s(x)=(s+4x^3)/3$. Take
$0<m<1/2$ and $0\le s\le T(m)$. Then $F_s$ maps $[0,m]$ to itself and is
increasing, with derivative at most $q=4m^2<1$. From $x_0=s/3$ the iterates
increase weakly since $x_1-x_0=4x_0^3/3$. Successive increments satisfy
$0\le x_{j+1}-x_j\le q^j(x_1-x_0)$. Summing the remaining geometric
series gives the unique root in this interval and its enclosure

$$
0\le x^*-x_n\le \frac{q^n}{1-q}(x_1-x_0).
$$

[The verifier](chord.py) checks every increment and error for the known
roots $1/100,1/20,1/5,1/3$ with $s=T(x^*)$. At $m=1/2$ the derivative
reaches one. The geometric guarantee ends there.

**Computed.** For one degree the triple sine is irrational. Use
$16\sin(3^\circ)=(\sqrt5-1)(\sqrt6+\sqrt2)-\sqrt{10+2\sqrt5}(\sqrt6-\sqrt2)$
from the difference of 18° and 15°. Integer square roots bound each
radical, with the sign of each term deciding which endpoint to take.
The root lies below $\pi/180<1/50$. Six steps on both rational endpoints
with $q=1/625$ and the upper tail bound give

$$
0.01745240643728351281 \le \sin(1^\circ) < 0.01745240643728351282.
$$

Direct cubic signs check these endpoints. In a separate digit extraction
each candidate prefix $p$ becomes $60p+d$. The signs at successive
fractions with denominator $60^j$ certify the first ten fractional digits
on a unit radius, truncated to **1, 2, 49, 43, 11, 14, 44, 16, 26, 18**.

## Rounding in the C kernel

**Computed.** Let $U=2^{-62}$ and measure the following errors in units
of $U$. The [C implementation](../../benchmarks/exact-operators/chord.c)
uses unsigned 128-bit products. A rounded product costs at most half a
unit of error. The nearest third of an integer $a$ is
$\lfloor(a+1)/3\rfloor$. Multiplying by $(2^{65}+1)/3$ and shifting right
65 gives the same integer because the excess before flooring is below
$1/6$ and the next integer is at least $1/3$ away.

For a supplied Q2.62 value $0\le s\le1/5$, set $m=17/250$ and $q=4m^2$.
A rounded square inside $4x^3$ costs at most $2m$ after scaling, the next
product costs $1/2$, and the nearest third contributes at most $1/3$.
Thus one step costs $L=(2m+1/2+1)/3$. Even $F_{1/5}(m)+LU$ stays below
$m$. The total error after twelve steps is at most
$q^{12}m/U+L/(1-q)<0.557$ units. A repeated integer permits early exit
since all subsequent steps return it. The certificate also tries eight
steps and rejects that bound there.

**Computed.** For signed radians $|t|\le\pi$ in units of $2^{-50}$, fold
the magnitude to $a\in[0,\pi/2]$. The alternating sums for Machin’s identity
certify the nearest multiple of $U$ to $\pi$. The fold therefore costs
at most half a unit. Evaluate $\sin(3a/25)$ with the odd Taylor polynomial
through degree 13, trisect, apply $P(x)=5x-20x^3+16x^5$ twice and restore
the sign. A control uses the same polynomial at $a/25$ and skips trisection.

The following bounds in `fixed_bounds` include coefficient rounding.

* The argument costs at most $1/2+(3/25)/2+(11/7)/8$ units from final
  rounding, folding and the reciprocal with 64 fractional bits. Both
  arguments stay below $r=1/5$. The Taylor tail costs $r^{15}/(15!U)$.
* Put $z=r^2+U/2$. The inner Horner error starts at $H_{13}=1/2$ and
  satisfies $H_j\le 1+zH_{j+2}+1/(2(j+2)!)$. The last term bounds the
  squared argument error times the exact alternating polynomial.
  Forming the cube and applying the inner polynomial costs at most
  $(rz+U/2)H_3+(1+r)/12+1/2$. All inner polynomials remain positive
  and the returned sine stays between zero and its argument.
* The inverse cubic scales input error by at most $1/(3(1-q))$ on the
  chosen interval. Add the rounded iteration error for the cubic path.
  For each quintuple use $5x-4x(5z'-4(z')^2)$ with rounded $z'=x^2$.
  The derivative of the inner quadratic has magnitude at most five, so
  its rounding costs at most $5/2+4/2$. The final product brings the
  local bound to $18x+1/2$. The two inputs are bounded by $m$ and $5m$,
  where $|P'|\le5$. Here $5x\le1.7$ and the inner quadratic stays in
  $[0,1]$, keeping subtractions nonnegative and products in range.

The resulting full-angle bounds are **41 units** with trisection and
**50 units** without it. These are upper bounds, independent of sampling.

## Comparison

**Computed.** Both grids use 100,000 midpoints, permuted by multiplication
by 65,537 modulo 100,000. Angles use the interval with endpoints
$\pm3537118876014220/2^{50}$ and supplied sines use $[0,1/5]$. Truncation
towards zero on the $2^{-50}$ grid makes every input exact in binary64.
The separate one-degree check rounds the radian angle and triple sine
independently. It sits outside the timed grids.

The standalone C diagnostic uses long double and can lose accuracy in
the last reported bits. The report uses independent integer intervals
for the error bounds and binary64 rounding.

The shift-add CORDIC controls use 31 and 63 rotations, angles
$\arctan(2^{-i})$ and the reciprocal gain $\prod_i(1+4^{-i})^{-1/2}$,
rounded to 30 or 62 fractional bits. The indexed angle arrays occupy
124 and 504 bytes. The cubic kernel uses zero indexed bytes. This
accounting excludes code, scalar constants and the system math library.
The radian cubic uses six factorial coefficients, the fold and scaling
constants and the reciprocal of three. It requires wide multiplication.
The verifier reads the literal constants and tables from the C source,
checks inverse factorials and reciprocals, brackets each arctangent with
40 and 41 terms (Machin’s identity at unity), and checks each gain by
comparing its exact square to the rounding threshold.

**Reading.** A fixed absolute spacing is attractive at moderate magnitudes.
Near zero it spans many binary64 steps. Compare native absolute errors
as well as the distance in representable binary64 values after rounding.
The direct polynomial control shows the cost of manufacturing a triple
sine when the caller has already supplied an angle.

## Storage and replay

**Computed.** The following sizes in bytes come from
`nm --print-size --radix=d` on the unsanitised x86-64 executable built
with GCC 16.2.1 and the runner's default flags. Each text symbol includes
its batch loop and immediate operands. The data column counts indexed
read-only arrays. It excludes alignment padding and input and output
buffers. The sums describe this build only.

| Batch function | Text | Indexed data | Sum |
|---|---:|---:|---:|
| `from_sine` | 175 | 0 | 175 |
| `from_angle` | 673 | 0 | 673 |
| `polynomial` | 604 | 0 | 604 |
| `rotate32` | 239 | 124 | 363 |
| `rotate64` | 213 | 504 | 717 |

Disassembly with `objdump -d` showed no divide or helper calls in these
five functions. Keeping the cubic loop rolled limits code expansion.
For the external controls only the wrappers are in this executable.
They occupy 77 bytes for the supplied sine, 64 for scalar sine and 63
for two-lane SSE2 sine via glibc libmvec. Attributing shared library
code and tables to individual callers lies outside this comparison.

**Replay.** Each `--dump` line contains eleven decimal integers. They give
the index, radian input, cubic angle output, triple sine, trisected
output, direct polynomial output, two CORDIC outputs and three raw
binary64 bit patterns (scalar angle, inverse then sine, vector angle).
The radian denominator is $2^{50}$, the 32-bit CORDIC denominator is
$2^{30}$ and the other fixed denominators are $2^{62}$. Index 100,000
holds the one-degree check. The supplied sine in that row needs
rounding for the binary64 call.

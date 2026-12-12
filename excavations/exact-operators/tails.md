# A correction at one and a lattice of rotations

**Reading.** The historical inputs are the three circle corrections and
the use of regular reciprocals. The extension to other arguments, the
choice of denominator bound and the rotation experiment are modern.
See the [report](REPORT.md) for sources and measurements. The earlier
[Kerala benchmark](../../benchmarks/kerala.md) treats the third formula
and the same Padé and Chebyshev controls. Here we also check both
minimax comparisons and the order of all three remainders.

## How many powers of the term count survive?

**Computed.** Write $S_n(x)=\sum_{j=0}^{n-1}(-1)^j x^{2j+1}/(2j+1)$.
At $x=1$ add $(-1)^n R(n)$ to $S_n(1)$. Define the signed error
$E_n=(-1)^n(\pi/4-S_n(1))-R(n)$. Then
$E_n+E_{n+1}=D_n=1/(2n+1)-R(n)-R(n+1)$. Set $m=n+1$.

| $R(n)$ | $D_n$ | $p$ | Limit of $n^p E_n$ |
|---|---|---|---|
| $1/(4n)$ | $-1/[4nm(2n+1)]$ | 3 | $-1/16$ |
| $n/(4n^2+1)$ | $4/[(2n+1)(4n^2+1)(4m^2+1)]$ | 5 | $1/16$ |
| $(n^2+1)/(4n^3+5n)$ | $-9/[nm(2n+1)(4n^2+5)(4m^2+5)]$ | 7 | $-9/64$ |

[The verifier](tails.py) clears these identities by testing seven points
for polynomial differences of degree at most six. The leading coefficients
of $1/D_n$ follow from finite differences. To see why half the leading term
of $D_n$ suffices, put $a_n=|D_n|$. For $n\ge2$ each denominator factor
has concave logarithm, so $a_n$ is decreasing and convex. Unfolding the
recurrence uses $E_n\to0$. It gives an alternating series in $a_n$ after
removing the fixed sign of $D_n$. Subtracting $a_n/2$ leaves half the
alternating series of first differences $a_n-a_{n+1}$. Thus

$$
a_n/2 \le |E_n| \le a_n/2+(a_n-a_{n+1})/2.
$$

The difference is of order $n^{-p-1}$. Each nonzero limit therefore
certifies the exact order.

**Computed.** For general $x$, add $(-1)^n x^{2n+1}R(n)$. The geometric
series under the integral for $\arctan x$ gives the error divided by
$(-1)^n x^{2n+1}$ as $I_n-R(n)$, where
$I_n=\int_0^1 u^{2n}/(1+x^2u^2)\,du$. Set $t=x^2$. Subtracting
$1/(1+t)$ from the reciprocal in the integrand gives

$$
0\le I_n-\frac{1}{(2n+1)(1+t)}
\le\frac{2t}{(2n+1)(2n+3)(1+t)}.
$$

All three satisfy $nR(n)\to1/4$. At any **fixed** $0<x<1$ the limit
of $n(I_n-R(n))$ is $(1-t)/(4(1+t))$. The error still has order
$x^{2n+1}/n$ there. This statement excludes $x$ approaching one with $n$.
Zero is exact and odd symmetry handles negative arguments.

The certificate checks both enclosures against independent alternating
sums for $n=2,3,8,16,32,64$. It records lower bounds in billionths for
$n^p E_n$ and $n(I_n-R(n))$ at $x=1/2$ for the latter. Throughout,
$\arctan x=\arctan(1/2)+\arctan((2x-1)/(2+x))$ keeps both arguments
within $[-1/2,1/2]$. Adjacent 88- and 89-term sums bound the constant.
The reduced argument uses 40 and 41 terms.

## Equal cost and the missing endpoint advantage

**Computed.** At $n=3$, each corrected kernel is an odd polynomial
through degree seven, $x(1-t/3+t^2/5-t^3R(3))$. The third gives
$161/205$ at one. It beats the tested polynomial controls and Padé there.
The rational exchange approximation wins even at one. Storing the
constant directly would avoid evaluating any of these kernels.

All [eight kernels](../../benchmarks/exact-operators/tails.c) use
four coefficients. Evaluating $x(a+t(b+t(c+td)))$ costs five multiplies
and three additions. The rational $x(a+bt)/(d+t(c+t))$ trades one
multiply for a division. We count each once and measure throughput
separately. The C comparison uses binary64 on $x=j/65536$ for
$j=0,\ldots,65536$ against `atanl`. The following bounds hold on the
whole interval for exact evaluation of the tabulated rational coefficients.

* At $7/8$ the three extensions miss by more than 0.0027, 0.0036 and
  0.0035 respectively. The Padé error decreases to its minimum at one.
  Its derivative multiplied by $(1+t)(d+t(c+t))^2$ is $-64t^4/9$.
  Five checks prove the degree-four identity. Its maximum absolute
  error is below 0.001085.
* Chebyshev starts with $2(-1)^j(\sqrt2-1)^{2j+1}/(2j+1)$ on
  $T_{2j+1}$ through $T_7$ as derived in the earlier study. We round
  $\sqrt2-1$ down to a multiple of $2^{-64}$ and convert to the power
  basis. The maximum absolute error is below 0.000092.
* Four polynomial exchanges start at the Chebyshev extrema. Five
  rational exchanges start at the resulting extrema with the Padé
  denominator. Each solves five linear equations for four coefficients
  and a signed alternating error. The rational solve freezes the
  denominator only in the term multiplying that error. Targets use
  the lower bound rounded to a multiple of $2^{-72}$. Polynomial and
  rational coefficients use multiples of $2^{-52}$ and $2^{-48}$.
* For each of these last three controls the derivative of the error
  clears to degree at most four in $t$. The verifier isolates four
  sign changes on a grid of width $1/32$ in $x$ and bisects each 40
  times. The denominators are positive. Evaluating at the left bracket
  endpoints and at one suffices after adding $2^{-45}$ times an upper
  bound on the absolute derivative. At zero the error vanishes.
* The five evaluations alternate in sign for each exchange result.
  To beat their smallest absolute error a competitor would have to
  cross the candidate four times at positive arguments. After removing
  the common factor $x$ and clearing positive denominators, their
  difference has degree at most three in $t$. This brackets the best
  uniform error in these two classes by $[81370,81371]$ and
  $[4309,4310]$ billionths respectively. The rational class allows
  any numerator of degree at most one and any denominator of degree at
  most two that stays positive on the interval.

## What regular denominators buy

**Computed.** Require a reduced shared denominator $h=2^a3^b5^c\le5^7$
for the two coordinates of a unit vector. In a primitive triple the
hypotenuse is odd by squares modulo four, and divisibility by three
would force both legs divisible by three. Only $h=5^k$ remains.
Taking $m+in=(2+i)^k$ gives $(m^2-n^2,2mn)/(m^2+n^2)$. Include
conjugates and quarter turns for $0\le k\le7$. An independent integer
square-root search over all positive first coordinates at each allowed
denominator exhausts one half-open quadrant. Both constructions give
15 directions there and 60 in total.

Covering radius means the largest angular distance to the nearest
direction. It is half the largest gap. Sorting the quadrant by ordinate
and taking the smallest adjacent dot product gives gap cosine
$76443/78125$. This is below $1-(22/210)^2/2$, hence below
$\cos(2\pi/60)$. Even a uniform grid of the same size covers better.
The C comparison also includes 64 uniformly spaced directions for
six-bit angle indexing. The uniform radii describe ideal angle grids
before rounding their sine and cosine to binary64.

**Computed.** Start at $(1,0)$ and repeat the $k=7$ rotation
$(76443+16124i)/78125$ for 10,000 steps. Its squared norm is one,
so multiplication preserves norm at every step. The numerator is
$3+4i$ modulo five, an idempotent modulo five. Neither component
ever becomes divisible by five. The reduced denominator at step $s$
is therefore exactly $5^{7s}$, requiring 162,535 bits at the end.
This growth is specific to the chain. Inverse pairs could cancel.

The C implementation uses GMP for both numerators and the evolving
common denominator. It applies each rotation separately. The verifier
uses integer exponentiation by squaring and checks the final norm as
a fraction. The binary64 comparisons use the same rational direction
rounded once, the same pair with normalisation every 64 steps and
at the end, and the nearest directions on the two uniform grids.
Drift is the final norm measured by `hypotl` minus one. A small drift
says nothing about pointing error. The timings exclude grid preparation
and final norm checks. The exact average includes the growing cost
of the operands over the full chain.

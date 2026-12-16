# A spherical mirror at the boundary between two images and none

**Reading.** The historical starting points and sources are in the
[report](REPORT.md). The aperture, coordinate choices, perturbation and
algorithm combining the two ideas are modern. The [C experiment](../../benchmarks/exact-operators/mirror.c)
asks for every distinct specular point inside one prescribed aperture.

## Reflection and the extremum test

**Computed.** Scale the mirror radius to one. In the plane of the two
points and the centre, write

$$
P=(1-t^2,2t)/(1+t^2),\qquad T=(-P_y,P_x).
$$

For a point $A$, the normal and tangential components of $A-P$ are
$A\cdot P-1$ and $A\cdot T$. Equal angles on opposite sides of the
normal give the conic

$$
F=(A\cdot P-1)(B\cdot T)+(B\cdot P-1)(A\cdot T)=0.
$$

The normal components must have the same nonzero sign. This excludes
transmission through the mirror. Put $H=A_xB_y+A_yB_x$,
$D=A_xB_x-A_yB_y$ and $(X,Y)=A+B$. Multiplying $F$ by the positive
$(1+t^2)^2$ gives the quartic with ascending coefficients

$$
(H-Y,\,2X-4D,\,-6H,\,2X+4D,\,H+Y).
$$

For the cubic $b x-x^3=a$ with $a,b>0$, the maximum on the positive
axis occurs at $x=\sqrt{b/3}$. Its square is $4b^3/27$. Thus
$1+\operatorname{sgn}(4b^3-27a^2)$ counts distinct positive roots.
The [oracle](mirror.py) checks both sides of the boundary at $b=3$,
$a=2,2\pm2^{-80}$. For the mirror the analogous test uses the minimum
of a *local quartic*. The cubic discriminant has no direct role there.

## Four controlled families

**Computed.** In each group $j=0,\ldots,2499$, set
$h=(512+j)/8192$. All solvers receive the aperture
$[h-2^{-12},h+2^{-12}]$. Rotate the following points together through
the angle with cosine and sine $P(r)$. The independent verifier works
in the unrotated coordinate $u=(t-r)/(1+rt)$, where $|u|<1/1024$.

* **Grazing.** Set $r=h+1/10000$, $w=(10000+j)/10^{11}$,
  $A=(1+w,1)$ and $B=(1+2w,-2)$. At $u=0$ both points are outside
  the tangent plane. The incidence angle is $\pi/2-\arctan w$, within
  $1.25\times10^{-7}$ rad of grazing. The local polynomial vanishes
  there and decreases strictly throughout the aperture.
* **Pair, contact, empty.** Take $r=h$, $A=(3/5,2/5)$ and
  $B=(1/3-d,-2/3-d/4)$, both inside the sphere. Use
  $d=s(1+(j\bmod 25))2^{-44-\lfloor j/250\rfloor}$, with $s$ equal to
  $+1,0,-1$ respectively. The local polynomial has constant term
  $-3d/10$, zero linear term and strictly positive second derivative
  throughout the aperture. Both endpoints have positive values.
  The sign at the centre therefore distinguishes two crossings,
  a double root and no crossing. The aperture supplies the stationary
  split to every solver. Finding the split for an arbitrary mirror is
  outside this test.

The verifier bounds the nonconstant terms of the relevant derivative
by their absolute sum on $|u|\leq1/1024$. It encloses each root to
$2^{-60}$ in $t$. Contact cases rotate one geometry through 2,500
coordinate frames. The table describes sensitivity to those frames
and perturbations. It cannot predict how often a renderer meets a fold.

## Arithmetic and controls

**Computed.** Setup supplies global rational points and their
round-to-nearest, ties-to-even binary64 coordinates. Timing includes
quartic formation, root extraction, aperture and reflecting-face tests.
The integer solver clears denominators with GMP, tests both ends and
the centre and bisects sign changes on a $2^{-56}$ grid. Each method
returns sorted points on a common $2^{-55}$ grid, merging equal grid
values. The integer solver's angular location error is at most
$2^{-55}$ rad since the derivative of $2\arctan t$ is at most two.

The filtered solver tries binary64 first and repeats an uncertain
sign with the **original rational data**. Here is a conservative
absolute bound for this filter. Rotation preserves the input norms,
so $|A_i|<1.5$, $|B_i|<2.25$, and $|t|<1/2$. With every product and
sum in the quartic expanded and taken in absolute value the total is
bounded by

$$
10.5+34.5/2+40.5/4+34.5/8+10.5/16 < 43.
$$

Each term accumulates at most 24 rounding factors. This allows two
coordinates, four coefficient operations, eight Horner operations and
four uses of the rounded argument, counting the integer-to-double
conversion twice per use. Scaling by powers of two is exact. Source
denominators are below $2^{90}$, so a rounded coordinate is a multiple
of $2^{-142}$. Products and four multiplications by dyadics of denominator
at most $2^{56}$ stay on a grid of spacing at least $2^{-508}$. There
is no underflow. For $e=2^{-53}$ the absolute error is bounded by
$43\cdot24e/(1-24e)<1024\,\mathrm{DBL\_EPSILON}$. Only results
exceeding that threshold in magnitude decide a sign in binary64.

The three binary64 controls share the same expanded global polynomial.
Ferrari depresses the quartic, takes the largest real root of the
resolvent and factors into quadratics. Newton starts at the outer end
of each sign-changing half, halves a failed step up to four times and
falls back to bisection. QR accepts real eigenvalues of the monic
companion matrix. No tolerance turns a complex pair into a double root.

**Source-checked.** [LAPACK DGEEV](https://github.com/Reference-LAPACK/lapack/blob/v3.12.0/SRC/dgeev.f#L354-L426)
balances the matrix and calls DHSEQR for eigenvalues. The C call uses
the LP64 interface with [GNU Fortran character lengths](https://gcc.gnu.org/onlinedocs/gfortran/Argument-passing-conventions.html).

## What failed

**Computed on the reference CPU.** Each entry counts configurations with
the wrong number of distinct roots out of 2,500. Angular maxima compare
sorted **mirror point locations** with the GMP grid output only when the
counts agree and are nonzero. The angle difference is
$2\operatorname{atan2}(|t_1-t_2|,1+t_1t_2)$. Empty cases have no angle.
The equality of the two integer-backed outputs was checked point by point.

| Family | GMP / filtered wrong | Ferrari wrong | Newton wrong | QR wrong | Ferrari max rad | Newton max rad | QR max rad |
|---|---:|---:|---:|---:|---:|---:|---:|
| Grazing | 0 / 0 | 10 | 0 | 0 | 7.214e−8 | 2.088e−16 | 6.457e−15 |
| Pair | 0 / 0 | 1,035 | 4 | 13 | 3.710e−4 | 1.076e−8 | 2.215e−8 |
| Contact | 0 / 0 | 2,356 | 2,429 | 2,492 | 5.889e−14 | 0 | 2.763e−16 |
| Empty | 0 / 0 | 1,008 | 5 | 17 | — | — | — |

**Computed.** For the pair at $j=600$, the ratio of cubic to leading
coefficient is about 1,454. Ferrari subtracts large terms to recover
two small, nearby locations. It returns two points but misses one by
$3.71\times10^{-4}$ rad. Counting alone hides that error. Across all
four groups Ferrari misses 3,112 roots and adds 3,106 by count.

| Centre sign disagreements with the rational scene | Grazing | Pair | Contact | Empty |
|---|---:|---:|---:|---:|
| Exact evaluation after rounding only the two points | 0 | 3 | 2,500 | 2 |
| Round exact coefficients once, then binary64 Horner | 0 | 0 | 1,588 | 0 |
| Binary64 points, formation and Horner | 0 | 4 | 2,429 | 5 |

**Computed.** The first diagnostic lifts each binary64 input back to a
rational before forming the conic. For the other two rows Python
independently reproduces the sign of every C evaluation. It scales each
rational to a 53-bit significand, uses the integer quotient and remainder
to resolve ties to even and stores the result as a dyadic fraction. The
second row rounds once per exact coefficient. The third also rounds
each coordinate and each arithmetic operation in coefficient formation.
Both rows round every product and sum in Horner evaluation separately.

**Reading.** Newton solves every grazing case quickly. The dominant
obstruction is exact contact. Rounding just the input destroys the
centre zero in every contact case. Further rounding can accidentally
restore a zero. An exact predicate on already rounded coordinates cannot
recover the original scene. The filtered result shows how to retain
the exact guarantee while avoiding many large integer operations.
Counts for the floating controls depend on the arithmetic and library.

**Replay.** The 23 fields of each `--dump` row are the scene index and
exact centre sign, four counts (GMP, Ferrari, Newton and QR), two
numerators per method (denominator $2^{55}$, with −1 for a missing
point), binary64 and once-rounded-coefficient centre signs, four
global coordinates as fractions, then the filtered count and two
numerators.

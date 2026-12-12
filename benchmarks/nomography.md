# Alignment charts under a fixed table budget

Maurice d’Ocagne’s *Traité de nomographie* (1899) describes alignment
charts. [L. I. Hewes, “Nomograms of Adjustment,” p. 194, eq. 1](https://upload.wikimedia.org/wikipedia/commons/0/06/Annals_of_Mathematics_1916_-_1917-_Vol_18_%28IA_sim_annals-of-mathematics_1916-1917_18%29.pdf#page=196)
gives the three-row determinant and cites d’Ocagne and Soreau.
[The MAA review of Evesham’s history](https://old.maa.org/press/maa-reviews/the-history-and-development-of-nomography)
discusses the representability question studied by Massau and Grönwall.
The choice of laws, floating-point tables and finite obstruction below is modern.

## Three exact charts

Use homogeneous row vectors with one input per row. For all three laws
the output scale is C(w) = (1,w,0). On x,y in [0,1], the single equation
det[A(x), B(y), C(w)] = 0 determines w uniquely. The matrix has rank
three away from the graph and rank two on it.

| Law | A(x) | B(y) | w |
|---|---|---|---|
| Net blackbody flux in normalized units | (1,x⁴,1) | (0,y⁴,1) | x⁴ − y⁴ |
| Collinear relativistic velocity in units of c | (u,1,1+u) | (1,1,1−v) | (u+v)/(1+uv) |
| van der Waals pressure with unit constants | (g,−g/(1+g)²,1) | (0,−T,1) | T/g − 1/(1+g)² |

For velocity use Doppler factors D = 1+x and E = 1+y, so
u = (D²−1)/(D²+1) and likewise v from E. The independent oracle uses
the product DE. For pressure the volume is 1+g with g = x+1/4 and
T = y+1/2. The code checks the laws with rational arithmetic.

Pressure requires more than an additive change of scale. If a smooth
regular regraduation satisfied h(w) = a(x)+b(y), the mixed derivative
of log|wₓ/wᵧ| would vanish. Here wₓ/wᵧ = (A−T)/g for A = 2g²/(1+g)³.
Since A ≤ 8/27 < T, the mixed derivative exists throughout the square
and equals 2g(2−g)/[(1+g)⁴(A−T)²] > 0.

The projective map H sends (a,b,c) to (a,b,a+b+c) and has determinant
one. The evaluator crosses AH with BH, then solves the resulting linear
equation on C(w)H, including points at infinity. An identity-map run
isolates the effect of H. The accuracy gain comes from storing the
one-dimensional scales. Changing projective coordinates alone gives
no consistent gain.

## Comparing the numerical readouts

Each method keeps exactly B/8 binary64 entries for B = 4096, 16384 or
32768 bytes. The budget covers persistent table payload. Code, scalar
constants, temporary arithmetic, offline fitting and reference queries
are excluded for both sides. No claim depends on actual L1 residency.

* The chart tabulates one nonlinear profile. The first two laws reuse
  it on both axes. Pressure uses the temperature directly.
* The uniform grids store either raw values for bilinear interpolation
  or tensor cubic B-spline coefficients with not-a-knot end conditions.
  The same cubic interpolation constructs the chart scales. Each grid
  gets both orientations of the nearest power-of-two rectangle. Pressure
  also gets an elongated grid with two temperature nodes, exact for its
  affine temperature dependence, and linear or cubic volume interpolation.
* The oracle evaluates the formulas on 4096 offset Hammersley pairs and
  512 boundary points, including the corners. All coordinates are dyadic.
  The score converts every binary64 answer back to its exact fraction
  before comparison. These are **sample maxima**. The gate requires a
  fivefold gain over the best tested grid on every law and budget.

| Law | KiB | Best grid | Grid max error | Chart max error | Grid / chart |
|---|---:|---|---:|---:|---:|
| Radiation | 4 | 16 × 32 | 1.34687e−5 | 1.03667e−11 | 1,299,233 |
| Radiation | 16 | 64 × 32 | 7.37895e−7 | 2.08722e−14 | 35,353,033 |
| Radiation | 32 | 64 × 64 | 4.66210e−8 | 1.22125e−15 | 38,175,001 |
| Velocity | 4 | 16 × 32 | 4.77596e−6 | 2.29110e−12 | 2,084,575 |
| Velocity | 16 | 32 × 64 | 2.74963e−7 | 1.76526e−14 | 15,576,355 |
| Velocity | 32 | 64 × 64 | 1.60946e−8 | 1.11025e−15 | 14,496,382 |
| Pressure | 4 | 256 × 2 | 1.97557e−7 | 3.80228e−11 | 5,196 |
| Pressure | 16 | 1024 × 2 | 6.20415e−10 | 1.39495e−13 | 4,448 |
| Pressure | 32 | 2048 × 2 | 1.90046e−11 | 8.71047e−15 | 2,182 |

The winning grids use cubic interpolation. Ratios near the binary64
rounding limit can vary across platforms. Evaluating the formulas
directly without any table gives maximum errors of 0, 8.05e−17 and
8.08e−16 respectively here. **Use the direct formulas when available.**
The chart wins the specified comparison against dense lookup tables.
There is no throughput claim.

## A global obstruction independent of the equation’s spelling

Put u = 2x, v = 2y and s = u+v. Consider the polynomial

    w = s − s(s−1)(s−2)/2 + 11u(u−1)v(v−1)/4.

At u,v in {0, 1/2, 1, 2} the 4 × 4 matrix of outputs has determinant
81/256. Its ordinary separation rank is exactly four since the polynomial
is cubic in each input. This also explains why bicubic interpolation
reproduces the control to within 5e−15 on the sample. A nonzero minor
alone cannot exclude another equation with the same zero set.

For that stronger conclusion suppose one global real projective
alignment chart gave precisely the graph. Write Aᵢ, Bⱼ, Cₖ for the
points at integer u,v,w. The three rows at u,v in {0,1,2} are

    0 1 2
    1 2 0
    2 0 3

All nine points with indices 0,1,2 must be distinct. Coincident input
marks would duplicate rows or columns, or allow every answer at one
cell. Coincident output marks would make the answer ambiguous. A shared
input and output point would force a constant row or column.

The base lines A₀ B₀ C₀ and A₁ B₁ C₂ are distinct. A mark on both
would add a false answer, as would coincident cross joins. The six
off-diagonal entries locate the following intersections.

    C₁ = A₀B₁ ∩ A₁B₀
    B₂ = A₀C₂ ∩ A₁C₀
    A₂ = B₀C₂ ∩ B₁C₀

[Pappus’s theorem](https://mathworld.wolfram.com/PappussHexagonTheorem.html)
forces these intersections to be collinear. That gives answer 1 at
(2,2), where the polynomial gives 3. The executable witness checks
the minor, incidences and false answer. This excludes every single
global three-row determinant chart, including rescaled equations.
It leaves local charts and piecewise representations open.

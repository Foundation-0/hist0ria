# One-dimensional charts for implicit roots

## Exact incidence

Take row points A = (1,a,0), B = (0,b,1), C = (p,q,1). Their determinant
is ap + b − q. The projective map H(r,s,w) = (r,s,w+r+s) has determinant
one. The line through AH and BH is (a−b, −1−b, b). Its incidence with CH
is again ap + b − q. [The exact checks](oracles.py) evaluate both
multiaffine polynomials on the 16 vertices of the unit hypercube. Equality
there proves the identity everywhere.

| Law and queried output | a | b | p(t) | q(t) | Domain |
|---|---|---|---|---|---|
| Colebrook–White f = 1/t² | 2.51/Re | (ε/D)/3.7 | t | 10^(−t/2) | Re from 4,000 to 10⁸, ε/D from 0 to 0.05 |
| Kepler E = t | e | M | sin t | t | 0 ≤ e ≤ 0.9, 0 ≤ M ≤ π |
| Shockley with series resistance I = exp(t) − 1 | −R | V | exp(t) − 1 | t | 0.1 ≤ R ≤ 1, 0 ≤ V ≤ 5 |

For Colebrook, exponentiating the logarithmic equation gives the
incidence above with 3 ≤ t ≤ 14. The model for the diode uses unit
saturation current and thermal voltage, so V = log(1+I) + RI and
0 ≤ t ≤ 3.2. Both equations also admit special-function inversions
using [Lambert W](https://www.sciencedirect.com/science/article/pii/S0009250906002508).
For example, I = W(R exp(V+R))/R − 1. The comparison concerns implicit
numerical evaluation without that special function. Each root is unique
by monotonicity, with Kepler derivative 1 − e cos E ≥ 0.1.

The three-term separation rank of each displayed residual is exact.
The input functions a, b and 1 are independent. For the output factor,
sample (p,1,−q) at t = (4,6,8), (0,π/2,π) and (1,2,3) log 2
respectively. The three rational determinants after column rescaling
are nonzero. This rank concerns the chosen residual. The three point
rows have matrix rank **two** on the solution itself.

## A coupled control with no global alignment chart

Let x,y ∈ [0,1], u = 2x, v = 2y, s = u+v. Solve

    t + a sin(πt) = b
    a = (1 + (xy)³)/8
    b = s + (3/2)uv(2uv − 3s + 4).

The left side has derivative at least 1−π/4 > 0. At fixed t = 1/2 the
matrix of residuals on x,y ∈ {0,1/3,2/3,1} has determinant 68/19683.
This proves a lower bound of four on separation rank. In particular a
three-row determinant at fixed output has rank at most two in the two
inputs, since the cross product with a fixed nonzero vector has rank two.

To exclude *every* re-expression with the same graph, evaluate at
u,v ∈ {0,1,2}. The integer b is the unique root in each cell.

| u ∖ v | 0 | 1 | 2 |
|---|---|---|---|
| 0 | 0 | 1 | 2 |
| 1 | 1 | 2 | 0 |
| 2 | 2 | 0 | 4 |

Suppose the marks Aᵢ, Bⱼ, Cₖ represented precisely these answers by
collinearity. Duplicate input marks would repeat a row or column.
Coincident A and B marks allow every answer. Coincident output marks
give ambiguous answers, and a shared input and output forces a constant
row or column. Hence the marks are distinct. The lines A₀B₀C₀ and
A₁B₁C₂ are distinct too, since otherwise cell (0,0) would also give 2.
The other six incidences give

    C₁ = A₀B₁ ∩ A₁B₀
    B₂ = A₀C₂ ∩ A₁C₀
    A₂ = B₀C₂ ∩ B₁C₀.

Coincident cross joins would collapse the two base lines.
[Pappus's theorem](https://mathworld.wolfram.com/PappussHexagonTheorem.html)
puts those three intersections on a line. That forces answer 1 at (2,2),
contradicting 4. Thus a single global projective chart is obstructed,
even under rescaling. The control still runs both grids and Newton.
This argument leaves local and piecewise schemes open.
The root table is machine-checked (`verify_structure` in `oracles.py`).
The Pappus step is a written proof.

## What the clocks measure

* Each nonzero table payload is exactly 4, 16 or 32 KiB of binary64
  values. Each method uses only its own entries. Scalar parameters, code,
  common queries and offline construction are excluded. These are
  L1-sized budgets. No hardware counter establishes cache residency.
* The chart stores one nonlinear ordinate, plus cosine for Kepler.
  Binary lifting finds adjacent knots from the signed incidence. The
  chord intersection gives the secant fraction L₀/(L₀−L₁). Up to two
  Newton corrections use local Taylor expansions at the left knot
  (orders 3, 5 or 7). The 32 KiB six-digit readout uses the chord alone.
  The speed comparison includes the search and all refinements. The
  advantage in resolution comes from the one-dimensional factorization.
* Bilinear and tensor four-point Lagrange interpolation share the same
  16×32, 32×64 or 64×64 samples. Each query pays for its coordinate
  conversion. The sampling coordinates are logarithmic in Re, 1+10⁶ε/D
  and R. For Kepler they are 1−√(1−e/0.9) and √(M/π). Other axes are
  linear. Performance applies to these particular grids.
* Newton evaluates the elementary functions directly. The stopping rule
  bounds the next root error by sup|F″| times the squared step divided
  by 2 inf|F′|, including the change of output variable for f. Iteration
  exhaustion fails the run. Its table cost is zero at each budget.
* Each law gets 4,096 offset Hammersley pairs in the grid coordinates
  and 512 boundary points including corners. The C reference bisects
  the original equations in long double. For eight probes per law,
  independent rational arithmetic checks the residual signs within
  ±10⁻¹⁶ of the printed answer. Log uses the atanh series on [1,2],
  π uses Machin's formula, and sine uses 42 terms. The sign guard
  of 10⁻²² covers the series tails, square-root rounding and argument
  rounding on these probes. The full sweep reports sampled maxima.
* Timings are median process CPU time over five trials of four sweeps
  each, after an untimed accuracy pass. The short test uses 128 interior
  and 16 boundary points and makes no timing assertions.

## Decision rule

For each target (10⁻⁶, 10⁻⁹, 10⁻¹²), take the fastest chart variant
whose measured error clears it. Require smaller error than both grids
and at least 5% less time than the fastest alternative that clears the
target. All solver variants can compete, even if a lower nominal
precision suffices. The 5% margin is a guard against small timing
differences, with no claim of statistical significance. The separate
raw comparison keeps both grids in the speed test even when they miss
the target. A budget wins overall only if it wins all three matched
comparisons. No exact chart exists for the control, so it receives
OBSTRUCTION throughout.

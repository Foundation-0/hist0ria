/-
  DeadBranchCerts/HaythamMirror.lean

  Ibn al-Haytham (Kitab al-Manazir, c. 1021, Book V):
  Exact spherical-mirror reflection hyperbola, Weierstrass quartic pullback,
  source-eye reciprocity, double-root caustic factorization, and exact caustic witness.

  Pure-Init Lean 4.36.0 (zero Mathlib, zero external dependencies).
-/

import DeadBranchCerts.IntPolyNorm

namespace DeadBranchCerts.HaythamMirror

open DeadBranchCerts.IntPolyNorm

def haythamS (ax ay bx by_ : Int) : Int := ax * by_ + ay * bx
def haythamC (ax ay bx by_ : Int) : Int := ax * bx - ay * by_
def haythamU (ax bx : Int) : Int := ax + bx
def haythamV (ay by_ : Int) : Int := ay + by_

/-- Rectangular hyperbola of Alhazen on the unit circle mirror u^2 + v^2 = 1. -/
def haythamHyperbola (ax ay bx by_ u v : Int) : Int :=
  haythamS ax ay bx by_ * (u * u - v * v)
    - 2 * haythamC ax ay bx by_ * u * v
    - haythamV ay by_ * u
    + haythamU ax bx * v

/-- Homogeneous Weierstrass pullback of the reflection hyperbola with
    u = 1 - t^2, v = 2*t, w = 1 + t^2. -/
def haythamQuartic (ax ay bx by_ t : Int) : Int :=
  let s := haythamS ax ay bx by_
  let c := haythamC ax ay bx by_
  let u := haythamU ax bx
  let v := haythamV ay by_
  (s + v) * t * t * t * t
    + (4 * c + 2 * u) * t * t * t
    - 6 * s * t * t
    + (2 * u - 4 * c) * t
    + (s - v)

/-- 16-term quartic discriminant of a*t^4 + b*t^3 + c*t^2 + d*t + e. -/
def quarticDisc (a b c d e : Int) : Int :=
  256 * a * a * a * e * e * e
    - 192 * a * a * b * d * e * e
    - 128 * a * a * c * c * e * e
    + 144 * a * a * c * d * d * e
    - 27 * a * a * d * d * d * d
    + 144 * a * b * b * c * e * e
    - 6 * a * b * b * d * d * e
    - 80 * a * b * c * c * d * e
    + 18 * a * b * c * d * d * d
    + 16 * a * c * c * c * c * e
    - 4 * a * c * c * c * d * d
    - 27 * b * b * b * b * e * e
    + 18 * b * b * b * c * d * e
    - 4 * b * b * b * d * d * d
    - 4 * b * b * c * c * c * e
    + b * b * c * c * d * d

/-- Equal-angle reflection law at unit-circle mirror point (u, v) with tangent
    T = (-v, u) and normal N = (u, v) reduces identically to the rectangular
    hyperbola H(u, v) = 0. -/
theorem haytham_hyperbola_from_reflection_law (ax ay bx by_ u v : Int) :
    (-ax * v + ay * u) * (bx * u + by_ * v - 1) +
        (-bx * v + by_ * u) * (ax * u + ay * v - 1) =
      haythamHyperbola ax ay bx by_ u v := by
  unfold haythamHyperbola haythamS haythamC haythamU haythamV
  let AX : PolyExpr := .var 0
  let AY : PolyExpr := .var 1
  let BX : PolyExpr := .var 2
  let BY : PolyExpr := .var 3
  let U : PolyExpr := .var 4
  let V : PolyExpr := .var 5
  exact poly_eq_of_norm_eq [ax, ay, bx, by_, u, v]
    ((-AX * V + AY * U) * (BX * U + BY * V - 1) + (-BX * V + BY * U) * (AX * U + AY * V - 1))
    ((AX * BY + AY * BX) * (U * U - V * V) - 2 * (AX * BX - AY * BY) * U * V
      - (AY + BY) * U + (AX + BX) * V)
    (by decide)

/-- Source-eye reciprocity: swapping A and B leaves the reflection hyperbola invariant. -/
theorem haytham_reciprocity_hyperbola (ax ay bx by_ u v : Int) :
    haythamHyperbola ax ay bx by_ u v = haythamHyperbola bx by_ ax ay u v := by
  unfold haythamHyperbola haythamS haythamC haythamU haythamV
  let AX : PolyExpr := .var 0
  let AY : PolyExpr := .var 1
  let BX : PolyExpr := .var 2
  let BY : PolyExpr := .var 3
  let U : PolyExpr := .var 4
  let V : PolyExpr := .var 5
  exact poly_eq_of_norm_eq [ax, ay, bx, by_, u, v]
    ((AX * BY + AY * BX) * (U * U - V * V) - 2 * (AX * BX - AY * BY) * U * V
      - (AY + BY) * U + (AX + BX) * V)
    ((BX * AY + BY * AX) * (U * U - V * V) - 2 * (BX * AX - BY * AY) * U * V
      - (BY + AY) * U + (BX + AX) * V)
    (by decide)

/-- Exact Weierstrass parameterization of the unit circle: (1 - t^2)^2 + (2*t)^2 = (1 + t^2)^2. -/
theorem haytham_weierstrass_circle_identity (t : Int) :
    (1 - t * t) * (1 - t * t) + (2 * t) * (2 * t) = (1 + t * t) * (1 + t * t) := by
  let T : PolyExpr := .var 0
  exact poly_eq_of_norm_eq [t]
    ((1 - T * T) * (1 - T * T) + (2 * T) * (2 * T))
    ((1 + T * T) * (1 + T * T))
    rfl

/-- Exact Weierstrass pullback: substituting homogeneous circle coordinates
    (u, v, w) = (1 - t^2, 2*t, 1 + t^2) into the homogenized reflection hyperbola
    yields the Weierstrass reflection quartic Q(t) identically. -/
theorem haytham_weierstrass_pullback (ax ay bx by_ t : Int) :
    let u := 1 - t * t
    let v := 2 * t
    let w := 1 + t * t
    haythamS ax ay bx by_ * (u * u - v * v)
      - 2 * haythamC ax ay bx by_ * u * v
      - haythamV ay by_ * u * w
      + haythamU ax bx * v * w =
    haythamQuartic ax ay bx by_ t := by
  dsimp only
  unfold haythamQuartic
  generalize haythamS ax ay bx by_ = s
  generalize haythamC ax ay bx by_ = c
  generalize haythamU ax bx = u0
  generalize haythamV ay by_ = v0
  let S : PolyExpr := .var 0
  let C : PolyExpr := .var 1
  let U0 : PolyExpr := .var 2
  let V0 : PolyExpr := .var 3
  let T : PolyExpr := .var 4
  exact poly_eq_of_norm_eq [s, c, u0, v0, t]
    (S * ((1 - T * T) * (1 - T * T) - (2 * T) * (2 * T))
      - 2 * C * (1 - T * T) * (2 * T)
      - V0 * (1 - T * T) * (1 + T * T)
      + U0 * (2 * T) * (1 + T * T))
    ((S + V0) * T * T * T * T
      + (4 * C + 2 * U0) * T * T * T
      - 6 * S * T * T
      + (2 * U0 - 4 * C) * T
      + (S - V0))
    (by decide)

/-- Source-eye reciprocity at the quartic level: Q_{A,B}(t) = Q_{B,A}(t). -/
theorem haytham_reciprocity_quartic (ax ay bx by_ t : Int) :
    haythamQuartic ax ay bx by_ t = haythamQuartic bx by_ ax ay t := by
  unfold haythamQuartic haythamS haythamC haythamU haythamV
  have hs : ax * by_ + ay * bx = bx * ay + by_ * ax := by
    let AX : PolyExpr := .var 0
    let AY : PolyExpr := .var 1
    let BX : PolyExpr := .var 2
    let BY : PolyExpr := .var 3
    exact poly_eq_of_norm_eq [ax, ay, bx, by_] (AX * BY + AY * BX) (BX * AY + BY * AX) rfl
  have hc : ax * bx - ay * by_ = bx * ax - by_ * ay := by
    let AX : PolyExpr := .var 0
    let AY : PolyExpr := .var 1
    let BX : PolyExpr := .var 2
    let BY : PolyExpr := .var 3
    exact poly_eq_of_norm_eq [ax, ay, bx, by_] (AX * BX - AY * BY) (BX * AX - BY * AY) rfl
  have hu : ax + bx = bx + ax := Int.add_comm ax bx
  have hv : ay + by_ = by_ + ay := Int.add_comm ay by_
  rw [hs, hc, hu, hv]

/-- Universal caustic tangency factorization: if Q(t0) = 0 and Q'(t0) = 0,
    then (t - t0)^2 divides Q(t) identically over Z. -/
theorem haytham_double_root_factorization (c4 c3 c2 c1 c0 t0 t : Int)
    (h0 : c4 * t0 * t0 * t0 * t0 + c3 * t0 * t0 * t0 + c2 * t0 * t0 + c1 * t0 + c0 = 0)
    (h1 : 4 * c4 * t0 * t0 * t0 + 3 * c3 * t0 * t0 + 2 * c2 * t0 + c1 = 0) :
    c4 * t * t * t * t + c3 * t * t * t + c2 * t * t + c1 * t + c0 =
      (t - t0) * (t - t0) *
        (c4 * t * t + (c3 + 2 * c4 * t0) * t + (c2 + 2 * c3 * t0 + 3 * c4 * t0 * t0)) := by
  have hc1 : c1 = -(4 * c4 * t0 * t0 * t0 + 3 * c3 * t0 * t0 + 2 * c2 * t0) := by
    let p1 := 4 * c4 * t0 * t0 * t0 + 3 * c3 * t0 * t0 + 2 * c2 * t0
    have hs : c1 = (p1 + c1) - p1 :=
      poly_eq_of_norm_eq [p1, c1] (PolyExpr.var 1) ((PolyExpr.var 0 + PolyExpr.var 1) - PolyExpr.var 0) (by decide)
    have h1' : p1 + c1 = 0 := h1
    rw [h1', Int.zero_sub] at hs
    exact hs
  have hc0 : c0 = -(c4 * t0 * t0 * t0 * t0 + c3 * t0 * t0 * t0 + c2 * t0 * t0 + c1 * t0) := by
    let p0 := c4 * t0 * t0 * t0 * t0 + c3 * t0 * t0 * t0 + c2 * t0 * t0 + c1 * t0
    have hs : c0 = (p0 + c0) - p0 :=
      poly_eq_of_norm_eq [p0, c0] (PolyExpr.var 1) ((PolyExpr.var 0 + PolyExpr.var 1) - PolyExpr.var 0) (by decide)
    have h0' : p0 + c0 = 0 := h0
    rw [h0', Int.zero_sub] at hs
    exact hs
  rw [hc0, hc1]
  let C4 : PolyExpr := .var 0
  let C3 : PolyExpr := .var 1
  let C2 : PolyExpr := .var 2
  let T0 : PolyExpr := .var 3
  let T : PolyExpr := .var 4
  let C1E : PolyExpr := -(4 * C4 * T0 * T0 * T0 + 3 * C3 * T0 * T0 + 2 * C2 * T0)
  let C0E : PolyExpr := -(C4 * T0 * T0 * T0 * T0 + C3 * T0 * T0 * T0 + C2 * T0 * T0 + C1E * T0)
  exact poly_eq_of_norm_eq [c4, c3, c2, t0, t]
    (C4 * T * T * T * T + C3 * T * T * T + C2 * T * T + C1E * T + C0E)
    ((T - T0) * (T - T0) * (C4 * T * T + (C3 + 2 * C4 * T0) * T + (C2 + 2 * C3 * T0 + 3 * C4 * T0 * T0)))
    (by decide)

/-- Exact rational caustic tangency witness at A = (3/4, 0), B* = (39/1550, 576/775):
    reduced integer quartic 112*t^4 + 140*t^3 - 288*t^2 + 127*t - 16 factors as
    (2*t - 1)^2 * (28*t^2 + 63*t - 16) for all t : Int, has exact quartic discriminant 0,
    and its complementary quadratic has strictly positive discriminant 5761 (2 simple + 1 double root). -/
theorem haytham_caustic_witness_exact (t : Int) :
    (112 * t * t * t * t + 140 * t * t * t - 288 * t * t + 127 * t - 16 =
      (2 * t - 1) * (2 * t - 1) * (28 * t * t + 63 * t - 16))
    ∧ quarticDisc 112 140 (-288) 127 (-16) = 0
    ∧ (63 * 63 - 4 * 28 * (-16) = (5761 : Int)) := by
  refine ⟨?_, ?_, ?_⟩
  · let T : PolyExpr := .var 0
    exact poly_eq_of_norm_eq [t]
      (112 * T * T * T * T + 140 * T * T * T - 288 * T * T + 127 * T - 16)
      ((2 * T - 1) * (2 * T - 1) * (28 * T * T + 63 * T - 16))
      (by decide)
  · decide
  · decide

end DeadBranchCerts.HaythamMirror

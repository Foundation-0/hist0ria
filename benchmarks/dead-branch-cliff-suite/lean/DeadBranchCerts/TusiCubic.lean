/-
  DeadBranchCerts/TusiCubic.lean

  Sharaf al-Din al-Tusi (al-Mu'adalat, c. 1200):
  Exact algebraic maximum and discriminant partition for x^3 + d = b*x (b, d > 0).

  Pure-Init Lean 4.36.0 (zero Mathlib, zero external dependencies).
-/

import DeadBranchCerts.IntPolyNorm

namespace DeadBranchCerts.TusiCubic

open DeadBranchCerts.IntPolyNorm

/-- Exact algebraic discriminant of x^3 + d = b*x. -/
def tusiDisc (b d : Int) : Int := 4 * b * b * b - 27 * d * d

/-- Universal polynomial identity governing al-Tusi's maximum barrier over Z:
    4*b^3 - 27*(b*x - x^3)^2 = (b - 3*x^2)^2 * (4*b - 3*x^2). -/
theorem tusi_discriminant_identity (b x : Int) :
    4 * b * b * b - 27 * (b * x - x * x * x) * (b * x - x * x * x) =
      (b - 3 * x * x) * (b - 3 * x * x) * (4 * b - 3 * x * x) := by
  let B : PolyExpr := .var 0
  let X : PolyExpr := .var 1
  exact poly_eq_of_norm_eq [b, x]
    (4 * B * B * B - 27 * (B * X - X * X * X) * (B * X - X * X * X))
    ((B - 3 * X * X) * (B - 3 * X * X) * (4 * B - 3 * X * X))
    (by decide)

/-- Cleared-denominator rational identity: whenever p^3 + d*q^3 = b*p*q^2,
    q^6 * (4*b^3 - 27*d^2) = (b*q^2 - 3*p^2)^2 * (4*b*q^2 - 3*p^2). -/
theorem tusi_scaled_discriminant_identity (b d p q : Int)
    (hroot : p * p * p + d * q * q * q = b * p * q * q) :
    q * q * q * q * q * q * tusiDisc b d =
      (b * q * q - 3 * p * p) * (b * q * q - 3 * p * p) * (4 * b * q * q - 3 * p * p) := by
  have hdq : d * q * q * q = b * p * q * q - p * p * p := by
    rw [← hroot]
    let D : PolyExpr := .var 0
    let P : PolyExpr := .var 1
    let Q : PolyExpr := .var 2
    exact poly_eq_of_norm_eq [d, p, q] (D * Q * Q * Q) (P * P * P + D * Q * Q * Q - P * P * P) (by decide)
  have hbp : b * p * q * q = b * q * q * p := by
    let B : PolyExpr := .var 0
    let P : PolyExpr := .var 1
    let Q : PolyExpr := .var 2
    exact poly_eq_of_norm_eq [b, p, q] (B * P * Q * Q) (B * Q * Q * P) (by decide)
  have hscale : q * q * q * q * q * q * tusiDisc b d =
      4 * (b * q * q) * (b * q * q) * (b * q * q) -
        27 * (d * q * q * q) * (d * q * q * q) := by
    unfold tusiDisc
    let B : PolyExpr := .var 0
    let D : PolyExpr := .var 1
    let Q : PolyExpr := .var 2
    exact poly_eq_of_norm_eq [b, d, q]
      (Q * Q * Q * Q * Q * Q * (4 * B * B * B - 27 * D * D))
      (4 * (B * Q * Q) * (B * Q * Q) * (B * Q * Q) - 27 * (D * Q * Q * Q) * (D * Q * Q * Q))
      (by decide)
  have h4bqq : 4 * (b * q * q) = 4 * b * q * q := by
    let B : PolyExpr := .var 0
    let Q : PolyExpr := .var 1
    exact poly_eq_of_norm_eq [b, q] (4 * (B * Q * Q)) (4 * B * Q * Q) (by decide)
  rw [hscale, hdq, hbp, tusi_discriminant_identity (b * q * q) p, h4bqq]

private theorem sq_nonneg (a : Int) : 0 ≤ a * a := by
  rcases Int.le_total 0 a with h | h
  · exact Int.mul_nonneg h h
  · have hneg : 0 ≤ -a := Int.neg_nonneg_of_nonpos h
    have heq : a * a = (-a) * (-a) := (Int.neg_mul_neg a a).symm
    rw [heq]
    exact Int.mul_nonneg hneg hneg

private theorem nonneg_of_pos_mul_nonneg {a b : Int} (ha : 0 < a) (hab : 0 ≤ a * b) : 0 ≤ b := by
  if hb : 0 ≤ b then
    exact hb
  else
    have hblt : b < 0 := Int.not_le.mp hb
    have hneg : 0 < -b := Int.neg_pos_of_neg hblt
    have hprod : 0 < a * (-b) := Int.mul_pos ha hneg
    rw [Int.mul_neg] at hprod
    have hneg_ab : a * b < 0 := Int.neg_of_neg_pos hprod
    exact False.elim (Int.not_le_of_gt hneg_ab hab)

private theorem eq_zero_of_mul_eq_zero_right {a b : Int} (hb : 0 < b) (hab : a * b = 0) : a = 0 := by
  rcases Int.mul_eq_zero.mp hab with ha | hbz
  · exact ha
  · rw [hbz] at hb
    exact False.elim (Int.lt_irrefl 0 hb)

private theorem eq_zero_of_sq_eq_zero {a : Int} (h : a * a = 0) : a = 0 := by
  rcases Int.mul_eq_zero.mp h with ha | ha <;> exact ha

private theorem four_bq2_sub_three_p2_pos {b d p q : Int}
    (hd : 0 < d) (hp : 0 < p) (hq : 0 < q)
    (hroot : p * p * p + d * q * q * q = b * p * q * q) :
    0 < 4 * b * q * q - 3 * p * p := by
  have hq2 : 0 < q * q := Int.mul_pos hq hq
  have hq3 : 0 < q * q * q := Int.mul_pos hq2 hq
  have hdq3 : 0 < d * q * q * q := by
    have h := Int.mul_pos hd hq3
    have heq : d * (q * q * q) = d * q * q * q := by
      let D : PolyExpr := .var 0
      let Q : PolyExpr := .var 1
      exact poly_eq_of_norm_eq [d, q] (D * (Q * Q * Q)) (D * Q * Q * Q) (by decide)
    rw [heq] at h
    exact h
  have hdiff_pos : 0 < p * (b * q * q - p * p) := by
    have heq : p * (b * q * q - p * p) = d * q * q * q := by
      have h1 : p * (b * q * q - p * p) = b * p * q * q - p * p * p := by
        let B : PolyExpr := .var 0
        let P : PolyExpr := .var 1
        let Q : PolyExpr := .var 2
        exact poly_eq_of_norm_eq [b, p, q] (P * (B * Q * Q - P * P)) (B * P * Q * Q - P * P * P) (by decide)
      rw [h1, ← hroot]
      let D : PolyExpr := .var 0
      let P : PolyExpr := .var 1
      let Q : PolyExpr := .var 2
      exact poly_eq_of_norm_eq [d, p, q] (P * P * P + D * Q * Q * Q - P * P * P) (D * Q * Q * Q) (by decide)
    rw [heq]
    exact hdq3
  have hbq2_ge_p2 : 0 ≤ b * q * q - p * p :=
    nonneg_of_pos_mul_nonneg hp (Int.le_of_lt hdiff_pos)
  have hp2 : 0 < p * p := Int.mul_pos hp hp
  have h4nn : 0 ≤ 4 * (b * q * q - p * p) := Int.mul_nonneg (by decide) hbq2_ge_p2
  have hsum : 0 < 4 * (b * q * q - p * p) + p * p := Int.add_pos_of_nonneg_of_pos h4nn hp2
  have hrew : 4 * (b * q * q - p * p) + p * p = 4 * b * q * q - 3 * p * p := by
    let B : PolyExpr := .var 0
    let P : PolyExpr := .var 1
    let Q : PolyExpr := .var 2
    exact poly_eq_of_norm_eq [b, p, q]
      (4 * (B * Q * Q - P * P) + P * P)
      (4 * B * Q * Q - 3 * P * P)
      (by decide)
  rw [hrew] at hsum
  exact hsum

/-- Al-Tusi's existence barrier over Q: if b, d, p, q > 0 satisfy
    p^3 + d*q^3 = b*p*q^2, then necessarily 4*b^3 >= 27*d^2. -/
theorem tusi_no_positive_rational_root_below_fold (b d p q : Int)
    (_hb : 0 < b) (hd : 0 < d) (hp : 0 < p) (hq : 0 < q)
    (hroot : p * p * p + d * q * q * q = b * p * q * q) :
    0 ≤ tusiDisc b d := by
  have hid := tusi_scaled_discriminant_identity b d p q hroot
  have h4bq_pos := four_bq2_sub_three_p2_pos hd hp hq hroot
  have hrhs_nonneg :
      0 ≤ (b * q * q - 3 * p * p) * (b * q * q - 3 * p * p) * (4 * b * q * q - 3 * p * p) :=
    Int.mul_nonneg (sq_nonneg (b * q * q - 3 * p * p)) (Int.le_of_lt h4bq_pos)
  have hq2 : 0 < q * q := Int.mul_pos hq hq
  have hq3 : 0 < q * q * q := Int.mul_pos hq2 hq
  have hq6_pos : 0 < q * q * q * q * q * q := by
    have h := Int.mul_pos hq3 hq3
    have heq : (q * q * q) * (q * q * q) = q * q * q * q * q * q := by
      let Q : PolyExpr := .var 0
      exact poly_eq_of_norm_eq [q] ((Q * Q * Q) * (Q * Q * Q)) (Q * Q * Q * Q * Q * Q) (by decide)
    rw [heq] at h
    exact h
  rw [← hid] at hrhs_nonneg
  exact nonneg_of_pos_mul_nonneg hq6_pos hrhs_nonneg

/-- At the critical fold 4*b^3 = 27*d^2, every positive rational root p/q
    must satisfy the unique critical equation 3*p^2 = b*q^2. -/
theorem tusi_fold_uniqueness_rational (b d p q : Int)
    (_hb : 0 < b) (hd : 0 < d) (hp : 0 < p) (hq : 0 < q)
    (hroot : p * p * p + d * q * q * q = b * p * q * q)
    (hfold : tusiDisc b d = 0) :
    3 * p * p = b * q * q := by
  have hid := tusi_scaled_discriminant_identity b d p q hroot
  rw [hfold, Int.mul_zero] at hid
  have h4bq_pos := four_bq2_sub_three_p2_pos hd hp hq hroot
  have hsq_zero : (b * q * q - 3 * p * p) * (b * q * q - 3 * p * p) = 0 :=
    eq_zero_of_mul_eq_zero_right h4bq_pos hid.symm
  have hlin := eq_zero_of_sq_eq_zero hsq_zero
  exact (Int.sub_eq_zero.mp hlin).symm

/-- Exact critical surplus factorization when b = 3*r^2:
    2*r^3 - (3*r^2*x - x^3) = (x - r)^2 * (x + 2*r). -/
theorem tusi_critical_surplus_factorization (r x : Int) :
    2 * r * r * r - (3 * r * r * x - x * x * x) = (x - r) * (x - r) * (x + 2 * r) := by
  let R : PolyExpr := .var 0
  let X : PolyExpr := .var 1
  exact poly_eq_of_norm_eq [r, x]
    (2 * R * R * R - (3 * R * R * X - X * X * X))
    ((X - R) * (X - R) * (X + 2 * R))
    (by decide)

/-- Global non-negative maximum of al-Tusi's function 3*r^2*x - x^3 <= 2*r^3
    for all r > 0 and x >= 0. -/
theorem tusi_critical_maximum_bound (r x : Int) (hr : 0 < r) (hx : 0 ≤ x) :
    3 * r * r * x - x * x * x ≤ 2 * r * r * r := by
  have hfac := tusi_critical_surplus_factorization r x
  have h2r : 0 ≤ 2 * r := Int.mul_nonneg (by decide) (Int.le_of_lt hr)
  have hpos : 0 ≤ x + 2 * r := Int.add_nonneg hx h2r
  have hnonneg : 0 ≤ (x - r) * (x - r) * (x + 2 * r) :=
    Int.mul_nonneg (sq_nonneg (x - r)) hpos
  rw [← hfac] at hnonneg
  exact Int.le_of_sub_nonneg hnonneg

/-- Strict domination away from the critical point x = r. -/
theorem tusi_maximum_strict_away_from_critical (r x : Int)
    (hr : 0 < r) (hx : 0 ≤ x) (hne : x ≠ r) :
    3 * r * r * x - x * x * x < 2 * r * r * r := by
  have hfac := tusi_critical_surplus_factorization r x
  have h2r : 0 < 2 * r := Int.mul_pos (by decide) hr
  have hlin_pos : 0 < x + 2 * r := Int.add_pos_of_nonneg_of_pos hx h2r
  have hsq_ne : (x - r) * (x - r) ≠ 0 := fun hz =>
    hne (Int.sub_eq_zero.mp (eq_zero_of_sq_eq_zero hz))
  have hsq_pos : 0 < (x - r) * (x - r) := by
    rcases Int.le_iff_lt_or_eq.mp (sq_nonneg (x - r)) with hlt | heq
    · exact hlt
    · exact False.elim (hsq_ne heq.symm)
  have hprod : 0 < (x - r) * (x - r) * (x + 2 * r) := Int.mul_pos hsq_pos hlin_pos
  rw [← hfac] at hprod
  exact Int.lt_of_sub_pos hprod

end DeadBranchCerts.TusiCubic

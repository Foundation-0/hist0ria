/-
  DeadBranchCerts/BiruniNonagon.lean

  Abu al-Rayhan al-Biruni (al-Qanun al-Mas'udi, c. 1030, Treatise III &
  Istikhraj al-Awtar):
  Exact nonagon chord cubic x^3 - 3*x + 1 = 0 (al-Tusi specialization b=3, d=1,
  Delta=81), irrationality (no rational root via parity), exact Sturm sign-change
  brackets, and rationalized chord-bisection cancellation-elimination identities.

  Pure-Init Lean 4.36.0 (zero Mathlib, zero external dependencies).
-/

import DeadBranchCerts.IntPolyNorm
import DeadBranchCerts.TusiCubic

namespace DeadBranchCerts.BiruniNonagon

open DeadBranchCerts.IntPolyNorm

/-- Al-Biruni's nonagon chord polynomial P(x) = x^3 - 3*x + 1. -/
def nonagonPoly (x : Int) : Int := x * x * x - 3 * x + 1

/-- Homogeneous nonagon polynomial p^3 - 3*p*q^2 + q^3 = q^3 * P(p/q). -/
def nonagonHom (p q : Int) : Int := p * p * p - 3 * p * q * q + q * q * q

/-- Al-Biruni's nonagon cubic x^3 + 1 = 3*x is the exact b = 3, d = 1
    specialization of al-Tusi's cubic with positive discriminant 81 = 9^2. -/
theorem biruni_tusi_specialization_discriminant :
    DeadBranchCerts.TusiCubic.tusiDisc 3 1 = 81 ∧ (0 : Int) < 81 := by
  decide

private theorem nat_even_or_odd : ∀ n : Nat, (∃ k : Int, Int.ofNat n = 2 * k) ∨ (∃ k : Int, Int.ofNat n = 2 * k + 1)
  | 0 => Or.inl ⟨0, rfl⟩
  | n + 1 => by
    rcases nat_even_or_odd n with ⟨k, hk⟩ | ⟨k, hk⟩
    · refine Or.inr ⟨k, ?_⟩
      change Int.ofNat n + 1 = 2 * k + 1
      rw [hk]
    · refine Or.inl ⟨k + 1, ?_⟩
      change Int.ofNat n + 1 = 2 * (k + 1)
      rw [hk]
      let K : PolyExpr := .var 0
      exact poly_eq_of_norm_eq [k] (2 * K + 1 + 1) (2 * (K + 1)) (by decide)

private theorem int_even_or_odd (z : Int) : (∃ k : Int, z = 2 * k) ∨ (∃ k : Int, z = 2 * k + 1) := by
  cases z with
  | ofNat n => exact nat_even_or_odd n
  | negSucc n =>
    rcases nat_even_or_odd n with ⟨k, hk⟩ | ⟨k, hk⟩
    · refine Or.inr ⟨-(k + 1), ?_⟩
      have hns : Int.negSucc n = -(Int.ofNat n + 1) := rfl
      rw [hns, hk]
      let K : PolyExpr := .var 0
      exact poly_eq_of_norm_eq [k] (-(2 * K + 1)) (2 * (-(K + 1)) + 1) (by decide)
    · refine Or.inl ⟨-(k + 1), ?_⟩
      have hns : Int.negSucc n = -(Int.ofNat n + 1) := rfl
      rw [hns, hk]
      let K : PolyExpr := .var 0
      exact poly_eq_of_norm_eq [k] (-(2 * K + 1 + 1)) (2 * (-(K + 1))) (by decide)

private theorem two_mul_add_one_ne_zero (k : Int) : 2 * k + 1 ≠ 0 := by
  cases k with
  | ofNat n =>
    have hpos : (0 : Int) < 2 * Int.ofNat n + 1 :=
      Int.add_pos_of_nonneg_of_pos (Int.mul_nonneg (by decide) (Int.natCast_nonneg n)) (by decide)
    intro h0
    rw [h0] at hpos
    exact Int.lt_irrefl 0 hpos
  | negSucc n =>
    have hrew : 2 * Int.negSucc n + 1 = -(2 * Int.ofNat n + 1) := by
      have hns : Int.negSucc n = -(Int.ofNat n + 1) := rfl
      rw [hns]
      let N : PolyExpr := .var 0
      exact poly_eq_of_norm_eq [Int.ofNat n] (2 * (-(N + 1)) + 1) (-(2 * N + 1)) (by decide)
    have hpos : (0 : Int) < 2 * Int.ofNat n + 1 :=
      Int.add_pos_of_nonneg_of_pos (Int.mul_nonneg (by decide) (Int.natCast_nonneg n)) (by decide)
    intro h0
    rw [hrew] at h0
    have h0' : 2 * Int.ofNat n + 1 = 0 := by
      have hneg := congrArg Neg.neg h0
      rw [Int.neg_neg] at hneg
      exact hneg
    rw [h0'] at hpos
    exact Int.lt_irrefl 0 hpos

/-- Exact irrationality of al-Biruni's nonagon chord: for any reduced rational
    p/q (at least one of p, q odd), p^3 - 3*p*q^2 + q^3 is odd, hence nonzero. -/
theorem biruni_nonagon_no_rational_root (p q : Int)
    (hcop : p % 2 ≠ 0 ∨ q % 2 ≠ 0) :
    nonagonHom p q ≠ 0 := by
  unfold nonagonHom
  rcases int_even_or_odd p with ⟨a, hp⟩ | ⟨a, hp⟩ <;>
    rcases int_even_or_odd q with ⟨b, hq⟩ | ⟨b, hq⟩
  · exfalso
    rw [hp, hq] at hcop
    rcases hcop with h | h
    · exact h (Int.mul_emod_right 2 a)
    · exact h (Int.mul_emod_right 2 b)
  · rw [hp, hq]
    have hform : (2 * a) * (2 * a) * (2 * a) - 3 * (2 * a) * (2 * b + 1) * (2 * b + 1) +
        (2 * b + 1) * (2 * b + 1) * (2 * b + 1) =
        2 * (4 * a * a * a - 12 * a * b * b - 12 * a * b - 3 * a + 4 * b * b * b + 6 * b * b + 3 * b) + 1 := by
      let A : PolyExpr := .var 0
      let B : PolyExpr := .var 1
      exact poly_eq_of_norm_eq [a, b]
        ((2 * A) * (2 * A) * (2 * A) - 3 * (2 * A) * (2 * B + 1) * (2 * B + 1) +
          (2 * B + 1) * (2 * B + 1) * (2 * B + 1))
        (2 * (4 * A * A * A - 12 * A * B * B - 12 * A * B - 3 * A + 4 * B * B * B + 6 * B * B + 3 * B) + 1)
        (by decide)
    rw [hform]
    exact two_mul_add_one_ne_zero _
  · rw [hp, hq]
    have hform : (2 * a + 1) * (2 * a + 1) * (2 * a + 1) - 3 * (2 * a + 1) * (2 * b) * (2 * b) +
        (2 * b) * (2 * b) * (2 * b) =
        2 * (4 * a * a * a + 6 * a * a + 3 * a - 12 * a * b * b - 6 * b * b + 4 * b * b * b) + 1 := by
      let A : PolyExpr := .var 0
      let B : PolyExpr := .var 1
      exact poly_eq_of_norm_eq [a, b]
        ((2 * A + 1) * (2 * A + 1) * (2 * A + 1) - 3 * (2 * A + 1) * (2 * B) * (2 * B) +
          (2 * B) * (2 * B) * (2 * B))
        (2 * (4 * A * A * A + 6 * A * A + 3 * A - 12 * A * B * B - 6 * B * B + 4 * B * B * B) + 1)
        (by decide)
    rw [hform]
    exact two_mul_add_one_ne_zero _
  · rw [hp, hq]
    have hform : (2 * a + 1) * (2 * a + 1) * (2 * a + 1) - 3 * (2 * a + 1) * (2 * b + 1) * (2 * b + 1) +
        (2 * b + 1) * (2 * b + 1) * (2 * b + 1) =
        2 * (4 * a * a * a + 6 * a * a - 12 * a * b * b - 12 * a * b + 4 * b * b * b - 3 * b - 1) + 1 := by
      let A : PolyExpr := .var 0
      let B : PolyExpr := .var 1
      exact poly_eq_of_norm_eq [a, b]
        ((2 * A + 1) * (2 * A + 1) * (2 * A + 1) - 3 * (2 * A + 1) * (2 * B + 1) * (2 * B + 1) +
          (2 * B + 1) * (2 * B + 1) * (2 * B + 1))
        (2 * (4 * A * A * A + 6 * A * A - 12 * A * B * B - 12 * A * B + 4 * B * B * B - 3 * B - 1) + 1)
        (by decide)
    rw [hform]
    exact two_mul_add_one_ne_zero _

/-- Exact Sturm sign-change isolation of all three real roots of x^3 - 3*x + 1 = 0
    in (-2, -1), (0, 1), and (1, 2). -/
theorem biruni_nonagon_three_brackets :
    nonagonPoly (-2) < 0 ∧
    0 < nonagonPoly (-1) ∧
    0 < nonagonPoly 0 ∧
    nonagonPoly 1 < 0 ∧
    0 < nonagonPoly 2 := by
  decide

/-- Sharp exact rational bracket certifying 0.34729635 < 2*sin(10 deg) < 0.34729636. -/
theorem biruni_nonagon_sharp_bracket_x1 :
    0 < nonagonHom 34729635 100000000 ∧
    nonagonHom 34729636 100000000 < 0 := by
  decide

/-- Al-Biruni's chord-bisection rationalization: on any circle of radius r with
    chord c and complementary chord s satisfying c^2 + s^2 = 4*r^2,
    (2*r - s)*(2*r + s) = c^2, eliminating subtractive cancellation when s ~ 2*r. -/
theorem biruni_chord_bisection_rationalization (r c s : Int)
    (hcirc : c * c + s * s = 4 * r * r) :
    (2 * r - s) * (2 * r + s) = c * c := by
  have hexp : (2 * r - s) * (2 * r + s) = 4 * r * r - s * s := by
    let R : PolyExpr := .var 0
    let S : PolyExpr := .var 1
    exact poly_eq_of_norm_eq [r, s] ((2 * R - S) * (2 * R + S)) (4 * R * R - S * S) (by decide)
  rw [hexp, ← hcirc]
  let C : PolyExpr := .var 0
  let S : PolyExpr := .var 1
  exact poly_eq_of_norm_eq [c, s] (C * C + S * S - S * S) (C * C) (by decide)

/-- Exact Pythagorean half-angle identities for H = p^2 + q^2, C = q^2 - p^2, S = 2*p*q. -/
theorem biruni_pythagorean_half_angle_identities (p q : Int) :
    let H := p * p + q * q
    let C := q * q - p * p
    let S := 2 * p * q
    (H - C) * (H + C) = S * S ∧ H - C = 2 * p * p ∧ H + C = 2 * q * q := by
  dsimp only
  refine ⟨?_, ?_, ?_⟩
  · let P : PolyExpr := .var 0
    let Q : PolyExpr := .var 1
    exact poly_eq_of_norm_eq [p, q]
      (((P * P + Q * Q) - (Q * Q - P * P)) * ((P * P + Q * Q) + (Q * Q - P * P)))
      ((2 * P * Q) * (2 * P * Q))
      (by decide)
  · let P : PolyExpr := .var 0
    let Q : PolyExpr := .var 1
    exact poly_eq_of_norm_eq [p, q] ((P * P + Q * Q) - (Q * Q - P * P)) (2 * P * P) (by decide)
  · let P : PolyExpr := .var 0
    let Q : PolyExpr := .var 1
    exact poly_eq_of_norm_eq [p, q] ((P * P + Q * Q) + (Q * Q - P * P)) (2 * Q * Q) (by decide)

/-- Exact cleared-denominator identity certifying that the rationalized half-angle
    formula (sin(theta) / sqrt(2*(1 + cos(theta))))^2 equals p^2 / (p^2 + q^2)
    identically for all integer Pythagorean pairs (p, q). -/
theorem biruni_rationalized_half_sine_exact (p q : Int) :
    let H := p * p + q * q
    let C := q * q - p * p
    let S := 2 * p * q
    S * S * H = p * p * (2 * H * (H + C)) := by
  dsimp only
  let P : PolyExpr := .var 0
  let Q : PolyExpr := .var 1
  let HE : PolyExpr := P * P + Q * Q
  let CE : PolyExpr := Q * Q - P * P
  let SE : PolyExpr := 2 * P * Q
  exact poly_eq_of_norm_eq [p, q]
    (SE * SE * HE)
    (P * P * (2 * HE * (HE + CE)))
    (by decide)

end DeadBranchCerts.BiruniNonagon

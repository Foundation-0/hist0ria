/-
  DeadBranchCerts/KashiContraction.lean

  Jamshid al-Kashi (Risalat al-Watar wa'l-Jayb, 1427):
  Exact algebraic difference identities (unit-radius and radius-60 sexagesimal forms),
  exact unit/radius-60 conjugacy, strict Lipschitz contraction bounds (< 1/60 on [0, 1/16]
  and <= 1/625 on [0, 1/50]), and monotone trapping invariance.

  Pure-Init Lean 4.36.0 (zero Mathlib, zero external dependencies).
-/

import DeadBranchCerts.IntPolyNorm

namespace DeadBranchCerts.KashiContraction

open DeadBranchCerts.IntPolyNorm

/-- Cleared-denominator unit-radius al-Kashi difference identity:
    3*(g(x) - g(y)) = 4*(x - y)*(x^2 + x*y + y^2). -/
theorem kashi_unit_diff_identity (s x y : Int) :
    (s + 4 * x * x * x) - (s + 4 * y * y * y) =
      4 * (x - y) * (x * x + x * y + y * y) := by
  let S : PolyExpr := .var 0
  let X : PolyExpr := .var 1
  let Y : PolyExpr := .var 2
  exact poly_eq_of_norm_eq [s, x, y]
    ((S + 4 * X * X * X) - (S + 4 * Y * Y * Y))
    (4 * (X - Y) * (X * X + X * Y + Y * Y))
    (by decide)

/-- Cleared-denominator radius-60 sexagesimal al-Kashi difference identity:
    2700*(G_60(X) - G_60(Y)) = (X - Y)*(X^2 + X*Y + Y^2). -/
theorem kashi_radius60_diff_identity (S X Y : Int) :
    (900 * S + X * X * X) - (900 * S + Y * Y * Y) =
      (X - Y) * (X * X + X * Y + Y * Y) := by
  let SV : PolyExpr := .var 0
  let XV : PolyExpr := .var 1
  let YV : PolyExpr := .var 2
  exact poly_eq_of_norm_eq [S, X, Y]
    ((900 * SV + XV * XV * XV) - (900 * SV + YV * YV * YV))
    ((XV - YV) * (XV * XV + XV * YV + YV * YV))
    (by decide)

/-- Exact conjugacy between radius-60 sexagesimal form G_60(60*x) and unit-radius
    form 60*g(x): 900*(60*s) + (60*x)^3 = 2700 * 20 * (s + 4*x^3). -/
theorem kashi_unit_radius60_conjugacy (s x : Int) :
    900 * (60 * s) + (60 * x) * (60 * x) * (60 * x) =
      2700 * (20 * (s + 4 * x * x * x)) := by
  let S : PolyExpr := .var 0
  let X : PolyExpr := .var 1
  exact poly_eq_of_norm_eq [s, x]
    (900 * (60 * S) + (60 * X) * (60 * X) * (60 * X))
    (2700 * (20 * (S + 4 * X * X * X)))
    (by decide)

private theorem mul_le_mul_nonneg {a b c d : Int}
    (ha : 0 ≤ a) (hc : 0 ≤ c) (hab : a ≤ b) (hcd : c ≤ d) :
    a * c ≤ b * d := by
  have h1 : a * c ≤ b * c := Int.mul_le_mul_of_nonneg_right hab hc
  have h2 : b * c ≤ b * d := Int.mul_le_mul_of_nonneg_left hcd (Int.le_trans ha hab)
  exact Int.le_trans h1 h2

private theorem quad_bound_scaled {x y M K : Int}
    (hx0 : 0 ≤ x) (hy0 : 0 ≤ y) (hK : 0 ≤ K)
    (hx : K * x ≤ M) (hy : K * y ≤ M) :
    K * K * (x * x + x * y + y * y) ≤ 3 * M * M := by
  have hKx0 : 0 ≤ K * x := Int.mul_nonneg hK hx0
  have hKy0 : 0 ≤ K * y := Int.mul_nonneg hK hy0
  have h1 : (K * x) * (K * x) ≤ M * M := mul_le_mul_nonneg hKx0 hKx0 hx hx
  have h2 : (K * x) * (K * y) ≤ M * M := mul_le_mul_nonneg hKx0 hKy0 hx hy
  have h3 : (K * y) * (K * y) ≤ M * M := mul_le_mul_nonneg hKy0 hKy0 hy hy
  have hsum : (K * x) * (K * x) + (K * x) * (K * y) + (K * y) * (K * y) ≤
      M * M + M * M + M * M :=
    Int.add_le_add (Int.add_le_add h1 h2) h3
  have hlhs : K * K * (x * x + x * y + y * y) =
      (K * x) * (K * x) + (K * x) * (K * y) + (K * y) * (K * y) := by
    let X : PolyExpr := .var 0
    let Y : PolyExpr := .var 1
    let KV : PolyExpr := .var 2
    exact poly_eq_of_norm_eq [x, y, K]
      (KV * KV * (X * X + X * Y + Y * Y))
      ((KV * X) * (KV * X) + (KV * X) * (KV * Y) + (KV * Y) * (KV * Y))
      (by decide)
  have hrhs : 3 * M * M = M * M + M * M + M * M := by
    let MV : PolyExpr := .var 0
    exact poly_eq_of_norm_eq [M] (3 * MV * MV) (MV * MV + MV * MV + MV * MV) (by decide)
  rw [hlhs, hrhs]
  exact hsum

/-- Exact rational Lipschitz contraction bound L <= 1/64 on [0, 1/16]:
    for 0 <= x <= y <= M/16, 64 * 4 * (y^3 - x^3) <= 3 * M^2 * (y - x),
    i.e., |g(y) - g(x)| <= (1/64) * |y - x|. -/
theorem kashi_strict_contraction_one_sixteenth (x y M : Int)
    (hx0 : 0 ≤ x) (hxy : x ≤ y) (hyM : 16 * y ≤ M) :
    64 * (4 * (y * y * y - x * x * x)) ≤ 3 * M * M * (y - x) := by
  have hy0 : 0 ≤ y := Int.le_trans hx0 hxy
  have hxM : 16 * x ≤ M := Int.le_trans (Int.mul_le_mul_of_nonneg_left hxy (by decide)) hyM
  have hq : 16 * 16 * (x * x + x * y + y * y) ≤ 3 * M * M :=
    quad_bound_scaled hx0 hy0 (by decide) hxM hyM
  have hdiff : 0 ≤ y - x := Int.sub_nonneg.mpr hxy
  have hmul : (16 * 16 * (x * x + x * y + y * y)) * (y - x) ≤ (3 * M * M) * (y - x) :=
    Int.mul_le_mul_of_nonneg_right hq hdiff
  have hid : 64 * (4 * (y * y * y - x * x * x)) =
      (16 * 16 * (x * x + x * y + y * y)) * (y - x) := by
    let X : PolyExpr := .var 0
    let Y : PolyExpr := .var 1
    exact poly_eq_of_norm_eq [x, y]
      (64 * (4 * (Y * Y * Y - X * X * X)))
      ((16 * 16 * (X * X + X * Y + Y * Y)) * (Y - X))
      (by decide)
  rw [hid]
  exact hmul

/-- Strict base-60 contraction certification on [0, 1/16]:
    for 0 <= x < y <= M/16 and M > 0, |g(y) - g(x)| < (1/60) * |y - x|,
    certifying strictly more than one base-60 sexagesimal digit per iteration. -/
theorem kashi_strict_contraction_base60_step (x y M : Int)
    (hM : 0 < M) (hx0 : 0 ≤ x) (hxy : x < y) (hyM : 16 * y ≤ M) :
    60 * (4 * (y * y * y - x * x * x)) < 3 * M * M * (y - x) := by
  have h64 := kashi_strict_contraction_one_sixteenth x y M hx0 (Int.le_of_lt hxy) hyM
  have hdiff_pos : 0 < y - x := Int.sub_pos.mpr hxy
  have hy3_ge_x3 : 0 ≤ y * y * y - x * x * x := by
    have hy0 : 0 ≤ y := Int.le_trans hx0 (Int.le_of_lt hxy)
    have h1 : 0 ≤ x * x + x * y + y * y :=
      Int.add_nonneg (Int.add_nonneg (Int.mul_nonneg hx0 hx0) (Int.mul_nonneg hx0 hy0))
        (Int.mul_nonneg hy0 hy0)
    have heq : y * y * y - x * x * x = (y - x) * (x * x + x * y + y * y) := by
      let X : PolyExpr := .var 0
      let Y : PolyExpr := .var 1
      exact poly_eq_of_norm_eq [x, y]
        (Y * Y * Y - X * X * X)
        ((Y - X) * (X * X + X * Y + Y * Y))
        (by decide)
    rw [heq]
    exact Int.mul_nonneg (Int.le_of_lt hdiff_pos) h1
  have hM2_pos : 0 < M * M := Int.mul_pos hM hM
  have hrhs_pos : 0 < 3 * M * M * (y - x) := by
    have h1 : 0 < 3 * (M * M) := Int.mul_pos (by decide) hM2_pos
    have h2 : 0 < (3 * (M * M)) * (y - x) := Int.mul_pos h1 hdiff_pos
    have heq : (3 * (M * M)) * (y - x) = 3 * M * M * (y - x) := by
      let MV : PolyExpr := .var 0
      let DV : PolyExpr := .var 1
      exact poly_eq_of_norm_eq [M, y - x] ((3 * (MV * MV)) * DV) (3 * MV * MV * DV) (by decide)
    rw [heq] at h2
    exact h2
  if hu : y * y * y - x * x * x = 0 then
    rw [hu, Int.mul_zero, Int.mul_zero]
    exact hrhs_pos
  else
    have hu_pos : 0 < y * y * y - x * x * x := by
      rcases Int.le_iff_lt_or_eq.mp hy3_ge_x3 with hlt | heq
      · exact hlt
      · exact False.elim (hu heq.symm)
    have h4u_pos : 0 < 4 * (y * y * y - x * x * x) := Int.mul_pos (by decide) hu_pos
    have hgap : 0 < 4 * (4 * (y * y * y - x * x * x)) := Int.mul_pos (by decide) h4u_pos
    have h60_lt_64 : 60 * (4 * (y * y * y - x * x * x)) < 64 * (4 * (y * y * y - x * x * x)) := by
      have hsub : 64 * (4 * (y * y * y - x * x * x)) - 60 * (4 * (y * y * y - x * x * x)) =
          4 * (4 * (y * y * y - x * x * x)) := by
        let U : PolyExpr := .var 0
        exact poly_eq_of_norm_eq [y * y * y - x * x * x]
          (64 * (4 * U) - 60 * (4 * U)) (4 * (4 * U)) (by decide)
      exact Int.lt_of_sub_pos (hsub.symm ▸ hgap)
    exact Int.lt_of_lt_of_le h60_lt_64 h64

/-- Exact rational Lipschitz contraction bound L <= 1/625 on [0, 1/50]
    (the domain containing sin(1 deg) < 0.02):
    625 * 4 * (y^3 - x^3) <= 3 * M^2 * (y - x). -/
theorem kashi_strict_contraction_one_fiftieth (x y M : Int)
    (hx0 : 0 ≤ x) (hxy : x ≤ y) (hyM : 50 * y ≤ M) :
    625 * (4 * (y * y * y - x * x * x)) ≤ 3 * M * M * (y - x) := by
  have hy0 : 0 ≤ y := Int.le_trans hx0 hxy
  have hxM : 50 * x ≤ M := Int.le_trans (Int.mul_le_mul_of_nonneg_left hxy (by decide)) hyM
  have hq : 50 * 50 * (x * x + x * y + y * y) ≤ 3 * M * M :=
    quad_bound_scaled hx0 hy0 (by decide) hxM hyM
  have hdiff : 0 ≤ y - x := Int.sub_nonneg.mpr hxy
  have hmul : (50 * 50 * (x * x + x * y + y * y)) * (y - x) ≤ (3 * M * M) * (y - x) :=
    Int.mul_le_mul_of_nonneg_right hq hdiff
  have hid : 625 * (4 * (y * y * y - x * x * x)) =
      (50 * 50 * (x * x + x * y + y * y)) * (y - x) := by
    let X : PolyExpr := .var 0
    let Y : PolyExpr := .var 1
    exact poly_eq_of_norm_eq [x, y]
      (625 * (4 * (Y * Y * Y - X * X * X)))
      ((50 * 50 * (X * X + X * Y + Y * Y)) * (Y - X))
      (by decide)
  rw [hid]
  exact hmul

/-- Monotone trapping self-map on [0, 1/16]:
    if M > 0, 0 <= s <= M/8, and 0 <= x <= M/16, then 0 <= g(x) <= 1/16,
    stated fraction-free as 0 <= s*M^2 + 4*x^3 and 16*(s*M^2 + 4*x^3) <= 3*M^3. -/
theorem kashi_monotone_trapping_one_sixteenth (s x M : Int)
    (hM : 0 < M) (hs0 : 0 ≤ s) (hsM : 8 * s ≤ M) (hx0 : 0 ≤ x) (hxM : 16 * x ≤ M) :
    0 ≤ s * M * M + 4 * x * x * x ∧ 16 * (s * M * M + 4 * x * x * x) ≤ 3 * M * M * M := by
  have hM0 : 0 ≤ M := Int.le_of_lt hM
  have hM2 : 0 ≤ M * M := Int.mul_nonneg hM0 hM0
  have hsM2 : 0 ≤ s * M * M := by
    have h := Int.mul_nonneg hs0 hM2
    have heq : s * (M * M) = s * M * M := by
      let S : PolyExpr := .var 0
      let MV : PolyExpr := .var 1
      exact poly_eq_of_norm_eq [s, M] (S * (MV * MV)) (S * MV * MV) (by decide)
    rw [heq] at h
    exact h
  have hx2 : 0 ≤ x * x := Int.mul_nonneg hx0 hx0
  have hx3 : 0 ≤ x * x * x := Int.mul_nonneg hx2 hx0
  constructor
  · have h4x3 : 4 * x * x * x = 4 * (x * x * x) := by
      let X : PolyExpr := .var 0
      exact poly_eq_of_norm_eq [x] (4 * X * X * X) (4 * (X * X * X)) (by decide)
    rw [h4x3]
    exact Int.add_nonneg hsM2 (Int.mul_nonneg (by decide) hx3)
  · have hterm1 : 16 * (s * M * M) ≤ 2 * (M * M * M) := by
      have h1 : (8 * s) * (M * M) ≤ M * (M * M) := Int.mul_le_mul_of_nonneg_right hsM hM2
      have h2 : 2 * ((8 * s) * (M * M)) ≤ 2 * (M * (M * M)) :=
        Int.mul_le_mul_of_nonneg_left h1 (by decide)
      have ha : 16 * (s * M * M) = 2 * ((8 * s) * (M * M)) := by
        let S : PolyExpr := .var 0
        let MV : PolyExpr := .var 1
        exact poly_eq_of_norm_eq [s, M] (16 * (S * MV * MV)) (2 * ((8 * S) * (MV * MV))) (by decide)
      have hb : 2 * (M * M * M) = 2 * (M * (M * M)) := by
        let MV : PolyExpr := .var 0
        exact poly_eq_of_norm_eq [M] (2 * (MV * MV * MV)) (2 * (MV * (MV * MV))) (by decide)
      rw [ha, hb]
      exact h2
    have h16x0 : 0 ≤ 16 * x := Int.mul_nonneg (by decide) hx0
    have h16x2 : (16 * x) * (16 * x) ≤ M * M := mul_le_mul_nonneg h16x0 h16x0 hxM hxM
    have h16x3 : (16 * x) * (16 * x) * (16 * x) ≤ M * M * M :=
      mul_le_mul_nonneg (Int.mul_nonneg h16x0 h16x0) h16x0 h16x2 hxM
    have hexp : (16 * x) * (16 * x) * (16 * x) = 4096 * (x * x * x) := by
      let X : PolyExpr := .var 0
      exact poly_eq_of_norm_eq [x] ((16 * X) * (16 * X) * (16 * X)) (4096 * (X * X * X)) (by decide)
    have hterm2 : 16 * (4 * x * x * x) ≤ M * M * M := by
      have h64 : 16 * (4 * x * x * x) = 64 * (x * x * x) := by
        let X : PolyExpr := .var 0
        exact poly_eq_of_norm_eq [x] (16 * (4 * X * X * X)) (64 * (X * X * X)) (by decide)
      rw [h64]
      rw [hexp] at h16x3
      have hstep : 64 * (x * x * x) ≤ 4096 * (x * x * x) :=
        Int.mul_le_mul_of_nonneg_right (by decide) hx3
      exact Int.le_trans hstep h16x3
    have hsplit : 16 * (s * M * M + 4 * x * x * x) = 16 * (s * M * M) + 16 * (4 * x * x * x) :=
      Int.mul_add 16 (s * M * M) (4 * x * x * x)
    have hrhs : 3 * M * M * M = 2 * (M * M * M) + M * M * M := by
      let MV : PolyExpr := .var 0
      exact poly_eq_of_norm_eq [M] (3 * MV * MV * MV) (2 * (MV * MV * MV) + MV * MV * MV) (by decide)
    rw [hsplit, hrhs]
    exact Int.add_le_add hterm1 hterm2

end DeadBranchCerts.KashiContraction

/-
  DeadBranchCerts/IntPolyNorm.lean

  Self-contained Pure-Init Lean 4.36.0 reflective multivariate polynomial
  normalizer over Int (zero Mathlib, zero external dependencies).
  Canonicalizes polynomial ASTs into sorted, zero-pruned sparse monomial lists
  so multivariate ring identities discharge by kernel definitional equality.
-/

namespace DeadBranchCerts.IntPolyNorm

/-- Syntax tree for multivariate integer polynomials. -/
inductive PolyExpr where
  | const (c : Int)
  | var (idx : Nat)
  | neg (a : PolyExpr)
  | add (a b : PolyExpr)
  | sub (a b : PolyExpr)
  | mul (a b : PolyExpr)
  deriving Repr

instance : Add PolyExpr := ⟨PolyExpr.add⟩
instance : Sub PolyExpr := ⟨PolyExpr.sub⟩
instance : Mul PolyExpr := ⟨PolyExpr.mul⟩
instance : Neg PolyExpr := ⟨PolyExpr.neg⟩
instance (n : Nat) : OfNat PolyExpr n := ⟨PolyExpr.const (Int.ofNat n)⟩

/-- Environment lookup (0 outside bounds). -/
def envGet : List Int → Nat → Int
  | [], _ => 0
  | x :: _, 0 => x
  | _ :: xs, k + 1 => envGet xs k

/-- Evaluate a polynomial syntax tree in an integer environment. -/
def PolyExpr.eval (env : List Int) : PolyExpr → Int
  | .const c => c
  | .var i => envGet env i
  | .neg a => -(a.eval env)
  | .add a b => a.eval env + b.eval env
  | .sub a b => a.eval env - b.eval env
  | .mul a b => a.eval env * b.eval env

/-- Monomial represented as a sorted list of variable indices. -/
abbrev Monom := List Nat

/-- Sparse canonical polynomial: sorted list of (monomial, nonzero coefficient). -/
abbrev SparsePoly := List (Monom × Int)

def evalMonom (env : List Int) : Monom → Int
  | [] => 1
  | i :: is => envGet env i * evalMonom env is

def evalPoly (env : List Int) : SparsePoly → Int
  | [] => 0
  | (m, c) :: rest => c * evalMonom env m + evalPoly env rest

private def natLeBool : Nat → Nat → Bool
  | 0, _ => true
  | _ + 1, 0 => false
  | m + 1, n + 1 => natLeBool m n

private def natOrd : Nat → Nat → Ordering
  | 0, 0 => .eq
  | 0, _ + 1 => .lt
  | _ + 1, 0 => .gt
  | m + 1, n + 1 => natOrd m n

private theorem natOrd_eq : ∀ m n : Nat, natOrd m n = .eq → m = n
  | 0, 0, _ => rfl
  | 0, _ + 1, h => Ordering.noConfusion h
  | _ + 1, 0, h => Ordering.noConfusion h
  | m + 1, n + 1, h => congrArg Nat.succ (natOrd_eq m n h)

private def insertVar (i : Nat) : Monom → Monom
  | [] => [i]
  | j :: js =>
    match natLeBool i j with
    | true => i :: j :: js
    | false => j :: insertVar i js

private def mulMonom : Monom → Monom → Monom
  | [], m2 => m2
  | i :: is, m2 => insertVar i (mulMonom is m2)

private def cmpMonom : Monom → Monom → Ordering
  | [], [] => .eq
  | [], _ :: _ => .lt
  | _ :: _, [] => .gt
  | x :: xs, y :: ys =>
    match natOrd x y with
    | .lt => .lt
    | .eq => cmpMonom xs ys
    | .gt => .gt

private theorem cmpMonom_eq : ∀ m1 m2 : Monom, cmpMonom m1 m2 = .eq → m1 = m2
  | [], [], _ => rfl
  | [], _ :: _, h => Ordering.noConfusion h
  | _ :: _, [], h => Ordering.noConfusion h
  | x :: xs, y :: ys, h => by
    unfold cmpMonom at h
    cases hc : natOrd x y with
    | lt => rw [hc] at h; exact Ordering.noConfusion h
    | gt => rw [hc] at h; exact Ordering.noConfusion h
    | eq =>
      rw [hc] at h
      rw [natOrd_eq x y hc, cmpMonom_eq xs ys h]

private def intIsZero : Int → Bool
  | .ofNat 0 => true
  | _ => false

private theorem intIsZero_eq : ∀ c : Int, intIsZero c = true → c = 0
  | .ofNat 0, _ => rfl
  | .ofNat (_ + 1), h => Bool.noConfusion h
  | .negSucc _, h => Bool.noConfusion h

private def insertTerm (m : Monom) (c : Int) : SparsePoly → SparsePoly
  | [] =>
    match intIsZero c with
    | true => []
    | false => [(m, c)]
  | (m', c') :: rest =>
    match cmpMonom m m' with
    | .lt =>
      match intIsZero c with
      | true => (m', c') :: rest
      | false => (m, c) :: (m', c') :: rest
    | .eq =>
      let s := c + c'
      match intIsZero s with
      | true => rest
      | false => (m', s) :: rest
    | .gt => (m', c') :: insertTerm m c rest

private def addPoly : SparsePoly → SparsePoly → SparsePoly
  | [], q => q
  | (m, c) :: ps, q => insertTerm m c (addPoly ps q)

private def negPoly : SparsePoly → SparsePoly
  | [] => []
  | (m, c) :: ps =>
    match intIsZero (-c) with
    | true => negPoly ps
    | false => (m, -c) :: negPoly ps

private def mulTermPoly (m : Monom) (c : Int) : SparsePoly → SparsePoly
  | [] => []
  | (m', c') :: qs => insertTerm (mulMonom m m') (c * c') (mulTermPoly m c qs)

private def mulPoly : SparsePoly → SparsePoly → SparsePoly
  | [], _ => []
  | (m, c) :: ps, q => addPoly (mulTermPoly m c q) (mulPoly ps q)

/-- Normalize a polynomial expression to canonical sparse form. -/
def norm : PolyExpr → SparsePoly
  | .const c =>
    match intIsZero c with
    | true => []
    | false => [([], c)]
  | .var i => [([i], 1)]
  | .neg a => negPoly (norm a)
  | .add a b => addPoly (norm a) (norm b)
  | .sub a b => addPoly (norm a) (negPoly (norm b))
  | .mul a b => mulPoly (norm a) (norm b)

private theorem evalMonom_insertVar (env : List Int) (i : Nat) :
    ∀ m : Monom, evalMonom env (insertVar i m) = envGet env i * evalMonom env m
  | [] => rfl
  | j :: js => by
    unfold insertVar
    cases natLeBool i j with
    | true => rfl
    | false =>
      change envGet env j * evalMonom env (insertVar i js) =
        envGet env i * (envGet env j * evalMonom env js)
      rw [evalMonom_insertVar env i js, ← Int.mul_assoc, Int.mul_comm (envGet env j), Int.mul_assoc]

private theorem evalMonom_mulMonom (env : List Int) :
    ∀ m1 m2 : Monom, evalMonom env (mulMonom m1 m2) = evalMonom env m1 * evalMonom env m2
  | [], m2 => by
    change evalMonom env m2 = 1 * evalMonom env m2
    exact (Int.one_mul (evalMonom env m2)).symm
  | i :: is, m2 => by
    change evalMonom env (insertVar i (mulMonom is m2)) =
      (envGet env i * evalMonom env is) * evalMonom env m2
    rw [evalMonom_insertVar, evalMonom_mulMonom env is m2, Int.mul_assoc]

private theorem evalPoly_insertTerm (env : List Int) (m : Monom) (c : Int) :
    ∀ p : SparsePoly, evalPoly env (insertTerm m c p) = c * evalMonom env m + evalPoly env p
  | [] => by
    unfold insertTerm
    cases hz : intIsZero c with
    | true =>
      have hc0 := intIsZero_eq c hz
      change 0 = c * evalMonom env m + 0
      rw [hc0, Int.zero_mul, Int.zero_add]
    | false => rfl
  | (m', c') :: rest => by
    unfold insertTerm
    cases hcmp : cmpMonom m m' with
    | lt =>
      cases hz : intIsZero c with
      | true =>
        have hc0 := intIsZero_eq c hz
        change evalPoly env ((m', c') :: rest) =
          c * evalMonom env m + evalPoly env ((m', c') :: rest)
        rw [hc0, Int.zero_mul, Int.zero_add]
      | false => rfl
    | eq =>
      have hm := cmpMonom_eq m m' hcmp
      dsimp only
      cases hz : intIsZero (c + c') with
      | true =>
        have hs0 := intIsZero_eq (c + c') hz
        change evalPoly env rest =
          c * evalMonom env m + (c' * evalMonom env m' + evalPoly env rest)
        rw [hm, ← Int.add_assoc, ← Int.add_mul, hs0, Int.zero_mul, Int.zero_add]
      | false =>
        change (c + c') * evalMonom env m' + evalPoly env rest =
          c * evalMonom env m + (c' * evalMonom env m' + evalPoly env rest)
        rw [hm, Int.add_mul, Int.add_assoc]
    | gt =>
      change c' * evalMonom env m' + evalPoly env (insertTerm m c rest) =
        c * evalMonom env m + (c' * evalMonom env m' + evalPoly env rest)
      rw [evalPoly_insertTerm env m c rest, ← Int.add_assoc,
        Int.add_comm (c' * evalMonom env m'), Int.add_assoc]

private theorem evalPoly_addPoly (env : List Int) :
    ∀ p q : SparsePoly, evalPoly env (addPoly p q) = evalPoly env p + evalPoly env q
  | [], q => by
    change evalPoly env q = 0 + evalPoly env q
    exact (Int.zero_add (evalPoly env q)).symm
  | (m, c) :: ps, q => by
    change evalPoly env (insertTerm m c (addPoly ps q)) =
      (c * evalMonom env m + evalPoly env ps) + evalPoly env q
    rw [evalPoly_insertTerm, evalPoly_addPoly env ps q, Int.add_assoc]

private theorem evalPoly_negPoly (env : List Int) :
    ∀ p : SparsePoly, evalPoly env (negPoly p) = -(evalPoly env p)
  | [] => rfl
  | (m, c) :: ps => by
    unfold negPoly
    cases hz : intIsZero (-c) with
    | true =>
      have hc0 := intIsZero_eq (-c) hz
      change evalPoly env (negPoly ps) = -(c * evalMonom env m + evalPoly env ps)
      rw [evalPoly_negPoly env ps, Int.neg_add, ← Int.neg_mul, hc0, Int.zero_mul, Int.zero_add]
    | false =>
      change (-c) * evalMonom env m + evalPoly env (negPoly ps) =
        -(c * evalMonom env m + evalPoly env ps)
      rw [evalPoly_negPoly env ps, Int.neg_mul, Int.neg_add]

private theorem evalPoly_mulTermPoly (env : List Int) (m : Monom) (c : Int) :
    ∀ q : SparsePoly, evalPoly env (mulTermPoly m c q) = (c * evalMonom env m) * evalPoly env q
  | [] => by
    change 0 = (c * evalMonom env m) * 0
    exact (Int.mul_zero (c * evalMonom env m)).symm
  | (m', c') :: qs => by
    change evalPoly env (insertTerm (mulMonom m m') (c * c') (mulTermPoly m c qs)) =
      (c * evalMonom env m) * (c' * evalMonom env m' + evalPoly env qs)
    rw [evalPoly_insertTerm, evalMonom_mulMonom, evalPoly_mulTermPoly env m c qs, Int.mul_add]
    have hmul : c * c' * (evalMonom env m * evalMonom env m') =
        c * evalMonom env m * (c' * evalMonom env m') := by
      rw [Int.mul_assoc c c', ← Int.mul_assoc c' (evalMonom env m),
        Int.mul_comm c' (evalMonom env m), Int.mul_assoc (evalMonom env m), ← Int.mul_assoc]
    rw [hmul]

private theorem evalPoly_mulPoly (env : List Int) :
    ∀ p q : SparsePoly, evalPoly env (mulPoly p q) = evalPoly env p * evalPoly env q
  | [], q => by
    change 0 = 0 * evalPoly env q
    exact (Int.zero_mul (evalPoly env q)).symm
  | (m, c) :: ps, q => by
    change evalPoly env (addPoly (mulTermPoly m c q) (mulPoly ps q)) =
      (c * evalMonom env m + evalPoly env ps) * evalPoly env q
    rw [evalPoly_addPoly, evalPoly_mulTermPoly, evalPoly_mulPoly env ps q, Int.add_mul]

private theorem evalPoly_norm (env : List Int) : ∀ e : PolyExpr, evalPoly env (norm e) = e.eval env
  | .const c => by
    unfold norm
    cases hz : intIsZero c with
    | true =>
      exact (intIsZero_eq c hz).symm
    | false =>
      change c * 1 + 0 = c
      rw [Int.mul_one, Int.add_zero]
  | .var i => by
    change 1 * (envGet env i * 1) + 0 = envGet env i
    rw [Int.mul_one, Int.one_mul, Int.add_zero]
  | .neg a => by
    change evalPoly env (negPoly (norm a)) = -(a.eval env)
    rw [evalPoly_negPoly, evalPoly_norm env a]
  | .add a b => by
    change evalPoly env (addPoly (norm a) (norm b)) = a.eval env + b.eval env
    rw [evalPoly_addPoly, evalPoly_norm env a, evalPoly_norm env b]
  | .sub a b => by
    change evalPoly env (addPoly (norm a) (negPoly (norm b))) = a.eval env - b.eval env
    rw [evalPoly_addPoly, evalPoly_negPoly, evalPoly_norm env a, evalPoly_norm env b, Int.sub_eq_add_neg]
  | .mul a b => by
    change evalPoly env (mulPoly (norm a) (norm b)) = a.eval env * b.eval env
    rw [evalPoly_mulPoly, evalPoly_norm env a, evalPoly_norm env b]

/-- Soundness bridge: equal canonical sparse normal forms imply equal integer evaluations. -/
theorem poly_eq_of_norm_eq (env : List Int) (e1 e2 : PolyExpr) (h : norm e1 = norm e2) :
    e1.eval env = e2.eval env := by
  rw [← evalPoly_norm env e1, ← evalPoly_norm env e2, h]

end DeadBranchCerts.IntPolyNorm

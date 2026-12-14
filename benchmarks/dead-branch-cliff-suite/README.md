# Exact-operator cliff suite for four classical algebraic and sexagesimal procedures

Near a discriminant fold, an optical caustic, a fixed-point precision floor or a vanishing chord difference, IEEE-754 `binary64` does not merely accumulate rounding noise; it silently flips the discrete topological answer — changing the number of real roots, crossing a mirror caustic, stalling above the required sexagesimal place or collapsing a small-angle chord to exact zero. Four classical medieval procedures avoid those failures because they compute over exact algebraic invariants, integer square roots or positional base-60 arithmetic rather than rounded floating-point intermediates.

This benchmark separates historical reconstruction from modern operator analysis, tests 4,000 deterministic near-cliff inputs alongside 1,000 well-conditioned controls against independent `binary64` solvers, verifies five-way byte-identical parity between zero-shared-code Python and C11 exact engines (with no `libm`, GMP or LAPACK dependency in the exact C11 oracle), and pairs the arithmetic with 29 self-contained Pure-`Init` Lean `4.36.0` theorems checked by `leanchecker --fresh`.

---

## Part 1: Historical reconstructions in their own terms

Each procedure below is stated first in the algebraic, geometric or sexagesimal vocabulary of its treatise, without retrofitting modern terminology such as derivatives, eigenvalues, Banach contractions or floating-point conditioning.

### 1. Sharaf al-Dīn al-Ṭūsī — *al-Muʿādalāt* (c. 1200)

In *Kitāb fī al-Muʿādalāt* (*Treatise on Equations*), Sharaf al-Dīn al-Ṭūsī classifies cubic equations by separating the cases that always possess a positive solution from those that depend on a bounding condition. For the equation

$$x^3 + d = b x \qquad (b, d > 0),$$

he asks how large the solid $b x - x^3$ can grow over positive magnitudes $x$. By finding the side $x_0$ where the expression reaches its greatest value — satisfying $3 x_0^2 = b$ — he obtains the maximum attainable surplus

$$M = b x_0 - x_0^3 = \frac{2 b}{3}\sqrt{\frac{b}{3}}.$$

Comparing the given constant $d$ against $M$ partitions the positive solutions without extracting a cubic radical:
- when $d < M$, the equation has two distinct positive solutions, one below $x_0$ and one above;
- when $d = M$, the two solutions coincide at $x_0$;
- when $d > M$, no positive solution exists.

Squaring the comparison $M \gtrless d$ eliminates the square root and yields the purely algebraic condition $4 b^3 - 27 d^2 \gtrless 0$.

- Primary corpus anchor: `03_mathematics/sharaf_al_din_al_tusi_d609h/al_muadilat_al_jabr_wa_al_handasa/02_critical_arabic_edition/roshdi_rashed_al_muadilat_1986/metadata.csv` (`sha256: 0851132f6fa6b813f413bd811e90d2d9b41fe130df4e577fd534ad547f943f95`).

### 2. Ibn al-Haytham — *Kitāb al-Manāẓir*, Book V (c. 1021)

In Book V of *Kitāb al-Manāẓir* (*Book of Optics*), al-Ḥasan ibn al-Haytham determines the reflection points on a spherical mirror for a given visible object $A$ and eye $B$ (the classical Alhazen problem). Because the reflected ray lies in the plane through $A$, $B$ and the centre $O$ of the sphere, the construction reduces to a circle of radius $R$ where the normal $OP$ at a reflection point $P$ must bisect the angle $\angle APB$. Ibn al-Haytham establishes six auxiliary geometric lemmas and locates $P$ as the intersection of the mirror circle with a rectangular hyperbola determined by $A$, $B$ and $O$; depending on the placement of eye and object relative to the boundary locus separating reflection regimes, the circle and hyperbola yield two or four real points of reflection (with tangency on the separating curve itself). Swapping $A$ and $B$ leaves the reflection locus unchanged.

- Primary corpus anchor: `04_optics_mechanics_chemistry/al_hasan_ibn_al_haytham_354_430h/kitab_al_manazir/kitab_al_manazir_maqalat_catalog.jsonl` (`sha256: 54602e03a089f580fdbff99596ccff7c2d7a478f9f1e1a54c8582bc8478b66a5`).

### 3. Jamshīd al-Kāshī — *Risālat al-Watar wa'l-Jayb* (1427)

In *Risālat al-Watar wa'l-Jayb* (*Treatise on the Chord and the Sine*), Ghiyāth al-Dīn Jamshīd al-Kāshī computes $\sin 1^\circ$ to nine sexagesimal places beyond the radius ($60$ parts; ten fractional sexagesimal places on a unit circle). Starting from the chord of $3^\circ$ — constructible via square roots from the regular pentagon ($72^\circ$) and hexagon ($60^\circ$) — he writes the triple-angle relation for the sine $X = 60 \sin 1^\circ$ in terms of $S = 60 \sin 3^\circ$ as

$$3 X - \frac{X^3}{900} = S \quad\Longleftrightarrow\quad X = \frac{900 S + X^3}{2700},$$

and extracts $X$ digit by digit in base 60 by substituting the accumulated sexagesimal partial sum into the cubic remainder and dividing by 45 (or equivalently $2700 = 45 \cdot 60$ in the scaled form). Under the unit-radius change of variable $X = 60 x$ and $S = 60 s$, the recurrence is algebraically conjugate to

$$x_{n+1} = \frac{s + 4 x_n^3}{3}.$$

His 1427 calculation reports $\operatorname{Sin} 1^\circ = 1;\,2,\,49,\,43,\,11,\,14,\,44,\,16,\,26,\,17$ in radius-60 sexagesimal parts (equivalently $0;\,1,\,2,\,49,\,43,\,11,\,14,\,44,\,16,\,26,\,17$ on the unit circle).

- Primary corpus anchor: `03_mathematics/ghiyath_al_din_al_kashi_d832h/miftah_al_hisab/02_critical_arabic_edition/al_kashi_miftah_al_hisab_demerdash_cairo_1969/metadata.csv` (`sha256: bcec4cdd0f0a078756f2b7d8fb9457c224de52837e61c7482601f5882edd2c27`).

### 4. Abū al-Rayḥān al-Bīrūnī — *al-Qānūn al-Masʿūdī* (c. 1030) and *Istikhrāj al-Awtār*

In Treatise III of *al-Qānūn al-Masʿūdī* (*The Masʿūdic Canon*) and in *Istikhrāj al-Awtār* (*Determination of Chords*), Abū al-Rayḥān al-Bīrūnī reduces the side of the inscribed regular nonagon ($2\sin 20^\circ$, or via the complementary triple-angle relation $x = 2\sin 10^\circ$, the chord of $20^\circ$ on a unit circle) to the cubic equation

$$x^3 + 1 = 3 x \qquad (x^3 - 3 x + 1 = 0),$$

showing that its positive root cannot be constructed by ruler and compass alone yet can be isolated and computed to high sexagesimal accuracy. Notice that this equation is a direct numerical specialisation of al-Ṭūsī's form $x^3 + d = b x$ with $b = 3$, $d = 1$ and algebraic surplus $4 b^3 - 27 d^2 = 81$. Alongside the cubic chord construction, al-Bīrūnī develops chord-bisection relations across *Istikhrāj al-Awtār* that compute the half-arc chord from exact squares and chords without subtracting nearly equal cosines when the arc becomes small.

- Primary corpus anchors:
  - `02_astronomy/abu_al_rayhan_al_biruni_362_440h/al_qanun_al_masudi/al_biruni_qanun_masudi.jsonl` (`sha256: 9b1a64b861902ba4498670603d46719f02433260f443ca73bf4fd0cc8d605bab`)
  - `03_mathematics/abu_al_rayhan_al_biruni_362_440h/istikhraj_al_awtar/al_biruni_istikhraj_al_awtar.jsonl` (`sha256: 435ddfce3ea793ae8e2afd54da263576b676f099fe0f1c137dbdebe04d884480`)

---

## Part 2: Exact-operator correspondence and near-cliff benchmark

Translated into modern exact-operator terms, the four procedures correspond to four failure boundaries of `binary64`:

1. **Al-Ṭūsī discriminant sign ($\Delta = 4 b^3 - 27 d^2$):** exact integer comparison over $0 < b, d < 2^{53}$ (so every input $(b, d)$ is represented with zero rounding error in `binary64`) vs. `binary64` Cardano $(b/3)^3 - (d/2)^2$, `binary64` expanded $4 b^3 - 27 d^2$ and `binary64` balanced $3\times 3$ companion-matrix Francis QR eigenvalues near the fold $|\Delta| \cdot 2^{51} < 4 b^3$.
2. **Ibn al-Haytham Weierstrass quartic root count ($Q(t) = 0$):** substituting the rational circle parametrisation $(x, y) = \left(\frac{1 - t^2}{1 + t^2}, \frac{2 t}{1 + t^2}\right)$ into the rectangular reflection hyperbola produces a degree-4 integer polynomial $Q(t)$. The Python oracle classifies its distinct real roots via an exact rational Sturm sequence; the independent C11 oracle classifies the same quartic via 1024-bit integer Sylvester/Rees invariants $(\Delta, P, D)$ with zero shared code. Both are tested against `binary64` $4\times 4$ companion-matrix Francis QR and `binary64` quartic discriminant invariants on 500 adjacent dyadic eye pairs (1,000 instances) straddling the exact caustic inside the unit disc.
3. **Al-Kāshī monotone sexagesimal contraction ($x_{n+1} = (s + 4 x_n^3)/3$):** exact interval arithmetic on the integer grid $M = 60^{15}$ with certified Lipschitz constant $L \le \frac{1}{64} < \frac{1}{60}$ on $[0, 1/16]$ (guaranteeing strictly more than one base-60 digit per step) vs. `binary64` al-Kāshī iteration and `binary64` `libm` $\sin(\arcsin(s)/3)$ at half-ULP resolution $\frac{1}{2}\cdot 60^{-10} \approx 8.27\times 10^{-19}$ (below the 53-bit significand floor of `binary64`).
4. **Al-Bīrūnī nonagon cubic and chord bisection:** exact Sturm isolation and integer bisection of $x^3 - 3 x + 1 = 0$ to $60^{-12}$, plus exact integer `isqrt` half-angle evaluation on 1,000 small-angle Pythagorean rational pairs $(p, q)$ with $q/p \in [5\times 10^4, 2\times 10^8]$, comparing naive `binary64` $\sqrt{(1 - \cos\theta)/2}$ (catastrophic subtraction cancellation) against rationalised `binary64` $\sin\theta / \sqrt{2(1 + \cos\theta)}$.

### Benchmark summary (4,000 near-cliff + 1,000 well-conditioned controls)

All inputs are exact `binary64` values (integers $< 2^{53}$, dyadic rationals or Pythagorean ratios) generated deterministically with no RNG seed (`preregistration.json` SHA-256 `43c0fc10713db7daf502e7123f9c17f54205b59a189a8ff2e41713779a8aed1e`). All C11 floating-point baselines compile with `-O2 -ffp-contract=off -lm` so fused multiply-add contraction cannot vary by architecture.

| Family | Regime ($N$) | Exact Python & C11 | `binary64` baseline | Cliff failures | Controls ($250$) | Exact McNemar Holm (7) | Exact Fisher Holm (7) |
|---|---|---|---|---:|---:|---:|---:|
| **1. Al-Ṭūsī** ($x^3 + d = bx$) | 900 tight nondeg + 100 exact fold (`1,000`) | `0 / 1,000` | Cardano $(b/3)^3 - (d/2)^2$ | `427 / 1,000` (`398 / 900` nondeg) | `0 / 250` | `8.656e-129` | `6.586e-154` |
| **1. Al-Ṭūsī** ($x^3 + d = bx$) | same `1,000` | `0 / 1,000` | Expanded $4b^3 - 27d^2$ | `375 / 1,000` (`350 / 900` nondeg) | `0 / 250` | `2.599e-113` | `6.468e-132` |
| **1. Al-Ṭūsī** ($x^3 + d = bx$) | same `1,000` | `0 / 1,000` | $3\times 3$ Companion Francis QR | `486 / 1,000` (`386 / 900` nondeg) | `0 / 250` | `2.503e-146` | `1.994e-180` |
| **2. Ibn al-Haytham** (mirror caustic) | 500 caustic-straddling pairs (`1,000`) | `0 / 1,000` | $4\times 4$ Companion Francis QR | `436 / 1,000` | `0 / 250` | `2.255e-131` | `9.526e-158` |
| **2. Ibn al-Haytham** (mirror caustic) | same `1,000` | `0 / 1,000` | Quartic invariants ($\Delta, P, D$) | `374 / 1,000` | `0 / 250` | `2.599e-113` | `8.400e-132` |
| **3. Al-Kāshī** (base-60 contraction) | $s = m\cdot 2^{-56}$, tol $\frac{1}{2}\cdot 60^{-10}$ (`1,000`) | `0 / 1,000` | `binary64` al-Kāshī iteration | `553 / 1,000` | `0 / 250` | `2.035e-166` | `4.308e-213` |
| **3. Al-Kāshī** (`libm` live check) | same `1,000` | `0 / 1,000` | `binary64` $\sin(\arcsin(s)/3)$ | `607 / 1,000` (live; gate $\ge 500$) | `0 / 250` | `1.883e-183` (raw) | — |
| **4. Al-Bīrūnī** (chord bisection) | $q/p \in [5\cdot 10^4, 2\cdot 10^8]$, rel $> 10^{-6}$ (`1,000`) | `0 / 1,000` | Naive $\sqrt{(1 - \cos\theta)/2}$ | `732 / 1,000` (`70` exact `0.0` collapses) | `0 / 250` | `3.099e-220` | `1.942e-317` |
| **4. Al-Bīrūnī** (modern control) | same `1,000`, rel $> 10^{-12}$ | `0 / 1,000` | Rationalised $\sin\theta / \sqrt{2(1+\cos\theta)}$ | `0 / 1,000` | `0 / 250` | — | — |

Every well-conditioned control across all four families (`1,000 / 1,000`) passes every baseline cleanly (`0` failures), confirming that the `binary64` implementations are correct away from the boundary cliffs. Every one of the seven platform-invariant algebraic Holm-Bonferroni comparisons rejects $\alpha = 10^{-30}$ by more than 80 orders of magnitude.

### Canonical $60^{-12}$ certifications

- **Al-Kāshī $\sin 1^\circ$:** certified on grid $60^{15}$ with interval width `2 / 60^15`:
  - Unit circle ($60^{-12}$): `0; 1, 2, 49, 43, 11, 14, 44, 16, 26, 18, 28, 49`
  - Radius-60 form ($60^{-11}$): `1; 2, 49, 43, 11, 14, 44, 16, 26, 18, 28, 49`
  - Decimal (21 digits): `0.017452406437283512819`
  - Comparison against al-Kāshī's 1427 hand value `1; 2, 49, 43, 11, 14, 44, 16, 26, 17`: the difference lies in `[1151137610, 1151137612] / 60^15`, i.e. $\approx 1.48 \cdot 60^{-10} \approx 2.45\times 10^{-18}$, which is smaller than a single `binary64` ULP at $\sin 1^\circ$ ($2^{-58} \approx 3.47\times 10^{-18}$, ratio $\approx 0.71$).
- **Al-Bīrūnī nonagon chord root ($x^3 - 3 x + 1 = 0$, $x_1 = 2\sin 10^\circ$):** exact Sturm sequence certifies `3` distinct real roots in `(-2, -1)`, `(0, 1)`, `(1, 2)` and discriminant $\Delta = 81$; exact bisection certifies $x_1$ to $60^{-12}$:
  - Unit circle ($60^{-12}$): `0; 20, 50, 16, 0, 45, 54, 27, 23, 46, 37, 4, 5`
  - Decimal (21 digits): `0.347296355333860697703`

### Zero-shared-code verification and Pure-`Init` Lean `4.36.0` certificates

- **Five-way exact byte parity:** `exact_oracle.py` (Python standard library `int`, `fractions.Fraction`, `math.isqrt`; AST-checked zero floats and zero bare `assert`s) and `exact_engine.c` (pure C11 stack-only 1024-bit signed integer arithmetic; zero `float`/`double`, zero `malloc`, zero GMP/LAPACK, linked without `-lm`) produce byte-identical exact output streams (`exact_stream_sha256 = a6c0cd8455a8e8e3be5f32c42117cb69b7d1f90540fbb071f10c37ab690966d3`) across all five execution configurations:
  1. `python3 -I -B`
  2. `python3 -I -O -B`
  3. `python3 -I -B -W error`
  4. C11 `-O2`
  5. C11 `-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer` (ASan + UBSan)
- **Strict mutation suite:** `test_suite.py` runs 22 assertion-free mutation and domain-guard tests across all three Python isolation modes (`-I -B`, `-I -O -B`, `-I -B -W error`).
- **Pure-`Init` Lean `4.36.0` package (`lean/`):** zero external packages (`lake-manifest.json` has `"packages": []`), zero `leanOptions`, zero `sorry`, zero `axiom`, zero `native_decide`, zero `Classical.choice`, zero `Quot.sound`. Every public theorem is checked by `lake build`, `lake env leanchecker --fresh DeadBranchCerts`, `lake env leanchecker --fresh VerifyAxioms`, and `lake env lean -DwarningAsError=true VerifyAxioms.lean` matched byte-for-byte against `lean/axiom_audit.log`.

| Lean module | Public theorems | Axiom footprint | What it certifies |
|---|---:|---|---|
| `DeadBranchCerts/IntPolyNorm.lean` | 1 | `[propext]` | Reflective sparse multivariate integer polynomial normaliser (`poly_eq_of_norm_eq`) |
| `DeadBranchCerts/TusiCubic.lean` | 7 | `[propext]` | Exact discriminant identity, scaled $\Delta = 4b^3 - 27d^2$ identity, non-existence of positive rational roots below the fold, fold uniqueness, critical surplus factorisation and global maximum bound |
| `DeadBranchCerts/HaythamMirror.lean` | 7 | `[propext]` | Reflection hyperbola from angle-bisector law, eye-object reciprocity, Weierstrass circle parametrisation and quartic pullback, double-root caustic factorisation and exact caustic tangency witness |
| `DeadBranchCerts/KashiContraction.lean` | 7 | `[propext]` | Unit and radius-60 difference identities, exact $X = 60 x$ conjugacy, strict contraction bounds on $[0, 1/16]$ ($L \le 1/64 < 1/60$) and $[0, 1/50]$, and monotone trapping |
| `DeadBranchCerts/BiruniNonagon.lean` | 7 | `3 []`, `4 [propext]` | Al-Ṭūsī specialisation ($\Delta = 81$), irrationality (no rational root), three isolating root brackets, sharp $60^{-3}$-scale bracket for $x_1$, rationalised chord-bisection identity and exact Pythagorean half-sine identity |
| **Total** | **29** | **`3 []`, `26 [propext]`** | **Strictly $\subseteq \{\text{propext}\}$; `leanchecker --fresh` exit code `0`** |

---

## Scope, novelty and limits

- **Historical priority (`N0`):** All four exact algorithms belong entirely to Sharaf al-Dīn al-Ṭūsī, Ibn al-Haytham, Jamshīd al-Kāshī and Abū al-Rayḥān al-Bīrūnī. The instability of `binary64` near multiple roots, caustics and small-angle subtractions belongs to classical floating-point conditioning theory.
- **What this folder adds (`N1`):** A self-contained, zero-dependency Python + C11 five-way exact-parity benchmark across 4,000 near-cliff instances and 1,000 controls, paired with a Pure-`Init` Lean `4.36.0` formal certificate package.
- **Limits:**
  1. The floating-point baselines test standard IEEE-754 `binary64`, not `binary128` or multi-precision floating point; widening the significand shifts the failure cliffs inward without eliminating them for unbounded algebraic inputs.
  2. In Family 3, the `libm` trigonometric baseline $\sin(\arcsin(s)/3)$ can vary by a few counts across C math library versions (`607 / 1,000` on glibc x86_64). For that reason, `certificate.json` (`payload_sha256 = db7aeae3a6bb355ea7dd4cfd3b264e03deffd8505af8c0157a7659ad25599c21`) byte-locks all seven algebraic IEEE-754 comparisons compiled under `-ffp-contract=off` and checks the `libm` trigonometric failure gate ($\ge 500 / 1,000$) live.
  3. In Family 4, the modern rationalised `binary64` formula $\sin\theta / \sqrt{2(1 + \cos\theta)}$ scores `0 / 1,000` failures even at relative error $10^{-12}$. That control is deliberate: it shows that the `732 / 1,000` failures come specifically from unguarded subtraction cancellation in $\sqrt{(1 - \cos\theta)/2}$, not from floating-point arithmetic generically.

---

## Reproduce

Run inside `benchmarks/dead-branch-cliff-suite/` on Linux x86_64 with Python 3, `gcc` and Lean `4.36.0` (`lean`, `lake`, `leanchecker`):

```bash
export CUDA_VISIBLE_DEVICES="" PYTHONDONTWRITEBYTECODE=1

# 1. Run 22 strict mutation and guard tests across all 3 Python isolation modes
for flags in "-I -B" "-I -O -B" "-I -B -W error"; do
  python3 $flags test_suite.py -v
done

# 2. Verify 5-way Python+C11 exact parity, ASan/UBSan, certificate.json byte parity,
#    and live Pure-Init Lean 4.36.0 lake build + leanchecker --fresh
python3 -I -B -W error run_benchmark.py --check --sanitize --five-way --live-lean --report-live

# 3. Verify SHA-256 manifest
sha256sum -c SHA256SUMS
```

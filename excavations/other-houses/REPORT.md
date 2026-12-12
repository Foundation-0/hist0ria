# Other Houses of Wisdom

Sources of knowledge that the Foundation-0 repositories had not yet drawn on, each tested on its own terms with exact arithmetic and then connected, where a real connection exists, to work already in the organisation.

**Status: exploration, 3 December 2026. Not reviewed by a person. Nothing here is claimed as new mathematics: every result is labelled `N0` (known, re-verified).**

## How to read this

Every statement carries one of four labels.

| Label | Meaning |
|---|---|
| **Computed** | Recomputed by `verify_other_houses.py` in this folder, in exact integer and rational arithmetic. |
| **Source-checked** | Found this session in a named source on the web by a separate fact-checking agent. The link is in the Sources section. |
| **Recalled** | From the author model's own knowledge. Not checked this session. |
| **Reading** | An interpretation offered here. Not a result. |

Each connection to existing work is one of these types.

| Type | Meaning |
|---|---|
| **Same object** | The computation lands on a value or object that is already in a Foundation-0 repository, in the named file. |
| **Instance** | The computation is an instance of a statement already verified in a repository. |
| **Same tool** | It uses the same criterion as a repository package. |
| **Reading** | A correspondence stated here but not run against the repository's code. |
| **Portal** | Nothing is linked yet. It is a lead. |

The verifier checks arithmetic only. It does not check who discovered what.

## How the sources were chosen

A scan counted the files mentioning each of about 190 scholars and centres of learning across 18 Foundation-0 repositories (cloned 3 December 2026) and the local expedition notes. The repositories already cover a great deal: the Baghdad polymaths, Archimedes, Brahmagupta, Mādhava, Pāṇini, Piṅgala, Qin Jiushao, Zu Chongzhi, Chokwe sona, Yoruba Ifá, Bamana divination, khipu, the Antikythera mechanism, the Maya Dresden Codex, Ramanujan, Leonardo, Mozart, Escher and others.

These had no mention in the public repositories, and are the ones taken up here: Hipparchus, Japanese temple geometry (wasan, sangaku), Seki Takakazu, Liu Hui, the Descartes–Soddy tangent-circle theorem and Apollonian packings, Dignāga, Charles Peirce, Emil Post, Nicole Oresme and the Merton calculators, the Babylonian Jupiter tablets, Shen Kuo, Zhu Zaiyu, al-Khalīl ibn Aḥmad, Sharaf al-Dīn al-Ṭūsī, Āryabhaṭa, and Plato's Divided Line.

## The five threads

### Thread 1. The invariant that survives every change of net

*Feeds: `continuum` (thesis, part I), `incentre-lattices`, `math0`.*

The continuum thesis says that what is real is "the invariant that survives every change of net". Three old sources give an exact, checkable case of that sentence, and they turn out to be about the same object.

**Hipparchus, 2nd century BCE.** Plutarch reports that Hipparchus counted 103,049 compound propositions that can be built from ten simple ones. The number went unexplained until 1994, when David Hough recognised it as the tenth little Schröder number: the number of ways to bracket a string of ten letters (Source-checked: Stanley 1997).

- Computed: 103,049 by three methods that share no code (a recurrence, a direct count of bracketings, and the Kirkman–Cayley count of polygon dissections).
- Computed: the same number counts all ways to cut an 11-sided polygon by non-crossing diagonals. Of these, 4,862 are full triangulations.
- Computed: Plutarch's second number is transmitted as 310,952. The value proposed for it, half the sum of the tenth and eleventh Schröder numbers, is 310,954. **The difference of 2 is real and is left as it stands.** (Source-checked: Habsieger, Kazarian and Lando 1998, as cited by Acerbi 2003.)
- Connection, **Instance**: `math0/results/oeis-a281000` proves that a certain sum equals the little Schröder numbers. Computed here: at n = 8 that sum is 103,049. Hipparchus's number is a term of a sequence on which math0 has a Lean-checked result.

**Japanese temple geometry, 1800.** A wooden tablet hung at a shrine in Tsuruoka in 1800 states that when a four-sided figure inscribed in a circle is cut by either diagonal, the two inscribed-circle radii add to the same total. The form for any number of sides was reported by Mikami in 1905; where it first arose is unresolved. (Source-checked: Uegaki 2001. This corrects my recollection, which placed the general theorem in the Edo period.)

- Computed: for inscribed polygons with 4 to 11 sides and rational coordinates, the sum of the inscribed-circle radii is identical for every triangulation. At 11 sides that is all 4,862 triangulations, the same 4,862 that sit inside Hipparchus's count.
- Computed: the reason is a cancellation. The total equals a sum taken over the polygon's outer sides only; every interior diagonal enters twice with opposite signs.
- Computed, as a control: the sum of *squared* radii does change with the triangulation (3,480 different values at 11 sides), so the test can tell an invariant from a non-invariant.
- Computed: in 8 inscribed quadrilaterals, the four incentres form a rectangle.
- Connection, **Reading**: here the "net" is the triangulation and the invariant is the radius sum. It belongs to the family the continuum periodic table calls opposing-pair conservation.
- Connection, **Same object**: the incentre is the founding construction of `incentre-lattices`.

**The Nine Chapters, China, with Liu Hui's commentary of 263 CE.** Problem 16 of chapter 9 asks for the diameter of the circle inscribed in a right triangle with sides 8 and 15, answers 6, and gives the rule: twice the product of the two short sides, divided by the sum of all three (Source-checked from the Chinese text).

- Computed: the rule agrees with "sum of the short sides minus the long side" on 315 right triangles.
- Computed: applied to the triangle in the incentre drawing (a square of side 2 with both diagonals), it gives an inscribed radius of √2 − 1 and places the dot at 2 − √2 from the centre.
- Connection, **Same object**: `incentre-lattices/research/1-mechanics.md` states "the dots sit at ±t eᵢ with t* = 2 − √2". The founding number of that repository is what this 2,000-year-old rule returns.

### Thread 2. Tangent circles, a quadratic form, and a wall found in 2023

*Feeds: `incentre-lattices` (radius ratios), `continuum/packages/pi-packing-covering-dichotomy`, `fractals`.*

**Descartes 1643; Yamaji Nushizumi 1751; Irisawa Shintarō Hiroatsu 1822; Soddy 1936.** Four mutually touching circles obey one quadratic equation in their curvatures. Yamaji stated a form of it in Japan in 1751. Soddy's "hexlet", a necklace of exactly six spheres around three touching spheres, was on a tablet dedicated to Samukawa Shrine in 1822, more than a century before Soddy. (All Source-checked.)

- Computed: the equation is a quadratic form with n + 1 positive directions and exactly 1 negative direction in every dimension n from 2 to 8. This is the signature the repositories certify with their inertia tools.
- Computed: for touching spheres packed as tightly as possible, the form reduces to (r + 1)² = 2n / (n + 1). At n = 2 this is 4/3 and at n = 3 it is 3/2. Recalled: these correspond to the triangular (0.155) and tetrahedral (0.225) radius-ratio limits of crystal chemistry. Connection, **Portal**: `incentre-lattices` reports a radius-ratio identity; whether its identity and this one are the same statement was not checked. *Update: checked in [transformed-fits](../transformed-fits/REPORT.md), case F8. The values agree for the triangle, tetrahedron and 5-cell rows.*
- Computed: the curvatures along a chain of spheres follow a two-term rule whose step matrix returns to the start after exactly six steps in three dimensions and never in two. In dimensions 2 to 2,000 the matrix can only have finite order in dimensions 2 and 3. An all-integer hexlet: fixed curvatures −1, 2, 3 and chain 2, 3, 5, 6, 5, 3.
- Reading: the six-sphere necklace closes in three dimensions and in no other. The argument (the turning angle has cosine 1/(n − 1), which is a rational fraction of a full turn only when n = 3) is derived in this report and is not machine-checked. I did not search for it in the literature.
- Connection, **Same tool**: the last step uses Niven's criterion, the same criterion `pi-packing-covering-dichotomy` is built on.

**Apollonian packings, and a conjecture that fell in 2023.** Filling the gaps between touching circles for ever gives a packing whose curvatures are all whole numbers. It was conjectured that every large enough number of the right remainder modulo 24 appears. Haag, Kertzer, Rickards and Stange proved this false (Annals of Mathematics, 2024).

- Computed before reading the paper: in eight packings, every curvature up to 100,000. Whole families are absent.

| Starting circles | Classes mod 24 | Squares n² | 2n² | 3n² | 6n² |
|---|---|---|---|---|---|
| (−1, 2, 2, 3) | 8 | none admissible | 112 of 112 | 90 of 91 | 65 of 65 |
| (−2, 3, 6, 7) | 8 | none admissible | **0 of 37** | 91 of 91 | 65 of 65 |
| (−3, 4, 12, 13) | 6 | 156 of 158 | **0 of 37** | 89 of 91 | **0 of 64** |
| (−3, 5, 8, 8) | 6 | **0 of 52** | 109 of 111 | 89 of 91 | **0 of 64** |
| (−4, 5, 20, 21) | 6 | 45 of 52 | **0 of 111** | **0 of 91** | 60 of 64 |
| (−4, 8, 9, 9) | 6 | 95 of 105 | 110 of 111 | **0 of 91** | **0 of 64** |
| (−5, 7, 18, 18) | 8 | none admissible | 36 of 37 | **0 of 91** | **0 of 65** |
| (−6, 11, 14, 15) | 8 | none admissible | **0 of 112** | **0 of 91** | **0 of 65** |

- Compared with the paper afterwards (Source-checked): its Theorem 1.6 says the (−3, 5, 8, 8) packing has no square curvatures, and its table gives that packing the missing families n² and 6n², and (−4, 5, 20, 21) the families 2n² and 3n². The table above agrees on all four. The paper also lists the type of (−1, 2, 2, 3) as showing no obstruction, and no whole family is absent from that row here. The other five rows were not compared with the paper.
- Scope: the counts are complete up to 100,000 and say nothing beyond it. The theorem for all sizes is the paper's.
- Connection, **Reading**: this is the kind of result the Aletheia method calls an obstruction that is itself a theorem. Connection, **Portal**: `fractals`.

### Thread 3. Making a slow sequence fast: Liu Hui, Seki, and al-Kāshī's own polygons

*Feeds: `bayt-al-hikma/veins-and-branches`, `cave-expedition/symbiosis/historical-operators`, `continuum` (subtractive selection).*

The repositories already certify al-Kāshī's computation of π from a polygon of 3 × 2²⁸ sides, and Mādhava's correction terms. Two more traditions attacked the same slow convergence.

**Liu Hui, 263 CE.** He computed the areas of the 96- and 192-sided polygons in a circle of radius 10 as 313 584/625 and 314 64/625, added 36/625, and obtained 3927/1250 (Source-checked from the Chinese text; a later check with a 3,072-sided polygon is mentioned there, and some attribute the passage to Zu Chongzhi).

- Computed: both of his figures are the true areas cut off at the 625ths place.
- Computed: their difference is 105/625. One third of it is 35/625; **he added 36/625.** The one-unit difference is left as it stands.
- Computed: adding a third of the difference to exact areas gives π with an error between 10⁻⁷ and 10⁻⁶, where the 192-sided polygon alone has an error between 10⁻⁴ and 10⁻³. His 3927/1250 has an error between 10⁻⁶ and 10⁻⁵.

**Seki Takakazu, published 1712.** From the perimeters of polygons with 2¹⁵, 2¹⁶ and 2¹⁷ sides he formed b + (b − a)(c − b) / ((b − a) − (c − b)) and reported 3.14159265359 "slightly less". This is the rule now named after Aitken, who published it in 1926 (Source-checked: Osada 2009).

- Computed: the rule is exact whenever the error shrinks by a fixed ratio, and it coincides with Liu Hui's one-third rule exactly when that ratio is 1/4.
- Computed: on those three polygons, the rule's error is between 10⁻¹⁹ and 10⁻¹⁸. The largest polygon alone has an error between 10⁻¹⁰ and 10⁻⁹.
- Computed, the transfer: **applied to al-Kāshī's last three polygons, the same rule gives an error between 10⁻³⁵ and 10⁻³⁴, where his largest polygon alone gives between 10⁻¹⁸ and 10⁻¹⁷.** One line of arithmetic from Edo Japan, used on the Samarkand data, doubles the number of correct digits.
- Connection, **Same object**: the polygon sequence is the one in `bayt-al-hikma/veins-and-branches`.
- Reading: all three accelerators (Liu Hui, Mādhava, Seki) cancel the leading error term by subtraction. That is the continuum thesis's "subtractive selection" in arithmetic form.

**Two smaller links into the Arabic programme.**

- Sharaf al-Dīn al-Ṭūsī (died about 1213) found that x²(a − x) is greatest at x = 2a/3. Computed: 4a³/27 − x²(a − x) = (x − 2a/3)²(x + a/3), and the sign of the discriminant matches his condition in 48 cases. Whether he used a derivative is disputed (Source-checked: Rashed for, Hogendijk 1989 against). Connection, **Portal**: Khayyām's cubics in `heritage-exact-operators`.
- al-Khalīl ibn Aḥmad (8th century) is credited with counting every possible Arabic word of 2 to 5 letters without repetition: 12,305,412 (Source-checked: al-Suyūṭī quoting Ḥamza al-Iṣfahānī). Computed: 756 + 19,656 + 491,400 + 11,793,600 = 12,305,412. The three-letter figure is garbled in the transmitted text; the total requires 19,656. Connection, **Portal**: denominators for the root inventory in `bayt-al-hikma/arabic-lexicon`. No occupancy figure is computed here, because that repository's own protocol requires hypotheses to be fixed before the data is inspected.

### Thread 4. How to know: Dignāga, Peirce, and the gates

*Feeds: `aletheia` (theory, section 7, prior work), `cave-expedition`.*

**Dignāga, about 500 CE.** His "wheel of reasons" lays out nine cases: a proposed sign of some property is found in all, none or some of the cases known to have the property, and in all, none or some of the cases known to lack it. Two of the nine are sound, two are contradictory, and five settle nothing (Source-checked: the standard table after Matilal, where the five are called "deviating").

- Computed: over every way of filling up to six example cases, the wheel is exactly this rule. Sound: the sign appears in no case lacking the property and in at least one case having it. Contradictory: the reverse. Everything else is unsettled. Cells 2 and 8 are sound, 4 and 6 contradictory.
- Connection, **Reading**: the two conditions for soundness are a negative control (the detector stays silent where the effect is absent) and a non-vacuity check (it fires at least once where the effect is present). Aletheia states these as Gates 3 and 6. The centre of the wheel, a sign seen in no example at all, matches what Aletheia labels `NOT_SHOWN`. This was not run against Aletheia's code.

**Charles Peirce, 1884–85.** With Joseph Jastrow he ran an experiment on small differences in sensation in which a shuffled pack of 25 cards decided the order of trials and a screen hid the operator from the subject. It is widely described as the first properly randomised experiment (Source-checked: the paper's own text; "first" rests on secondary sources).

- Connection, **Reading**: Aletheia's theory, section 7, lists its prior work (the principle of charity, mutation testing, holdout reuse and others). Dignāga's conditions and the Peirce–Jastrow design are earlier statements of the negative control and of randomisation. Whether to cite them there is the owner's decision.

**Plato, Republic 509d–511e.** The cave allegory is preceded by the Divided Line: cut a line in a ratio, then cut each part in the same ratio.

- Computed: the two middle segments come out equal for every ratio (144 ratios checked; the general identity is r/(1 + r)²). Source-checked: noted by Stocks in 1911; Plato does not state it.
- Connection, **Portal**: a small exact fact inside the text that `cave-expedition` takes its name from.

**Three cases where a transmitted number and a computed number disagree.** They are recorded, not repaired. *Update: the second study, [transformed-fits](../transformed-fits/REPORT.md), searches for the transformation behind each (cases F4, F3 and F1). It also found that the Shen Kuo row below needs correcting: in the text read there, the main text has 43, and the 52 stands in a small-print note that itself carries the variant 43.*

| Source | Transmitted | Computed | Note |
|---|---|---|---|
| Plutarch, second number of Hipparchus | 310,952 | 310,954 | Difference 2 |
| Shen Kuo, positions on a Go board (1088) | the word "ten thousand" written 52 times | 43 times fits 3³⁶¹; 52 overshoots by 35 orders of magnitude | Source-checked: old editions read 52, a modern collated text prints 43. My recollection was 43. |
| Liu Hui, correction to the 192-gon | 36/625 | 35/625 by the one-third rule | Difference 1 |

### Āryabhaṭa’s sine differences

**Computed.** Start at s₀ = 0, s₁ = 225. For a fixed divisor D set sₙ₊₁ = (2 − 1/D)sₙ − sₙ₋₁. Carry exact fractions, then round each cumulative value to the nearest integer with ties up. At D = 225 only seven entries match. The original certificate’s `best_single_divisor_in_200_to_260` covers the 121 **half-integers** only. Its 14 misses were incorrectly generalized to the continuum. The minimum over **all real D in [200, 260] is 11**. D = 1166/5 misses precisely entries 5 through 15.

To prove optimality put t = 1/D. Expanding the generating function 225z / ((1 − z)² + tz) gives sₙ = 225 Σⱼ (−t)ʲ binom(n+j,2j+1) for 0 ≤ j < n. For 2 ≤ n ≤ 24 the derivative starts negative and alternates. Consecutive magnitudes for j ≥ 1 have ratio

`((j+1)/j) t (n²−(j+1)²) / ((2j+3)(2j+2)) ≤ 2·572/(200·5·4) = 0.286.`

Thus sₙ increases with D. On each closed interval the left endpoint forces a miss if already high after rounding, the right if still low. The verifier checks these endpoint inequalities with fractions.

| D | High indices | Low indices | Forced misses |
|---|---|---|---:|
| 200 to 232.4 | — | 14–24 | 11 |
| 232.4 to 233 | 5–10 | 18, 21–24 | 11 |
| 233 to 233.1 | 5–13 | 22–24 | 12 |
| 233.1 to 260 | 5–15 | — | 11 |

**A different rounding stage.** The *Āryabhaṭīya* gives differences in I.12 and a rule in II.12. [Takao Hayashi, *Historia Mathematica* 24 (1997), §5 and Table 1, pp. 401–403](https://doi.org/10.1006/hmat.1997.2160) proposes a reconstruction. See the [article text](https://www.academia.edu/84604088/%C4%80ryabhaas_Rule_and_Table_for_Sine_Differences). With K₁ = J₁ = 225, compute Kᵢ₊₁ = Kᵢ − (225/3438)² Jᵢ and Jᵢ₊₁ = Jᵢ + Kᵢ₊₁ exactly. Separately sum the rounded K values. Entries 8 and 24 are 1720 and 3439, one high each. Lower the first difference rounded upward, K₆, by one. The resulting cumulative values reproduce **24/24** entries. This checks the integer output, allowing for differences in intermediate printed decimals.

**Historical authorship is unresolved.** Hayashi points out that lowering K₈ instead would also satisfy both anchors. The full table distinguishes these choices. The [threshold fit in F2](../transformed-fits/REPORT.md) describes the output without identifying how the table was made.

### Thread 5. One connective, and the 32 words of a sand divination

*Feeds: `cave-expedition/symbiosis/historical-operators`, `silic0n`.*

**Peirce 1880, Stamm 1911, Sheffer 1913, Post 1941.** In an 1880 manuscript, unprinted until 1933, Peirce showed that a single logical connective is enough to build all the others. In 1941 Emil Post classified every closed family of logical functions and gave the test for when a set generates everything: it must escape five families. (Source-checked; Stamm published before Sheffer.)

- Computed: all 65,535 non-empty sets of two-input connectives. Brute-force closure and Post's five-family test agree on every one. 64,800 sets are complete. Exactly two connectives are enough alone: NAND and NOR. There are 26 distinct closed families.
- Computed: AND with XOR generates exactly the 8 functions that send all-false to false; adding the constant "true" makes the set complete.
- Computed: one of Post's five families, the affine functions, has exactly 32 members on four inputs, with 1 of weight 0, 30 of weight 8 and 1 of weight 16.
- Connection, **Same object**: those 32 are the code already certified in `historical-operators` for Bamana sand divination (`bamana_rm14_codewords = 32`, weight enumerator 1 + 30x⁸ + x¹⁶). The Bamana figures are exactly one of the five walls in Post's test.
- Connection, **Portal**: the membership test used here is the binary Möbius transform, which `silic0n`'s description names. That repository holds only a README on `main`, so there is nothing to link to yet.

## Leads not yet computed

Everything in this section is **Recalled** unless marked, and none of it was computed. Each line gives a source, why it may matter, and the repository it would feed. *Update: the list is continued, at greater length, in the [atlas](../../atlas/README.md). The Jupiter rounding question below is settled in transformed-fits, case F7.*

**Sources whose records are data** (for `astr0`, which already mines a century of Harvard plates).

- Korean court astronomers recorded a new star on 11 March 1437. In 2017 it was identified, using a 1923 Harvard plate for the star's motion and Harvard plates showing outbursts in 1934, 1935 and 1942 (Source-checked: Shara et al., Nature 2017). This is the published precedent for the method of `plate-novae`.
- Babylonian, Chinese, Greek and Arab eclipse records from 720 BCE onward measure the slowing of the Earth's rotation: the day lengthens by about 1.8 milliseconds per century (Source-checked: Stephenson, Morrison and Hohenkerk 2016).
- Babylonian tablets of 350 to 50 BCE find Jupiter's displacement as the area of a trapezoid on a time–velocity graph (Source-checked: Ossendrijver 2016). Computed here: the area is 10;45 degrees, and the time to cover half of it is 28;15,42,0,44,58 days. The paper's modern value was read by the fact-checker as 28;15,42,0,48; computed here, that is the value obtained when the crossing velocity is cut at five sexagesimal places. A question for a careful reader of the paper, nothing more.
- A carbonised, unopened Herculaneum scroll was read by machine learning from X-ray scans; the 2023 Grand Prize was announced on 5 February 2024 for more than 2,000 characters, and a few hundred scrolls remain unopened (Source-checked: scrollprize.org). This is the cave-expedition premise, statistical inference reaching what the senses cannot, carried out on a library.

**Sources for the continuum thesis.**

- The thesis's first move, points replaced by overlapping regions, was argued by Peirce (his "synechism"), Whitehead, Brouwer and Hermann Weyl (*Das Kontinuum*, 1918) before the modern theory of locales. A prior-art note for `continuum/thesis`.
- Pierre Curie, 1894: an effect cannot be more symmetric than its causes; "it is dissymmetry that creates the phenomenon". The thesis's section on symmetry fracture.
- Carathéodory, 1909: the second law as a statement about which states can be reached, a geometric form of irreversibility. The thesis's section on irreversibility as geometry.
- Kelvin and Tait, 1867 onward: atoms as knotted vortices in a continuous medium, which began the tabulation of knots. The thesis's "knot in the continuum".
- D'Arcy Thompson, 1917: related living forms as coordinate transformations of one another. `vitruvian3d`, `bi0`.
- Robert Grosseteste's *De luce* (about 1225) has already been turned into a numerical model by others (Source-checked: Bower et al. 2014). A precedent for reading an old cosmology on its own terms.

**Sources for the mathematics and physics hubs.**

- Roger Boscovich, 1758: matter as point centres under one force law that alternates between attraction and repulsion. `point-charges`.
- Ettore Majorana, 1932: a spin state drawn as points on a sphere. `point-charges`, `relative-equilibria`.
- Oliver Heaviside's operational calculus, distrusted for decades. `ramanujan` (Mellin calculus).
- Grothendieck's *Esquisse d'un programme* (1984): curves over number fields drawn as simple graphs on surfaces. `math0`.
- Sophie Germain's manuscripts on Fermat's Last Theorem; Kovalevskaya's top.
- Ibn Munʿim and Ibn al-Bannāʾ (Marrakesh, 13th century): the arithmetic triangle and counting formulas. `bayt-al-hikma`.
- Tamil kolam and Vanuatu sand drawings: the single-line drawing rule already certified for Chokwe sona may hold in further traditions. `historical-operators`.

**A form-tagged control corpus for `bayt-al-hikma`.** Its README records that the verb-form study has no form-tagged control (`form_tagged_openiti_control_present: false`). Biblical Hebrew is a sister language with a fully tagged open corpus in which every verb carries its stem, the counterpart of the Arabic forms. The hypotheses would have to be fixed before the corpus is opened, as that repository's protocol requires. I have not opened it.

## What was run

```bash
python3 -I -B verify_other_houses.py --check      # recomputes everything, compares with the committed certificate
python3 -I -B test_verify_other_houses.py         # known answers and must-fail controls; silent on success
```

| Check | Result |
|---|---|
| Verifier, three interpreter modes (`-I -B`, `-I -O -B`, `-I -B -W error`) | PASS, identical output in all three; about 6 seconds each |
| Test suite, same three modes | Exit 0, no output; about 40 seconds each |
| `aletheia audit-check` at commit `5fd1a24` | PASS: 0 bare asserts, 0 CRLF, 0 safety findings |
| Curvature enumerator against a second, independent enumerator | Equal for all 8 packings up to 2,000 |

Not done: no Lean formalisation; `aletheia mutate` was not run; no person has reviewed this. The study was written before this repository existed and was moved here unchanged, apart from the notes marked *Update*. During testing, one expected value I had written from memory was wrong (a list that omitted 39); the independent enumerator settled it and now replaces it.

Files: `verify_other_houses.py` (verifier), `test_verify_other_houses.py` (tests), `other_houses_certificate.json` (results; payload SHA-256 `dab4cd2247b29c31d0f9ba2c5ada91d42de9fe2df74c0cf6d66f0841e9f820d3`).

## Sources

Found by the fact-checking agents on 3 December 2026.

- Stanley, "Hipparchus, Plutarch, Schröder, and Hough", Amer. Math. Monthly 104 (1997): https://math.mit.edu/~rstan/papers/hip.pdf
- Acerbi, "On the shoulders of Hipparchus", Arch. Hist. Exact Sci. 57 (2003): https://web.archive.org/web/20110721023220/http://stl.recherche.univ-lille3.fr/sitespersonnels/acerbi/acerbipub5.pdf
- Uegaki on the Japanese theorem, Bull. Fac. Educ. Mie Univ. 52 (2001): https://mie-u.repo.nii.ac.jp/records/3152
- Rectangle of incentres: https://www.cut-the-knot.org/Curriculum/Geometry/CyclicQuadrilateral.shtml
- Soddy's hexlet and the 1822 tablet: https://en.wikipedia.org/wiki/Soddy%27s_hexlet
- Yamaji 1751: https://koreascience.kr/article/JAKO198411921896693.pdf and https://en.wikipedia.org/wiki/Descartes%27s_theorem
- Osada on Seki's acceleration, RIMS Kôkyûroku 1625 (2009): https://www.kurims.kyoto-u.ac.jp/~kyodo/kokyuroku/contents/pdf/1625-19.pdf
- Haag, Kertzer, Rickards, Stange, Annals of Math. 200 (2024): https://arxiv.org/abs/2307.02749
- Stocks, "The Divided Line of Plato Rep. VI", Classical Quarterly 5 (1911): https://www.cambridge.org/core/journals/classical-quarterly/article/divided-line-of-plato-rep-vi/54F8B8C4CF41E71628C3F767A94448FC
- Nine Chapters, Chinese text (Liu Hui's π; problem 9.16): https://zh.wikisource.org/wiki/九章算術
- Liu Hui's π algorithm: https://en.wikipedia.org/wiki/Liu_Hui%27s_%CF%80_algorithm
- Hetucakra: https://en.wikipedia.org/wiki/Hetucakra and https://plato.stanford.edu/entries/logic-india/
- Shen Kuo, Dream Pool Essays, chapter 18: https://zh.wikisource.org/wiki/夢溪筆談/卷18
- Zhu Zaiyu, Lülü jingyi: https://zh.wikisource.org/wiki/律呂精義/內篇卷一
- Āryabhaṭa's sine table: https://en.wikipedia.org/wiki/Āryabhaṭa%27s_sine_table
- al-Suyūṭī, al-Muzhir: https://ar.wikisource.org/wiki/المزهر/النوع_الأول
- Sharaf al-Dīn al-Ṭūsī: https://arxiv.org/abs/2201.13282 and Hogendijk, Historia Mathematica 16 (1989), doi:10.1016/0315-0860(89)90099-2
- Peirce's one-connective manuscript: https://iep.utm.edu/sheffers/ and https://en.wikipedia.org/wiki/Sheffer_stroke
- Peirce and Jastrow 1885: https://psychclassics.yorku.ca/Peirce/small-diffs.htm
- Post's lattice: https://en.wikipedia.org/wiki/Post%27s_lattice
- Ossendrijver, Science 351 (2016): https://userpage.fu-berlin.de/ossendrijver/ossendrijver-2016-science-all.pdf
- Stephenson, Morrison, Hohenkerk, Proc. R. Soc. A 472 (2016): https://pmc.ncbi.nlm.nih.gov/articles/PMC5247521/
- Shara et al., Nature 548 (2017): https://arxiv.org/abs/1704.00086
- Vesuvius Challenge: https://scrollprize.org/grandprize
- Bower et al., Proc. R. Soc. A 470 (2014): https://arxiv.org/abs/1403.0769

# Transformed fits

Where a number handed down in a source disagrees with the number computed today, this study searches a declared set of transformations for one that makes them agree before the mismatch is accepted. It applies Aletheia's Law 2b (the transformational steelman) to eight cases.

**Status: exploration, 3 December 2026. Not reviewed by a person. Every result is labelled `N0`: nothing here is claimed as new. Prior work was searched only where a line says so.**

## The short version

| Case | The mismatch | What the search found | Law 2b gate |
|---|---|---|---|
| F1 Liu Hui, 263 | He adds 36/625 where one third of his difference is 35/625; his working figures differ from true values in their last digits | **Resolved.** One rounding convention regenerates all seven of his working figures. The 36 is his result rounded to hundredths, written back as a fraction. | Certified, twice |
| F2 Āryabhaṭa, 499 | Five of his 24 sines are off by one; his rule does not regenerate his table | **Table: one rule fits all 22 free entries.** Rule: exact once the divisor is corrected, as Nīlakaṇṭha's school already did. | Certified, twice |
| F3 Shen Kuo, 1088 | "52" where 43 fits; three long figures are not powers of three | **One figure is a single dropped character.** Two are corrupt with no simple cause. The 52 is contradicted by the same note. | Not submitted |
| F4 Plutarch on Hipparchus | 310,952 where the model gives 310,954 | Two candidates; **one is the published explanation**, the other fits exactly but is rejected in the literature | Not submitted |
| F5 Plimpton 322 | Six cells differ from the generating rule | **Five are single-step slips** (one wedge, a square, a half, two merged places). One has no explanation in the set tried. | Not submitted |
| F6 Jing Fang, 1st century BCE | 176,776 where the exact value is 176,777 and a fraction | **One convention out of 26 gives it**, and predicts four more figures that can be checked. *Update: checked against the source; one of the four is right. Withdrawn.* | Not submitted |
| F7 A 2016 paper on Babylonian tablets | Printed crossing time differs from the exact one in the fifth place | **Resolved.** The velocity was cut at the place the paper prints it. | Certified |
| F8 A lead left open in the first study | Is the tangent-sphere identity the same as the radius-ratio identity in `incentre-lattices`? | **Yes for the simplex rows.** The values agree to the four places printed. | Not applicable |

## How to read this

- **Computed** means recomputed by `verify_transformed_fits.py` in exact arithmetic.
- **Source-checked** means a fact-checking agent read it in the named source on 3 December 2026. Links are at the end.
- **Recalled** means from the author model's memory, not read this session.
- The verifier checks arithmetic only. Every transmitted figure is typed into it by hand, and the certificate records where each came from.
- "Certified" means Aletheia's gate (`aletheia.gates_v2.certify_transformational_steelman`, commit `5fd1a24`) accepted the record. The gate checks that the counts satisfy its guards; the verifier recomputes the counts.

## F1. Liu Hui's working figures and his 36

**What the text says (source-checked).** For a circle of radius 10 *cun* (one million *hu*), Liu Hui doubles from the hexagon and states, at each step, the squared side in square *hu*:

| Polygon | His squared side | Quarter of the previous one, as he states it |
|---|---|---|
| 12 sides | 267,949,193,445 | |
| 24 sides | 68,148,349,466 | 66,987,298,361 |
| 48 sides | 17,110,278,813 | 17,037,087,366 |
| 96 sides | 4,282,154,012 | 4,277,569,703 |

He writes "the remaining fraction is discarded" nine times. He then gives the sides 1.30806 and 0.65438 *cun*, the areas 313 584/625 and 314 64/625, their difference 105/625, adds 36/625, and states the area of the circle as 314 4/25.

**The first mismatch.** His 12-gon figure is not the true value: the true squared side, cut off, is 267,949,192,431. The last four digits differ.

**Computed: the replay.** His doubling step is: quarter the squared side; take the long leg by square root; subtract it from the radius; square that; add the quarter back. Twelve ways of keeping remainders were tried (zero to five decimal places of a *hu*, cut off or rounded). **Exactly one regenerates all seven figures in the table: keep the long leg to one decimal place of a *hu* and cut off every remainder.** The text itself says that below the *hu* one further place is kept, with ten as its denominator, and gives "two fifths of a *hu*" (source-checked). The differing digits are the trace of his procedure, not a mistake.

**Computed: the held-out test.** Choosing the convention with all seven figures in view proves less than it seems. So the convention is fixed on the first figure alone, and the five figures that follow are predictions. Four conventions fit the first figure. One of the four reproduces all five that follow; no other convention matches even one of them. As a control, the same search was run on 12 tables that should not fit: each of the five figures moved by one unit in its last place, and the true values cut off or rounded. It fitted none. In the gate record the fit counts two free choices against three constraints, because two of the five held-out figures are quarters of a figure already counted.

**The second mismatch.** One third of 105/625 is 35/625. He adds 36/625.

**Computed: three transformations.**

- **A. He fixed the result in decimals.** 314 64/625 plus 35/625 is 314.1584. Rounded to hundredths it is 314.16, which is exactly his 314 4/25, and 314.16 minus his 192-gon area is exactly 36/625. The 36 is not a separate datum; it is the rounded result written back in 625ths. The true area and the one-third rule on unrounded areas both round to 314.16 as well. Control: of the 30 other proper fractions with denominator up to 10, none gives 314.16. (With denominators up to 12, one more does, 4/11; the test suite checks that this is noticed.)
- **B.** The true gap between the circle and his printed 192-gon area is between 35.5 and 36.5 parts of 625. So 36 is also simply the right whole number.
- **C.** A geometric tail with the ratio measured at the 12-, 24- and 48-gon gives 36; measured at any later stage it gives 35. One edition reads "taking the area of the 12-gon as the rate", another "the 192-gon" (source-checked), so the text may or may not support this.

A and B need no free choice. They do not exclude each other.

In the gate record, A counts no free choice and one constraint. The rounding unit is the one his stated result is written in, and his added term and his stated area are tied by his own sum, so they count once. The 30 other fractions are the control.

## F2. Āryabhaṭa's sine table and his rule

**The mismatch (computed; the same five are listed by Yano 2019, source-checked).** Against the true values rounded to the nearest whole number, entries 6 and 7 (1315, 1520) are one too small and entries 16, 17 and 18 (2978, 3084, 3177) are one too large.

**Computed: the table.**

- All 11 entries above 45° are the true value rounded *up*. Ordinary rounding fails at exactly 16, 17 and 18, which are the three whose fractions are below one half.
- Read the entries above 45° as versed sines (radius minus sine, a quantity the same text tabulates). Then **one rule reproduces all 22 entries that geometry does not fix: count a fraction as a unit only when it is at least a threshold lying between 0.7022 and 0.7205.** No single threshold works if every entry is treated as a sine.
- Control: changing any one entry by one unit breaks the rule, except the two entries that sit at the edges of the window (2 of 22). Put the other way, 20 of the 22 entries are forced by the other 21 when left out. The gate record counts those 20 as constraints, against two free choices: the threshold, and the switch to versed sines above 45°.
- A second account: build the table from 3438 and 1719 by half-arcs and complements in whole numbers. Of 18 procedures tried, the best (the half-chord formula, half-arcs to nearest, complements rounded up) gives 22 of 24 and misses entries 6 and 7; the runner-up gives 20. No procedure in the set regenerates the *correctly* rounded table (best 21), so the table is nearer to this construction than a correct table would be.

**Computed: the rule.** Read literally, with divisor 225, the rule regenerates at most 7 of the 24 entries under every rounding tried. With the divisor 1 / (2(1 − cos 3.75°)), which lies between 233;31 and 233;32, it is an exact identity: the second difference of the sines is the sine times a constant. Along the recurrence the quantity s(n)² − s(n+1)·s(n−1) stays fixed, which is to say the rule is a rotation.

**Prior work (source-checked).** Nīlakaṇṭha's *Tantrasaṅgraha* gives the divisor as 233½ and its commentator as 233;32 (Gupta 1972). Hayashi (1997) reads the rule after Nīlakaṇṭha and is cited by Yano as explaining the five values by "successive approximation". **I could not obtain Hayashi's paper.** If his reading regenerates all 24 entries, it is the better account and the threshold rule above is a description of its output. That comparison is the first thing to do next.

**Open.** No rounding convention I know of has a threshold near 0.71. The window excludes one half, two thirds, 0.7 and three quarters, and contains 43/60.

## F3. Shen Kuo's Go count

**What the text says (source-checked, Chinese Wikisource).** The main text reads 43. The small-print note opens with 52, carries a recorded variant 43, and later says "multiply by ten thousand 43 times". The first study reported 52 as the transmitted reading; that is true of the note only.

**Computed.**

- Of seven figures in the passage, four are exact powers of three (boards of 2, 3, 4 and 5 lines).
- The figure for one row of 19 is short by exactly 100,000,000: **one character, a single "one", is missing.**
- The figures for 36 points and for two rows agree with the exact values in their first 10 digits and not after. Both are even, so neither can be any product of position counts. No single-step slip in the set tried explains them.
- His "quickest" procedure (square the row figure, cube, cube, multiply once more) reaches 3³⁶¹ in six multiplications. **Six is the fewest possible for the exponent 19.** He says "only five", counting from the squared figure he has just given.
- The search did find fits for 52: a board of 21 lines, or 23 rows of 19. **The text rules both out.** This is what Law 2b's guard against one free choice per datum is for.

## F4. Plutarch's second number

**What the text says (source-checked, Perseus).** Both numbers are written out in words. Both passages give 310,952. One passage has 103,049 and the edition read prints 101,049 in the other.

**Computed.** The model value 310,954 is the number of ways to bracket a negation sign followed by ten letters so that the negation governs exactly one constituent; brute force agrees with the formula up to six letters. Ten other counting rules were tried; none comes within one numeral letter of 310,952.

- **Candidate A:** a copyist read the numeral letter for 4 as short for the word "two". **This is the published explanation** (Netz, reported by Acerbi 2003, source-checked).
- **Candidate B:** leave out the string with no brackets at all, which has two readings under the model. That gives exactly 310,952. **Acerbi considers removing two cases and rejects it** on the ground that Stoic logic does not allow it. Counting the two readings once gives 310,953, which is also one letter away.

Neither is certified. Nothing else in the text can tell them apart.

## F5. Plimpton 322

**The tablet's figures here are recalled, not read from a transliteration.** Computed: the 15 rows regenerate from the standard generating pairs. Of 30 cells in the two side columns, 4 differ; two cells checked in the first column differ.

| Cell | Tablet | Expected | Slip |
|---|---|---|---|
| Row 9, short side | 9,1 | 8,1 | one wedge |
| Row 13, short side | 7,12,1 | 2,41 | the square was written |
| Row 15, diagonal | 53 | 1,46 | half was written |
| Row 2, first column | …14,56,15 | …14,50,6,15 | two places written as one |
| Row 8, first column | …33,59,3,45 | …33,45,14,3,45 | two places written as one |
| Row 2, diagonal | 3,12,1 | 1,20,25 | **none found** among sums, differences and products of the row's own quantities |

## F6. Jing Fang's 53rd pitch

**The transmitted figure is recalled.** Computed: after 53 steps of two thirds or four thirds from 177,147 the exact length is 2⁸⁴/3⁴², whole part 176,777. Of 26 ways to keep remainders, one gives 176,776: lengths kept in 27ths and cut off at each step. If that is right, four other steps must read one less than the exact value: step 29 (90,816), step 52 (132,582), step 56 (104,756) and step 57 (139,675). The *Hou Han shu* lists all sixty; that is the test.

*Update, 3 December 2026: the test was run and the candidate failed.* The source confirms 176,776. Of the four further figures, the source has 132,582 as predicted; 90,817 where 90,816 was predicted; 139,670 in the number column and 139,674 in the string column where 139,675 was predicted; and 104,756 in the number column but 104,757 in the string column. No single convention in a wider family of 41 reproduces the table (best 45 of 60). The candidate is withdrawn; the sentence above is left as written. The full table and the checks are in `excavations/jing-fang-table` (pull request 4).

## F7. A modern rounding

Source-checked in the first study: Ossendrijver (2016) prints the crossing velocity as 0;10,49,20,44,58,… and the crossing time as 28;15,42,0,48,…. Computed: the exact time is 28;15,42,0,44,58,33,…; the printed one is what results when the velocity is cut at the five places printed. Cutting at any of ten other places does not give it. Nothing in the paper's argument depends on this digit.

## F8. A lead closed

The first study left open whether the tangent-sphere identity for n+1 equal spheres, (n+1)(r+1)² = 2n, is the radius-ratio identity of `incentre-lattices`. Computed: it gives 0.1547, 0.2247 and 0.2649 for n = 2, 3, 4, the values printed in `research/2-chemistry.md` for the triangle, tetrahedron and 5-cell. Also (r+1)² = 2 − 2/(n+1) exactly, so the ratio climbs to √2 − 1, the value in that table's square and cube rows. For balls at the corners of a cube the hole equals the ball only in dimension 4, and for the checkerboard lattice only in dimension 8.

## What the eight cases teach

1. **The last digits carry the procedure.** Liu Hui's working figures, Āryabhaṭa's five entries and the paper's fifth place all looked like errors and were signatures.
2. **A fit is not an explanation.** The search found a 21-line Go board and an exclusion rule for Plutarch. The first is ruled out by the text and the second by the literature.
3. **Read the source before fitting.** Three of the transmitted figures used in the first study were not what the source says.

## Corrections

- **3 December 2026, after first publication.** Three gate records counted more constraints than the evidence supports. The Liu Hui working-figures record counted all seven figures, though the convention had been chosen with all seven in view; it now uses the held-out test above (three constraints). The Liu Hui added-term record counted four checks as four constraints; two were the same transmitted fact and two were facts about π, not about the text. It now counts one. The Āryabhaṭa table record counted all 22 entries; it now counts the 20 that the others force. All five records still pass the gate. No finding changed.

## Limits

- The seven transformation families of Law 2b were written for operators. Filing a rounding convention under "order and domain" or a change of notation under "chart" is my reading of them.
- F5 and F6 rest on recalled figures.
- The Āryabhaṭa rule record certifies a statement about a formula: with the corrected divisor the rule is an identity. Its 138 "constraints" are test instances of that identity, not transmitted figures, and any number of instances would pass.
- No Lean formalisation. No mutation-testing run.

## What was run

```bash
python3 -I -B verify_transformed_fits.py --check
python3 -I -B test_verify_transformed_fits.py
PYTHONPATH=/path/to/aletheia python3 -B run_law2b_gate.py
```

| Check | Result |
|---|---|
| Verifier, three interpreter modes | PASS, identical output |
| Tests, three interpreter modes | Exit 0, no output |
| Law 2b gate at Aletheia `5fd1a24` | Five records `CERTIFIED_TRANSFORMED_EXACT` |

## Sources

Read by fact-checking agents on 3 December 2026.

- Shen Kuo, chapter 18: https://zh.wikisource.org/wiki/夢溪筆談/卷18
- Liu Hui on the circle-field rule: https://zh.wikisource.org/wiki/九章算術 and https://zh.wikisource.org/wiki/九章算術_(四部叢刊本)/卷第一
- Plutarch, Greek text: https://raw.githubusercontent.com/PerseusDL/canonical-greekLit/master/data/tlg0007/tlg112/tlg0007.tlg112.perseus-grc2.xml and https://raw.githubusercontent.com/PerseusDL/canonical-greekLit/master/data/tlg0007/tlg136/tlg0007.tlg136.perseus-grc2.xml
- Acerbi, "On the shoulders of Hipparchus" (2003): https://web.archive.org/web/20110721023220/http://stl.recherche.univ-lille3.fr/sitespersonnels/acerbi/acerbipub5.pdf
- Āryabhaṭīya, Sanskrit: https://sa.wikisource.org/wiki/ARYABHATIYA_OF_ARYABHATA ; Clark's translation (1930): https://archive.org/details/The_Aryabhatiya_of_Aryabhata_Clark_1930
- Gupta, Indian J. Hist. Sci. 7 (1972): https://web.archive.org/web/20200825161426/https://insa.nic.in/writereaddata/UpLoadedFiles/IJHS/Vol07_2_1_RCGupta.pdf
- Yano, Hist. Sci. South Asia 7 (2019): https://journals.library.ualberta.ca/hssa/index.php/hssa/article/download/43/93/
- Review of Hayashi (1997), the paper itself not obtained: https://zbmath.org/1121604
- Ossendrijver, Science 351 (2016): https://userpage.fu-berlin.de/ossendrijver/ossendrijver-2016-science-all.pdf

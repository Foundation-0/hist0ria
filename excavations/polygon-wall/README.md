# The polygon wall

Where a fixed working unit stops the doubling of inscribed polygons, and where two old computations stop.

**Status: exploration. Written by an AI agent. Not reviewed by a person. Novelty `N0`: nothing here is claimed as new, and no prior-art search was made.**

```bash
python3 -I -B excavations/polygon-wall/verify_polygon_wall.py --check
python3 -I -B excavations/polygon-wall/test_verify_polygon_wall.py
```

The first prints one `PASS POLYGON_WALL` line. The second prints nothing. Standard library only, whole numbers and exact fractions, no floating point, under a second.

## Labels

| Label | Meaning |
|---|---|
| **Computed** | Recomputed by `verify_polygon_wall.py`. |
| **Source-checked** | Read in the named source on 3 December 2026. |
| **Recalled** | From the author's memory. Not checked. |
| **Reading** | An interpretation. Not a result. |

## The finding

Liu Hui (263) computes the squared side of each inscribed polygon in whole *hu*, with the radius one *chi* = 1,000,000 *hu*, and writes "remainders discarded" after each figure (Source-checked). Each doubling adds to a quarter of the squared side the square of a short leg, and that addition shrinks about sixteenfold per step.

- **Computed.** Under the remainder convention that reproduces his seven working figures, the addition is 1,122 square *hu* going into the 768-gon, 70 into the 1536-gon, 4 into the 3072-gon, and 0 into the 6144-gon. The true addition into the 6144-gon is 0.27 square *hu*. From there the squared side is exactly a quarter of the one before: the chord halves, the perimeter stops growing, and no further polygon carries new information.
- **Computed.** All ten conventions in the declared family that keep at least one decimal place put the first discarded addition at the 6144-gon. So the last polygon that Liu Hui's unit resolves is the 3072-gon.
- **Source-checked.** The last polygon his text names is the 3072-gon: "find the side of the 1536-gon, obtain the area of the 3072-gon, trim its small fractions, and the number is again as it should be".

Zu Chongzhi's method is lost. The Book of Sui gives his unit and his bounds: "taking the diameter as one hundred million for one *zhang*", π between 3.1415926 and 3.1415927 (Source-checked).

- **Computed.** With that unit (radius 50,000,000) the last polygon resolved is the 24576-gon.
- **Computed.** Under Liu Hui's inequality, area of the 2n-gon < circle < that area plus its gain over the n-gon, the lower bound 3.1415926 is first reached by the area of the 24576-gon and the upper bound 3.1415927 first closes with the area of the 49152-gon. The area of a 2n-gon uses the side of the n-gon, so the largest polygon whose side is needed is the 24576-gon.

**The last polygon each computation reaches, or needs, is the last one its stated unit can resolve.**

| | Unit | Last polygon resolved (Computed) | Last polygon in the source |
|---|---|---|---|
| Liu Hui | radius 10⁶ | 3072 | 3072 (Source-checked) |
| Zu Chongzhi | diameter 10⁸ | 24576 | 24576 is the largest side his bounds need (Computed); that he used Liu Hui's inequality is the usual reconstruction (Recalled) |

## The same wall elsewhere in the organisation

`bayt-al-hikma/heritage-exact-operators` proves, for al-Kāshī's chord doubling, that the subtraction loses 2k + 2 bits at chord scale 2⁻ᵏ, so 53-bit floating point collapses at k = 26 (`kashi_cancellation_bit_loss_wall`; read in that package's report, the Lean file was not rebuilt here).

- **Computed.** For a radius of 2⁵³ units this program's last resolved polygon has 6 × 2²⁶ sides. Its chord is 2π / (6 × 2²⁶), about 2⁻²⁵·⁹. That is the k = 26 of the theorem, reached by a different route: an exact doubling replay with no bit counting.
- **By hand, from the theorem's statement.** 2k + 2 first exceeds the 19.9 bits of 10⁶ at k = 9, and the polygon with chord nearest 2⁻⁹ is the 3072-gon. It first exceeds the 25.6 bits of 5 × 10⁷ at k = 12, and the polygon with chord nearest 2⁻¹² is the 24576-gon.

So a theorem written for al-Kāshī and IEEE-754 gives the last polygon of two Chinese computations made more than nine hundred years before him. In the four-part form `aletheia/prompts/synthesizer.md` asks for:

1. **Objects.** A fixed-radix accumulator holding a squared chord in whole units, on both sides.
2. **Map.** The radius in units. `last_resolved(radius)` runs for any radius.
3. **Closure defect.** Zero at the level of polygons for radius 10⁶, 5 × 10⁷ and 2⁵³. The two definitions of the wall (bits lost against bits held; addition below one unit) differ by half a bit.
4. **Transfer.** The wall follows n ≈ π√(r/2). Computed: for r = 10⁴ to 10¹⁶ and for 2⁵³ the last resolved polygon lies within one doubling above that value. By hand: the polygon's shortfall is π²/(6n²) of the whole, which at the wall is about 1/(3r), one third of a unit of the radius. The wall is where the method's own error meets the unit.

## A second result: the 3072-gon check needs a finer side

- **Computed.** The replay reproduces the two sides Liu Hui states (130,806 and 65,438 *hu*, remainders discarded) and both areas (313 584/625 and 314 64/625 square *cun*).
- **Computed.** One *hu* of side of the 1536-gon is 48/625 square *cun* of area of the 3072-gon. Whole-*hu* sides give 314 70/625 or 314 118/625. Neither is within half of 1/25 of the 314 4/25 the text says the check returns. With whole-*hu* sides the areas peak at 314 94/625 (768-gon and 1536-gon) and then fall.
- **Computed.** With the side kept to a tenth of a *hu*, 4090.6, the area is 314.158, which trims to 314 4/25.

So the check the text describes cannot have been made with the whole-*hu* sides of the 96-gon stage. It needs one more place, the place his long legs are kept to. **Reading:** the sentence is in the conditional ("one should find"), and whether Liu Hui or a later hand wrote this passage is debated (Recalled); this result bears on that question and does not settle it.

## What this does not show

- **No claim about intent.** It is not shown that either author knew of the wall or stopped because of it. A unit chosen to match the accuracy wanted puts the wall near the last polygon needed, whoever chooses it.
- **Zu Chongzhi's accumulator is assumed.** His working is lost. The computation assumes squared sides in whole units as in Liu Hui's text, and reads "one hundred million" as 10⁸.
- **Not submitted to the Law 2b gate.** There are two matches and the definition of the wall was fixed after the first was seen. A different definition, the long leg no longer distinguishable from the radius at one decimal place, puts Liu Hui's wall at the 12288-gon. The polygons come one per doubling, so a chance match within two doublings either way has odds of about one in five each.
- **Errors do not pile up.** The replayed squared sides differ from the true ones by 1014, 2045, 1561, 490, 216, 64, 18, 4 and 0 square *hu* from the 12-gon to the 3072-gon (Computed): each step quarters the error it inherits.

## Sources

- Liu Hui, commentary on the *Nine Chapters*, circle-field rule: https://zh.wikisource.org/wiki/九章算術
- Book of Sui, chapter 16: https://zh.wikisource.org/wiki/隋書/卷16
- `Foundation-0/bayt-al-hikma`, `heritage-exact-operators/REPORT.md`, section on the chord-doubling wall, read at commit `a66b43d`.
- The working convention comes from `excavations/transformed-fits` in pull request 1 of this repository.

## Files

| File | What it is |
|---|---|
| `verify_polygon_wall.py` | The computation and eight must-fail controls. `--check`, `--json`, `--write`. |
| `test_verify_polygon_wall.py` | Known answers, nine further controls, and the three interpreter modes. |
| `polygon_wall_certificate.json` | The results, with a SHA-256 digest. |

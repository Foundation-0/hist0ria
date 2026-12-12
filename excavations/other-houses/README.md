# Other Houses of Wisdom

Fourteen exact checks on historical sources that the Foundation-0 repositories had not yet drawn on, with the points where each one meets work already in the organisation.

**Status: exploration, 3 December 2026. Not reviewed by a person. Every result is `N0`: known mathematics, re-verified.**

This is the first study in this repository. The mismatches it records are taken up in [transformed-fits](../transformed-fits/REPORT.md), and its list of leads is continued in the [atlas](../../atlas/README.md).

Read [REPORT.md](REPORT.md) for the findings.

## Files

| File | What it is |
|---|---|
| `REPORT.md` | The findings, the connections, what did not hold, and the sources. |
| `verify_other_houses.py` | The verifier. Python standard library only; whole numbers and exact fractions, no floating point. |
| `test_verify_other_houses.py` | Known-answer checks and must-fail controls. Prints nothing when everything passes. |
| `other_houses_certificate.json` | The results the verifier produces, with a SHA-256 of the payload. |

## Run it

```bash
python3 -I -B verify_other_houses.py --check
python3 -I -B test_verify_other_houses.py
```

The first command recomputes all fourteen checks and compares the result byte for byte with the certificate. It prints one line starting `PASS OTHER_HOUSES` and takes about 6 seconds. The second takes about 40 seconds and prints nothing on success.

## The fourteen checks

| # | Source | What is recomputed |
|---|---|---|
| 1 | Hipparchus, via Plutarch | 103,049 by three independent counts; the second number differs from the proposed value by 2 |
| 2 | Japanese temple geometry | The sum of inscribed-circle radii is the same for every triangulation of an inscribed polygon, 4 to 11 sides |
| 3 | Nine Chapters, problem 9.16 | The inscribed-circle rule, and the value 2 − √2 it gives for the incentre drawing |
| 4 | Descartes, Yamaji, Irisawa, Soddy | The tangent-sphere quadratic form in dimensions 2 to 8; the six-sphere chain; eight circle packings to curvature 100,000 |
| 5 | Liu Hui, Seki Takakazu | Two acceleration rules for π, applied also to al-Kāshī's polygons |
| 6 | Dignāga | The nine cases of the wheel of reasons, as one rule |
| 7 | Peirce, Stamm, Sheffer, Post | Every set of two-input connectives; which generate all logic |
| 8 | Babylonian Jupiter tablets, Merton, Oresme | The trapezoid area and the half-distance time |
| 9 | Shen Kuo | The size of 3³⁶¹ against the transmitted figure |
| 10 | Zhu Zaiyu | The twelfth root of 2 to 25 figures |
| 11 | al-Khalīl ibn Aḥmad | The count of possible Arabic words of 2 to 5 letters |
| 12 | Sharaf al-Dīn al-Ṭūsī | The maximum of x²(a − x) |
| 13 | Plato | The two middle segments of the Divided Line are equal |
| 14 | Āryabhaṭa | Rounding cumulative sines leaves at least 11 misses on [200, 260]. Hayashi’s adjusted differences reproduce 24/24. |

## Limits

- The verifier checks arithmetic. It does not check who discovered what; attributions are in the report with their sources.
- The circle-packing counts are complete up to curvature 100,000 and say nothing beyond it.
- There is no Lean formalisation, and no mutation-testing run.

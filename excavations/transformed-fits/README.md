# Transformed fits

Eight cases where a number handed down in a historical source disagrees with the number computed today. For each, a declared set of transformations is searched for one that makes the two agree, under the guards of Aletheia's Law 2b, before the mismatch is accepted.

**Status: exploration, 3 December 2026. Not reviewed by a person. Every result is `N0`: nothing is claimed as new.**

Read [REPORT.md](REPORT.md) for the findings. The method is in [METHOD.md](../../METHOD.md).

## Files

| File | What it is |
|---|---|
| `REPORT.md` | The findings for each case, the prior work, the limits and the sources. |
| `verify_transformed_fits.py` | The verifier. Python standard library only; whole numbers, exact fractions and certified intervals, no floating point. |
| `test_verify_transformed_fits.py` | Known-answer checks and must-fail controls. Prints nothing when everything passes. |
| `transformed_fits_certificate.json` | The results the verifier produces, with a SHA-256 of the payload, and the five records submitted to the Law 2b gate. |
| `run_law2b_gate.py` | Feeds those records to Aletheia's gate. Needs an Aletheia checkout on `PYTHONPATH`. |

## Run it

```bash
python3 -I -B verify_transformed_fits.py --check
python3 -I -B test_verify_transformed_fits.py
PYTHONPATH=/path/to/aletheia python3 -B run_law2b_gate.py
```

The first command recomputes all eight cases and compares the result byte for byte with the certificate. It prints one line starting `PASS TRANSFORMED_FITS`. The second prints nothing on success. Both finish in under a second. The third prints one line per record; without Aletheia it prints a `SKIP` line and exits with status 2.

## The eight cases

| # | Source | Outcome |
|---|---|---|
| F1 | Liu Hui's circle computation, 263 | One rounding convention regenerates his seven working figures; his 36/625 is his result rounded to hundredths |
| F2 | Āryabhaṭa's sine table, 499 | One threshold reproduces all 22 free entries; the rule is exact with the corrected divisor |
| F3 | Shen Kuo's Go count, 1088 | One figure is a single dropped character; two are corrupt; the "52" has no fit the text allows |
| F4 | Hipparchus's second number, in Plutarch | Two candidates, one published and one rejected in the literature; neither certified |
| F5 | Plimpton 322 | Five of six differing cells are single-step slips; one is unexplained |
| F6 | Jing Fang's 53rd pitch | One rounding convention out of 26 fits, and predicts four further figures |
| F7 | A printed value in a 2016 paper | The velocity was cut at the printed place |
| F8 | A lead from the first study | The tangent-sphere identity gives the radius ratios printed in `incentre-lattices` |

## Limits

- The verifier checks arithmetic. The transmitted figures are typed in by hand; the certificate says where each came from. The figures for F5 and F6 are recalled, not read from a source.
- The gate checks that a record's counts satisfy its guards. It does not recompute the counts; the verifier does.
- There is no Lean formalisation, and no mutation-testing run.

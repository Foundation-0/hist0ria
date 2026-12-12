# hist0ria

Excavations into historical science research.

Many scholars and centres of learning left work that has not been fully read. This repository studies such sources one at a time: each is recomputed exactly, tested on its own terms, and then connected to work elsewhere in Foundation-0 where a real connection exists.

**Status: two studies and an atlas, all by one author model on 3 December 2026. Nothing here has been reviewed by a person. Every computed result is labelled `N0`: known, re-verified, not claimed as new.**

## What is here

| Path | What it is | How far to trust it |
|---|---|---|
| [`excavations/other-houses`](excavations/other-houses/REPORT.md) | Fourteen exact checks on sources from Hipparchus to Emil Post, each tied to a named Foundation-0 file | Arithmetic is certified. Attributions are source-checked where the report says so. |
| [`excavations/transformed-fits`](excavations/transformed-fits/REPORT.md) | Eight cases where a transmitted number disagrees with the computed one, each searched for the transformation that explains it | Arithmetic is certified. Five fits passed Aletheia's Law 2b gate; four cases were not submitted, with reasons. |
| [`atlas`](atlas/README.md) | Sources not yet studied: fifteen operations that separate traditions reached independently, sixteen centres of learning, fifty scholars, seventeen record series | **Unverified.** Written from memory so that it can be checked. |
| [`METHOD.md`](METHOD.md) | The method, and how Aletheia's laws are applied to old texts | |

## What the two studies found

- **Liu Hui, 263.** The last digits of his working figures differ from the true values. One rounding convention, out of twelve tried, regenerates all seven figures. His much-discussed 36/625 is his result rounded to hundredths and written back as a fraction.
- **Āryabhaṭa, 499.** Five of his 24 sines are off by one. One rounding threshold reproduces all 22 entries that geometry does not fix, once the upper half of the table is read as versed sines. An account by Hayashi (1997) of the same five values was not obtained and must be compared.
- **Shen Kuo, 1088.** His figure for one row of a Go board is short by one dropped character. His quick method reaches 3³⁶¹ in the fewest multiplications possible.
- **Hipparchus's first number**, 103,049, is confirmed by three independent counts. The gap of 2 in his second number has a published scribal explanation.
- **Sand divination and Post's lattice.** The 32 figures certified for Bamana divination in `cave-expedition` are exactly one of the five families in Emil Post's 1941 test for a complete set of logical connectives.
- **The Nine Chapters and `incentre-lattices`.** A rule from about the first century returns 2 − √2, the founding number of that repository, and the tangent-sphere identity gives the radius ratios in its chemistry table.

Each line is stated with its evidence and limits in the reports.

## Run the checks

Python 3, standard library only.

```bash
cd excavations/other-houses
python3 -I -B verify_other_houses.py --check
python3 -I -B test_verify_other_houses.py

cd ../transformed-fits
python3 -I -B verify_transformed_fits.py --check
python3 -I -B test_verify_transformed_fits.py
PYTHONPATH=/path/to/aletheia python3 -B run_law2b_gate.py
```

Each verifier prints one `PASS` line. Each test file prints nothing on success.

## Where this went

Draft pull requests opened on 3 December 2026 from the connections this study checked. None has been reviewed by a person. None is merged.

| Repository | Pull request | What it adds | Still proposed, not opened |
|---|---|---|---|
| `aletheia` | [145](https://github.com/Foundation-0/aletheia/pull/145) | A domain pack for transmitted sources, and a worked Law 2b demo on Liu Hui's figures | Whether the specification adopts the pack's reading of its families for transmitted numbers |
| `math0` | [77](https://github.com/Foundation-0/math0/pull/77) | Hipparchus's count as an instance of the Schröder numbers | Minggatu's series with Catalan-number coefficients (atlas test 6) |
| `incentre-lattices` | [114](https://github.com/Foundation-0/incentre-lattices/pull/114) | The Nine Chapters rule that returns 2 − √2; the tangent-sphere relation for three rows of the radius-ratio table | |
| `cave-expedition` | [38](https://github.com/Foundation-0/cave-expedition/pull/38) | Post's affine class beside the Bamana code, in `symbiosis/historical-operators` | |
| `bayt-al-hikma` | [27](https://github.com/Foundation-0/bayt-al-hikma/pull/27) | al-Kāshī's polygons under Liu Hui's and Seki's rules | al-Khalīl's sound classes as a fixed partition for the root-avoidance test |

Nothing was opened in `f0`, `physics0`, `bi0`, `silic0n`, `astr0` or `continuum`. This study has no checked result that belongs in them yet; its notes for `continuum` are readings and prior-art pointers, listed in the first report.

The atlas lists twelve further tests in [`atlas/README.md`](atlas/README.md).

## Adding a study

Follow [METHOD.md](METHOD.md). A study is a folder under `excavations/` with a report, a verifier, tests and a certificate. An atlas entry moves to `excavations/` once its source has been read and its claim recomputed.

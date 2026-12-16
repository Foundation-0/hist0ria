# hist0ria

Excavations into historical science research.

Many scholars and centres of learning left work that has not been fully read. This repository studies such sources one at a time: each is recomputed exactly, tested on its own terms, and then connected to work elsewhere in Foundation-0 where a real connection exists.

**Five historical studies and an atlas.** The studies replay the arithmetic and distinguish computed results from interpretations. Historical attribution remains open where several explanations fit. The original studies are machine-authored and make no priority claims.

## CPU benchmarks

[Three executable comparisons](benchmarks/) test projective charts,
byte-residue matrix products, a Kerala series correction and adaptive
sampling near a rainbow. The table reports the gains, the exact
obstructions and the cases where a direct modern calculation wins.

[Exact operators](excavations/exact-operators/REPORT.md) compares a cubic
sine iteration, spherical mirror reflection, rational series corrections
and plane rotations against modern C11 kernels. Independent integer and
fraction checks separate exact results from machine timings.

## What is here

| Path | What it is | How far to trust it |
|---|---|---|
| [`excavations/other-houses`](excavations/other-houses/REPORT.md) | Fourteen exact checks on sources from Hipparchus to Emil Post, each tied to a named Foundation-0 file | Arithmetic is certified. Attributions are source-checked where the report says so. |
| [`excavations/transformed-fits`](excavations/transformed-fits/REPORT.md) | Eight cases where a transmitted number disagrees with the computed one, each searched for the transformation that explains it | Arithmetic is certified. Five fits passed Aletheia's Law 2b gate; four cases were not submitted, with reasons. |
| [Polygon wall](excavations/polygon-wall/) | Precision in Liu Hui’s and Zu Chongzhi’s polygon calculations | The limits depend on the working unit and rounding convention. |
| [Jing Fang](excavations/jing-fang-table/) | Sixty pitches and a failed prediction from case F6 | The number and string columns agree in 53 rows. Four reconstructions tie. |
| [Exact operators](excavations/exact-operators/REPORT.md) | Three comparisons of historical procedures with binary64 and fixed-point kernels | The certificates cover the stated domains. Timings and floating-point failures depend on the platform. |
| [Atlas](atlas/README.md) | Leads for historical studies | Entries drawn from memory require verification. |
| [CPU benchmarks](benchmarks_wave2/) | Implicit equations, spherical grids and predictive coding | Exact structural checks accompany measured errors and timings on synthetic inputs. |
| [CPU benchmarks for ML](benchmarks_wave3/) | Zolotarev polar factors and whitening, Gauss log sums, continued fractions for activations | [Measured crossovers](benchmarks_wave3/RESULTS.md) on a single CPU with synthetic gradients, spiked sample covariances and scalar inputs. |
| [`METHOD.md`](METHOD.md) | The method, and how Aletheia's laws are applied to old texts | |

## Findings and limits

- **Liu Hui, 263.** One of twelve conventions regenerates seven working figures. Rounding to hundredths can explain 36/625. The final fraction alone leaves the grid ambiguous.
- **Āryabhaṭa, 499.** With fixed initial values, a single divisor in [200, 260] leaves at least 11 misses when rounding cumulative sines. Hayashi’s proposal rounds differences and adjusts one of them. It reproduces 24/24 entries. Historical authorship remains unresolved.
- **Jing Fang.** Printed commentary already proposes both changes supported by the pipe digits. At step 44 it challenges two agreeing columns. Only one of four further predictions from F6 matched both columns, so the candidate was withdrawn.
- **Shen Kuo, 1088.** His figure for one row of a Go board is short by one dropped character. His quick method reaches 3³⁶¹ in the fewest multiplications possible.
- **Hipparchus's first number**, 103,049, is confirmed by three independent counts. The gap of 2 in his second number has a published scribal explanation.
- **Sand divination and Post's lattice.** The 32 figures certified for Bamana divination in `cave-expedition` are exactly one of the five families in Emil Post's 1941 test for a complete set of logical connectives.
- **The Nine Chapters and `incentre-lattices`.** A rule from about the first century returns 2 − √2, the founding number of that repository, and the tangent-sphere identity gives the radius ratios in its chemistry table.

Each line is stated with its evidence and limits in the reports.

## Run the checks

The four excavations need only Python 3 and its standard library. The
[first CPU suite](benchmarks_wave2/) also needs a C11 compiler. The
[ML suite](benchmarks_wave3/) adds NumPy and BLAS/LAPACK; CI installs these two
pinned wheels from PyPI, so the `verify` job is not fully offline.

```bash
for study in other-houses transformed-fits polygon-wall jing-fang-table exact-operators; do
  name="${study//-/_}"
  python3 -I -B "excavations/$study/verify_$name.py" --check
  python3 -I -B "excavations/$study/test_verify_$name.py"
done
```

Each verifier prints one `PASS` line. Each test file prints nothing on success.

## Where this went

The original studies prompted these related proposals. Follow each link for current review and merge status.

| Repository | Pull request | What it adds | Still proposed, not opened |
|---|---|---|---|
| `aletheia` | [145](https://github.com/Foundation-0/aletheia/pull/145) | A domain pack for transmitted sources, and a worked Law 2b demo on Liu Hui's figures | Whether the specification adopts the pack's reading of its families for transmitted numbers |
| `math0` | [77](https://github.com/Foundation-0/math0/pull/77) | Hipparchus's count as an instance of the Schröder numbers | Minggatu's series with Catalan-number coefficients (atlas test 6) |
| `incentre-lattices` | [114](https://github.com/Foundation-0/incentre-lattices/pull/114) | The Nine Chapters rule that returns 2 − √2; the tangent-sphere relation for three rows of the radius-ratio table | |
| `cave-expedition` | [38](https://github.com/Foundation-0/cave-expedition/pull/38) | Post's affine class beside the Bamana code, in `symbiosis/historical-operators` | |
| `bayt-al-hikma` | [27](https://github.com/Foundation-0/bayt-al-hikma/pull/27) | al-Kāshī's polygons under Liu Hui's and Seki's rules | al-Khalīl's sound classes as a fixed partition for the root-avoidance test |

Nothing was opened in `f0`, `physics0`, `bi0`, `silic0n`, `astr0` or `continuum`. This study has no checked result that belongs in them yet; its notes for `continuum` are readings and prior-art pointers, listed in the first report.

The [atlas](atlas/README.md) tracks proposed and completed checks.

## Adding a study

Follow [METHOD.md](METHOD.md). A study is a folder under `excavations/` with a report, a verifier, tests and a certificate. An atlas entry moves to `excavations/` once its source has been read and its claim recomputed.

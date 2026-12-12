# Atlas

Sources of knowledge that Foundation-0 has not yet drawn on, written down from the author model's own knowledge so that the team can check them.

**Status: unverified. Nothing in the atlas has been checked unless a line says "computed" or "source-checked" and links to an excavation.** It is here because the request was to put down what is known first and verify afterwards. Treat every date, name and figure as a claim to be checked.

## Pages

| Page | What is in it |
|---|---|
| [operators.md](operators.md) | Fifteen operations that separate traditions reached independently. Start here. |
| [houses.md](houses.md) | Centres of learning and individual scholars, with what is still unread in each. |
| [records.md](records.md) | Old records that work as data sets. |

## Confidence marks

| Mark | Meaning |
|---|---|
| **(H)** | The facts as stated are probably right. |
| **(M)** | The main fact is probably right; dates, figures and attributions may be off. |
| **(L)** | Uncertain. |

These are the author model's own estimates of its memory. They are not evidence.

## How an entry leaves the atlas

1. Find the source and read it. Record what was read and how much.
2. State the source's claim in its own terms, and test it with exact arithmetic.
3. If the numbers disagree, search a declared family of transformations before accepting the mismatch ([METHOD.md](../METHOD.md)).
4. Only then compare with Foundation-0 work, and say what kind of connection it is.
5. Move it to `excavations/` with a verifier and a certificate.

## The first twelve tests

Chosen because each is small, exact, and lands on work Foundation-0 already has.

| # | Test | Lands on |
|---|---|---|
| 1 | Fix al-Khalīl's eighth-century sound classes as the partition, then test whether Arabic roots avoid two consonants from one class | `bayt-al-hikma/arabic-lexicon` |
| 2 | Compare the 59 other pitch lengths that the "27ths, cut off" rule predicts for Jing Fang with the *Hou Han shu* | this repository, case F6 |
| 3 | Obtain Hayashi (1997) and compare his account of Āryabhaṭa's five off-by-one sines with the single-threshold account | this repository, case F2 |
| 4 | Run the Nine Chapters elimination and Bareiss's side by side on problem 8.1 | `aletheia` (exact Bareiss certifier) |
| 5 | Prove the Japanese theorem mechanically by Wu's elimination method, then in Lean | `math0`, `incentre-lattices` |
| 6 | Check Minggatu's series for sin 2α as a power-series identity with Catalan-number coefficients | `math0/results/oeis-a281000` |
| 7 | Apply Takebe's repeated extrapolation to al-Kāshī's polygons and find where the gain stops | `bayt-al-hikma/veins-and-branches` |
| 8 | Implement Bürgi's sine procedure in exact fractions and measure the error ratio per sweep | `continuum` |
| 9 | Compute the Dehn invariant of Liu Hui's tetrahedron for a 1 × 1 × 2 box | `incentre-lattices` |
| 10 | Refit Boscovich's five arcs by least absolute error, exactly | `cosmic-denoising` |
| 11 | Check Levi ben Gerson's theorem on powers of 2 and 3 to a large bound | `continuum` periodic table, Class A |
| 12 | Run Post's tag system from many starting words and record what each does | `silic0n` |

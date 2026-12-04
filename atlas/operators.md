# One operation, many houses

Fifteen operations that separate traditions arrived at independently, with the Foundation-0 work each one touches and a first test someone could run.

**Everything on this page is recalled from the author model's own knowledge and has not been checked, except where a line says "computed" and points to an excavation.** Confidence marks: **(H)** the facts as stated are probably right; **(M)** the main fact is probably right, details such as dates and figures may be off; **(L)** uncertain, check before leaning on it.

The pattern to look for is the operation, not the number. When Baghdad, Kerala, Edo and Cambridge all reach for the same move, the move is probably a real object, and the places where their versions differ are where to dig.

---

## 1. Cancel the leading error

Take a slowly converging sequence, work out how its error shrinks, and subtract that error away.

| Who | Where and when | The move |
|---|---|---|
| Liu Hui | China, 263 | Adds a third of the last difference of polygon areas. Computed: [other-houses](../excavations/other-houses/REPORT.md), [transformed-fits](../excavations/transformed-fits/REPORT.md) |
| Mādhava | Kerala, about 1400 | End-correction terms for the π series. In `cave-expedition`. (H) |
| Willebrord Snell, Christiaan Huygens | Leiden, 1621 and 1654 | Huygens's *De circuli magnitudine inventa* combines inscribed and circumscribed polygons with weights that cancel the first error term; three times the digits of Archimedes from the same polygons. (M) |
| Seki Takakazu | Edo, published 1712 | The rule now named after Aitken (1926). Computed: other-houses |
| Takebe Katahiro | Edo, 1722 | Applies the cancellation again and again to the same polygon data ("repeated extrapolation") and reaches about 41 digits of π from a 1,024-sided polygon. This is Romberg's method (1955). (M) |
| Lewis Fry Richardson | England, 1911 and 1927 | "The deferred approach to the limit". (H) |

- **Touches:** `continuum` thesis (subtractive selection); `bayt-al-hikma/veins-and-branches` (al-Kāshī's polygons); the periodic table family `SUBTRACTIVE_CANCELLATION_WALL`.
- **First test:** run Takebe's repeated rule on al-Kāshī's polygon sequence in exact interval arithmetic. Each pass should multiply the number of correct digits until the stored precision of the inputs stops it. Where it stops is a "wall" of the kind the periodic table names; measure it.
- **What differs between houses:** Liu Hui and Richardson assume the ratio (one quarter). Seki measures it from the data. That is the difference between a fixed and a learned operator.

## 2. The quantity that survives re-cutting

Cut a figure a different way and some total stays the same.

- **Japanese temple geometry, 1800.** The sum of inscribed-circle radii over any triangulation of an inscribed polygon. Computed: other-houses.
- **Liu Hui, 263.** "Out-in complementarity" (出入相補): proofs by moving pieces, including the right-triangle theorem. (H)
- **Liu Hui's pyramid.** He shows that a box splits into a *yangma* (pyramid) and a *bienao* (tetrahedron) in volume ratio 2 to 1. For a cube he does it by moving pieces. For a general box he uses an endless halving argument and says the pieces get "too fine to describe". Dehn's 1900 answer to Hilbert's third problem shows that some such limit is unavoidable for pyramids in general. Wagner (1979) made the connection. (M)
- **Zu Geng, about 500.** "If the areas of the sections are equal at every height, the volumes cannot differ": Cavalieri's principle, eleven centuries early. (H)
- **Euclid I.35 to I.45; Wallace, Bolyai, Gerwien (1807 to 1833).** Any two polygons of equal area can be cut into each other. (H)

- **Touches:** `continuum` (the invariant under change of net); `incentre-lattices` (folds and dissections).
- **First test:** compute the Dehn invariant of Liu Hui's *bienao* for a 1 × 1 × 1 box (it should vanish; the piece is a Hill tetrahedron) and for a 1 × 1 × 2 box. If the second does not vanish, his limit argument was necessary in exactly Dehn's sense, and that is a checkable statement about a third-century proof.

## 3. The second difference is the value itself

A table of sines can be grown from the rule "the change in the change is proportional to the entry".

- **Āryabhaṭa, 499.** States the rule with divisor 225. Computed: the exact divisor lies between 233;31 and 233;32, and the rule is then an identity ([transformed-fits](../excavations/transformed-fits/REPORT.md)).
- **Nīlakaṇṭha, about 1500.** Source-checked (Gupta 1972, cited in transformed-fits): his *Tantrasaṅgraha* gives the divisor as 233½, and its commentator gives 233;32. Recalled: the school also gives a geometric proof. (M)
- **Jost Bürgi, 1580s.** His "Kunstweg" builds a sine table by repeated summing and halving of a column of rough guesses. The manuscript (*Fundamentum Astronomiae*) was found in 2013; Folkerts, Launert and Thom (2016) showed the procedure converges because it is a power iteration: the sine column is the leading eigenvector of the summing matrix. (M)
- **Liu Zhuo (China, 600) and Brahmagupta (India, 665).** The same second-difference interpolation formula, within decades of each other, for the Sun's and Moon's motion. It is the Newton–Stirling formula. (M)

- **Touches:** `continuum` (intrinsic flow: the recurrence is a rotation, and it keeps the quantity s(n)² − s(n+1)·s(n−1) fixed; computed); `pi-packing-covering-dichotomy` (same Chebyshev recurrences).
- **First test:** implement Bürgi's procedure in exact fractions. The error should fall by a fixed factor per sweep (about one ninth if the eigenvalue reading is right). An exact witness for an algorithm that was lost for four centuries.

## 4. Cycles brought into step

Find when several independent cycles line up, or how nearly they do.

- **Sunzi, 3rd to 5th century; Qin Jiushao, 1247.** The remainder problem and its general solution. In `cave-expedition`. (H)
- **Āryabhaṭa's *kuṭṭaka* ("pulveriser"), 499.** Solves ax + c = by by the continued division that Euclid uses for the greatest common divisor. (H)
- **The Chinese "superior epoch" (上元).** Calendar makers searched for a past instant when the new moon, the winter solstice, the sexagenary day and the planets all began together; that is a large system of remainder conditions. (M)
- **The Hebrew calendar's month.** 29 days, 12 hours and 793 parts (of 1,080 to the hour). As a sexagesimal number of days this is exactly 29;31,50,8,20, the month of Babylonian "System B", which Hipparchus and Ptolemy also used. One constant, carried unchanged from cuneiform to a calendar in use today. (H; the arithmetic identity 13753/25920 = 0;31,50,8,20 I checked by hand while writing this, not by machine.)
- **Saros (223 months), Metonic cycle (235 months = 19 years), Callippic and Hipparchic refinements.** (H)
- **Āryabhaṭa's revolution counts.** The Moon makes 57,753,336 turns and the Earth 1,582,237,500 rotations in 4,320,000 years. (M)

- **Touches:** periodic table family `DIOPHANTINE_RESONANCE_LATTICE`; `astr0`.
- **First test:** take each tradition's month and year as an exact fraction, expand it as a continued fraction, and see which historical cycles are convergents and which are not. Where a tradition used a non-convergent, ask why.

## 5. The comma: how close is close enough

Two ratios that cannot be equal are made to stand in for each other, and the leftover is measured.

- **Jing Fang, China, 1st century BCE.** Carried the cycle of fifths to 60 pitches on the base 177,147 = 3¹¹ and found that 53 fifths nearly return to the start. Computed: the exact length after 53 steps is 2⁸⁴/3⁴², which is 176,777 and a fraction; the figure I recall for his text is 176,776; keeping lengths in 27ths and cutting off at each step gives 176,776 ([transformed-fits](../excavations/transformed-fits/REPORT.md)). (M for the transmitted figure)
- **He Chengtian (5th century), Qian Lezhi (360 pitches), Zhu Zaiyu (1584, exact twelfth root of two).** Zhu computed: other-houses.
- **Ṣafī al-Dīn al-Urmawī, Baghdad, 13th century.** A 17-step scale built from a chain of fifths. (H)
- **Nicholas Mercator and William Holder, 17th century.** The 53-step division again. (H)
- **Levi ben Gerson, Provence, 1343.** At the request of the composer Philippe de Vitry he proved that the only pairs of consecutive numbers built from 2s and 3s alone are (1, 2), (2, 3), (3, 4) and (8, 9). A theorem about commas, proved for a musician. (H)

- **Touches:** the periodic table already holds 3⁵³ > 2⁸⁴ in Class A.
- **First test:** Levi's theorem by exhaustive check to a large bound, next to the comma inequalities already certified. Then the 59 other lengths the candidate rounding predicts for Jing Fang, against the *Hou Han shu*.

## 6. Count by structure, not by listing

- **Hipparchus, 2nd century BCE.** 103,049. Computed: other-houses.
- **Virahāṅka, Gopāla, Hemacandra (India, 600 to 1150).** The number of metres of a given length made from short and long syllables: the Fibonacci numbers, before Fibonacci. (H)
- **al-Khalīl (8th century) and Ibn Munʿim (Marrakesh, d. 1228).** al-Khalīl counts possible Arabic words (computed: other-houses). Ibn Munʿim builds the arithmetic triangle to count tassels of coloured silk, then returns to al-Khalīl's problem with repetition and vowels allowed. (M)
- **Nārāyaṇa Paṇḍita, 1356.** A herd in which each cow calves yearly from her fourth year: a(n) = a(n−1) + a(n−3). Also methods for generating all permutations in order. (H)
- **Zhu Shijie, 1303.** Sums of stacked series, including the identity now named after Vandermonde (1772). (M)
- **Levi ben Gerson, 1321.** Proofs by what we call induction of the formulas for permutations and combinations. (H)
- **Minggatu (Ming Antu), Qing court, 1730s.** In expanding sin 2α as a series in sin α he obtained the numbers 1, 1, 2, 5, 14, 42: the Catalan numbers, before Euler's account of them reached print in the West. The series is 2 sin α − Σ Cₙ₋₁ sin²ⁿ⁺¹α / 4ⁿ⁻¹. (M for the history; the series I derived while writing this and did not machine-check.)
- **The game of Genji incense (Japan, Edo period).** The 52 ways to group five scents are the Bell number B(5); the wasan mathematician Matsunaga is credited with a recurrence for these numbers. (M)
- **Sefer Yetzirah (2nd to 6th century).** "Two stones build two houses, three build six, ... seven build 5,040": factorials. (H)

- **Touches:** `math0` (the Lean-checked result `oeis-a281000` is stated with Catalan numbers, so Minggatu's series and Hipparchus's count meet in one math0 file); `historical-operators`.
- **First test:** check Minggatu's series as a formal power-series identity; then ask whether his own derivation (a geometric recursion on chords) gives the Catalan recurrence directly.

## 7. Elimination without fractions

- **Nine Chapters, chapter 8 (*fangcheng*).** Systems of linear equations on a counting board, with red and black rods for positive and negative, solved by column operations that cross-multiply so that no fraction appears until the end. Problem 1: three grades of grain, answers 9¼, 4¼, 2¾. (H)
- **Seki Takakazu (1683) and Leibniz (1693).** Determinants, in the same decade, for the same purpose: eliminating unknowns. (H)
- **Zhu Shijie, 1303.** Elimination among polynomial equations in up to four unknowns. (H)
- **Wu Wenjun, Beijing, 1977.** Mechanical proving of geometry theorems by elimination ("characteristic sets"), which he said he drew from Zhu Shijie and the Chinese algorithmic tradition. (H)
- **Erwin Bareiss, 1968.** Fraction-free elimination in which every division is exact.

- **Touches:** `aletheia` (the exact Bareiss certifier merged in pull request 141 is the modern form of the *fangcheng* board); `incentre-lattices` and `math0` (Lean proofs).
- **First test:** run the Nine Chapters procedure and Bareiss's side by side on problem 8.1 and compare the whole numbers on the board at each step. Then use Wu's method to prove the Japanese theorem (pattern 2) mechanically: a Chinese method, a Japanese theorem, and a machine check.

## 8. Space from overlap, not from points

- **Aristotle; the Mohist canon (China, about 300 BCE); Hui Shi.** A continuum is not made of points; a stick halved every day is never used up. (H)
- **Thomas Bradwardine, Oxford, 1320s.** *Tractatus de continuo* sorts every position then held on what a continuum is made of. (M)
- **Nāgārjuna, India, about 200.** Things have no nature of their own; they exist only in dependence on one another. Carlo Rovelli cites him for relational quantum mechanics. (H)
- **Peirce (1890s), Brouwer, Weyl (1918), Whitehead (1919 to 1929).** Points as limits of regions; Whitehead's "extensive abstraction" became region-connection calculus (1992). (H)
- **Felix Klein, 1872.** A geometry is the study of what a group of transformations leaves unchanged. (H)
- **Grothendieck, 1984.** "Tame topology": rebuild topology so that wild sets cannot arise. (H)

- **Touches:** `continuum` thesis, part I (points replaced by overlapping relations; "quotient out the observer" is Klein's programme stated for measurements).
- **First test:** the composition table of the eight region relations (64 entries), derived by exhaustive enumeration over small exact models. A finite, exact witness for "space from overlap".

## 9. Time read off the motion itself

- **Babylonian, Chinese and Arab eclipse records** now measure the slowing of the Earth's spin. Source-checked in other-houses.
- **Ephemeris time, 1952.** Astronomers defined the second by the orbit of the Earth because the day had proved unsteady: time is whatever makes the tables fit. (H)
- **Augustine, *Confessions* XI; Leibniz against Clarke; Mach.** Time as relation, not container. (H)
- **Mullā Ṣadrā, Isfahan and Shiraz, d. 1640.** "Substantial motion": a thing does not sit in time and change; its being is the flow. (M)

- **Touches:** `continuum` (external clocks replaced by intrinsic flow).
- **First test:** none proposed; this row is prior art for the thesis.

## 10. Symmetry, and what breaks it

- **Theaetetus and Euclid XIII.** Exactly five regular solids. (H)
- **Kepler, 1611 and 1619.** The six-cornered snowflake; the densest packing conjecture; the eleven uniform tilings. (H)
- **Evgraf Fedorov, St Petersburg, 1885 and 1891.** Five shapes that fill space by translation alone (cube, hexagonal prism, rhombic dodecahedron, elongated dodecahedron, truncated octahedron), then the 230 space groups. (H)
- **Korkine and Zolotarev, St Petersburg, 1870s.** The densest lattices in dimensions up to five, and the quadratic form now called E₈. (M)
- **Pierre Curie, 1894.** An effect is at least as symmetric as its causes; "it is dissymmetry that creates the phenomenon". (H)
- **Emmy Noether, 1918.** Her second theorem, on symmetries that depend on position, is still less used than her first. (H)
- **Warlpiri and Murngin kinship (Australia).** Marriage and descent rules form a group; André Weil worked this out in an appendix to Lévi-Strauss (1949). (H)

- **Touches:** `continuum` (symmetry fracture); `incentre-lattices` (truncated octahedron, D₄, E₈, the Barnes–Wall and Leech lattices are already there).
- **First test:** Fedorov's five shapes against the cells that `incentre-lattices` constructs: which of the five does the incentre rule produce, and which can it not?

## 11. Two descriptions, one thing

- **Aristoxenus, 4th century BCE.** Treats musical intervals as lengths to be added, where the Pythagoreans multiplied ratios. That is a logarithm, two thousand years early. (H)
- **Nicole Oresme, Paris, about 1350.** Ratios of ratios with fractional and irrational exponents; an argument that two celestial motions are "probably" incommensurable, so that the heavens never exactly repeat. (H)
- **Ibn Bājja (Avempace), Zaragoza, d. 1138.** Speed goes as force minus resistance, where Aristotle had force divided by resistance. The same observations, read on two different scales. (M)
- **Kramers and Wannier, 1941.** A hot lattice and a cold lattice are the same system; the fixed point gives the critical temperature before anyone could solve the model. (H)
- **Marshall Stone, 1936.** Every Boolean algebra is the algebra of a space, and every such space comes from an algebra: logic and space as two views of one object. (H)

- **Touches:** `continuum` (duality and emergent space); the Law 2b family "change of chart" in `aletheia`.
- **First test:** Oresme's claim as an exact statement: for a rational ratio of periods the joint configuration repeats; for a ratio known to be irrational, bound how nearly it repeats within N turns using its continued fraction.

## 12. Knowing despite error

- **Abū Bakr al-Rāzī, Baghdad, about 900.** Reported to have treated one group of patients by bloodletting and deliberately left another untreated, to compare. (M)
- **Ibn Sīnā, *Canon*, 1025.** Seven rules for testing a drug: on a simple condition, on opposed conditions, in proportionate dose, with timing observed, repeatedly, and on the human body. (H)
- **Ibn al-Haytham, *Doubts on Ptolemy*.** "The duty of one who investigates the writings of scientists, if learning the truth is his goal, is to make himself an enemy of all that he reads ... He should also suspect himself as he performs his critical examination of it." (M for the wording)
- **Hadith criticism, 8th century onward.** Every report carries its chain of transmitters; chains are graded; a report with many independent chains has a different standing from one with a single chain; a class of "hidden defects" is catalogued. A full provenance calculus. (H)
- **The Chinese Astronomical Bureau.** Rival calendar systems were tested against eclipses not yet seen; the 1629 solar eclipse decided a reform. (M)
- **Roger Boscovich, 1757.** Fits a line to five measurements of the Earth's shape by making the sum of absolute errors least, with errors summing to zero. This is robust regression, a century and a half before the name. (H)
- **Peirce and Jastrow, 1885.** Randomisation. Source-checked in other-houses.
- **Alan Turing, Bletchley Park, 1940.** Evidence measured in "bans", added up test by test until a threshold is crossed. (H)
- **Harold Hurst, Cairo, 1951.** From eight centuries of Nile flood readings taken at the Roda gauge he found that river levels remember their past far longer than chance allows. Mandelbrot built fractional noise on that finding. (H)

- **Touches:** `aletheia` (prior work for controls, provenance tags, pre-registration and the second-pass advocate); `cosmic-denoising` (absolute-error fitting); `fractals` (Hurst's exponent).
- **First test:** refit Boscovich's five arcs exactly. I recall the lengths of a degree as 56,751 (Quito), 57,037 (Cape), 56,979 (Rome), 57,074 (Paris) and 57,422 (Lapland) toises (M). With five points the best line can be found by exhaustive exact search.

## 13. Machines that carry a direction

- **The south-pointing chariot (China, 3rd century, Ma Jun).** Gearing between the two wheels keeps a figure pointing the same way as the cart turns. On a curved surface the figure drifts by exactly the amount geometry calls holonomy. Santander (1992) wrote this up. (M)
- **Su Song's clock tower, Kaifeng, 1092.** A water-driven escapement and an endless chain drive. (H)
- **Zhang Heng's seismoscope, 132.** Dropped a ball in the direction of a distant earthquake. How it worked is still argued. (H)
- **Pancharatnam, Bangalore, 1956.** At 22 he found that light carried around a loop of polarisation states comes back shifted by half the area of the loop on a sphere: the geometric phase, 28 years before Berry. (H)

- **Touches:** `continuum` (gauge geometry and obstruction); the holonomy tracks in `aletheia`.
- **First test:** drive an ideal chariot around one corner of a cube in exact arithmetic. The pointer should come back turned by a quarter turn.

## 14. Structure read before meaning

- **al-Kindī, 9th century.** Letter-frequency analysis. In `bayt-al-hikma`.
- **Alice Kober, New York, 1940s.** Without reading a word of Linear B she showed from the way sign groups vary at their ends that the script wrote an inflected language, and laid out the grid Ventris filled in 1952. (H)
- **Yuri Knorozov, 1952.** The count of distinct Maya signs is too large for an alphabet and too small for a word-script, so it is syllabic. (H)
- **Andrei Markov, 1913.** Counted 20,000 letters of *Eugene Onegin* as vowels and consonants and showed that each depends on the one before. The first statistical model of a text. (H)
- **Pāṇini, al-Khalīl, Sefer Yetzirah, King Sejong (1443).** Four traditions that sorted the sounds of speech by where in the mouth they are made. al-Khalīl ordered his dictionary from the throat outward; Sejong drew the letters of Hangul as pictures of the tongue and lips. (H)
- **Joseph Greenberg, 1950.** In Semitic roots, two consonants made at the same place in the mouth seldom occur together. (H)

- **Touches:** `bayt-al-hikma/arabic-lexicon`; `aletheia` (own terms first, no language smuggling: this is what that rule looks like in practice); `cave-expedition`.
- **First test, and a strong one:** for the Arabic root study, fix al-Khalīl's own eighth-century sound classes as the partition *before* looking at the data, then test Greenberg's avoidance on the root inventory. The hypothesis, the partition and the corpus all come from the tradition itself. Separately: run Kober's method blind on unlabelled Arabic word forms and see whether it recovers the root-and-pattern structure.

## 15. Reading what the eye cannot

- **The Herculaneum scrolls (2023 to 2024).** Source-checked in other-houses.
- **The Archimedes Palimpsest.** A prayer book written over the only copy of the *Method* and the *Stomachion*; read by imaging the iron in the ink. (H)
- **Codex Climaci Rescriptus, 2022.** Multispectral imaging of a palimpsest from St Catherine's, Sinai, showed star coordinates attributed to Hipparchus's lost catalogue. (M)
- **The En-Gedi scroll, 2016.** A charred lump virtually unrolled to show Leviticus. (H)
- **Riemann's notes.** Siegel found in them, in 1932, the formula Riemann had used privately to compute zeros of the zeta function. (H)
- **Gauss's notes.** A method for fitting orbits that is the fast Fourier transform, written about 1805 and noticed in 1977. (H)
- **Thomas Harriot's papers, about 8,000 pages.** The sine law of refraction (1602), binary arithmetic, the area of a spherical triangle, a telescopic Moon map before Galileo. Almost none of it printed in his lifetime. (H)
- **Grothendieck's papers.** Some 28,000 pages were put online by Montpellier in 2017; more remain. (M)

- **Touches:** `cave-expedition` (its premise); `astr0`.
- **First test:** none proposed; these are the places where an unread result is most likely to be sitting.

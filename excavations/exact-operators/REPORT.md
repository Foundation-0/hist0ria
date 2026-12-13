# Which calculations benefit from exact arithmetic?

**Status.** Machine-authored, awaiting human review. Novelty N0, known
methods re-verified. [Replay instructions](../../benchmarks/exact-operators/)
and [canonical certificate](exact_operators_certificate.json).

**Computed.** Exact signs retained every double reflection point in a
controlled aperture. The fixed-point cubic traded relative precision
for small absolute errors. Series corrections gained powers of the term
count at one. Exact rotations preserved length but required 162,535 bits
for the final denominator alone.

## What the sources describe

**Source-checked.** These readings use the cited sections of published
accounts and reconstructions. We did not inspect original manuscripts
or the tablet.

* Al-Kāshī starts from the sine of a triple angle. A known three-degree
  sine supplies a cubic for the two-degree chord, twice the one-degree
  sine on the same radius. [Azarian, §4.1, pp. 237–239](https://www.academia.edu/102028467/A_Study_of_Risa_la_al_Watar_wa_l_Jaib_The_Treatise_on_the_Chord_and_Sine_)
  describes base-sixty corrections on a radius of 60.
  [Savadi, introduction and conclusion](https://www.nazariyat.org/content/5-sayilar/22-cilt-11-sayi-1/6-sinus-1-yi-yaklasik-belirleme-hakkindaki-i-ki-kayip-risaleyi-ali-kuscu-nun-serh-i-zic-i-sultani-si-uzerinden-i-nsa-etmek/6_fateme_savadi_en.pdf#page=4)
  dates the lost *al-Watar wa-l-jayb* to 1424–1427 and distinguishes
  the surviving accounts. [Strick, p. 3](https://mathshistory.st-andrews.ac.uk/Strick/al-kashi.pdf#page=3)
  gives 1427 and the fixed-point form.
* In Book V of Ibn al-Haytham's *Kitāb al-Manāẓir* the task is to locate
  the point where the incident and reflected rays meet the mirror.
  The construction intersects a circle and a hyperbola
  ([Wilk on Book V](https://blog.oup.com/2015/03/alhazens-problem-optics-light/)).
  Separately, Sharaf al-Dīn al-Ṭūsī's *Treatise on Equations* compares
  a positive constant with the maximum of $bx-x^3$
  ([MacTutor, cubic example](https://mathshistory.st-andrews.ac.uk/Biographies/Al-Tusi_Sharaf/)).
  The use of a local extremum to classify mirror roots here is a modern
  adaptation. We make no claim that either author used this algorithm.
* In the Kerala tradition of Mādhava and Nīlakaṇṭha, the circle series
  gives circumference divided by four diameters. A signed end correction
  replaces the remaining terms. [Srinivas, §B.1.5 and notes 45–46](https://iks.iitgn.ac.in/wp-content/uploads/2016/02/Proofs-in-Indian-Mathematics-MD-Srinivas-2005.pdf#page=36)
  gives the three rules and their transmission. For the commentary
  tradition see [the account of Nīlakaṇṭha and Jyeṣṭhadeva](https://iccr.gov.in/sites/default/files/sites/default/files/Tender/Tender_2.pdf#page=23).
  The extension to arbitrary arguments is our control.
* A regular reciprocal terminates in base sixty. [Robson, section on reciprocal pairs and Table 6](https://mathcs.holycross.edu/~little/Mont201617/RobsonNeither.pdf#page=20)
  discusses a way to generate right-triangle data for Plimpton 322.
  Applying regularity to a reduced hypotenuse and constructing a
  rotation grid are new constraints in this experiment. The comparison
  supplies no evidence for the tablet's use as a trigonometric table.

## One-degree sine and the cost of a triple angle

**Computed.** [The contraction proof](chord.md) bounds the small root
of $3x-4x^3=s$ from exact rational witnesses and from a radical
enclosure of the irrational $s=\sin 3°$. Six iterations after $s/3$
give $0.01745240643728351281\le\sin 1°<0.01745240643728351282$.
The Q2.62 cubic returns the correctly rounded integer 80485018754732517
for the rounded three-degree input.

**Computed.** The tenth fractional sexagesimal digit on a unit radius is
18 by truncation or nearest rounding, 19 by rounding upwards. Azarian's
reconstruction ends in 17. Halving its printed chord with ties upwards
reproduces 17. The exact chord itself ends in 36 or 37 under the three
rules, while the printed chord ends in 33. **Reading.** This accounts
only for the last halving. It leaves the earlier discrepancy open.
A single digit cannot establish a rounding practice or a textual error.

**Computed.** Each input interface has 100,000 cases. Absolute error
bounds round outwards. ULP counts measure binary64 steps after rounding
both the result and the reference to binary64. The indexed table
column excludes code and immediate constants. [Code sizes](chord.md#storage-and-replay)
show the additional cost. External library internals are unmeasured.

| Input and kernel | ns/eval | Cycles/eval | Max absolute error ≤ | Max ULP | Indexed bytes |
|---|---:|---:|---:|---:|---:|
| Triple sine, cubic | 28.62 | 112.0 | 1.187e−19 | 433 | 0 |
| Triple sine, sin(asin(s)/3) | 7.98 | 29.8 | 1.611e−17 | 2 | — |
| Radians, cubic reconstruction | 62.65 | 230.1 | 4.715e−18 | 547 | 0 |
| Radians, direct fixed polynomial | 18.17 | 69.6 | 5.824e−18 | 547 | 0 |
| Radians, CORDIC32 | 53.26 | 211.9 | 1.289e−8 | 468,081,943,292 | 124 |
| Radians, CORDIC64 | 111.40 | 447.4 | 5.113e−18 | 412 | 504 |
| Radians, scalar libm | 6.33 | 23.9 | 5.577e−17 | 1 | — |
| Radians, two-lane libmvec | 3.23 | 12.0 | 3.394e−16 | 3 | — |

**Reading.** The cubic is useful when the input is already a triple
sine and the required absolute error is below the binary64 spacing. Given radians,
the direct fixed polynomial is over three times faster than constructing
a triple sine and trisecting it. Both require wide multiplies. CORDIC
can use shifts and additions. Near zero the fixed grid spans many
binary64 steps, so the ULP ranking reverses the absolute-error ranking.

## Mirror roots at a fold

**Computed.** [The four families](mirror.md) have 2,500 scenes each.
One family approaches grazing to about $10^{-7}$ rad. Three others
straddle a fold with two, one or zero distinct points in the aperture.
Every method gets the same aperture with the stationary split supplied
for the fold. The exact solvers keep the rational coordinates. The
floating controls receive their nearest binary64 values.

| Solver | ns/scene | Cycles/scene | Wrong count / 10,000 | Missing | Extra | Max location error, rad |
|---|---:|---:|---:|---:|---:|---:|
| Exact signs, GMP | 3,500.07 | 12,410 | 0 | 0 | 0 | ≤ 2⁻⁵⁵ |
| Filter with exact fallback | 2,624.05 | 9,673 | 0 | 0 | 0 | ≤ 2⁻⁵⁵ |
| Ferrari | 112.11 | 410 | 4,409 | 3,112 | 3,106 | 3.710e−4 |
| Damped Newton | 257.00 | 997 | 2,438 | 1,155 | 1,292 | 1.076e−8 |
| Companion QR | 2,408.60 | 8,467 | 2,522 | 1,230 | 1,322 | 2.215e−8 |

Missing and extra count differences in cardinality. Floating angular
maxima compare sorted locations with the certified grid output only
when equal nonzero counts permit pairing. Exact centre signs agreed
with the independent local proof in 10,000/10,000 cases. Binary64
formation and evaluation gave nine strict sign reversals and lost
2,429 zeros. Rounding the coordinates alone and evaluating exactly
lost all 2,500 contacts.

**Reading.** Grazing alone does not justify exact arithmetic here.
Newton found every grazing root at 98.40 ns per scene. Exact signs matter most at contact.
A filter reduces the time of the exact method by about a quarter.
The test presupposes access to the original coordinates and a known
aperture. It measures neither global isolation nor renderer failure rates.

## End corrections and regular rotations

**Computed.** [The tail identities](tails.md) give exact error orders
$n^{-3},n^{-5},n^{-7}$ at one. At each fixed $0<x<1$ the tested
extensions all retain order $x^{2n+1}/n$. For three terms plus a
correction, the following eight-operation kernels use four binary64
coefficients each. Maxima use 65,537 points in $[0,1]$.

| Kernel | ns/eval | Cycles/eval | Absolute error at 1 | Max absolute error |
|---|---:|---:|---:|---:|
| Four uncorrected terms | 0.628 | 3.09 | 6.159e−2 | 6.159e−2 |
| First correction | 0.638 | 3.08 | 2.065e−3 | 2.826e−3 |
| Second | 0.634 | 3.07 | 1.874e−4 | 3.605e−3 |
| Third | 0.639 | 3.07 | 3.231e−5 | 3.521e−3 |
| Chebyshev | 0.651 | 2.98 | 6.998e−5 | 9.188e−5 |
| Polynomial exchange | 0.679 | 3.01 | 8.137e−5 | 8.137e−5 |
| Padé [1/2] | 0.679 | 3.01 | 1.084e−3 | 1.084e−3 |
| Rational exchange [1/2] | 0.674 | 3.06 | 4.309e−6 | 4.309e−6 |

**Computed.** The third correction yields $161/205$ at one. It beats
the two polynomial approximants there. Rational exchange wins even at
one. At $7/8$ each correction misses by over 0.0027. The rational
exchange error stays below 0.000004310 on the whole interval by the
derivative and alternation checks.

**Computed.** With a reduced 5-smooth denominator at most $5^7$ there
are 60 directions. Repeating one nontrivial rotation for 10,000 steps
gives the following final signed norm errors. Uniform controls quantise
the angle first. Same-direction controls isolate arithmetic drift.

| Rotation | ns/step | Cycles/step | Norm drift | Covering radius, rad |
|---|---:|---:|---:|---:|
| Exact regular grid | 4,858.13 | 17,185 | 0 | 0.103941 |
| Same direction rounded to binary64 | 2.229 | 9.35 | −3.856e−13 | — |
| Same with periodic normalisation | 2.476 | 10.03 | +1.203e−16 | — |
| Uniform 60 | 2.233 | 9.24 | +5.070e−13 | 0.052360 |
| Uniform 64 | 2.236 | 9.22 | −1.443e−15 | 0.049087 |

**Reading.** Exact norm preservation costs over 2,000 times as much
per step here. The denominator grows by seven powers of five per step.
Even the equal-size uniform grid nearly halves the worst angular gap.
Where tiny drift is tolerable, occasional normalisation is inexpensive.

## Measurement and connections

**Computed.** The [runner](../../benchmarks/exact-operators/run.py)
used logical CPU 4 on an Intel Core i9-11900H, GCC 16.2.1, glibc 2.44,
GMP 6.3.0, reference LAPACK 3.12 and Python 3.14.8. Tables give medians
of three invocations per clock, each taking the median of five warm
batches. Hardware cycles count user mode in a separate run. Absolute
times varied under load. For example, the cubic reconstruction ranged
from 56.31 to 70.49 ns and scalar sine from 6.27 to 11.04 ns. The
small differences among polynomial timings do not support a speed claim.

**Reading.** The [earlier Kerala study](../../benchmarks/kerala.md)
checks the same third correction. The [rainbow study](../../benchmarks/optics.md)
also uses a stationary point, for a different optical task. The
[polygon study](../polygon-wall/) likewise separates a chord from its
working unit. No priority search or historical attribution beyond the
cited passages is claimed.

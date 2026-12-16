# Al-Fārisī and the secondary rainbow

**Source-checked.** Kamāl al-Dīn al-Fārisī used a water-filled sphere to study the rainbow.
The secondary bow requires two internal reflections between entry and exit, as
[Encyclopaedia Iranica describes](https://www.iranicaonline.org/articles/faresi-2/).
The [catalogue for a 708 AH / 1309 copy of the *Tanqīḥ al-Manāẓir*](https://www.sothebys.com/en/auctions/ecatalogue/2018/arts-of-the-islamic-world-l18220/lot.32.html)
locates the rainbow section at folio 301a. The date identifies that manuscript.
The stationary point calculation follows [J. A. Adam, *Physics Reports* 356 (2002), §1.3, p. 244](https://gblanc.fr/IMG/pdf/adam2002.pdf#page=16).
The sampling rule and jitter model are modern experiments.

## What 128 rays can resolve

For incidence angle i and refracted angle r, Snell's law gives sin r = sin i / n.
After two internal reflections the deviation, modulo a full turn, is D = 2i − 6r.
Setting its derivative to zero gives the fold at sin² i⋆ = (9 − n²)/8.
Near that minimum, two incident angles land in the same narrow output band.

We estimate the fraction of a uniformly illuminated projected disk in each of
16 detector bins of width 1/1024 in cos D, starting at the fold. The control
spreads 16 bins over the full interval [−1, 1]. Both rules cover the entire disk
and assign a cell its projected area Δsin² i. One uses 128 uniform incidence
intervals on [0, π/2]. The other splits the interval at i⋆, assigning rays in proportion
to angular span rounded to the nearest integer. On each side, distance from
the fold scales as the square of the fractional cell index. Each rule traces
one ray at the midpoint in its own parameter and uses the same histogram storage.
The comparison measures accuracy per ray. It makes no speed claim and ignores
Fresnel losses, interference and dispersion.

Both methods know the index n. We sweep n about 4/3 and the ray slope multiplier
s about 1 in one percentage point steps from −5% to +5%. After grid construction
each ray enters at tan i′ = s tan i. In the first test, all rays share one
unknown s. We compare mean and maximum per-setting MSE over the 121 pairs.
In a separate test, each ray draws s independently and uniformly from the
11 values. We compare with the slope-averaged disk flux for each n. A ray of
weight w hitting a bin on c of 11 draws contributes w² c(11−c)/121 to its
variance. Summing these variances and adding squared bias gives expected MSE
without a random seed. The local test requires at least 15% improvement on
all three metrics.

| Mean squared bin-mass error | Uniform | Adaptive | Change |
| --- | ---: | ---: | ---: |
| Fold window, mean | 2.089405e−5 | 8.118197e−6 | −61.15% |
| Fold window, maximum | 5.161577e−5 | 1.408120e−5 | −72.72% |
| Fold window, independent jitter | 3.385747e−5 | 1.794879e−5 | −46.99% |
| Full field, mean | 1.398821e−5 | 2.502822e−5 | +78.92% |
| Full field, maximum | 2.606367e−5 | 5.518371e−5 | +111.73% |
| Full field, independent jitter | 1.112980e−4 | 1.447386e−4 | +30.05% |

**Computed.** The local detector wins. It clears the threshold separately
at 109 of 121 settings. The full-field control clears it at only 14.
The maxima are taken separately. At −2% on both axes, adaptive MSE rises
from 8.860303e−6 to 1.193231e−5, an increase of 34.67%.
Clustering near the fold leaves wider cells elsewhere. The same rule loses
when the detector needs the whole angular distribution.

## How the reference encloses the integral

At the fold, cos D⋆ = 1 − (9 − n²)³(n² − 1)/(32 n⁶). Thus
1 + cos D⋆ = (n⁴ + 18n² − 27)²/(32 n⁶) stays positive from n = 19/15 to 3.
Since D⋆ is continuous and zero at n = 3, it stays above −π. On our sweep D
decreases from zero to this minimum and increases to π − 6 asin(1/n) < 0.
Consequently each cosine sublevel set is a single interval around the fold.

For z = sin² i′ and y = z/n² the detector uses the identity

    cos D = (1 − 2z)(1 − 2y(3 − 4y)²) + 4(3 − 4y)(1 − 4y)√(z(1 − z)y(1 − y)).

After clearing denominators, a signed integer square root gives the exact
bin at rational z. Floating point chooses the quadrature nodes and cell edges,
rounded in sin² i to multiples of 2⁻⁴⁸. The oracle instead bisects both sides of
the continuous fold to that spacing in z. It maps each bracket back to projected
area z / (z + s²(1 − z)) with outward rounding. Differencing successive enclosed
areas bounds each bin mass. The gate compares the adaptive upper squared error
to 85% of the uniform lower bound with integer arithmetic. Run
`python3 -I -B benchmarks/optics.py` for the bounds.

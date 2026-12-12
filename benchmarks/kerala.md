# A Kerala end correction for π/4

**Source-checked.** Jyeṣṭhadeva’s *Yuktibhāṣā* (c. 1530) discusses successive
corrections to the circle series associated with Mādhava. See
[K. Ramasubramanian, equations 41–42](https://ems.press/content/book-chapter-files/33358#page=19)
and [M. D. Srinivas, §B.1.5, p. 244](https://iks.iitgn.ac.in/wp-content/uploads/2016/02/Proofs-in-Indian-Mathematics-MD-Srinivas-2005.pdf#page=36).
After K terms of 1 − 1/3 + 1/5 − …, the third correction adds (−1)ᴷ R(K),
where R(K) = (K² + 1)/(4K³ + 5K). This rational approximation works because
the remaining defect between successive corrected sums has a constant numerator.

    1/(2K+1) − R(K) − R(K+1) = −9 / [(2K+1)K(K+1)(4K²+5)(4(K+1)²+5)].

At K = 3 the result is 13/15 − 10/123 = 161/205. Its absolute error for
π/4 is 0.000032309739. Multiplication by four gives 644/205 for π, with
error 0.000129238956. This is the best endpoint result among the tested
formulas. Storing π directly would of course be cheaper for a constant.

## Does the correction travel to atan(x)?

We test a **modern extension** that multiplies the correction by x⁷.
With t = x² the resulting kernel is H(x) = x(1 − t/3 + t²/5 − 10t³/123).
The gate compares maximum absolute error on [0,1] against Padé and Chebyshev
at eight scalar operations and at most 32 bytes of binary64 coefficients.
The longer raw Gregory–Leibniz sums show the cost of continuing the series.

| Formula | Operations | Coefficient bytes | Error at 1 | Maximum grid error |
| --- | ---: | ---: | ---: | ---: |
| Raw K = 3 | 6 | 24 | 0.0812685033 | 0.0812685033 |
| Raw K = 4 | 8 | 32 | 0.0615886396 | 0.0615886396 |
| Raw K = 6 | 12 | 48 | 0.0413866194 | 0.0413866194 |
| Raw K = 12 | 24 | 96 | 0.0207974719 | 0.0207974719 |
| Raw K = 96 | 192 | 768 | 0.0026040960 | 0.0026040960 |
| K = 3 with correction | 8 | 32 | 0.0000323097 | 0.0035208387 |
| Padé [1/2] in t | 8 | 24 | 0.0010844379 | 0.0010844379 |
| Chebyshev through T₇ | 8 | 32 | 0.0000699824 | 0.0000918674 |

**Computed.** Both exact rational evaluation and binary64 give these rounded
errors on x = j/256 for j = 0,…,256. The extension peaks on the grid at
223/256. Run `python3 -I -B benchmarks/kerala.py` for separate enclosures.
The reference uses adjacent 48- and 49-term alternating partial sums.
For x > 1/3 it adds atan(1/2) and atan((2x−1)/(2+x)), keeping all arguments
at most 1/2 in magnitude. Binary64 results are converted back to their exact
rational values before computing error bounds.

Coefficients are prepared once. A four-coefficient odd polynomial uses
five multiplies and three additions by Horner evaluation, including the
square and final multiply. This costs 33⅓% more than three raw terms.
Padé uses four multiplies, three additions and one division. Every scalar
operation counts once. The comparison concerns approximation quality per
operation, with no assumption of equal latency for division. Coefficient
bytes count packed numeric payload, excluding interpreter and oracle overhead.

## Exact obstruction on the whole interval

At x = 7/8 the extension already misses by more than 0.0035. Both modern
controls have smaller maximum error over the entire interval in rational
arithmetic. The following bounds establish the separation independently of
the sampling grid.

* The derivative of H(x) − atan(x) is t³(53−70t)/(123(1+t)). Its magnitude
  stays below one. Bracketing the interior peak at √(53/70) to 2⁻⁶⁴ and
  checking the endpoint gives maximum absolute error 0.00352095057003.
* The Padé approximation is x(35/3 + 55t/9)/Q(t) with Q(t) = 35/3 + 10t + t².
  The derivative of its signed error is −64t⁴/(9(1+t)Q(t)²). Hence the
  maximum absolute error occurs at x = 1 and is below 0.0011.
* Set x = cos θ and r = √2 − 1. The product of 1 + ir exp(iθ) and
  1 + ir exp(−iθ) is 2r(1 + ix). Taking imaginary parts of the two log
  series gives coefficients 2(−1)ʲr²ʲ⁺¹/(2j+1) for T₂ⱼ₊₁(x).
  Since |Tₖ(x)| ≤ 1, the omitted tail is bounded by 2r⁹/(9(1−r²)).
  Rounding r down to a multiple of 2⁻⁶⁴ perturbs the four terms by at
  most 8·2⁻⁶⁴ in total. Rounding the four power coefficients to multiples
  of 2⁻⁵² adds at most 4·2⁻⁵³. Even rounding r upward in the tail bound,
  the total stays below 0.0001.

The obstruction concerns this fixed extension. The circle correction retains
its accuracy at the endpoint where the historical rule applies.

# From Gauss's table to a log-space reduction

## Source-checked

C. F. Gauss, [*Tafel zur bequemern Berechnung des Logarithmen der Summe oder
Differenz zweyer Größen, welche selbst nur durch ihre Logarithmen gegeben
sind*](https://api.digitale-sammlungen.de/iiif/image/v2/bsb10538615_00510/full/full/0/default.jpg),
*Monatliche Correspondenz* **26** (November 1812), 498–528. We read
pp. 498–500 and sampled the first and last table pages in the Bavarian
State Library scan. [Page 499](https://api.digitale-sammlungen.de/iiif/image/v2/bsb10538615_00511/full/full/0/default.jpg)
credits Leonelli with the idea and explains the choice of five decimals.
[Page 500](https://api.digitale-sammlungen.de/iiif/image/v2/bsb10538615_00512/full/full/0/default.jpg)
sets $A=\log m$, $B=\log(1+1/m)$ and $C=\log(1+m)=A+B$. For positive
$a\ge b$, enter at $A=\log a-\log b$ and add $B$ to $\log a$.
The difference procedure also uses these columns.

**Computed.** [Page 502](https://api.digitale-sammlungen.de/iiif/image/v2/bsb10538615_00514/full/full/0/default.jpg)
gives 0.30103 for both output columns at zero.
[Page 528](https://api.digitale-sammlungen.de/iiif/image/v2/bsb10538615_00540/full/full/0/default.jpg)
gives 0.00043, 0.00004 and 0.00000 for $B$ at 3, 4 and 5.
[The Python check](lns.py) encloses the decimal logarithms with rational
arithmetic. For $t\ge1$ write $z=(t-1)/(t+1)$ and sum $2z^k/k$ over odd
$k$ through 31. The remaining positive terms total at most
$2z^{33}/(33(1-z^2))$. For the change of base use
$\ln 10=3\ln 2+\ln(5/4)$. Each enclosure fits inside the rounding
interval and each printed $C$ agrees with $A+B$.
This checks four entries, with a one-unit perturbation as a negative control.

## Binary adaptation

For $S=2^f$, integer $q$ represents the positive number $2^{q/S}$.
Use signed 16-bit range with $f=5$ and signed 32-bit range with $f=20$.
Multiplication and division of represented numbers add and subtract codes
exactly within range. The kernel rejects overflow. Encoding real inputs,
adding and decoding all incur error. In particular L16 trades substantial
precision for range. Its smallest positive value is $2^{-1024}$.

For $u\ge v$, factor $2^{u/S}$ out of the sum to get its code before
rounding,

$$
u+S\Phi((u-v)/S),\qquad \Phi(d)=\log_2(1+2^{-d}).
$$

Only Gauss's $B$ column is needed. A 4, 8 or 16 KiB allocation holds
$N+1$ unsigned 32-bit samples of $2^{28}\Phi(32i/N)$ rounded to nearest.
This is the entire table payload. Construction, scalar parameters and
scratch space are separate. Cache residency is unmeasured.
Divide $(u-v)N$ by $32S$ to get index $i$ and remainder $r$.
Weight adjacent integers by $32S-r$ and $r$, add in 64 bits, and round
the result divided by $2^{33}$ to nearest with ties up.
At $d\ge32$ the correction is at most $2^{-32}/\ln 2$, below half a
code unit for either format. The chord error is bounded by
$(32/N)^2\ln(2)/32$ because $0\le\Phi''\le\ln(2)/4$.
The C check allows another $2^{-29}+1/(2S)$ for table and output rounding
on 8,193 probes per configuration. The table builder itself uses libm.
This bound applies to an individual addition, with exact input codes.

## Workloads and accuracy gates

All C fixtures use the same seeded generator. The full clock is median
process CPU time over three batches of six passes after a warm-up.
Each pass processes 32,768 logits, matrix elements or edges on one CPU.
Input generation, table setup and binary64 scoring are outside the clock.
FP16 and BF16 are software emulations with round-to-nearest ties to even.
The test uses IEEE binary32 layout and gradual underflow.

* **Attention probabilities.** Group uniform logits in $[-5,5]$ into
  rows of 64, 512 or 2,048. Time FP32 input through FP32 output,
  including encoding, balanced pairwise log addition, subtraction of
  the log sum from each code, and conversion back. The log
  codes use 32-bit scratch with a range check for each format. Floating
  controls subtract the maximum, sum in FP32 and multiply by the reciprocal.
  FP16 and BF16 round the input logits and output probabilities.
  The polynomial control reduces $x=k\ln 2+r$ with nearest integer $k$,
  uses the Taylor polynomial through degree five, and constructs $2^k$
  from the exponent field. It falls back to `expf` below −87.
  For reference probabilities $p$ and renormalized output $q$, compute
  $\sum_i[p_i\log(1+(p_i-q_i)/q_i)+q_i-p_i]$ with `log1p`.
  The linear terms sum to zero. This avoids cancellation in small KL
  divergences. Keep the original output for the mass error and for
  the absolute error in a weighted sum of scalar values in $[-1,1]$.
  Applying those values is outside the timing. Require maxima of
  at most $10^{-6}$ nats KL and $10^{-4}$ for both other errors.
* **Extreme rows.** Each 512-wide row starts with 0, −100 and −700.
  The first row continues with −700, the others with ordinary logits.
  All methods return FP32 natural logs. Reading back rounded probabilities
  can give $-\infty$. The stable FP32 control instead subtracts a single
  shifted log partition directly from each logit. LNS converts the integer
  differences directly to natural logs. A finite log score can still
  underflow when converted to a probability.
* **Weighted paths.** Each of 64 two-state chains starts with both weights
  one. At each of 128 steps each destination receives two products with
  independent edge weights whose natural logs are uniform in $[-5.5,-5.4]$.
  Take maxima for the Viterbi score or sums for the forward partition,
  including one final merge. Every Viterbi path weighs at most
  $e^{-691.2}<10^{-300}$ and at least $e^{-704}$, so a direct FP64
  recurrence supplies the reference. Time pre-encoded edges through final
  log score. FP16 and BF16 round edges, products and sums in FP32 storage.
  The logFP32 sum uses the larger log plus `log1pf(expf(-gap))`.
  A second control scales linear FP32 by $2^{60}$ every eight steps and
  subtracts $960\ln 2$ at the end. This schedule uses the known range.
  Viterbi uses no addition table. Its LNS timing pools three replicate
  medians per width by taking their median. For both paths and extreme
  rows require maximum absolute log error at most $10^{-3}$ nats.
* **Signed GEMV.** Multiply a 64 × 512 matrix by a length-512 vector.
  Signs are equiprobable and magnitudes uniform on $[0.5,1.5]$.
  Inputs are prepacked at the stated width. FP16 and BF16 pay for
  software unpacking before FP32 `fmaf` with four accumulators.
  LNS uses one sign bit and a biased log code in the remaining bits.
  Separately reduce positive and negative products, decode, then subtract
  in FP32. This avoids a subtraction table but exposes cancellation.
  Require absolute error divided by $\sum_i |a_i b_i|$ at most $10^{-4}$
  on every dot.

**Decision.** A WIN requires passing the accuracy gate and taking at least
5% less time than the fastest passing floating control for that task.
Otherwise record OBSTRUCTION. A speedup against a log-domain control alone
can disappear against rescaled FP32. In the [recorded sample](RESULTS.md)
the unscaled floating recurrences round all 64 final scores to zero.
Both log-space approaches and rescaled FP32 preserve the scores.
These are sampled synthetic workloads. No inference throughput or
historical priority follows from the comparison.

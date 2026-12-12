# Predictive coding of synthetic KV streams

A 512 × 32 stream starts with independent standard normal entries. Each subsequent
row is $x_t = ρ x_{t-1} + \sqrt{1-ρ^2} z_t$ with independent Gaussian innovations.
Values and residuals use these rows directly. Keys rotate pair $i$ of row $t$
through $t θ_i$ with $θ_i = 10000^{-2i/32}$. The same Box–Muller draws
(seed 23091) serve every method and correlation. The white case has $ρ=0$.
We assume known source parameters and phases at both ends. Results describe
this source, with no estimate of the cost of learning a model on real traces.

## One channel for every method

Each scalar costs exactly 2, 3 or 4 bits, packed low bits first. A symmetric
midrise quantizer rounds to the nearest half-integer multiple of its step,
breaking ties upward and saturating at the outer levels. Both ends know the
step. There are no transmitted scales, raw starting tokens or resets.

* **RTN** uses direct rounding. **Had** applies the normalized Walsh–Hadamard
  transform within each row before rounding and inverts it after decoding.
* **AR1** predicts from the last reconstruction using coefficient $ρ$.
  On rotating keys its uncompensated scalar coefficient is $ρ$ times the
  mean of $\cos θ_i$. **RoPE** instead advances the last reconstruction by
  $θ_i$ before multiplying by $ρ$. Orthogonality leaves the innovations white.
* **LPC2** and **LPC4** use two and four decoded rows. For keys, lag $k$
  advances by $k θ_i$. The first $p$ rows use RTN. Each later row codes
  the residual against the decoder's prediction. Thus the reconstruction
  error equals the current residual quantization error, even with clipping.
* **Delta** uses unit gain and the same phase compensation. **Open** changes
  only the encoder history to the original input. Its errors accumulate
  after alignment. For an unrotated zero stream and unit steps the error
  grows by exactly 1/2 each token. Closed feedback alternates 1/2 and 0.

For a unit Gaussian the direct steps 0.99569, 0.58602 and 0.33520 approximately
minimize uniform quantization MSE $c$. Python integrates the Gaussian over each
bin including the tails. To set the predictive steps we **model** quantization
error as independent additive noise with variance $c$ times the residual
variance. The stationary AR1 residual variance is then
$V=(1-ρ^2)/(1-cρ^2)$. Delta and Open share $V=2(1-ρ)/(1-c)$.
LPC uses the AR1 proxy $d=cV$ in the noisy Yule–Walker system
$A_{ij}=ρ^{|i-j|}+d δ_{ij}$, $r_i=ρ^i$ for one-based lags, $Aw=r$.
Its residual variance estimate is $1-r^T w$. Each method scales the direct
step by its estimated residual standard deviation. The tests check these
equations independently of the C filtering recursion.

## Three distinct comparisons

1. **Information bound.** Give the decoder the exact past. The remaining
   Gaussian innovation has variance $v=1-ρ^2$. A packet can remove at most
   $b$ bits of entropy per component. Gaussian maximum entropy at MSE $D$
   gives $\tfrac12\log_2(2πeD) ≥ \tfrac12\log_2(2πev)-b$,
   hence $D ≥ v/4^b$ in expectation. At zero correlation no causal predictor
   has information about the next draw. AR1 and both LPC predictors reduce
   exactly to RTN. The bound alone does not order two finite scalar codecs.
2. **Model prediction.** The AR1 noise model gives gain $1/V$ over direct
   rounding. Its +3 dB crossing is $\sqrt{(g-1)/(g-c)}$ for $g=10^{0.3}$.
   Actual rounding errors can depend on the input and the initial rows.
3. **Measured gate.** For AR1 on values and RoPE on keys, scan
   $ρ=0,0.01,\ldots,0.99$. At zero both sources use the same white control.
   Divide the smaller baseline sum of squared errors by the predictor's.
   WIN requires the tenth power of this ratio to reach 1000 and stay there
   on the remaining grid. Python compares the recorded binary64 sums as
   exact fractions. The first passing point gives the sampled crossover.
   A single synthetic realization cannot establish a continuous threshold.

SNR is $-20\log_{10}$ of relative Frobenius error. Logit RMSE uses all
$16 × 512$ scaled dot products against a separate set of standard normal
queries. For value rows this tests their distortion if used as keys.
C timings report median CPU time over three batches of four streams. They
cover encoding, packing, unpacking and reconstruction with shared prediction,
excluding model setup, data generation and scoring. Python independently
packs and reconstructs 32 rotating tokens, checking every byte and decoded
value against C (absolute tolerance $10^{-12}$ for floating point). The
fixture timings use three batches of 64 passes in C and three passes in
Python, reporting the median per element. No random-access decoding or
end-to-end inference throughput is measured.

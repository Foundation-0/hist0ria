# Zolotarev maps for polar factors and whitening

## The historical problem

**Source-checked.** E. I. Zolotarev, *Application of elliptic functions
to questions of functions deviating least and most from zero*, Zapiski
Imperatorskoi Akademii Nauk **30** (1877), no. 5. We used the
[collected works scan](https://history-of-approximation-theory.com/fpapers/zolo1.pdf),
title page and [Problem IV, §26, p. 45](https://history-of-approximation-theory.com/fpapers/zolo1.pdf#page=45).
His rational fraction must be at least one on $[1,1/k]$ and at most
minus one on its reflection. Minimize its largest magnitude there,
with one degree equal to $n$ and the other at most $n$.
The [odd product on p. 56](https://history-of-approximation-theory.com/fpapers/zolo1.pdf#page=56)
and [even product (8) on p. 58](https://history-of-approximation-theory.com/fpapers/zolo1.pdf#page=58)
use the elliptic tangent $\mathrm{tn}=\mathrm{sn}/\mathrm{cn}$.

**Reading.** Multiply the independent variable by $k$ and center the
range of the positive branch about one. This gives the modern minimax
sign problem. For the even product the factor at $K'$ is one, and
$\mathrm{tn}(K'-u)=1/(k\,\mathrm{tn}(u))$ reverses the denominator
indices. The matrix algorithms below follow
[Nakatsukasa and Freund, §§3–4](https://people.maths.ox.ac.uk/nakatsukasa/publishedpdf/zoloeigsvd.pdf)
and [Gawlik, Lemma 11 and (54)–(59)](https://webpages.scu.edu/ftp/egawlik/pdf/Ga2018.pdf#page=14).

## Poles, residues and normalization

Write $\ell=k$, $k'=\sqrt{1-\ell^2}$ and $K'=K(k')$. For degree
$d=2r$ or $2r+1$, arguments $u_i=iK'/d$ and modulus $k'$ give

$$
c_i=\ell^2\frac{\mathrm{sn}^2 u_i}{\mathrm{cn}^2 u_i}
=\frac{\mathrm{dn}^2 u_i}{\mathrm{cn}^2 u_i}-1,\qquad 1\le i<d.
$$

The subtraction follows from $\mathrm{dn}^2=\mathrm{cn}^2+\ell^2\mathrm{sn}^2$.
Computing the left expression avoids cancellation. The
[AGM descent](https://dlmf.nist.gov/22.20#ii) in [zolotarev.h](zolotarev.h)
starts at $(a_0,b_0)=(1,\ell)$, replaces the pair by its arithmetic and
geometric means, and saves $t_j=(a_j-b_j)/(a_j+b_j)$ before each step.
Since $K'=\pi/(2a_\infty)$ the terminal angle is
$\phi_N=2^{N-1}\pi i/d$. Descend by
$\phi_j=(\phi_{j+1}+\arcsin(t_j\sin\phi_{j+1}))/2$.
Sine and cosine of $\phi_0$ give sn and cn. Use the hypotenuse of cn
and $\ell\,\mathrm{sn}$ for dn. Reflect the upper half with
$c_{d-i}=\ell^2/c_i$. All numerical coefficients use binary64 and libm.

With $p_j=c_{2j-1}$, multiply by $t+p_j$ and substitute $t=-p_j$ to
obtain the residues

$$
h(t)=\frac{\prod_{2i<d}(t+c_{2i})}{\prod_{j=1}^r(t+p_j)}
=(d\bmod 2)+\sum_{j=1}^r\frac{w_j}{t+p_j},\qquad
w_j=\frac{\prod_{2i<d}(c_{2i}-p_j)}{\prod_{k\ne j}(p_k-p_j)}.
$$

Products start at one. A pure sum needs $2r$ subdivisions. With $2r+1$
subdivisions the two products have equal degree and the leading term
is essential. For $F(x)=xh(x^2)$ take $L=F(\ell)$ and $U=F(1)$ for
odd degree, $U=F(\ell/\mathrm{dn}(u_1))$ for even degree.
Multiply by $M=2/(L+U)$. The next interval is $[ML,MU]$. For any new
interval $[a,b]$ use $\ell=a/b$ and apply the map to $x/b$, so poles
scale by $b^2$, residues by $b$ and the constant by $1/b$.

**Computed control.** At $d=2$, $\ell=1/4$, the pole is $1/4$.
The centered fraction $(10/9)x/(x^2+1/4)$ takes values
$8/9,10/9,8/9$ at $1/4,1/2,1$. Replacing the pole by $5/4$ loses
equality at the endpoints. [Tests](test_matrix.py) check this in
rational arithmetic and count alternating extrema on a separate grid.

## Matrix work

For $G=U\Sigma V^T$, the polar factor $UV^T$ is the upper right block
of the sign of the symmetric dilation with off-diagonal blocks $G,G^T$.
Start $X=G$ with unit spectral norm and apply $Xh(X^TX)$, now including
normalization in $h$. The rational kernel solves shifted systems by
Cholesky. For poles below $10^{-6}$ it instead factors the vertical
stack of $X$ and $\sqrt p I$ by thin QR. Its two Q blocks satisfy
$Q_1Q_2^T/\sqrt p=X(X^TX+pI)^{-1}$ since $R^TR=X^TX+pI$.

For $H_a$ with largest eigenvalue one, start $Y=H_a$, $Z=I$. Compute
$D=h(ZY)$, then $Z\gets DZ$, $Y\gets YD$. In exact arithmetic the pair
commutes, $Y=H_aZ$ persists and each eigenvalue of $H_a^{1/2}Z$ follows
the sign map. Thus $Z$ approaches $H_a^{-1/2}$. Use $\ell=1/\sqrt\kappa$.
Form each shifted inverse by Cholesky and reuse the resulting $D$.
Defer updating $Y$ until a further step needs it.

* NS uses $h(t)=(3-t)/2$. PE uses $h(t)=a+bt+ct^2$ from the
  [Polar Express minimax exchange, Appendix F](https://arxiv.org/pdf/2505.16932#page=25).
  Solve $ax+bx^3+cx^5\pm E=1$ on the endpoints and two interior
  points with alternating signs. Replace the interior pair by the
  positive roots of $a+3bx^2+5cx^4=0$ and repeat until the extremal
  errors agree to $2\cdot10^{-14}$. Advance to $[1-E,1+E]$.
  On intervals narrower than five parts per million use the limiting
  quintic $(15s-10s^3+3s^5)/8$ with $s=x/b_{\rm upper}$.
* Z2, Z4, Z6, Z8, Z10 and Z11 each run once and twice with the
  interval updated between applications. The degree here is for
  one map. NS and PE get one cleanup step beyond their predicted
  binary64 convergence. No cap of five optimizer steps applies.
* At step $j$ polar NS costs $2j$ dense products and PE costs $3j$.
  Polar Z costs $j$ Gram products plus $jr$ shifted solves, with one
  extra product per QR. Whitening NS costs $3(j-1)$ products, PE adds
  $j$ more, and Z adds $jr$ Cholesky inversions to the NS product count.
  These counts distinguish operations that have very different costs.

## Fixtures and decision

**Computed.** The [driver](matrix.py) uses dimension $n$ and seed
$1877+n$. The synthetic gradient has independent orthogonal factors
from Gaussian QR and log-spaced singular values from 1 to $1/\kappa$.
The whitening input starts with $4n$ independent real Gaussian rows
with population covariance $I+(2\kappa-1)vv^T$ for a random unit vector.
For their uncentered sample covariance $W$ and extreme eigenvalues
$m,M$ use $a=(M-\kappa m)/(\kappa-1)$ and
$H_a=(W+aI)/(M+a)$. This gives the requested condition number with a
random Wishart bulk. Each size reuses the same underlying draws across
condition numbers. These fixtures model optimizer and whitening inputs.
They contain no trained parameters or measured Hessian traces.

Use $\|X^TX-I\|_F/\sqrt n$ for the polar gate and relative Frobenius
distance from the NumPy eigh result for whitening. Also record relative
distance to the SVD polar factor, since orthogonality alone cannot
establish the orientation. SVD and eigh are binary64 LAPACK references.
Disagreement at the tightest tolerance can include oracle error.

The [C11 kernel](matrix.c) records cumulative wall times with
`timespec_get` in three passes after an untimed accuracy pass. The
NumPy oracle clock includes reconstruction of the output in each of
three calls after warm-up. Take the median. All methods receive the
same normalized matrix. Generating inputs, estimating spectral bounds,
choosing schedules, allocating the C workspace, transferring fixtures
and checking errors are outside the clocks. The comparison assumes
known bounds and precomputed coefficients. It measures serial kernels.

[Records](results.json) give the first strict hit at each tolerance
and last step for NS and PE, both steps for every Z map, and the oracle
time. Each vector holds step, products, Cholesky count, QR count, gate
error, relative distance to the reference and cumulative milliseconds.
Choose the fastest qualifying Z prefix. Report every sampled crossing
against NS and the oracle, then require 5% less time than **all** three
controls for WIN. A missing hit cannot win. A later loss breaks any
inference of a persistent threshold. No interpolation between sampled
condition numbers is made.

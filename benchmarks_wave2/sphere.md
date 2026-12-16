# Two planispheres on a sphere

**WIN for angular fidelity.** The two stereographic charts have equal
scale in orthogonal directions everywhere they are used. They also give
the smallest global peak and RMS Laplacian errors at 4 KiB. At 32 KiB
the polar peak falls from 657 for equirectangular coordinates to 36.1
for the two disks, but the cube reaches 30.2.

**OBSTRUCTION for general interpolation.** Equirectangular coordinates
win on harmonic and kernel RMS across all three sizes and both regions.
The cube has the smallest quadrature errors. These are results for the
specified grids and boundary rules. Conformality alone cannot determine
the best spacing or stencil.

## Geometry

For sign $s=+1$ in the north and $-1$ in the south, project to
$u+iv=(x+iy)/(1+sz)$. With $q=1+u^2+v^2$, lift to
$(2u,2v,s(2-q))/q$. Both maps are defined at the equator, where the
north wins ties. The opposite chart gives $1/\bar\zeta$ on the
overlap away from the poles. Reversing its imaginary axis gives the
orientation-preserving Möbius transition $1/\zeta$.
The two columns of the inverse differential are

$$
\frac{2}{q^2}(q-2u^2,-2uv,-2su),\qquad
\frac{2}{q^2}(-2uv,q-2v^2,-2sv).
$$

Their Gram matrix is $(2/q)^2 I$, the Cauchy–Riemann isotropy
condition with metric factor $\lambda=2/q$. The Python oracle checks
these identities at rational points. The C code checks round trips
through the selected face for every grid node.

The continuous distortion measure is the ratio $K$ of larger to smaller
singular value of the inverse map. Stereo has $K=1$. Longitude and
colatitude $(u,v)$ give $K=1/\sin v$, singular at the poles. Each cube
face normalizes a cyclic permutation of $(\pm1,u,v)$, choosing the
largest absolute component as face normal. The radial and transverse
scales are $1/q$ and $1/\sqrt q$, so $K=\sqrt q$. The report measures
$K-1$ on the same finite, off-pole probes for every budget.

The area per unit coordinate area is $(1+|z|)^2$, $\sin v$ or
$\max(|x|,|y|,|z|)^3$, respectively. In the belt within 15° of the
equator the largest-to-smallest ratios are $(1+\sin 15°)^2$,
$1/\cos 15°$ and $(\sqrt2/\cos 15°)^3$. Equirectangular spacing
has the least area variation there.

## Equal storage

| KiB cap | Values | Bytes | Stereo | Equirectangular | Cube |
|---|---:|---:|---|---|---|
| 4 | 480 | 3,840 | 2 × 15 × 16 | 30 × 16 | 6 × 8 × 10 |
| 16 | 2,040 | 16,320 | 2 × 30 × 34 | 60 × 34 | 6 × 17 × 20 |
| 32 | 4,050 | 32,400 | 2 × 45 × 45 | 90 × 45 | 6 × 25 × 27 |

Each scalar field gets one binary64 table, including repeated poles,
face edges and the portions of both stereographic squares outside the
unit disks. Those corners supply overlapping stencil values. The two
square charts and the six cube faces span $[-1,1]^2$. Longitude is
periodic, with no duplicate endpoint. All other axes include both ends.
Queries, weights and derivative coefficients are computed on demand.
The residual bytes stay unused to match point counts across factorizations.

## Operators and oracles

- Each region has 1,024 golden-angle probes spaced uniformly in $z$,
  globally or alternating between caps within 15° of the poles. Both exact
  poles are added for field measurements. Maxima and RMS pool all
  point–field pairs within each operator. These are sampled errors.
- The 169 real orthonormal harmonics through degree 12 use a Cartesian
  associated Legendre recurrence with cosine and sine components.
  Closed forms for two low modes and the addition theorem check the
  normalization. The Laplacian oracle is $-\ell(\ell+1)Y_\ell^m$.
- The unnormalized attention kernel is $\exp(4x\cdot k)$ for
  $k=(0,0,1),(1,0,0),(1,2,2)/3$. Each key is a rotation of the polar
  axis. This tests directional queries on the sphere, with no dependence
  on roll. Both harmonic and kernel references are evaluated analytically
  at the original Cartesian query in binary64.
- Global quadrature uses normalized Jacobian weights. Each incident cube
  edge halves a node's weight. Disk nodes on the equator get half weight
  and nodes outside the disk get zero. This simple cut at the disk edge
  loses accuracy. The exact area means are zero for nonconstant harmonics,
  $1/\sqrt{4\pi}$ for the constant and $\sinh(4)/4$ for every kernel.

All methods interpolate with a tensor product of two four-point Lagrange
polynomials. At boundaries the stencil shifts inward except for periodic
longitude. Differentiate that same polynomial $f$ to estimate the
Laplace–Beltrami operator. The code tests all three formulas on a mixed
quadratic before measuring.

| Chart | Laplacian |
|---|---|
| Stereo | $q^2(f_{uu}+f_{vv})/4$ |
| Equirectangular | $f_{uu}/\sin^2v+f_{vv}+\cot(v)f_v$ |
| Cube | $q[(1+u^2)f_{uu}+2uvf_{uv}+(1+v^2)f_{vv}+2uf_u+2vf_v]$ |

At an exact pole the equirectangular rule uses twice the difference
between the first ring mean and the pole, divided by $1-\cos(\Delta v)$.
Near a pole, cancellation between independently approximated derivative
terms can fail. That effect contributes to the large equirectangular
peak. The gate requires lower peak and lower RMS than both competitors,
separately for each operator, region and budget.

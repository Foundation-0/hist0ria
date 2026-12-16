# Three historical methods on one CPU

[Measurements by budget and operator](RESULTS.md) include the losing
cases. Those measured tables are `sampled`, local and unchecked by CI; only the exact witnesses and a few bounds are covered by tests. The references and controls below distinguish exact identities
from numerical results on a finite sample.

| Experiment | Where it won on this run | Where it fell short |
|---|---|---|
| [Projective nomography](laws.md) | At 4 KiB Kepler and Shockley beat Newton at all three accuracy targets. Shockley also won at 16 KiB. | Colebrook was faster with Newton. Bilinear lookup always had lower raw latency. A coupled control rules out a global chart. |
| [Dual stereographic charts](sphere.md) | Exact angular fidelity and the lowest global Laplacian errors at 4 KiB | Equirectangular grids had lower harmonic and kernel RMS. The cube won on global quadrature. |
| [Closed-loop prediction](predict.md) | At 3 bits and ρ = 0.95, advancing the rotary phase raised key SNR from 15.970 to 24.330 dB. Both direct and Hadamard rounding scored below 14.5 dB. | White noise gave no predictive gain. Open-loop differencing accumulated error. |

## Run locally

Use Python 3.11 or later, its standard library and a C11 compiler with
binary64 and libm. From the repository root, run

```bash
export CUDA_VISIBLE_DEVICES="" WEIGHTS=0
python3 -I -B benchmarks_wave2/run.py
for mode in "-I -B" "-I -O -B" "-I -B -W error"; do
  python3 $mode -m unittest discover -s benchmarks_wave2
done
SANITIZE=1 python3 -I -B -W error benchmarks_wave2/run.py >/dev/null
```

The runner builds in a temporary directory with `-std=c11 -O3 -Wall
-Wextra -Werror`, honors `CC` and uses one logical CPU when affinity is
available. Each of `laws.py`, `sphere.py` and `predict.py` also runs by
itself. Sanitizer mode needs AddressSanitizer and UndefinedBehaviorSanitizer.
Use release builds for timing. CI runs the regression tests alongside
the four existing studies in each isolated Python mode.

The tests verify rational witnesses, analytic solutions and encoded
bytes. Timing and the finite correlation sweep belong to the full
benchmark. All inputs are generated locally. No weights, network access
or accelerator are needed. These are modern experiments with historical
methods. The results apply to the specified CPU, grids and synthetic
sources. No priority or historical reconstruction is claimed.

## Historical sources

* [A contemporary review of d'Ocagne's 1899 treatise](https://www.persee.fr/doc/bastr_0572-7405_1899_num_16_1_11519_t1_0364_0000_1)
  describes the move from intersecting lines to aligned points.
  [Hewes, equation 1](https://upload.wikimedia.org/wikipedia/commons/0/06/Annals_of_Mathematics_1916_-_1917-_Vol_18_%28IA_sim_annals-of-mathematics_1916-1917_18%29.pdf#page=196)
  gives the determinant form used here.
* [Rosenfeld and Sergeeva, section 6](https://sidoli.w.waseda.jp/Rosenfield_Sergeeva_1977_Stereographic_Projection.pdf#page=41)
  discuss al-Farghānī's proof concerning the projection of circles.
  [The History of Cartography, volume 2, book 1](https://press.uchicago.edu/books/hoc/HOC_V2_B1/HOC_VOLUME2_Book1_chapter2.pdf#page=23)
  describes al-Bīrūnī's treatment of the polar stereographic projection
  common in astrolabes.
* The Bell Laboratories applications by
  [Cutler](https://patents.google.com/patent/US2605361A) and
  [Oliver](https://patents.google.com/patent/US2701274A/en), both filed
  in 1950, cover differential quantization and linear prediction.
  [Elias's predictive coding paper](https://people.videolan.org/~tmatth/papers/elias_predictive_coding.pdf)
  describes reconstruction from prediction errors. The
  [Gaussian rate–distortion formula](https://web.stanford.edu/class/ee376a/files/2017-18/lecture_17.pdf#page=3)
  supplies the information bound.

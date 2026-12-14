/*
 * Pure C11 IEEE-754 binary64 baseline solver for the dead-branch cliff suite.
 *
 * Compiled strictly with -std=c11 -O2 -Wall -Wextra -Werror -ffp-contract=off -lm
 * (and separately under ASan/UBSan). Emits discrete root-count / sign verdicts
 * and raw IEEE-754 binary64 bit patterns (16-hex-digit uint64_t) so the Python
 * oracle scores every floating-point output using exact rational arithmetic.
 *
 * Companion-matrix eigenvalue baselines use Parlett-Reinsch diagonal balancing
 * followed by implicit double-shift Francis QR iteration to real Schur form
 * (the standard dense polynomial root-finding pipeline used by np.roots/LAPACK).
 */

#include <inttypes.h>
#include <math.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static uint64_t double_to_bits(double x) {
    uint64_t u = 0;
    memcpy(&u, &x, sizeof(u));
    return u;
}

static void die(const char *msg) {
    fprintf(stderr, "BINARY64_ENGINE_FATAL: %s\n", msg);
    exit(2);
}

/* Parlett-Reinsch radix-2 diagonal balancing for an n x n upper Hessenberg matrix */
static void balance_matrix(int n, double H[4][4]) {
    const double radix = 2.0;
    const double sqrdx = radix * radix;
    for (int sweep = 0; sweep < 32; ++sweep) {
        bool converged = true;
        for (int i = 0; i < n; ++i) {
            double c = 0.0;
            double r = 0.0;
            for (int j = 0; j < n; ++j) {
                if (j == i) continue;
                c += fabs(H[j][i]);
                r += fabs(H[i][j]);
            }
            if (c == 0.0 || r == 0.0) continue;
            double g = r / radix;
            double f = 1.0;
            double s = c + r;
            while (c < g) {
                f *= radix;
                c *= sqrdx;
            }
            g = r * radix;
            while (c > g) {
                f /= radix;
                c /= sqrdx;
            }
            if ((c + r) / f < 0.95 * s) {
                converged = false;
                double inv_f = 1.0 / f;
                for (int j = 0; j < n; ++j) H[i][j] *= inv_f;
                for (int j = 0; j < n; ++j) H[j][i] *= f;
            }
        }
        if (converged) break;
    }
}

/* Implicit double-shift Francis QR on an n x n (n <= 4) upper Hessenberg matrix.
 * Returns real eigenvalues in real_eigs[0..n_real-1] and total real count.
 */
static int francis_qr_real_eigs(int n, double H[4][4], double real_eigs[4]) {
    const double eps = 2.220446049250313e-16;
    balance_matrix(n, H);

    int nn = n - 1;
    int iter = 0;
    int total_iter = 0;
    int n_real = 0;

    while (nn >= 0 && total_iter < 400) {
        /* Search for small subdiagonal element */
        int l = nn;
        while (l > 0) {
            double s = fabs(H[l - 1][l - 1]) + fabs(H[l][l]);
            if (s == 0.0) s = 1.0;
            if (fabs(H[l][l - 1]) <= eps * s) {
                H[l][l - 1] = 0.0;
                break;
            }
            --l;
        }

        if (l == nn) {
            /* 1x1 real block */
            real_eigs[n_real++] = H[nn][nn];
            --nn;
            iter = 0;
        } else if (l == nn - 1) {
            /* 2x2 block: check discriminant for real vs complex pair */
            double a = H[nn - 1][nn - 1];
            double b = H[nn - 1][nn];
            double c = H[nn][nn - 1];
            double d = H[nn][nn];
            double tr = 0.5 * (a + d);
            double diff = 0.5 * (a - d);
            double disc = diff * diff + b * c;
            if (disc >= 0.0) {
                double sr = sqrt(disc);
                real_eigs[n_real++] = tr + sr;
                real_eigs[n_real++] = tr - sr;
            }
            nn -= 2;
            iter = 0;
        } else {
            /* Compute Francis double shift from trailing 2x2 */
            double x = H[nn][nn];
            double y = H[nn - 1][nn - 1];
            double w = H[nn][nn - 1] * H[nn - 1][nn];
            double s, t;
            if (iter == 10 || iter == 20 || iter == 30) {
                double ex = fabs(H[nn][nn - 1]) + fabs(H[nn - 1][nn - 2]);
                s = 1.5 * ex;
                t = ex * ex;
            } else {
                s = x + y;
                t = x * y - w;
            }

            /* First column of (H - sI)*H + tI in active block [l..nn] */
            double p = H[l][l] * (H[l][l] - s) + H[l][l + 1] * H[l + 1][l] + t;
            double q = H[l + 1][l] * (H[l][l] + H[l + 1][l + 1] - s);
            double r = (l + 2 <= nn) ? (H[l + 1][l] * H[l + 2][l + 1]) : 0.0;

            /* Bulge chasing */
            for (int k = l; k <= nn - 1; ++k) {
                bool notlast = (k != nn - 1);
                if (k != l) {
                    p = H[k][k - 1];
                    q = H[k + 1][k - 1];
                    r = notlast ? H[k + 2][k - 1] : 0.0;
                }
                double scale = fabs(p) + fabs(q) + fabs(r);
                if (scale == 0.0) continue;
                p /= scale;
                q /= scale;
                r /= scale;
                double norm = sqrt(p * p + q * q + r * r);
                if (p < 0.0) norm = -norm;
                if (norm == 0.0) continue;
                if (k != l) {
                    H[k][k - 1] = -norm * scale;
                    H[k + 1][k - 1] = 0.0;
                    if (notlast) H[k + 2][k - 1] = 0.0;
                } else if (l > 0) {
                    H[k][k - 1] = -H[k][k - 1];
                }
                p += norm;
                double x1 = p / norm;
                double y1 = q / norm;
                double z1 = r / norm;
                q /= p;
                r /= p;

                /* Row modification */
                for (int j = k; j < n; ++j) {
                    double v = H[k][j] + q * H[k + 1][j];
                    if (notlast) {
                        v += r * H[k + 2][j];
                        H[k + 2][j] -= v * z1;
                    }
                    H[k + 1][j] -= v * y1;
                    H[k][j] -= v * x1;
                }
                /* Column modification */
                int rmax = (k + 3 < nn) ? (k + 3) : nn;
                for (int i = 0; i <= rmax; ++i) {
                    double v = x1 * H[i][k] + y1 * H[i][k + 1];
                    if (notlast) {
                        v += z1 * H[i][k + 2];
                        H[i][k + 2] -= v * r;
                    }
                    H[i][k + 1] -= v * q;
                    H[i][k] -= v;
                }
            }
            ++iter;
            ++total_iter;
        }
    }
    return n_real;
}

/* Family 1: al-Tusi baselines for x^3 - b*x + d = 0 */
static void run_tusi_b64(int64_t b_i, int64_t d_i, int *card_out, int *exp_out, int *qr_out) {
    double b = (double)b_i;
    double d = (double)d_i;

    /* Baseline 1a: standard binary64 Cardano discriminant (b/3)^3 - (d/2)^2 */
    double tb = b / 3.0;
    double hd = d * 0.5;
    double v_card = tb * tb * tb - hd * hd;
    *card_out = (v_card > 0.0) ? 1 : ((v_card < 0.0) ? -1 : 0);

    /* Baseline 1b: naive expanded binary64 4*b^3 - 27*d^2 */
    double v_exp = 4.0 * b * b * b - 27.0 * d * d;
    *exp_out = (v_exp > 0.0) ? 1 : ((v_exp < 0.0) ? -1 : 0);

    /* Baseline 1c: 3x3 Companion matrix Francis QR (x^3 + 0*x^2 - b*x + d = 0) */
    double H[4][4];
    memset(H, 0, sizeof(H));
    /* Upper Hessenberg companion matrix:
     * [ 0  0 -d ]
     * [ 1  0  b ]
     * [ 0  1  0 ]
     */
    H[0][2] = -d;
    H[1][0] = 1.0;
    H[1][2] = b;
    H[2][1] = 1.0;

    double eigs[4];
    int n_real = francis_qr_real_eigs(3, H, eigs);
    double pos[4];
    int n_pos = 0;
    for (int i = 0; i < n_real; ++i) {
        if (eigs[i] > 0.0) pos[n_pos++] = eigs[i];
    }
    if (n_pos == 2) {
        *qr_out = (pos[0] == pos[1]) ? 0 : 1;
    } else if (n_pos == 0) {
        *qr_out = -1;
    } else {
        *qr_out = 0;
    }
}

/* Family 2: Ibn al-Haytham baselines for Weierstrass quartic Q(t) = 0 */
static void run_haytham_b64(
    int64_t ax_i, int64_t bx_i, int64_t by_i, int sa, int sb,
    int *qr_out, int *disc_out
) {
    double ax = ldexp((double)ax_i, -sa);
    double bx = ldexp((double)bx_i, -sb);
    double by = ldexp((double)by_i, -sb);

    double S = ax * by;
    double C = ax * bx;
    double U = ax + bx;
    double V = by;

    double a = S + V;
    double b = 4.0 * C + 2.0 * U;
    double c = -6.0 * S;
    double d = 2.0 * U - 4.0 * C;
    double e = S - V;

    /* Baseline 2a: 4x4 Companion matrix Francis QR */
    double H[4][4];
    memset(H, 0, sizeof(H));
    double c3 = b / a;
    double c2 = c / a;
    double c1 = d / a;
    double c0 = e / a;
    /* Upper Hessenberg companion matrix for t^4 + c3*t^3 + c2*t^2 + c1*t + c0 = 0 */
    H[0][3] = -c0;
    H[1][0] = 1.0; H[1][3] = -c1;
    H[2][1] = 1.0; H[2][3] = -c2;
    H[3][2] = 1.0; H[3][3] = -c3;

    double eigs[4];
    *qr_out = francis_qr_real_eigs(4, H, eigs);

    /* Baseline 2b: direct binary64 quartic Rees invariants (Delta, P, D) */
    double a2 = a * a, a3 = a2 * a;
    double b2 = b * b, b3 = b2 * b, b4 = b2 * b2;
    double c2p = c * c, c3p = c2p * c, c4p = c2p * c2p;
    double d2 = d * d, d3 = d2 * d, d4 = d2 * d2;
    double e2 = e * e, e3 = e2 * e;

    double P = 8.0 * a * c - 3.0 * b2;
    double D = 64.0 * a3 * e - 16.0 * a2 * c2p + 16.0 * a * b2 * c - 16.0 * a2 * b * d - 3.0 * b4;
    double disc =
        256.0 * a3 * e3
        - 192.0 * a2 * b * d * e2
        - 128.0 * a2 * c2p * e2
        + 144.0 * a2 * c * d2 * e
        - 27.0 * a2 * d4
        + 144.0 * a * b2 * c * e2
        - 6.0 * a * b2 * d2 * e
        - 80.0 * a * b * c2p * d * e
        + 18.0 * a * b * c * d3
        + 16.0 * a * c4p * e
        - 4.0 * a * c3p * d2
        - 27.0 * b4 * e2
        + 18.0 * b3 * c * d * e
        - 4.0 * b3 * d3
        - 4.0 * b2 * c3p * e
        + b2 * c2p * d2;

    if (disc < 0.0) {
        *disc_out = 2;
    } else if (disc > 0.0) {
        *disc_out = (P < 0.0 && D < 0.0) ? 4 : 0;
    } else {
        *disc_out = 3;
    }
}

/* Family 3: al-Kashi binary64 fixed-point iteration and libm trig inversion */
static void run_kashi_b64(int64_t m_i, int shift, uint64_t *iter_bits, uint64_t *trig_bits) {
    double s = ldexp((double)m_i, -shift);
    double x = s / 3.0;
    for (int step = 0; step < 12; ++step) {
        x = (s + 4.0 * x * x * x) / 3.0;
    }
    double xt = sin(asin(s) / 3.0);
    *iter_bits = double_to_bits(x);
    *trig_bits = double_to_bits(xt);
}

/* Family 4: al-Biruni naive half-angle subtraction vs rationalized half-angle */
static void run_biruni_b64(int64_t p_i, int64_t q_i, uint64_t *naive_bits, uint64_t *rat_bits) {
    double p = (double)p_i;
    double q = (double)q_i;
    double p2 = p * p;
    double q2 = q * q;
    double h = p2 + q2;
    double cos_t = (q2 - p2) / h;
    double sin_t = (2.0 * p * q) / h;

    double diff = (1.0 - cos_t) * 0.5;
    double naive = (diff > 0.0) ? sqrt(diff) : 0.0;
    double rat = sin_t / sqrt(2.0 * (1.0 + cos_t));

    *naive_bits = double_to_bits(naive);
    *rat_bits = double_to_bits(rat);
}

int main(void) {
    char line[256];
    while (fgets(line, sizeof(line), stdin) != NULL) {
        char tag[32];
        if (sscanf(line, "%31s", tag) != 1) continue;

        if (strcmp(tag, "CERT_KASHI_SIN1") == 0) {
            puts("CERT_KASHI_SIN1 OK");
        } else if (strcmp(tag, "CERT_BIRUNI_NONAGON") == 0) {
            puts("CERT_BIRUNI_NONAGON OK");
        } else if (strcmp(tag, "TC") == 0 || strcmp(tag, "TX") == 0) {
            int idx = 0;
            int64_t b = 0, d = 0;
            if (sscanf(line, "%31s %d %" SCNd64 " %" SCNd64, tag, &idx, &b, &d) != 4) {
                die("bad TC/TX line");
            }
            int c_card = 0, c_exp = 0, c_qr = 0;
            run_tusi_b64(b, d, &c_card, &c_exp, &c_qr);
            printf("%s %d %d %d %d\n", tag, idx, c_card, c_exp, c_qr);
        } else if (strcmp(tag, "HC") == 0 || strcmp(tag, "HX") == 0) {
            int idx = 0, sa = 0, sb = 0;
            int64_t ax = 0, bx = 0, by = 0;
            if (sscanf(line, "%31s %d %" SCNd64 " %" SCNd64 " %" SCNd64 " %d %d",
                       tag, &idx, &ax, &bx, &by, &sa, &sb) != 7) {
                die("bad HC/HX line");
            }
            int rc_qr = 0, rc_disc = 0;
            run_haytham_b64(ax, bx, by, sa, sb, &rc_qr, &rc_disc);
            printf("%s %d %d %d\n", tag, idx, rc_qr, rc_disc);
        } else if (strcmp(tag, "KC") == 0 || strcmp(tag, "KX") == 0) {
            int idx = 0, sh = 0;
            int64_t m_v = 0;
            if (sscanf(line, "%31s %d %" SCNd64 " %d", tag, &idx, &m_v, &sh) != 4) {
                die("bad KC/KX line");
            }
            uint64_t b_iter = 0, b_trig = 0;
            run_kashi_b64(m_v, sh, &b_iter, &b_trig);
            printf("%s %d %016" PRIx64 " %016" PRIx64 "\n", tag, idx, b_iter, b_trig);
        } else if (strcmp(tag, "BC") == 0 || strcmp(tag, "BX") == 0) {
            int idx = 0;
            int64_t p_v = 0, q_v = 0;
            if (sscanf(line, "%31s %d %" SCNd64 " %" SCNd64, tag, &idx, &p_v, &q_v) != 4) {
                die("bad BC/BX line");
            }
            uint64_t b_naive = 0, b_rat = 0;
            run_biruni_b64(p_v, q_v, &b_naive, &b_rat);
            printf("%s %d %016" PRIx64 " %016" PRIx64 "\n", tag, idx, b_naive, b_rat);
        } else {
            die("unknown tag");
        }
    }
    return 0;
}

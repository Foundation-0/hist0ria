/* Eight-operation atan kernels and application of a single plane rotation. */
#include "bench.h"
#include <gmp.h>
#include <inttypes.h>
#include <math.h>
#include <stdint.h>
#include <string.h>

enum { GRID = 65536, STEPS = 10000, DEPTH = 7, DIRECTIONS = 4*(2*DEPTH + 1) };

static const double coefficients[][4] = {
    {1, -1.0/3, 1.0/5, -1.0/7},
    {1, -1.0/3, 1.0/5, -1.0/12},
    {1, -1.0/3, 1.0/5, -3.0/37},
    {1, -1.0/3, 1.0/5, -10.0/123},
    {0x1.ff8e6b58e9c0cp-1, -0x1.4839e1203bdb0p-2, 0x1.28ec946d4e118p-3, -0x1.39616d7f26340p-5},
    {0x1.ff98f3ed6bf1ep-1, -0x1.48e217564ba38p-2, 0x1.2b8cb3ff640f8p-3, -0x1.3f60a56e82d80p-5},
    {35.0/3, 55.0/9, 10, 35.0/3},
    {0x1.1cb8a0df46502p+4, 0x1.e156f6e73df68p+2, 0x1.ae00fa7597922p+3, 0x1.1cbc01cf86d10p+4}
};
static const char *const names[] = {
    "raw4", "R1", "R2", "R3", "Chebyshev", "Remez", "Pade", "Remez[1/2]"
};
enum { POLYS = 6, METHODS = sizeof coefficients / sizeof coefficients[0] };
_Static_assert(METHODS == sizeof names / sizeof names[0], "missing kernel name");

static double evaluate(int method, double x)
{
    const double *p = coefficients[method];
    double t = x*x;
    if (method >= POLYS)
        return x*(p[0] + t*p[1])/(p[3] + t*(p[2] + t));
    return x*(p[0] + t*(p[1] + t*(p[2] + t*p[3])));
}

static void dump_atan(void)
{
    for (int i = 0; i <= 16; ++i) {
        printf("atan %d", i);
        for (int j = 0; j < METHODS; ++j)
            printf(" %" PRId64, (int64_t)(evaluate(j, i/16.0)*0x1p63));
        putchar('\n');
    }
}

static volatile double sink;

static void bench_atan(void)
{
    static double xs[GRID+1], ys[GRID+1];
    static long double targets[GRID+1];
    for (int i = 0; i <= GRID; ++i) {
        xs[i] = (double)i / GRID;
        targets[i] = atanl(xs[i]);
    }
    for (int m = 0; m < METHODS; ++m) {
        double samples[5];
        for (int rep = -1; rep < 5; ++rep) {
            double start = bench_now();
            for (int i = 0; i <= GRID; ++i)
                ys[i] = evaluate(m, xs[i]);
            double elapsed = bench_now() - start;
            if (rep >= 0)
                samples[rep] = elapsed / (GRID + 1);
            double sum = 0;
            for (int i = 0; i <= GRID; ++i)
                sum += ys[i];
            sink = sum;
        }
        long double peak = 0;
        int witness = 0;
        for (int i = 0; i <= GRID; ++i) {
            long double e = fabsl(ys[i] - targets[i]);
            if (!isfinite(e))
                exit(EXIT_FAILURE);
            if (e > peak) {
                peak = e;
                witness = i;
            }
        }
        printf("atan %-9s " BENCH_UNIT "/eval %.4f max_abs %.10Le at %d/%d at_one_abs %.10Le\n",
               names[m], bench_median(samples), peak, witness, GRID,
               fabsl(ys[GRID] - targets[GRID]));
    }
}

/* (2+i)^14 = A+iB. The reduced common denominator is a power of D. */
enum { A = 76443, B = 16124, D = 78125 };

static void exact_chain(int dump)
{
    mpz_t x, y, d, u, v;
    mpz_inits(x, y, d, u, v, NULL);
    double samples[5];
    for (int rep = -1; rep < (dump ? 0 : 5); ++rep) {
        mpz_set_ui(x, 1);
        mpz_set_ui(y, 0);
        mpz_set_ui(d, 1);
        double start = bench_now();
        for (int k = 1; k <= STEPS; ++k) {
            mpz_mul_ui(u, x, A);
            mpz_submul_ui(u, y, B);
            mpz_mul_ui(v, y, A);
            mpz_addmul_ui(v, x, B);
            mpz_mul_ui(d, d, D);
            mpz_swap(x, u);
            mpz_swap(y, v);
            if (dump && (k <= 2 || k == STEPS))
                gmp_printf("rotate %d %Zx %Zx %Zx\n", k, x, y, d);
        }
        double elapsed = bench_now() - start;
        if (rep >= 0)
            samples[rep] = elapsed / STEPS;
    }
    mpz_mul(u, x, x);
    mpz_addmul(u, y, y);
    mpz_mul(v, d, d);
    if (mpz_cmp(u, v) || (mpz_divisible_ui_p(x, 5) && mpz_divisible_ui_p(y, 5)))
        exit(EXIT_FAILURE);
    if (!dump)
        printf("rotation exact " BENCH_UNIT "/step %.4f drift 0 denominator_bits %zu\n",
               bench_median(samples), mpz_sizeinbase(d, 2));
    mpz_clears(x, y, d, u, v, NULL);
}

static int compare_angle(const void *a, const void *b)
{
    long double x = *(const long double *)a, y = *(const long double *)b;
    return (x > y) - (x < y);
}

static void coverage(long double pi)
{
    long double angles[DIRECTIONS + 1];
    int m = 1, n = 0, count = 0;
    for (int k = 0; k <= DEPTH; ++k) {
        for (int side = 1; side >= (k ? -1 : 1); side -= 2) {
            int a = m*m - n*n, b = side*2*m*n;
            for (int q = 0; q < 4; ++q) {
                angles[count++] = atan2l(b, a);
                int previous = a;
                a = -b;
                b = previous;
            }
        }
        int old_m = m;
        m = 2*m - n;
        n = old_m + 2*n;
    }
    if (count != DIRECTIONS)
        exit(EXIT_FAILURE);
    qsort(angles, count, sizeof *angles, compare_angle);
    angles[count] = angles[0] + 2*pi;
    long double gap = 0;
    for (int j = 0; j < count; ++j)
        gap = fmaxl(gap, angles[j+1] - angles[j]);
    printf("cover radius_rad regular%d %.10Lf uniform%d %.10Lf uniform64 %.10Lf\n",
           count, gap/2, count, pi/count, pi/64);
}

static void binary_chain(const char *name, double a, double b, int normalise)
{
    double samples[5], x = 0, y = 0;
    for (int rep = -1; rep < 5; ++rep) {
        x = 1;
        y = 0;
        double start = bench_now();
        for (int k = 1; k <= STEPS; ++k) {
            double u = x*a - y*b;
            y = x*b + y*a;
            x = u;
            if (normalise && (k % 64 == 0 || k == STEPS)) {
                double scale = 1 / sqrt(x*x + y*y);
                x *= scale;
                y *= scale;
            }
        }
        double elapsed = bench_now() - start;
        if (rep >= 0)
            samples[rep] = elapsed / STEPS;
        sink = x + y;
    }
    long double drift = hypotl(x, y) - 1;
    if (!isfinite(drift) || fabsl(drift) > 1e-10L)
        exit(EXIT_FAILURE);
    printf("rotation %s " BENCH_UNIT "/step %.4f drift %+.10Le\n", name, bench_median(samples), drift);
}

int main(int argc, char **argv)
{
    if (argc == 2 && strcmp(argv[1], "--dump") == 0) {
        dump_atan();
        exact_chain(1);
        return 0;
    }
    if (argc != 1)
        return EXIT_FAILURE;
    bench_atan();
    long double pi = acosl(-1);
    coverage(pi);
    exact_chain(0);
    binary_chain("same", (double)A/D, (double)B/D, 0);
    binary_chain("same-normalised", (double)A/D, (double)B/D, 1);
    long double angle = atan2l(B, A);
    for (int count = DIRECTIONS; count <= 64; count += 4) {
        long double step = 2*pi/count;
        long double rounded = roundl(angle/step)*step;
        binary_chain(count == 64 ? "uniform64" : "uniform60",
                     (double)cosl(rounded), (double)sinl(rounded), 0);
    }
    return 0;
}

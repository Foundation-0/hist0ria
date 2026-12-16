/* Compare all evaluators on the same shuffled, exactly representable inputs. */
#include <float.h>
#include <inttypes.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#ifdef USE_MPFR
#include <mpfr.h>
#endif

_Static_assert(sizeof(float) == 4 && FLT_MANT_DIG == 24, "need IEEE binary32");
_Static_assert(sizeof(double) == 8 && DBL_MANT_DIG == 53, "need IEEE binary64");

enum { TANH, ERF, GELU, FUNCTIONS };
enum { NESTED, PADE, HORNER, ESTRIN, LIBM, METHODS };
enum { POINTS = 8193, BINS = 16 };
static const char *functions[] = {"tanh", "erf", "gelu"};
static const char *methods[] = {"nested", "pade", "horner", "estrin", "libm"};
typedef struct { float f; double d; long double ld; } Oracle;
static Oracle ref[FUNCTIONS][POINTS];
static float input[POINTS];
static volatile double sink;

static void reference(int n)
{
#ifdef USE_MPFR
    mpfr_t t, x, root;
    mpfr_inits2(128, t, x, root, (mpfr_ptr)0);
    mpfr_sqrt_ui(root, 2, MPFR_RNDN);
    for (int i = 0; i < n; i++) {
        mpfr_set_flt(x, input[i], MPFR_RNDN);
        for (int f = 0; f < FUNCTIONS; f++) {
            if (f == TANH) mpfr_tanh(t, x, MPFR_RNDN);
            else if (f == ERF) mpfr_erf(t, x, MPFR_RNDN);
            else {
                mpfr_div(t, x, root, MPFR_RNDN);
                mpfr_neg(t, t, MPFR_RNDN);
                mpfr_erfc(t, t, MPFR_RNDN);
                mpfr_mul(t, t, x, MPFR_RNDN);
                mpfr_div_2ui(t, t, 1, MPFR_RNDN);
            }
            ref[f][i] = (Oracle){mpfr_get_flt(t, MPFR_RNDN), mpfr_get_d(t, MPFR_RNDN),
                                 mpfr_get_ld(t, MPFR_RNDN)};
        }
    }
    mpfr_clears(t, x, root, (mpfr_ptr)0);
    mpfr_free_cache();
#else
    for (int i = 0; i < n; i++) {
        long double x = input[i];
        long double vals[] = {tanhl(x), erfl(x), x*erfcl(-x/sqrtl(2))/2};
        for (int f = 0; f < FUNCTIONS; f++)
            ref[f][i] = (Oracle){(float)vals[f], (double)vals[f], vals[f]};
    }
#endif
}

static int compare(const void *a, const void *b)
{
    double x = *(const double *)a, y = *(const double *)b;
    return (x > y) - (x < y);
}

#define PREC 32
#define T float
#define FN(name) name##f
#include "activation_kernels.h"
#undef FN
#undef T
#undef PREC

#define PREC 64
#define T double
#define FN(name) name
#include "activation_kernels.h"

static uint32_t random_word(void)
{
    static uint32_t state = 1909;
    state = state * UINT32_C(1664525) + UINT32_C(1013904223);
    return state;
}

int main(int argc, char **argv)
{
    int quick = argc == 2 && !strcmp(argv[1], "--check");
    if (argc != 1 && !quick) return 2;
    int n = quick ? 513 : POINTS;
    for (int i = 0; i < n; i++) {
        /* Keep half-unit boundaries, jitter interior points by < 1/4 step. */
        float delta = i % ((n-1)/32) ? (random_word() >> 9)*0x1p-24f - 0.25f : 0;
        float x = (i - (n-1)/2 + delta)*(16.0f/(n-1));
        int j = (int)(random_word() % (unsigned)(i+1));
        input[i] = input[j];
        input[j] = x;
    }
    reference(n);
    runf(n, quick);
    run(n, quick);
    return 0;
}

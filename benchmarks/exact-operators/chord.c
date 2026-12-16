/* Two interfaces: a known triple sine and a signed radian angle. */
#include "bench.h"

#include <emmintrin.h>
#include <float.h>
#include <inttypes.h>
#include <math.h>
#include <stdint.h>
#include <string.h>

_Static_assert(DBL_MANT_DIG == 53 && sizeof(double) == 8, "need binary64");
_Static_assert(LDBL_MANT_DIG >= 64, "accuracy audit needs extended precision");
_Static_assert((-2 >> 1) == -1, "CORDIC needs arithmetic right shift");

typedef __uint128_t wide;
enum { COUNT = 100000 };
#define PI62 UINT64_C(14488038916154245685)

#define THIRD UINT64_C(0xaaaaaaaaaaaaaaab)
#define TRIPLE_SCALE UINT64_C(2213609288845146194)
#define DIRECT_SCALE UINT64_C(737869762948382065)
#define FACT_3 UINT64_C(768614336404564651)
#define FACT_5 UINT64_C(38430716820228233)
#define FACT_7 UINT64_C(915017067148291)
#define FACT_9 UINT64_C(12708570377060)
#define FACT_11 UINT64_C(115532457973)
#define FACT_13 UINT64_C(740592679)
#define GAIN_30 INT32_C(652032874)
#define GAIN_62 INT64_C(2800459870029452954)

/* Q2.62 nonnegative products rounded to nearest, ties up. */
static inline uint64_t mul(uint64_t a, uint64_t b)
{
    return (uint64_t)(((wide)a*b + (UINT64_C(1) << 61)) >> 62);
}

/* floor((a+1)/3) by a reciprocal rounded upwards at bit 65. */
static inline uint64_t third(uint64_t a)
{
    return (uint64_t)(((wide)(a+1)*THIRD) >> 65);
}

/* 0 <= s <= 1/5 on the Q2.62 grid. */
static uint64_t trisect(uint64_t s)
{
    uint64_t x = third(s);
#if defined(__GNUC__) && !defined(__clang__)
#pragma GCC unroll 1
#endif
    for (int k = 0; k < 12; ++k) {
        uint64_t next = third(s + mul(4*x, mul(x, x)));
        if (x == next) break;
        x = next;
    }
    return x;
}

/* Evaluate sin(u) for 0 <= u <= 1/5 by Horner's rule.
   The coefficients are round(2^62/j!) for odd j in [3,13]. */
static inline uint64_t small_sine(uint64_t u)
{
    uint64_t z = mul(u, u);
    uint64_t a = FACT_11 - mul(z, FACT_13);
    a = FACT_9 - mul(z, a);
    a = FACT_7 - mul(z, a);
    a = FACT_5 - mul(z, a);
    a = FACT_3 - mul(z, a);
    return u - mul(mul(u, z), a);
}

static inline uint64_t quintuple(uint64_t x)
{
    uint64_t z = mul(x, x);
    return 5*x - mul(4*x, 5*z - 4*mul(z, z));
}

/* |t| <= pi in units of 2^-50. The unsigned intermediate holds pi. */
static inline uint64_t fold(int64_t t)
{
    uint64_t a = (uint64_t)(t < 0 ? -t : t) << 12;
    return a < PI62-a ? a : PI62-a;
}

static int64_t reconstructed(int64_t t, int cubic)
{
    /* Q0.64 reciprocal constants 3/25 or 1/25. */
    uint64_t factor = cubic ? TRIPLE_SCALE : DIRECT_SCALE;
    uint64_t u = (uint64_t)(((wide)fold(t)*factor + (UINT64_C(1) << 63)) >> 64);
    uint64_t s = small_sine(u);
    uint64_t x = cubic ? trisect(s) : s;
    int64_t y = (int64_t)quintuple(quintuple(x));
    return t < 0 ? -y : y;
}

/* round(2^b atan(2^-i)) in radians. */
static const int32_t atan30[] = {
    843314857, 497837829, 263043837, 133525159,
    67021687, 33543516, 16775851, 8388437,
    4194283, 2097149, 1048576, 524288,
    262144, 131072, 65536, 32768,
    16384, 8192, 4096, 2048,
    1024, 512, 256, 128,
    64, 32, 16, 8, 4, 2, 1
};

static const int64_t atan62[] = {
    3622009729038561421, 2138197195906305897, 1129764675555192497, 573486189672913778,
    287855953345232185, 144068303048368715, 72051730834756822, 36028064038054493,
    18014306884351854, 9007187801521084, 4503598195715550, 2251799634728303,
    1125899884473003, 562949950625109, 281474976361131, 140737488311637,
    70368744172203, 35184372088149, 17592186044331, 8796093022197,
    4398046511103, 2199023255552, 1099511627776, 549755813888,
    274877906944, 137438953472, 68719476736, 34359738368,
    17179869184, 8589934592, 4294967296, 2147483648,
    1073741824, 536870912, 268435456, 134217728,
    67108864, 33554432, 16777216, 8388608,
    4194304, 2097152, 1048576, 524288,
    262144, 131072, 65536, 32768,
    16384, 8192, 4096, 2048,
    1024, 512, 256, 128,
    64, 32, 16, 8, 4, 2, 1
};

static int32_t cordic32(int64_t t)
{
    int32_t x = GAIN_30, y = 0;
    int32_t z = (int32_t)((fold(t) + (UINT64_C(1) << 31)) >> 32);
    for (int i = 0; i <= 30; ++i) {
        int32_t mask = z >> 31;
        int32_t dx = ((y >> i) ^ mask) - mask;
        y += ((x >> i) ^ mask) - mask;
        x -= dx;
        z -= (atan30[i] ^ mask) - mask;
    }
    return t < 0 ? -y : y;
}

static int64_t cordic64(int64_t t)
{
    int64_t x = GAIN_62, y = 0;
    int64_t z = (int64_t)fold(t);
    for (int i = 0; i <= 62; ++i) {
        int64_t mask = z >> 63;
        int64_t dx = ((y >> i) ^ mask) - mask;
        y += ((x >> i) ^ mask) - mask;
        x -= dx;
        z -= (atan62[i] ^ mask) - mask;
    }
    return t < 0 ? -y : y;
}

static int64_t angle[COUNT], fixed[COUNT];
static uint64_t given[COUNT];
static double rad[COUNT], sine3[COUNT], fp[COUNT];
static long double reference[COUNT];

static void setup(void)
{
    for (int i = 0; i < COUNT; ++i) {
        int p = (int)((int64_t)i*65537 % COUNT);
        angle[i] = (int64_t)((__int128_t)(2*p+1-COUNT)*3537118876014220 / COUNT);
        given[i] = (uint64_t)(((wide)(2*p+1) << 50) / (10*COUNT)) << 12;
        rad[i] = (double)angle[i]*0x1p-50;
        sine3[i] = (double)given[i]*0x1p-62;
    }
}

static void from_sine(void)
{
    for (int i = 0; i < COUNT; ++i) fixed[i] = (int64_t)trisect(given[i]);
}

static void from_sine_libm(void)
{
    for (int i = 0; i < COUNT; ++i) fp[i] = sin(asin(sine3[i])/3.0);
}

static void from_angle(void)
{
    for (int i = 0; i < COUNT; ++i) fixed[i] = reconstructed(angle[i], 1);
}

static void polynomial(void)
{
    for (int i = 0; i < COUNT; ++i) fixed[i] = reconstructed(angle[i], 0);
}

static void rotate32(void)
{
    for (int i = 0; i < COUNT; ++i) fixed[i] = cordic32(angle[i]);
}

static void rotate64(void)
{
    for (int i = 0; i < COUNT; ++i) fixed[i] = cordic64(angle[i]);
}

static void from_angle_libm(void)
{
    for (int i = 0; i < COUNT; ++i) fp[i] = sin(rad[i]);
}

/* glibc libmvec, two binary64 lanes per call. No fast-math flags. */
extern __m128d _ZGVbN2v_sin(__m128d);

static void vector_sine(void)
{
    for (int i = 0; i < COUNT; i += 2)
        _mm_storeu_pd(fp + i, _ZGVbN2v_sin(_mm_loadu_pd(rad + i)));
}

static uint64_t raw_bits(double x)
{
    uint64_t u;
    memcpy(&u, &x, sizeof u);
    return u;
}

static uint64_t ordered(double x)
{
    uint64_t u = raw_bits(x);
    return (u >> 63) ? 0-u : u + (UINT64_C(1) << 63);
}

static void measure(const char *name, void (*fn)(void), int bits, long double tolerance)
{
    void (*volatile run)(void) = fn;
    double samples[5];
    run();
    for (int k = 0; k < 5; ++k) {
        double t = bench_now();
        run();
        samples[k] = (bench_now() - t)/COUNT;
    }
    long double worst = 0;
    uint64_t ulps = 0;
    for (int i = 0; i < COUNT; ++i) {
        long double y = bits ? ldexpl((long double)fixed[i], -bits) : fp[i];
        long double err = fabsl(y - reference[i]);
        if (!(err < tolerance)) {
            fprintf(stderr, "%s error at %d exceeds bound: %.5Le\n", name, i, err);
            exit(EXIT_FAILURE);
        }
        if (err > worst) worst = err;
        uint64_t a = ordered((double)y), b = ordered((double)reference[i]);
        uint64_t diff = a > b ? a-b : b-a;
        if (diff > ulps) ulps = diff;
    }
    printf("%-18s %8.3f " BENCH_UNIT "/eval  max_abs %.6Le  max_binary64_ulp %" PRIu64 "\n",
           name, bench_median(samples), worst, ulps);
}

static void dump_row(int i, int64_t t, uint64_t s)
{
    double angle_fp = sin((double)t*0x1p-50);
    double given_fp = sin(asin((double)s*0x1p-62)/3.0);
    double vec = i < COUNT ? fp[i] : _mm_cvtsd_f64(_ZGVbN2v_sin(_mm_set1_pd((double)t*0x1p-50)));
    printf("%d %" PRId64 " %" PRId64 " %" PRIu64 " %" PRIu64
           " %" PRId64 " %" PRId32 " %" PRId64 " %" PRIu64 " %" PRIu64 " %" PRIu64 "\n",
           i, t, reconstructed(t, 1), s, trisect(s), reconstructed(t, 0),
           cordic32(t), cordic64(t), raw_bits(angle_fp), raw_bits(given_fp), raw_bits(vec));
}

int main(int argc, char **argv)
{
    setup();
    if (argc == 2 && strcmp(argv[1], "--dump") == 0) {
        vector_sine();
        for (int i = 0; i < COUNT; ++i) dump_row(i, angle[i], given[i]);
        dump_row(COUNT, 19650660422301, 241356997666611639);
        return 0;
    }
    if (argc != 1) return EXIT_FAILURE;
    puts("Diagnostic errors use long double. The independent audit checks exact bounds.");
    printf("chord N=%d, indexed table bytes: cubic 0, CORDIC32 %zu, CORDIC64 %zu\n",
           COUNT, sizeof atan30, sizeof atan62);
    for (int i = 0; i < COUNT; ++i) reference[i] = sinl(asinl(sine3[i])/3.0L);
    measure("given/cubic", from_sine, 62, 0x1p-61L);
    measure("given/libm", from_sine_libm, 0, 0x1p-53L);
    for (int i = 0; i < COUNT; ++i) reference[i] = sinl(rad[i]);
    measure("angle/cubic", from_angle, 62, 0x1p-55L);
    measure("angle/polynomial", polynomial, 62, 0x1p-55L);
    measure("angle/CORDIC32", rotate32, 30, 0x1p-24L);
    measure("angle/CORDIC64", rotate64, 62, 0x1p-55L);
    measure("angle/libm", from_angle_libm, 0, 0x1p-52L);
    measure("angle/libmvec", vector_sine, 0, 0x1p-49L);
    return 0;
}

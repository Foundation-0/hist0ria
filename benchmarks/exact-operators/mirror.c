/* Unit spherical mirror in the plane through object, eye and centre.
   The aperture contains a single monotone arc or two meeting at its centre.
   See the companion study for the input domain and the independent proof. */
#include "bench.h"
#include <float.h>
#include <fenv.h>
#include <gmp.h>
#include <limits.h>
#include <math.h>
#include <stdint.h>
#include <string.h>

_Static_assert(LONG_MAX >= INT64_MAX && DBL_MANT_DIG == 53, "needs LP64 and binary64");
enum { PER_GROUP = 2500, TOTAL = 4 * PER_GROUP, BITS = 56 };
#define RADIUS 0x1p-12
#define STEP (1L << (BITS - 12))

typedef struct { mpz_t x, y, z; } point;
typedef struct {
    point a, b;
    double ax, ay, bx, by, h;
} ray;
typedef struct { int n; long t[2]; } roots;
typedef struct { double c[5]; } polynomial;

static void fail(const char *message)
{
    fprintf(stderr, "mirror: %s\n", message);
    exit(EXIT_FAILURE);
}

/* GMP truncates towards zero. Compare twice the rational to the sum of
   adjacent doubles, breaking exact ties by the low significand bit. */
static double nearest(mpz_srcptr num, mpz_srcptr den)
{
    mpq_t value, sum, next;
    mpq_inits(value, sum, next, NULL);
    mpq_set_num(value, num);
    mpq_set_den(value, den);
    mpq_canonicalize(value);
    double lo = mpq_get_d(value), hi = nextafter(lo, copysign(INFINITY, lo));
    mpq_set_d(sum, lo);
    mpq_set_d(next, hi);
    mpq_add(sum, sum, next);
    mpq_mul_2exp(value, value, 1);
    int cmp = mpq_cmp(value, sum);
    uint64_t bits;
    memcpy(&bits, &lo, sizeof(bits));
    if ((signbit(lo) ? cmp < 0 : cmp > 0) || (cmp == 0 && (bits & 1)))
        lo = hi;
    mpq_clears(value, sum, next, NULL);
    return lo;
}

static void rotate(point *p, long x, long y, long z, long m, long n)
{
    long c = n*n - m*m, s = 2*m*n;
    mpz_t tmp;
    mpz_inits(tmp, p->x, p->y, p->z, NULL);
    mpz_set_si(p->x, x);
    mpz_mul_si(p->x, p->x, c);
    mpz_set_si(tmp, y);
    mpz_submul_ui(p->x, tmp, s);
    mpz_mul_si(p->y, tmp, c);
    mpz_set_si(tmp, x);
    mpz_addmul_ui(p->y, tmp, s);
    mpz_set_si(p->z, z);
    mpz_mul_si(p->z, p->z, n*n + m*m);
    mpz_clear(tmp);
}

static void generate(ray *r, int i)
{
    int g = i / PER_GROUP, j = i % PER_GROUP;
    long m = 512+j, n = 8192;
    r->h = (double)m / n;
    if (!g) {
        long z = 100000000000L, u = 10000+j;
        m = m*10000 + n;
        n *= 10000;
        rotate(&r->a, z+u, z, z, m, n);
        rotate(&r->b, z+2*u, -2*z, z, m, n);
    } else {
        long z = 1L << (44 + j/250), u = (2-g)*(1+j%25);
        rotate(&r->a, 3, 2, 5, m, n);
        rotate(&r->b, 4*z-12*u, -8*z-3*u, 12*z, m, n);
    }
    r->ax = nearest(r->a.x, r->a.z);
    r->ay = nearest(r->a.y, r->a.z);
    r->bx = nearest(r->b.x, r->b.z);
    r->by = nearest(r->b.y, r->b.z);
}

/* Conic on the circle, times (1+t^2)^2. Coefficients in ascending order. */
static polynomial expand(const ray *r)
{
    double h = r->ax*r->by + r->ay*r->bx;
    double d = r->ax*r->bx - r->ay*r->by;
    double x = r->ax+r->bx, y = r->ay+r->by;
    return (polynomial){{h-y, 2*x-4*d, -6*h, 2*x+4*d, h+y}};
}

static void integers(const ray *r, mpz_t c[5])
{
    const point *a = &r->a, *b = &r->b;
    mpz_t h, d, x, y;
    mpz_inits(h, d, x, y, NULL);
    mpz_mul(h, a->x, b->y);
    mpz_addmul(h, a->y, b->x);
    mpz_mul(d, a->x, b->x);
    mpz_submul(d, a->y, b->y);
    mpz_mul(x, a->x, b->z);
    mpz_addmul(x, a->z, b->x);
    mpz_mul(y, a->y, b->z);
    mpz_addmul(y, a->z, b->y);
    mpz_mul_ui(x, x, 2);
    mpz_mul_ui(d, d, 4);
    mpz_sub(c[0], h, y);
    mpz_sub(c[1], x, d);
    mpz_mul_si(c[2], h, -6);
    mpz_add(c[3], x, d);
    mpz_add(c[4], h, y);
    mpz_clears(h, d, x, y, NULL);
}

static int sign_at(mpz_t c[5], long t, mpz_t work)
{
    mpz_set(work, c[4]);
    for (int i = 3; i >= 0; --i) {
        mpz_mul_ui(work, work, t);
        mpz_add(work, work, c[i]);
    }
    return mpz_sgn(work);
}

static double value(polynomial p, double t)
{
    return (((p.c[4]*t+p.c[3])*t+p.c[2])*t+p.c[1])*t+p.c[0];
}

typedef struct {
    const ray *r;
    int filtered, ready;
    polynomial approx;
    mpz_t c[5], work;
} predicate;

static int test_sign(predicate *state, long t)
{
    if (state->filtered) {
        double v = value(state->approx, (double)t*0x1p-56);
        /* Covers rounding of the geometry, t, coefficients and Horner
           on this aperture only. Derivation in mirror.md. */
        if (fabs(v) > 1024*DBL_EPSILON)
            return v > 0 ? 1 : -1;
    }
    if (!state->ready) {
        mpz_init(state->work);
        for (int i = 0; i < 5; ++i)
            mpz_init(state->c[i]);
        integers(state->r, state->c);
        for (int i = 0; i < 4; ++i)
            mpz_mul_2exp(state->c[i], state->c[i], BITS*(4-i));
        state->ready = 1;
    }
    return sign_at(state->c, t, state->work);
}

/* Intervals supplied here have opposite nonzero endpoint signs. */
static long bisect(predicate *state, long l, long r, int left)
{
    while (r-l > 1) {
        long m = (l+r)/2;
        int s = test_sign(state, m);
        if (!s)
            return (m+1)/2;
        if (s == left)
            l = m;
        else
            r = m;
    }
    return r/2;
}

/* Sign of the normal component of the ray to p at t / 2^55. */
static int side(const point *p, long t)
{
    mpz_t a, b;
    mpz_inits(a, b, NULL);
    mpz_add(a, p->x, p->z);
    mpz_mul_ui(a, a, t);
    mpz_mul_2exp(b, p->y, BITS);
    mpz_sub(a, b, a);
    mpz_mul_ui(a, a, t);
    mpz_sub(b, p->x, p->z);
    mpz_mul_2exp(b, b, 2*(BITS-1));
    mpz_add(a, a, b);
    int sign = mpz_sgn(a);
    mpz_clears(a, b, NULL);
    return sign;
}

static roots bracket(const ray *r, int filtered)
{
    predicate state = {.r = r, .filtered = filtered};
    if (filtered)
        state.approx = expand(r);
    long h = (long)ldexp(r->h, BITS);
    int left = test_sign(&state, h-STEP);
    int centre = test_sign(&state, h);
    int right = test_sign(&state, h+STEP);
    roots out = {0, {-1, -1}};
    if (!centre)
        out.t[out.n++] = h/2;
    if (left*centre < 0)
        out.t[out.n++] = bisect(&state, h-STEP, h, left);
    if (right*centre < 0)
        out.t[out.n++] = bisect(&state, h, h+STEP, centre);
    for (int i = 0; i < out.n; ++i)
        if (side(&r->a, out.t[i])*side(&r->b, out.t[i]) <= 0)
            fail("non-reflecting branch in certified window");
    if (state.ready) {
        for (int i = 0; i < 5; ++i)
            mpz_clear(state.c[i]);
        mpz_clear(state.work);
    }
    return out;
}

static roots exact(const ray *r) { return bracket(r, 0); }
static roots filtered(const ray *r) { return bracket(r, 1); }

/* A real quartic root also needs visibility from the same face. */
static void accept(roots *out, const ray *r, double t)
{
    if (!isfinite(t) || fabs(t-r->h) > RADIUS)
        return;
    double x = 1-t*t, y = 2*t, z = 1+t*t;
    if ((r->ax*x+r->ay*y-z)*(r->bx*x+r->by*y-z) <= 0)
        return;
    long k = lround(ldexp(t, BITS-1));
    for (int i = 0; i < out->n; ++i)
        if (out->t[i] == k)
            return;
    if (out->n == 2)
        fail("unexpected third numerical root inside window");
    if (out->n && k < out->t[0]) {
        out->t[1] = out->t[0];
        out->t[0] = k;
    } else {
        out->t[out->n] = k;
    }
    ++out->n;
}

/* Damped Newton on each sign-changing half. Fall back to bisection
   when the proposed step leaves the bracket or fails to improve it. */
static roots newton(const ray *r)
{
    polynomial p = expand(r);
    roots out = {0, {-1, -1}};
    double f0 = value(p, r->h);
    if (!f0) {
        accept(&out, r, r->h);
        return out;
    }
    for (int direction = -1; direction <= 1; direction += 2) {
        double a = r->h, b = a+direction*RADIUS;
        double x = b, f = value(p, x);
        if (f*f0 > 0)
            continue;
        for (int i = 0; f != 0 && i < 64; ++i) {
            double df = ((4*p.c[4]*x+3*p.c[3])*x+2*p.c[2])*x+p.c[1];
            double step = df ? f/df : b-a;
            double u = x-step;
            for (int j = 0; j < 4 && ((u-a)*(u-b) >= 0 ||
                         fabs(value(p,u)) >= fabs(f)); ++j) {
                step *= 0.5;
                u = x-step;
            }
            if ((u-a)*(u-b) >= 0 || fabs(value(p,u)) >= fabs(f))
                u = (a+b)/2;
            if (u == a || u == b)
                break;
            x = u;
            f = value(p,x);
            if (f*f0 > 0)
                a = x;
            else
                b = x;
        }
        accept(&out, r, x);
    }
    return out;
}

/* Largest real zero of z^3 + a z^2 + b z + c, using the trigonometric
   form for three real roots. */
static double resolvent(double a, double b, double c)
{
    double p = (b-a*a/3)/3, q = (a*(2*a*a/27-b/3)+c)/2;
    double disc = q*q+p*p*p;
    if (disc >= 0) {
        double u = cbrt(-q-copysign(sqrt(disc), q));
        double v = u ? -p/u : 0;
        double y = u+v;
        return (disc ? y : fmax(y, -y/2))-a/3;
    }
    double arg = -q/sqrt(-p*p*p);
    return 2*sqrt(-p)*cos(acos(fmin(1, fmax(-1,arg)))/3)-a/3;
}

static roots ferrari(const ray *r)
{
    polynomial f = expand(r);
    double a = f.c[3]/f.c[4], b = f.c[2]/f.c[4];
    double c = f.c[1]/f.c[4], d = f.c[0]/f.c[4];
    double h = a/4;
    double p = b-6*h*h, q = c-2*h*b+8*h*h*h;
    double s = d-h*(c-h*(b-3*h*h));
    roots out = {0, {-1, -1}};
    if (!q) {
        double disc = p*p-4*s;
        if (disc >= 0)
            for (int i = -1; i <= 1; i += 2) {
                double w = (-p+i*sqrt(disc))/2;
                if (w >= 0) {
                    accept(&out, r, -h+sqrt(w));
                    accept(&out, r, -h-sqrt(w));
                }
            }
        return out;
    }
    /* (y^2+(p+z)/2)^2 = (sqrt(z)y-q/(2sqrt(z)))^2 */
    double z = resolvent(2*p, p*p-4*s, -q*q);
    if (z > 0)
        for (int i = -1; i <= 1; i += 2) {
            double u = i*sqrt(z);
            double disc = -2*p-z-2*q/u;
            if (disc >= 0) {
                accept(&out, r, -h+(u+sqrt(disc))/2);
                accept(&out, r, -h+(u-sqrt(disc))/2);
            }
        }
    return out;
}

/* GNU Fortran LP64 LAPACK ABI with two trailing CHARACTER lengths.
   DGEEV balances the matrix and uses the nonsymmetric QR algorithm. */
extern void dgeev_(char *, char *, int *, double *, int *, double *, double *,
                   double *, int *, double *, int *, double *, int *, int *,
                   size_t, size_t);

static roots companion(const ray *r)
{
    polynomial p = expand(r);
    double m[16] = {0,1,0,0, 0,0,1,0, 0,0,0,1};
    for (int i = 0; i < 4; ++i)
        m[12+i] = -p.c[i]/p.c[4];
    char no = 'N';
    int n = 4, one = 1, size = 256, info;
    double re[4], im[4], work[256], dummy;
    dgeev_(&no, &no, &n, m, &n, re, im, &dummy, &one, &dummy, &one,
           work, &size, &info, 1, 1);
    if (info)
        fail("LAPACK dgeev failed");
    roots out = {0, {-1, -1}};
    for (int i = 0; i < 4; ++i)
        if (!im[i])
            accept(&out, r, re[i]);
    return out;
}

static int sign_double(double v)
{
    return (v > 0) - (v < 0);
}

/* Lift finite binary64 coordinates back to exact rationals. */
static void lift(point *p, double x, double y)
{
    mpq_t a, b;
    mpq_inits(a, b, NULL);
    mpq_set_d(a, x);
    mpq_set_d(b, y);
    mpz_inits(p->x, p->y, p->z, NULL);
    mpz_mul(p->x, mpq_numref(a), mpq_denref(b));
    mpz_mul(p->y, mpq_numref(b), mpq_denref(a));
    mpz_mul(p->z, mpq_denref(a), mpq_denref(b));
    mpq_clears(a, b, NULL);
}

static void signs(const ray *r, int s[4])
{
    mpz_t c[5], den, work;
    mpz_inits(den, work, NULL);
    mpz_mul(den, r->a.z, r->b.z);
    polynomial rounded;
    for (int i = 0; i < 5; ++i)
        mpz_init(c[i]);
    integers(r,c);
    for (int i = 0; i < 5; ++i) {
        rounded.c[i] = nearest(c[i], den);
        mpz_mul_2exp(c[i], c[i], BITS*(4-i));
    }
    s[0] = sign_at(c, (long)ldexp(r->h, BITS), work);
    s[1] = sign_double(value(expand(r), r->h));
    s[2] = sign_double(value(rounded, r->h));
    ray q;
    lift(&q.a, r->ax, r->ay);
    lift(&q.b, r->bx, r->by);
    integers(&q, c);
    for (int i = 0; i < 4; ++i)
        mpz_mul_2exp(c[i], c[i], BITS*(4-i));
    s[3] = sign_at(c, (long)ldexp(r->h, BITS), work);
    mpz_clears(q.a.x, q.a.y, q.a.z, q.b.x, q.b.y, q.b.z, NULL);
    for (int i = 0; i < 5; ++i)
        mpz_clear(c[i]);
    mpz_clears(den, work, NULL);
}

enum { FILTER = 4, SOLVERS = 5 };
static roots (*const solve[SOLVERS])(const ray *) = {exact, ferrari, newton, companion, filtered};
static const char *const names[] = {"exact", "Ferrari", "Newton", "QR", "filtered"};
static ray cases[TOTAL];
static roots result[SOLVERS][TOTAL];
static volatile long sink;

static void report(int start, int stop, const char *group, int method, double elapsed)
{
    int wrong = 0, missed = 0, extra = 0, matched = 0;
    long double worst = 0;
    for (int i = start; i < stop; ++i) {
        roots ref = result[0][i], test = result[method][i];
        if (test.n != ref.n) {
            ++wrong;
            if (test.n < ref.n)
                missed += ref.n-test.n;
            else
                extra += test.n-ref.n;
            continue;
        }
        for (int j = 0; j < ref.n; ++j) {
            ++matched;
            long double a = ldexpl(ref.t[j], 1-BITS);
            long double b = ldexpl(test.t[j], 1-BITS);
            worst = fmaxl(worst, 2*atan2l(fabsl(a-b), 1+a*b));
        }
    }
    printf("mirror %-8s %-8s %9.2f %5d %5d %5d %5d %.8Le\n",
           group, names[method], elapsed, wrong, missed, extra, matched, worst);
}

int main(int argc, char **argv)
{
    if (fegetround() != FE_TONEAREST)
        fail("expected round-to-nearest");
    int dump = argc == 2 && !strcmp(argv[1], "--dump");
    if (argc != 1 && !dump)
        fail("expected no options or --dump");
    static const char *const groups[] = {"grazing", "pair", "tangent", "none"};
    static const int count[] = {1, 2, 1, 0};
    static const int expected_sign[] = {1, -1, 0, 1};
    for (int i = 0; i < TOTAL; ++i) {
        generate(&cases[i], i);
        if (!expand(&cases[i]).c[4])
            fail("degenerate quartic");
    }

    /* One warm-up and five timed passes. Rotate solver order. */
    double times[SOLVERS][5][5] = {{{0}}};
    for (int pass = -1; pass < (dump ? 0 : 5); ++pass)
        for (int k = 0; k < SOLVERS; ++k) {
            int m = (k+pass+1)%SOLVERS;
            for (int g = 0; g < 4; ++g) {
                int start = g*PER_GROUP;
                double before = bench_now();
                for (int i = start; i < start+PER_GROUP; ++i)
                    result[m][i] = solve[m](&cases[i]);
                double elapsed = (bench_now()-before)/PER_GROUP;
                if (pass >= 0) {
                    times[m][g][pass] = elapsed;
                    times[m][4][pass] += elapsed/4;
                }
                long total = 0;
                for (int i = start; i < start+PER_GROUP; ++i)
                    total ^= result[m][i].t[0] ^ result[m][i].t[1];
                sink = total;
            }
        }

    int wrong[4][3] = {{0}};
    for (int i = 0; i < TOTAL; ++i) {
        ray *r = &cases[i];
        int s[4], g = i/PER_GROUP;
        signs(r, s);
        if (s[0] != expected_sign[g] || result[0][i].n != count[g])
            fail("exact topology mismatch");
        roots fast = result[FILTER][i], ref = result[0][i];
        if (fast.n != ref.n || fast.t[0] != ref.t[0] || fast.t[1] != ref.t[1])
            fail("filtered roots disagree");
        for (int j = 0; j < 3; ++j)
            wrong[g][j] += s[j+1] != s[0];
        if (dump) {
            /* See mirror.md for the 23 columns of the independent replay. */
            printf("%d %d", i, s[0]);
            for (int k = 0; k < FILTER; ++k)
                printf(" %d", result[k][i].n);
            for (int k = 0; k < FILTER; ++k)
                printf(" %ld %ld", result[k][i].t[0], result[k][i].t[1]);
            gmp_printf(" %d %d %Zd/%Zd %Zd/%Zd %Zd/%Zd %Zd/%Zd", s[1], s[2],
                       r->a.x, r->a.z, r->a.y, r->a.z, r->b.x, r->b.z, r->b.y, r->b.z);
            printf(" %d %ld %ld\n", fast.n, fast.t[0], fast.t[1]);
        }
        mpz_clears(r->a.x, r->a.y, r->a.z, r->b.x, r->b.y, r->b.z, NULL);
    }
    if (!dump) {
        puts("mirror group    solver     " BENCH_UNIT "/eval wrong  miss extra  hits max_angle_rad");
        for (int g = 0; g < 4; ++g) {
            for (int k = 0; k < SOLVERS; ++k)
                report(g*PER_GROUP, (g+1)*PER_GROUP, groups[g], k, bench_median(times[k][g]));
            printf("mirror %s centre sign errors: binary64=%d rounded_coefficients=%d rounded_input_only=%d\n",
                   groups[g], wrong[g][0], wrong[g][1], wrong[g][2]);
        }
        for (int k = 0; k < SOLVERS; ++k)
            report(0, TOTAL, "all", k, bench_median(times[k][4]));
    }
    return EXIT_SUCCESS;
}

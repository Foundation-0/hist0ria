/* Column-major binary64. Python supplies the matrices, the independent
   reference and the offline polynomial schedule. No scoring in timed passes. */
#include "zolotarev.h"
#include <cblas.h>
#include <lapacke.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#ifdef SCIPY_BLAS
#define BLAS(name) scipy_ ## name
#else
#define BLAS(name) name
#endif

enum { MAX_N = 256, AREA = MAX_N*MAX_N, LIMIT = 48, TRIALS = 3 };
_Static_assert(sizeof(double) == 8 && DBL_MANT_DIG == 53, "need binary64");
typedef struct { int gemm, chol, qr; } Cost;
typedef struct { double a,b,c; } Polynomial;
typedef struct {
    int steps;
    Polynomial poly[LIMIT];
    Map map[2];
    bool rational;
} Plan;
typedef struct {
    Cost cost;
    double error, distance, ms[TRIALS];
} Reading;

static int n;
static bool polar;
static double input[AREA], reference[AREA], x[AREA], y[AREA], gram[AREA];
static double h[AREA], tmp[AREA], shifted[AREA], stacked[2*AREA], tau[MAX_N];
static Cost cost;

static void check(bool ok)
{
    if (!ok) {
        fputs("invalid matrix case or failed factorization\n", stderr);
        exit(EXIT_FAILURE);
    }
}

static int count_arg(const char *s, int limit)
{
    char *end;
    long v = strtol(s,&end,10);
    check(*end == '\0' && v > 0 && v <= limit);
    return (int)v;
}

static double lower_bound(const char *s)
{
    char *end;
    double v = strtod(s,&end);
    check(*end == '\0' && v >= 1e-7 && v <= 1);
    return v;
}

static void product(const double *a, const double *b, double *out, bool transpose)
{
    BLAS(cblas_dgemm)(CblasColMajor, transpose ? CblasTrans : CblasNoTrans,
                      CblasNoTrans, n,n,n, 1,a,n,b,n, 0,out,n);
    ++cost.gemm;
}

/* Avoid squaring the conditioning of a nearly singular shifted problem.
   The two blocks of thin Q are interleaved within each column. */
static void qr_term(double pole, double weight)
{
    double root = sqrt(pole);
    for (int j=0; j<n; ++j) {
        double *col = stacked + 2*n*j;
        memcpy(col, x+n*j, n*sizeof(double));
        memset(col+n, 0, n*sizeof(double));
        col[n+j] = root;
    }
    check(BLAS(LAPACKE_dgeqrf)(LAPACK_COL_MAJOR, 2*n,n,stacked,2*n,tau) == 0);
    check(BLAS(LAPACKE_dorgqr)(LAPACK_COL_MAJOR, 2*n,n,n,stacked,2*n,tau) == 0);
    BLAS(cblas_dgemm)(CblasColMajor, CblasNoTrans, CblasTrans, n,n,n,
                      weight/root, stacked,2*n,stacked+n,2*n, 1,h,n);
    ++cost.qr;
    ++cost.gemm;
}

/* For polar accumulate X h(X'X) directly. For whitening form h(ZY)
   once and reuse it for both members of the coupled iteration. */
static void fractions(const Map *m)
{
    for (int i=0; i<n*n; ++i) h[i] = polar ? m->lead*x[i] : 0;
    if (!polar) for (int i=0; i<n; ++i) h[i*(n+1)] = m->lead;
    for (int j=0; j<m->r; ++j) {
        double p = m->pole[j], w = m->weight[j];
        if (polar && p < 1e-6) {
            qr_term(p,w);
            continue;
        }
        memcpy(shifted, gram, n*n*sizeof(double));
        for (int i=0; i<n; ++i) shifted[i*(n+1)] += p;
        ++cost.chol;
        if (polar) {
            for (int a=0; a<n; ++a)
                for (int b=0; b<n; ++b) tmp[a*n+b] = x[b*n+a];
            check(BLAS(LAPACKE_dposv)(LAPACK_COL_MAJOR,'L',n,n,shifted,n,tmp,n) == 0);
            for (int a=0; a<n; ++a)
                for (int b=0; b<n; ++b) h[a*n+b] += w*tmp[b*n+a];
        } else {
            check(BLAS(LAPACKE_dpotrf)(LAPACK_COL_MAJOR,'L',n,shifted,n) == 0);
            check(BLAS(LAPACKE_dpotri)(LAPACK_COL_MAJOR,'L',n,shifted,n) == 0);
            for (int a=0; a<n; ++a) {
                h[a*(n+1)] += w*shifted[a*(n+1)];
                for (int b=a+1; b<n; ++b) {
                    double v = w*shifted[a*n+b];
                    h[a*n+b] += v;
                    h[b*n+a] += v;
                }
            }
        }
    }
}

static void step(const Plan *plan, int k)
{
    size_t bytes = n*n*sizeof(double);
    if (polar) {
        product(x,x,gram,true);
    } else if (k == 0) {
        memcpy(gram, input, bytes);
    } else {
        /* Defer the Y update until a further iterate is requested. */
        product(y,h,tmp,false);
        memcpy(y,tmp,bytes);
        product(x,y,gram,false);
    }
    if (plan->rational) {
        fractions(&plan->map[k]);
    } else {
        Polynomial f = plan->poly[k];
        if (f.c != 0) product(gram,gram,tmp,false);
        for (int i=0; i<n*n; ++i)
            h[i] = f.c == 0 ? f.b*gram[i] : f.b*gram[i]+f.c*tmp[i];
        for (int i=0; i<n; ++i) h[i*(n+1)] += f.a;
    }
    if (polar && !plan->rational) {
        product(x,h,tmp,false);
        memcpy(x,tmp,bytes);
    } else if (polar || k == 0) {
        memcpy(x,h,bytes);
    } else {
        product(h,x,tmp,false);
        memcpy(x,tmp,bytes);
    }
}

static void score(Reading *out)
{
    out->cost = cost;
    double d = 0, scale = 0;
    for (int i=0; i<n*n; ++i) {
        double e = x[i]-reference[i];
        d += e*e;
        scale += reference[i]*reference[i];
    }
    out->distance = sqrt(d/scale);
    out->error = out->distance;
    if (polar) {
        product(x,x,tmp,true);
        cost = out->cost;
        d = 0;
        for (int i=0; i<n; ++i) tmp[i*(n+1)] -= 1;
        for (int i=0; i<n*n; ++i) d += tmp[i]*tmp[i];
        out->error = sqrt(d/n);
    }
    check(isfinite(out->error) && isfinite(out->distance));
}

static void measure(const char *method, const Plan *plan)
{
    Reading trace[LIMIT];
    for (int trial=-1; trial<TRIALS; ++trial) {
        cost = (Cost){0};
        struct timespec start, end;
        check(timespec_get(&start,TIME_UTC) == TIME_UTC);
        memcpy(polar ? x : y, input, n*n*sizeof(double));
        for (int k=0; k<plan->steps; ++k) {
            step(plan,k);
            if (trial < 0) {
                score(&trace[k]);
            } else {
                check(timespec_get(&end,TIME_UTC) == TIME_UTC);
                trace[k].ms[trial] = 1e3*(end.tv_sec-start.tv_sec)
                                  + 1e-6*(end.tv_nsec-start.tv_nsec);
            }
        }
    }
    for (int k=0; k<plan->steps; ++k) {
        Reading v = trace[k];
        double a = v.ms[0], b = v.ms[1], c = v.ms[2];
        double ms = fmax(fmin(a,b), fmin(fmax(a,b),c));
        check(ms > 0);
        printf("%s %d %d %d %d %.17g %.17g %.9g\n", method,k+1,
               v.cost.gemm,v.cost.chol,v.cost.qr,v.error,v.distance,ms);
    }
}

int main(int argc, char **argv)
{
    if (argc == 4 && !strcmp(argv[1],"map")) {
        Map m;
        check(coefficients(lower_bound(argv[2]),1,count_arg(argv[3],MAX_DEGREE),&m));
        printf("%.17g %.17g %.17g\n",m.low,m.high,m.lead);
        for (int j=0; j<m.r; ++j) printf("%.17g %.17g\n",m.pole[j],m.weight[j]);
        return 0;
    }
    check(argc == 6);
    polar = !strcmp(argv[1],"polar");
    check(polar || !strcmp(argv[1],"white"));
    n = count_arg(argv[2],MAX_N);
    double ell = lower_bound(argv[3]);
    Plan ns = {.steps=count_arg(argv[4],LIMIT)}, pe = {.steps=count_arg(argv[5],LIMIT)};
    size_t count = (size_t)n*n;
    check(fread(input,sizeof(double),count,stdin) == count);
    check(fread(reference,sizeof(double),count,stdin) == count);
    for (int i=0; i<ns.steps; ++i) ns.poly[i] = (Polynomial){1.5,-0.5,0};
    for (int i=0; i<pe.steps; ++i) {
        double p[3];
        check(fread(p,sizeof(double),3,stdin) == 3);
        pe.poly[i] = (Polynomial){p[0],p[1],p[2]};
    }
    measure("NS",&ns);
    measure("PE",&pe);
    const int degrees[] = {2,4,6,8,10,11};
    for (size_t i=0; i<sizeof degrees/sizeof *degrees; ++i) {
        int d = degrees[i];
        Plan z = {.steps=2,.rational=true};
        check(coefficients(ell,1,d,&z.map[0]));
        check(coefficients(z.map[0].low,z.map[0].high,d,&z.map[1]));
        char name[8];
        snprintf(name,sizeof name,"Z%d",d);
        measure(name,&z);
    }
    return 0;
}

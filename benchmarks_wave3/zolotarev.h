/* Zolotarev sign maps on [lo,hi] and its reflection. See matrix.md. */
#ifndef ZOLOTAREV_H
#define ZOLOTAREV_H
#include <float.h>
#include <math.h>
#include <stdbool.h>

enum { MAX_DEGREE = 16 };
typedef struct {
    int r;
    double lead, pole[MAX_DEGREE/2], weight[MAX_DEGREE/2];
    double low, high;  /* positive image interval */
} Map;

/* u = fraction*K(sqrt(1-ell^2)). Starting the AGM at (1,ell)
   preserves the complementary modulus even for very small ell. */
static bool jacobi(double ell, double fraction, double *sn, double *cn, double *dn)
{
    double a = 1, b = ell, ratio[32];
    int depth = 0;
    while (a-b > 2*DBL_EPSILON*a) {
        if (depth == 32) return false;
        ratio[depth++] = (a-b)/(a+b);
        double next = (a+b)/2;
        b = sqrt(a*b);
        a = next;
    }
    /* a_N cancels in 2^N a_N u. */
    double phi = ldexp(acos(-1.0)*fraction, depth-1);
    while (depth) phi = (phi+asin(ratio[--depth]*sin(phi)))/2;
    *sn = sin(phi);
    *cn = cos(phi);
    *dn = hypot(*cn, ell * *sn);
    return true;
}

static double evaluate(const Map *m, double x)
{
    double value = m->lead;
    for (int j=0; j<m->r; ++j) value += m->weight[j]/(x*x + m->pole[j]);
    return x*value;
}

static bool coefficients(double lo, double hi, int d, Map *m)
{
    if (!(0 < lo && lo <= hi && hi <= 2) || d < 2 || d > MAX_DEGREE) return false;
    double ell = lo/hi, c[MAX_DEGREE], peak = 1;
    for (int i=1; i<=d/2; ++i) {
        double sn, cn, dn;
        if (!jacobi(ell, (double)i/d, &sn, &cn, &dn)) return false;
        if (i == 1 && d%2 == 0) peak = ell/dn;
        double t = ell*sn/cn;
        c[i] = t*t;
        if (d-i != i) c[d-i] = ell*ell/c[i];
    }
    m->lead = d%2;
    m->r = d/2;
    for (int j=0; j<m->r; ++j) {
        double p = c[2*j+1], w = 1;
        for (int k=2; k<d; k+=2) w *= c[k]-p;
        for (int k=1; k<d; k+=2) if (k != 2*j+1) w /= c[k]-p;
        if (!(p > 0 && w > 0 && isfinite(w))) return false;
        m->pole[j] = p;
        m->weight[j] = w;
    }
    double left = evaluate(m, ell), right = evaluate(m, peak);
    double scale = 2/(left+right);
    m->low = fmin(1, scale*left);
    m->high = 2-m->low;
    m->lead *= scale/hi;
    for (int j=0; j<m->r; ++j) {
        m->weight[j] *= scale*hi;
        m->pole[j] *= hi*hi;
    }
    return isfinite(scale) && scale > 0;
}
#endif

/* Implicit laws on one CPU. Only the final table, never its construction,
   belongs to the timed query. Build with a C11 compiler and -lm. */
#include <float.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

_Static_assert(sizeof(double) == 8 && DBL_MANT_DIG == 53, "need binary64");
static const double pi = 3.14159265358979323846;
static const double k = 1.15129254649702284201; /* log(10)/2 */
enum law { COLEBROOK, KEPLER, SHOCKLEY, CONTROL };
static const char *names[] = {"colebrook", "kepler", "shockley", "control"};
typedef struct { double x, y; } Pair;
typedef struct {
    enum law law;
    int nx, ny;
    double *data;
} Table;

/* The independent oracle bisects the original equations. Keep the input
   exactly as queried (binary64) but do all subsequent work in long double. */
static long double oracle(enum law law, Pair in)
{
    long double x = in.x, y = in.y, lo = 0, hi = 4;
    long double u = 2*x, v = 2*y, s = u+v, p = x*y;
    long double b = s + 1.5L*u*v*(2*u*v-3*s+4), a = (1+p*p*p)/8;
    if ((law == KEPLER || law == SHOCKLEY) && y == 0) return 0;
    if (law == COLEBROOK) { lo = 3; hi = 14; }
    if (law == SHOCKLEY) hi = 50;
    if (law == CONTROL) { lo = b-a; hi = b+a; }
    for (int i = 0; i < LDBL_MANT_DIG + 60; ++i) {
        long double t = (lo+hi)/2, r;
        if (t == lo || t == hi) break;
        switch (law) {
        case COLEBROOK: r = t+2*log10l(y/3.7L+2.51L*t/x); break;
        case KEPLER: r = t-x*sinl(t)-y; break;
        case SHOCKLEY: r = log1pl(t)+x*t-y; break;
        default: r = t+a*sinl(3.141592653589793238462643383279502884L*t)-b;
        }
        if (r == 0) { lo = hi = t; break; }
        if (r < 0) lo = t;
        else hi = t;
    }
    long double t = (lo+hi)/2;
    return law == COLEBROOK ? 1/(t*t) : t;
}

/* Uniform LUT coordinates resolve smooth pipes and near-parabolic orbits.
   The input warp is charged to the LUTs, including its logarithms. */
static Pair physical(enum law law, double u, double v)
{
    switch (law) {
    case COLEBROOK:
        return (Pair){4000*pow(25000, u), v == 1 ? 0.05 : 1e-6*expm1(log(50001)*v)};
    case KEPLER: return (Pair){0.9*u*(2-u), pi*v*v};
    case SHOCKLEY: return (Pair){0.1*pow(10, u), 5*v};
    default: return (Pair){u, v};
    }
}

static Pair coordinates(enum law law, Pair in)
{
    double x = in.x, y = in.y;
    switch (law) {
    case COLEBROOK: return (Pair){log(x/4000)/log(25000), log(1+1e6*y)/log(50001)};
    case KEPLER: return (Pair){1-sqrt(fmax(0, 1-x/0.9)), sqrt(y/pi)};
    case SHOCKLEY: return (Pair){log(10*x)/log(10), y/5};
    default: return in;
    }
}

static void grid(Table *t, int count)
{
    int nx = t->nx = count == 512 ? 16 : count == 2048 ? 32 : 64;
    int ny = t->ny = count/nx;
    for (int j = 0; j < ny; ++j)
        for (int i = 0; i < nx; ++i) {
            Pair in = physical(t->law, (double)i/(nx-1), (double)j/(ny-1));
            t->data[j*nx+i] = (double)oracle(t->law, in);
        }
}

static int cell(double x, int n, int width)
{
    int i = (int)x - (width == 4);
    return i < 0 ? 0 : i > n-width ? n-width : i;
}

/* Lagrange interpolation on four successive samples. */
static double cubic(const double *s, double x)
{
    return ((3-x)*(s[0]*(1-x)+3*s[1]*x)*(2-x)
            +(x-1)*(3*s[2]*(3-x)+s[3]*(x-2))*x)/6;
}

static double lookup(const Table *t, Pair in, int width)
{
    Pair uv = coordinates(t->law, in);
    int nx = t->nx;
    double x = uv.x*(nx-1), y = uv.y*(t->ny-1);
    int i = cell(x, nx, width), j = cell(y, t->ny, width);
    const double *s = t->data + j*nx+i;
    x -= i;
    y -= j;
    if (width == 2)
        return (1-y)*((1-x)*s[0]+x*s[1])+y*((1-x)*s[nx]+x*s[nx+1]);
    double row[4];
    for (int r = 0; r < 4; ++r) row[r] = cubic(s+r*nx, x);
    return cubic(row, y);
}

/* If the next step is d, |F(t-d)| <= sup|F''| d^2 / 2. Divide by
   inf|F'| to bound root error, and for friction multiply by 2/3^3.
   The diode starts below the root and its concavity keeps it there. */
static double newton(const Table *table, Pair in, int digits)
{
    double tol = digits == 6 ? 1e-6 : digits == 9 ? 1e-9 : 1e-12;
    double x = in.x, y = in.y, t;
    switch (table->law) {
    case COLEBROOK: {
        double a = 2.51/x, b = y/3.7;
        t = 7;
        for (int i = 0; i < 16; ++i) {
            double z = a*t+b, d = (k*t+log(z))/(k+a/z);
            t -= d;
            if (t < 3) t = 3;
            else if (d*d <= 243*k*tol) return 1/(t*t);
        }
        break;
    }
    case KEPLER:
        t = y+0.85*x;
        for (int i = 0; i < 16; ++i) {
            double d = (t-x*sin(t)-y)/(1-x*cos(t));
            t -= d;
            if (x*d*d <= 2*(1-x)*tol) return t;
        }
        break;
    case SHOCKLEY:
        t = y/(1+x);
        for (int i = 0; i < 16; ++i) {
            double z = 1+t, d = (log1p(t)+x*t-y)/(1/z+x);
            t -= d;
            if (d*d <= 2*x*z*z*tol) return t;
        }
        break;
    case CONTROL: {
        double u = 2*x, v = 2*y, s = u+v, p = x*y;
        double b = s + 1.5*u*v*(2*u*v-3*s+4), a = (1+p*p*p)/8;
        double lo = b-a, hi = b+a;
        t = b;
        for (int i = 0; i < 64; ++i) {
            double f = t+a*sin(pi*t)-b, d = f/(1+a*pi*cos(pi*t));
            if (a*pi*pi*d*d <= 2*(1-a*pi)*tol) return t-d;
            if (f < 0) lo = t;
            else hi = t;
            t -= d;
            if (t <= lo || t >= hi) t = (lo+hi)/2;
        }
        break;
    }
    }
    return NAN; /* Exhaustion must fail the run. */
}

static double lower(enum law law) { return law == COLEBROOK ? 3 : 0; }
static double step(enum law law, int n)
{
    return (law == COLEBROOK ? 11 : law == KEPLER ? pi : 3.2)/(n-1);
}

static void scale(Table *table, int count)
{
    enum law law = table->law;
    int n = table->nx = law == KEPLER ? count/2 : count;
    table->ny = count/n;
    for (int i = 0; i < n; ++i) {
        double t = lower(law)+i*step(law, n);
        if (law == COLEBROOK) table->data[i] = exp(-k*t);
        else if (law == SHOCKLEY) table->data[i] = expm1(t);
        else {
            table->data[i] = sin(t);
            table->data[n+i] = cos(t);
        }
    }
}

/* A=(1,a,0), B=(0,b,1), C=(p,q,1). Apply H:(r,s,w)->(r,s,w+r+s).
   The transformed join AH x BH has coordinates (a-b,-1-b,b). */
typedef struct { double x, y, w; } Line;
static double incidence(Line l, enum law law, double t, double sample)
{
    double p = law == COLEBROOK ? t : sample;
    double q = law == COLEBROOK ? sample : t;
    return l.x*p+l.y*q+l.w*(1+p+q);
}

/* Taylor increments about the left knot. The finest budget uses these
   only for nine or twelve digits. No library transcendental on this path. */
static double increment(double z, int digits)
{
    double p = 1.0/6;
    if (digits >= 9) {
        double q = 1.0/120;
        if (digits == 12) q += z*(1.0/720+z/5040);
        p += z*(1.0/24+z*q);
    }
    return z*(1+z*(0.5+z*p));
}

static double projective(const Table *table, Pair in, int digits)
{
    enum law law = table->law;
    int n = table->nx;
    const double *v = table->data;
    double a = law == COLEBROOK ? 2.51/in.x : law == KEPLER ? in.x : -in.x;
    double b = law == COLEBROOK ? in.y/3.7 : in.y;
    Line l = {a-b, -1-b, b};
    double start = lower(law), h = step(law, n);
    /* Binary lifting on an increasing signed incidence. Collect the
       terms in the index and the tabulated ordinate once per query.
       Each budget gives a power of two knots, so mid never exceeds n-1. */
    double slope = law == COLEBROOK ? l.x+l.w : -l.y-l.w;
    double factor = law == COLEBROOK ? l.y+l.w : -l.x-l.w;
    double offset = (law == COLEBROOK ? l.w : -l.w) + slope*start;
    slope *= h;
    int lo = 0;
    for (int step_size = n/2; step_size; step_size /= 2) {
        int mid = lo+step_size;
        if (offset+slope*mid+factor*v[mid] < 0) lo = mid;
    }
    if (lo == n-1) --lo;
    int hi = lo+1;
    /* Intersect the join with the chord in homogeneous coordinates. */
    double base = start+h*lo;
    double left = incidence(l, law, base, v[lo]);
    double right = incidence(l, law, start+h*hi, v[hi]);
    double t = base+h*(left/(left-right));
    int steps = 1 + (digits == 12 || (digits == 9 && n == 256));
    if (table->nx*table->ny == 4096) steps = digits == 6 ? 0 : 1;
    for (int i = 0; i < steps; ++i) {
        double d = t-base;
        if (law == COLEBROOK) {
            double q = v[lo]*(1+increment(-k*d, digits));
            t -= (a*t+b-q)/(a+k*q);
        } else if (law == KEPLER) {
            double s = v[lo], c = v[lo+n], z = -d*d;
            double sd = 1.0/6, cd = 0.5;
            if (digits >= 9) {
                sd += z*(1.0/120 + (digits == 12 ? z/5040 : 0));
                cd += z*(1.0/24 + (digits == 12 ? z/720 : 0));
            }
            sd = d*(1+z*sd);
            cd = 1+z*cd;
            t -= (t-a*(s*cd+c*sd)-b)/(1-a*(c*cd-s*sd));
        } else {
            double p = v[lo]+(1+v[lo])*increment(d, digits);
            t -= (a*p+b-t)/(a*(1+p)-1);
        }
    }
    return law == COLEBROOK ? 1/(t*t) : law == KEPLER ? t : (t-b)/a;
}

enum { MAX_POINTS = 4096+512 };
static Pair inputs[MAX_POINTS];
static long double target[MAX_POINTS];

static int probes(enum law law, int quick)
{
    int n = quick ? 128 : 4096, edges = n/32;
    for (int i = 0; i < n; ++i) {
        int j = 0;
        for (int mask = 1; mask < n; mask *= 2)
            j = 2*j + ((i & mask) != 0);
        inputs[i] = physical(law, (i+0.5)/n, (j+0.5)/n);
    }
    for (int i = 0; i < edges; ++i) {
        double u = (double)i/edges;
        inputs[n++] = physical(law, u, 0);
        inputs[n++] = physical(law, 1, u);
        inputs[n++] = physical(law, 1-u, 1);
        inputs[n++] = physical(law, 0, 1-u);
    }
    for (int i = 0; i < n; ++i) target[i] = oracle(law, inputs[i]);
    return n;
}

typedef double (*Solver)(const Table *, Pair, int);
static volatile double checksum;

static void measure(const Table *table, int n, int kib, const char *method,
                    Solver solve, int option)
{
    long double worst = 0;
    for (int i = 0; i < n; ++i) {
        double answer = solve(table, inputs[i], option);
        if (!isfinite(answer)) { fprintf(stderr, "%s failed\n", method); exit(EXIT_FAILURE); }
        long double error = fabsl(answer-target[i]);
        if (error > worst) worst = error;
    }

    /* Median CPU time. Rotate the query order to keep every pass live. */
    double times[5];
    int trials = n == MAX_POINTS ? 5 : 1;
    for (int trial = 0; trial < trials; ++trial) {
        int passes = 0;
        clock_t start = clock(), elapsed;
        do {
            double sum = 0;
            for (int i = 0; i < n; ++i) {
                int j = i + (passes & 31);
                sum += solve(table, inputs[j >= n ? j-n : j], option);
            }
            checksum = sum;
            ++passes;
            clock_t stop = clock();
            if (start == (clock_t)-1 || stop == (clock_t)-1 || stop < start) {
                fputs("CPU timer unavailable\n", stderr);
                exit(EXIT_FAILURE);
            }
            elapsed = stop-start;
        } while (passes < 4 || elapsed <= 0);
        double ns = (double)elapsed*1e9/CLOCKS_PER_SEC/n/passes;
        int j = trial;
        while (j && times[j-1] > ns) { times[j] = times[j-1]; --j; }
        times[j] = ns;
    }
    int bytes = solve == newton ? 0 : table->nx*table->ny*(int)sizeof(double);
    printf("%s %d %s %d %.17Lg %.6f\n", names[table->law], kib, method,
           bytes, worst, times[trials/2]);
}

int main(int argc, char **argv)
{
    int quick = argc == 2 && strcmp(argv[1], "--check") == 0;
    int samples = argc == 2 && strcmp(argv[1], "--oracle") == 0;
    if (argc > 1 && !quick && !samples) {
        fputs("usage: laws [--check | --oracle]\n", stderr);
        return EXIT_FAILURE;
    }
    for (enum law law = COLEBROOK; law <= CONTROL; ++law) {
        if (samples) {
            for (int i = 0; i < 8; ++i) {
                double u = i < 4 ? i%2 : (i-3.5)/4;
                double v = i < 4 ? i/2 : 1-u;
                Pair in = physical(law, u, v);
                printf("%s %.17g %.17g %.21Lg\n", names[law], in.x, in.y, oracle(law, in));
            }
            continue;
        }
        int n = probes(law, quick);
        const int budgets[] = {4, 16, 32};
        for (int i = 0; i < 3; ++i) {
            int kib = budgets[i], count = kib*1024/8;
            Table t = {.law = law, .data = malloc(count*sizeof(double))};
            if (!t.data) return EXIT_FAILURE;
            grid(&t, count);
            measure(&t, n, kib, "bilinear", lookup, 2);
            measure(&t, n, kib, "bicubic", lookup, 4);
            measure(&t, n, kib, "newton6", newton, 6);
            measure(&t, n, kib, "newton9", newton, 9);
            measure(&t, n, kib, "newton12", newton, 12);
            if (law != CONTROL) {
                scale(&t, count);
                measure(&t, n, kib, "pgl6", projective, 6);
                measure(&t, n, kib, "pgl9", projective, 9);
                measure(&t, n, kib, "pgl12", projective, 12);
            }
            free(t.data);
        }
    }
    return EXIT_SUCCESS;
}

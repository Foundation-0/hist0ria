/* One table per scalar field. Generate queries and stencils on demand. */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>

#define PI 3.14159265358979323846
enum { STEREO, EQ, CUBE, CHARTS };
enum { HARMONIC, LAPLACE, KERNEL, DISTORTION, QUADRATURE, METRICS };
enum { GLOBAL, POLAR, ZONES, SAMPLES = 1024 };
typedef struct { double x[3]; } Point;
typedef struct { int face; double u, v; } UV;
typedef struct { int kind, nx, ny; } Grid;
typedef struct { double value, laplace; } Estimate;
typedef struct { double max, sum2; int n; } Error;
typedef struct { int l, m; double scale; } Field;

static const Grid grids[][CHARTS] = {
    {{STEREO, 15, 16}, {EQ, 30, 16}, {CUBE, 8, 10}},
    {{STEREO, 30, 34}, {EQ, 60, 34}, {CUBE, 17, 20}},
    {{STEREO, 45, 45}, {EQ, 90, 45}, {CUBE, 25, 27}}
};
static const Point keys[] = {{{0,0,1}}, {{1,0,0}}, {{1./3,2./3,2./3}}};

static void check(int ok) {
    if (!ok) {
        fputs("sphere oracle or grid check failed\n", stderr);
        exit(EXIT_FAILURE);
    }
}

static int count(Grid g) {
    int faces = g.kind == STEREO ? 2 : g.kind == EQ ? 1 : 6;
    return faces*g.nx*g.ny;
}

static double dx(Grid g) { return g.kind == EQ ? 2*PI/g.nx : 2./(g.nx-1); }
static double dy(Grid g) { return (g.kind == EQ ? PI : 2.)/(g.ny-1); }

static UV node(Grid g, int index) {
    double origin = g.kind == EQ ? 0 : -1;
    return (UV){index/(g.nx*g.ny), origin + dx(g)*(index%g.nx),
                origin + dy(g)*(index/g.nx%g.ny)};
}

static Point lift(int kind, UV p) {
    double u = p.u, v = p.v, r2 = 1+u*u+v*v;
    if (kind == STEREO)
        return (Point){{2*u/r2, 2*v/r2, (p.face ? -1 : 1)*(1-u*u-v*v)/r2}};
    if (kind == EQ) {
        double s = v == PI ? 0 : sin(v);
        return (Point){{cos(u)*s, sin(u)*s, cos(v)}};
    }
    int a = p.face/2;
    Point x;
    double h = 1/sqrt(r2);
    x.x[a] = p.face%2 ? -h : h;
    x.x[(a+1)%3] = u*h;
    x.x[(a+2)%3] = v*h;
    return x;
}

static UV project(int kind, Point p) {
    double x = p.x[0], y = p.x[1], z = p.x[2];
    if (kind == STEREO)
        return (UV){z < 0, x/(1+fabs(z)), y/(1+fabs(z))};
    if (kind == EQ) {
        double u = atan2(y,x);
        return (UV){0, u < 0 ? u+2*PI : u, atan2(hypot(x,y),z)};
    }
    int a = 0;
    for (int i = 1; i < 3; i++)
        if (fabs(p.x[i]) > fabs(p.x[a])) a = i;
    double h = fabs(p.x[a]);
    return (UV){2*a+(p.x[a]<0), p.x[(a+1)%3]/h, p.x[(a+2)%3]/h};
}

static double weight(Grid g, UV p) {
    double r2 = p.u*p.u + p.v*p.v;
    if (g.kind == EQ) return sin(p.v);
    if (g.kind == STEREO) {
        if (r2 > 1+1e-13) return 0;
        return (r2 < 1-1e-13 ? 4 : 2)/((1+r2)*(1+r2));
    }
    double edge = (fabs(p.u)>1-1e-13 ? .5 : 1)*(fabs(p.v)>1-1e-13 ? .5 : 1);
    return edge/((1+r2)*sqrt(1+r2));
}

/* Singular-value ratio of the chart differential, minus one. */
static double distortion(int kind, UV p) {
    if (kind == STEREO) return 0;
    if (kind == EQ) return 1/sin(p.v)-1;
    return sqrt(1+p.u*p.u+p.v*p.v)-1;
}

/* Real orthonormal harmonics. Negative order uses the sine component.
   A negative degree selects an exponential dot-product field. */
static Field field(int l, int m) {
    if (l < 0) return (Field){l,m,1};
    double s = (2*l+1)*(m ? 2 : 1)/(4*PI);
    for (int k = l-abs(m)+1; k <= l+abs(m); k++) s /= k;
    return (Field){l,m,sqrt(s)};
}

static double exact(Field f, Point p) {
    double x = p.x[0], y = p.x[1], z = p.x[2];
    if (f.l < 0) {
        Point k = keys[f.m];
        return exp(4*(x*k.x[0]+y*k.x[1]+z*k.x[2]));
    }
    int m = abs(f.m);
    double re = 1, im = 0;
    for (int i = 1; i <= m; i++) {
        double next = (1-2*i)*(x*re-y*im);
        im = (1-2*i)*(y*re+x*im);
        re = next;
    }
    double prev = 0, a = f.m < 0 ? im : re;
    for (int i = m+1; i <= f.l; i++) {
        double next = ((2*i-1)*z*a-(i+m-1)*prev)/(i-m);
        prev = a;
        a = next;
    }
    return f.scale*a;
}

/* Cubic Lagrange basis and its first two derivatives at a fractional index. */
typedef struct { double b[4], d[4], dd[4]; int first; } Axis;
static Axis stencil(double t, int n, double h, int periodic) {
    Axis a;
    int start = (int)floor(t)-1;
    if (!periodic) start = start < 0 ? 0 : start > n-4 ? n-4 : start;
    a.first = start;
    t -= start;
    for (int i = 0; i < 4; i++) {
        double b = 1, d = 0, dd = 0, w = 1;
        for (int j = 0; j < 4; j++) {
            if (i == j) continue;
            dd = dd*(t-j)+2*d;
            d = d*(t-j)+b;
            b *= t-j;
            w *= i-j;
        }
        a.b[i] = b/w;
        a.d[i] = d/(w*h);
        a.dd[i] = dd/(w*h*h);
    }
    return a;
}

static Estimate estimate(Grid g, const double *data, UV p) {
    double u = p.u, v = p.v;
    int eq = g.kind == EQ;
    if (eq && (v == 0 || v == PI)) {
        int pole = v == 0 ? 0 : g.ny-1, ring = v == 0 ? 1 : g.ny-2;
        double a = data[pole*g.nx], sum = 0;
        for (int i = 0; i < g.nx; i++) sum += data[ring*g.nx+i]-a;
        return (Estimate){a, 2*sum/(g.nx*(1-cos(dy(g))))};
    }
    double origin = eq ? 0 : -1;
    Axis x = stencil((u-origin)/dx(g), g.nx, dx(g), eq);
    Axis y = stencil((v-origin)/dy(g), g.ny, dy(g), 0);
    double val = 0, du = 0, dv = 0, duu = 0, duv = 0, dvv = 0;
    for (int j = 0; j < 4; j++) {
        int row = (p.face*g.ny+y.first+j)*g.nx;
        double a = 0, b = 0, c = 0;
        for (int i = 0; i < 4; i++) {
            double z = data[row+(x.first+i+g.nx)%g.nx];
            a += z*x.b[i];
            b += z*x.d[i];
            c += z*x.dd[i];
        }
        val += a*y.b[j];
        du += b*y.b[j];
        dv += a*y.d[j];
        duu += c*y.b[j];
        duv += b*y.d[j];
        dvv += a*y.dd[j];
    }
    double q = 1+u*u+v*v, laplace;
    if (g.kind == STEREO) laplace = q*q*(duu+dvv)/4;
    else if (eq) laplace = duu/(sin(v)*sin(v))+dvv+dv*cos(v)/sin(v);
    else laplace = q*((1+u*u)*duu+2*u*v*duv+(1+v*v)*dvv+2*(u*du+v*dv));
    return (Estimate){val,laplace};
}

static Point query(int zone, int i) {
    if (i >= SAMPLES) return (Point){{0,0,i == SAMPLES ? 1 : -1}};
    double phi = i*PI*(3-sqrt(5));
    double t = (i+.5)/SAMPLES;
    double z = zone == GLOBAL ? 1-2*t : (1-t*(1-cos(PI/12)))*(i%2 ? -1 : 1);
    double s = sqrt(1-z*z);
    return (Point){{s*cos(phi),s*sin(phi),z}};
}

static void record(Error *e, double error) {
    check(isfinite(error));
    e->max = fmax(e->max,fabs(error));
    e->sum2 += error*error;
    e->n++;
}

static void measure(Grid g, double *data, Field f, Error errors[ZONES][METRICS]) {
    double area = 0, integral = 0;
    for (int i = 0; i < count(g); i++) {
        UV p = node(g,i);
        double w = weight(g,p);
        data[i] = exact(f,lift(g.kind,p));
        area += w;
        integral += w*data[i];
    }
    double mean = f.l < 0 ? sinh(4)/4 : f.l ? 0 : f.scale;
    record(&errors[GLOBAL][QUADRATURE],integral/area-mean);
    for (int zone = 0; zone < ZONES; zone++) {
        for (int i = 0; i < SAMPLES+2; i++) {
            Point x = query(zone,i);
            UV p = project(g.kind,x);
            double ref = exact(f,x);
            Estimate y = estimate(g,data,p);
            record(&errors[zone][f.l < 0 ? KERNEL : HARMONIC],y.value-ref);
            if (f.l >= 0)
                record(&errors[zone][LAPLACE],y.laplace+f.l*(f.l+1)*ref);
            if (!f.l && i < SAMPLES)
                record(&errors[zone][DISTORTION],distortion(g.kind,p));
        }
    }
}

static void verify(Grid g, double *data) {
    for (int i = 0; i < count(g); i++) {
        Point x = lift(g.kind,node(g,i));
        Point y = lift(g.kind,project(g.kind,x));
        for (int j = 0; j < 3; j++) check(fabs(x.x[j]-y.x[j]) < 1e-14);
        data[i] = 1;
    }
    Point p = keys[2];
    for (int i = 0; i < SAMPLES+2; i++) {
        Estimate y = estimate(g,data,project(g.kind,query(POLAR,i)));
        check(fabs(y.value-1) < 1e-14 && fabs(y.laplace) < 1e-8);
    }
    /* A mixed quadratic independently exercises every derivative. */
    for (int i = 0; i < count(g); i++) {
        UV t = node(g,i);
        data[i] = t.u*t.u + t.u*t.v + t.v*t.v;
    }
    Estimate y = estimate(g,data,(UV){0,.5,.25});
    double lap = g.kind == EQ ? 2/(sin(.25)*sin(.25))+2+1/tan(.25)
               : g.kind == CUBE ? 1113./128 : 441./256;
    check(fabs(y.value-7./16) < 1e-14 && fabs(y.laplace-lap) < 1e-10);
    check(fabs(exact(field(2,0),p)-sqrt(5/(16*PI))/3) < 1e-14);
    check(fabs(exact(field(1,-1),p)+sqrt(3/(4*PI))*2/3) < 1e-14);
    check(fabs(exact(field(-1,2),p)-exp(4)) < 1e-12);
    for (int l = 0; l <= 12; l++) {
        double sum = 0;
        for (int m = -l; m <= l; m++) {
            double a = exact(field(l,m),p);
            sum += a*a;
        }
        check(fabs(sum-(2*l+1)/(4*PI)) < 1e-13);
    }
}

int main(void) {
    const int kib[] = {4,16,32};
    for (int b = 0; b < 3; b++) {
        for (int k = 0; k < CHARTS; k++) {
            Grid g = grids[b][k];
            size_t bytes = count(g)*sizeof(double);
            check(count(g) == count(grids[b][0]) && bytes <= 1024u*kib[b]);
            double *data = malloc(bytes);
            check(data != NULL);
            verify(g,data);
            Error errors[ZONES][METRICS] = {0};
            for (int l = 0; l <= 12; l++)
                for (int m = -l; m <= l; m++) measure(g,data,field(l,m),errors);
            for (int m = 0; m < 3; m++) measure(g,data,field(-1,m),errors);
            free(data);
            for (int z = 0; z < ZONES; z++) {
                for (int op = 0; op < METRICS; op++) {
                    Error e = errors[z][op];
                    if (e.n) printf("%d %d %d %d %d %d %.17g %.17g\n",
                                    kib[b], count(g), k, z, op, e.n, e.max, sqrt(e.sum2/e.n));
                }
            }
        }
    }
    return 0;
}

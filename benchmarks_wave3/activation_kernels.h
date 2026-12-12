/* Instantiate once per precision. The loop bounds are fixed so the compiler
   can schedule independent cells and expand the short recurrences. */
#if PREC == 32
enum { NTf=12, NGf=12, NLf=16, NSf=4, NHf=8, NCf=8 };
#else
enum { NT=17, NG=22, NL=30, NS=12, NH=16, NC=12 };
#endif
typedef struct { T p[16], q[16]; } FN(Ratio);
static FN(Ratio) FN(rat)[5];
static T FN(nodes)[FN(NH)], FN(b)[FN(NH)+1];
static T FN(poly)[FUNCTIONS][BINS][FN(NC)];

static void FN(load_row)(T *dst, int n)
{
    for (int i = 0; i < n; i++) {
        double v;
        if (scanf("%lf", &v) != 1 || !isfinite(v)) exit(2);
        dst[i] = (T)v;
    }
}

static void FN(load)(void)
{
    FN(load_row)(FN(nodes), FN(NH));
    FN(load_row)(FN(b), FN(NH)+1);
    int lengths[] = {FN(NT)/2+1, FN(NG)/2+1, FN(NL)/2+1, FN(NS)/2+1, FN(NH)/2+1};
    for (int i = 0; i < 5; i++) {
        FN(load_row)(FN(rat)[i].p, lengths[i]);
        FN(load_row)(FN(rat)[i].q, i == 0 ? (FN(NT)+1)/2 : lengths[i]);
    }
    for (int f = 0; f < FUNCTIONS; f++)
        for (int k = 0; k < BINS; k++)
            FN(load_row)(FN(poly)[f][k], FN(NC));
}

static inline T FN(horner)(const T *c, T t, int n)
{
    T v = c[n-1];
    for (int i = n-2; i >= 0; i--) v = c[i]+t*v;
    return v;
}

static inline T FN(estrin)(const T *c, T t)
{
    T t2 = t*t, t4 = t2*t2;
    T low = (c[0]+t*c[1]) + t2*(c[2]+t*c[3]);
    T mid = (c[4]+t*c[5]) + t2*(c[6]+t*c[7]);
#if PREC == 32
    return low + t4*mid;
#else
    T high = (c[8]+t*c[9]) + t2*(c[10]+t*c[11]);
    return (low+t4*mid) + t4*t4*high;
#endif
}

static inline T FN(piecewise)(int f, T x, int mode)
{
    T a = FN(fabs)(x);
    int k = (int)(2*a);
    if (k == BINS) k--;
    T t = 4*a - (2*k+1);
    const T *c = FN(poly)[f][k];
    T y = mode == HORNER ? FN(horner)(c,t,FN(NC)) : FN(estrin)(c,t);
    return f == GELU ? (x > 0 ? x : 0)-a*y : x*y;
}

static inline T FN(lambert)(T x, int mode)
{
    T z = x*x;
    if (mode == PADE) {
        const FN(Ratio) *r = &FN(rat)[0];
        return x*FN(horner)(r->q,z,(FN(NT)+1)/2) / FN(horner)(r->p,z,FN(NT)/2+1);
    }
    T d = 2*FN(NT)-1;
    for (int i = FN(NT)-2; i >= 0; i--) d = (2*i+1)+z/d;
    return x/d;
}

static inline T FN(gauss)(T x, int mode)
{
    T z = x*x, e = (T)0.564189583547756287*FN(exp)(-z);
    if (FN(fabs)(x) < (PREC == 32 ? (T)1.5 : (T)2)) {
        if (mode == PADE) {
            const FN(Ratio) *r = &FN(rat)[1];
            int n = FN(NG)/2+1;
            return 2*x*e*FN(horner)(r->q,z,n)/FN(horner)(r->p,z,n);
        }
        T d = FN(NG)+(T)0.5;
        for (int i = FN(NG)-1; i > 0; i--)
            d = (i+(T)0.5) + ((i%2 ? (T)0.5 : (T)-0.5)*(i+1))*z/d;
        return 2*x*e/(1-z/d);
    }
    T a = FN(fabs)(x), tail;
    int short_tail = a >= 3;
    int n = short_tail ? FN(NS) : FN(NL);
    if (mode == PADE) {
        const FN(Ratio) *r = &FN(rat)[2+short_tail];
        tail = e*FN(horner)(r->q,z,n/2+1)/(a*FN(horner)(r->p,z,n/2+1));
    } else {
        T d = a;
        for (int i = n-1; i > 0; i--) d = a + (i*(T)0.5)/d;
        tail = e/d;
    }
    return FN(copysign)(1-tail, x);
}

static inline T FN(thiele)(T x, int mode)
{
    T a = FN(fabs)(x), r;
    if (mode == PADE) {
        const FN(Ratio) *c = &FN(rat)[4];
        int n = FN(NH)/2+1;
        r = FN(horner)(c->p,a,n)/FN(horner)(c->q,a,n);
    } else {
        r = FN(b)[FN(NH)];
        for (int i = FN(NH)-1; i >= 0; i--)
            r = FN(b)[i] + (a-FN(nodes)[i])/r;
    }
    return (x > 0 ? x : 0)-a*FN(exp)((T)-0.5*x*x)*r;
}

static inline T FN(evaluate)(T x, int f, int mode)
{
    if (mode == HORNER || mode == ESTRIN) return FN(piecewise)(f,x,mode);
    if (mode == LIBM) {
        if (f == TANH) return FN(tanh)(x);
        if (f == ERF) return FN(erf)(x);
        return x*(T)0.5*FN(erfc)((T)-0.7071067811865475244*x);
    }
    if (f == TANH) return FN(lambert)(x,mode);
    if (f == ERF) return FN(gauss)(x,mode);
    return FN(thiele)(x,mode);
}

#define BATCH(f,m) for (int i=0; i<n; i++) out[i]=FN(evaluate)(in[i],f,m)
#define CASES(f) switch (mode) { \
    case NESTED: BATCH(f,NESTED); break; case PADE: BATCH(f,PADE); break; \
    case HORNER: BATCH(f,HORNER); break; case ESTRIN: BATCH(f,ESTRIN); break; \
    default: BATCH(f,LIBM); break; }
static void FN(batch)(const T *restrict in, T *restrict out, int n, int f, int mode)
{
    if (f == TANH) { CASES(TANH) }
    else if (f == ERF) { CASES(ERF) }
    else { CASES(GELU) }
}
#undef CASES
#undef BATCH

static uint64_t FN(rank)(T x)
{
#if PREC == 32
    uint32_t bits;
#else
    uint64_t bits;
#endif
    memcpy(&bits, &x, sizeof bits);
    uint64_t sign = UINT64_C(1) << (PREC-1);
    return bits & sign ? sign - (bits-sign) : sign + bits;
}

static void FN(run)(int count, int quick)
{
    static T in[POINTS], out[POINTS];
    static int idx[POINTS];
    FN(load)();
    for (int tail = 0; tail < 2; tail++) {
        int n = 0;
        for (int i = 0; i < count; i++) {
            if (!tail || fabsf(input[i]) >= 3) {
                idx[n] = i;
                in[n++] = input[i];
            }
        }
        for (int f = 0; f < FUNCTIONS; f++) for (int m = 0; m < METHODS; m++) {
            FN(batch)(in,out,n,f,m);
            long double err = 0;
            uint64_t ulp = 0;
            for (int j = 0; j < n; j++) {
                if (!isfinite(out[j])) exit(3);
                Oracle r = ref[f][idx[j]];
                err = fmaxl(err, fabsl(out[j]-r.ld));
                uint64_t a = FN(rank)(out[j]), b = FN(rank)(PREC == 32 ? r.f : r.d);
                uint64_t diff = a > b ? a-b : b-a;
                if (diff > ulp) ulp = diff;
            }
            double trials[5] = {0};
            if (!quick) {
                void (*volatile call)(const T *, T *, int, int, int) = FN(batch);
                int repeats = 1 + 131072/n;
                for (int k = 0; k < 5; k++) {
                    clock_t start = clock();
                    for (int i = 0; i < repeats; i++) call(in,out,n,f,m);
                    trials[k] = (clock()-start)*1e9 / CLOCKS_PER_SEC / (n*repeats);
                    sink += out[k];
                }
                qsort(trials, 5, sizeof(double), compare);
            }
            printf("%d %s %s %d %.18Lg %" PRIu64 " %.12g\n",
                   PREC, functions[f], methods[m], tail, err, ulp, trials[2]);
        }
    }
}

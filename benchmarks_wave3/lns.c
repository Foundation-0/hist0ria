/* Positive base-two log numbers, plus a packed sign for signed dot products. */
#include <float.h>
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

_Static_assert(FLT_RADIX == 2 && FLT_MANT_DIG == 24 && FLT_MAX_EXP == 128
               && sizeof(float) == 4 && sizeof(uint32_t) == 4, "need binary32");

enum { LENGTH = 2048, WIDTH = 512, COUNT = 32768, STEPS = 128, CHAINS = 64 };
enum method { FP32, POLY, HALF, BF16, SCALED, LOGFP, L16, L32 };
static enum method mode;
static const double ln2 = 0x1.62e42fefa39efp-1;
static int quick, frac, scale, intervals;
static uint32_t *phi;

static void require(int ok) {
    if (!ok) {
        fputs("invalid log-number calculation\n", stderr);
        exit(EXIT_FAILURE);
    }
}

static void table(int kib) {
    frac = mode == L16 ? 5 : 20;
    scale = 1 << frac;
    intervals = kib * 1024 / (int)sizeof(*phi) - 1;
    phi = malloc((intervals + 1) * sizeof(*phi));
    require(phi != NULL);
    for (int i = 0; i <= intervals; ++i)
        phi[i] = (uint32_t)llround(0x1p28 * log1p(exp2(-32.0*i/intervals))/ln2);
}

/* q represents 2^(q/scale). Inputs are finite positive weights. */
static int32_t checked(int64_t q) {
    require(mode == L16 ? (INT16_MIN <= q && q <= INT16_MAX)
                        : (INT32_MIN <= q && q <= INT32_MAX));
    return (int32_t)q;
}

static int32_t encode(double natural_log) {
    return checked(llround(natural_log * (scale / ln2)));
}

static int32_t product(int32_t a, int32_t b) { return checked((int64_t)a + b); }
static int32_t quotient(int32_t a, int32_t b) { return checked((int64_t)a - b); }

static int32_t add(int32_t a, int32_t b) {
    int32_t hi = a > b ? a : b, lo = a > b ? b : a;
    uint32_t gap = (uint32_t)hi - (uint32_t)lo;
    if (gap >= 32u * scale) return hi;
    uint64_t position = (uint64_t)gap * intervals;
    int i = (int)(position >> (frac + 5));
    uint32_t r = position & (32u * scale - 1);
    uint64_t z = (uint64_t)(32u * scale - r) * phi[i] + (uint64_t)r * phi[i + 1];
    return checked(hi + (int64_t)((z + (UINT64_C(1) << 32)) >> 33));
}

static int32_t reduce(int32_t *a, int n) {
    while (n > 1) {
        for (int i = 0; i < n/2; ++i) a[i] = add(a[2*i], a[2*i + 1]);
        if (n % 2) a[n/2] = a[n - 1];
        n = (n+1)/2;
    }
    return a[0];
}

static float from_bits(uint32_t u) {
    float x;
    memcpy(&x, &u, sizeof x);
    return x;
}

static uint32_t bits(float x) {
    uint32_t u;
    memcpy(&u, &x, sizeof u);
    return u;
}

/* Round the finite values in these fixtures to nearest, ties to even. */
static float narrow(float x) {
    if (mode == HALF && fabsf(x) < 0x1p-14f)
        return nearbyintf(x * 0x1p24f) * 0x1p-24f;
    uint32_t shift = mode == HALF ? 13 : 16, u = bits(x);
    u += ((1u << (shift-1)) - 1) + ((u >> shift) & 1);
    return from_bits((u >> shift) << shift);
}

static float fast_exp(float x) {
    if (x < -87) return expf(x);
    int k = (int)nearbyintf(x * 0x1.715476p+0f);
    float r = (x - k*0.693145751953125f) - k*1.42860677e-6f;
    float p = 1 + r*(1 + r*(0.5f + r*(1/6.f + r*(1/24.f + r/120.f))));
    return from_bits((uint32_t)(127 + k) << 23) * p;
}

static int length, log_space;
static float logits[COUNT], extreme[COUNT], probabilities[COUNT], values[COUNT];
static int32_t codes[LENGTH], work[LENGTH];

static void softmax(void) {
    for (int row = 0; row < COUNT; row += length) {
        float *x = (log_space ? extreme : logits) + row, *y = probabilities + row;
        if (mode >= L16) {
            for (int i = 0; i < length; ++i) work[i] = codes[i] = encode(x[i]);
            int32_t total = reduce(work, length);
            for (int i = 0; i < length; ++i) {
                int32_t code = quotient(codes[i], total);
                y[i] = log_space ? (float)(code * (ln2/scale)) : exp2f((float)code/scale);
            }
        } else {
            int low = mode == HALF || mode == BF16;
            float m = -FLT_MAX, sum = 0;
            for (int i = 0; i < length; ++i) {
                y[i] = low ? narrow(x[i]) : x[i];
                if (y[i] > m) m = y[i];
            }
            for (int i = 0; i < length; ++i) {
                y[i] = mode == POLY ? fast_exp(y[i]-m) : expf(y[i]-m);
                sum += y[i];
            }
            if (mode == LOGFP) {
                float total = m + logf(sum);
                for (int i = 0; i < length; ++i) y[i] = x[i]-total;
            } else {
                float inv = 1/sum;
                for (int i = 0; i < length; ++i) {
                    y[i] = low ? narrow(y[i]*inv) : y[i]*inv;
                    if (log_space) y[i] = y[i] == 0 ? -INFINITY : logf(y[i]);
                }
            }
        }
    }
}

static double time_job(void (*volatile job)(void));

static void extremes(void) {
    length = WIDTH;
    log_space = 1;
    double ns = time_job(softmax), peak = 0;
    log_space = 0;
    for (int i = 0; i < COUNT; i += WIDTH) {
        double total = 0;
        for (int j = i; j < i+WIDTH; ++j) total += exp(extreme[j]);
        for (int j = i; j < i+WIDTH; ++j) {
            double y = probabilities[j];
            require(isfinite(y) || y == -INFINITY);
            peak = fmax(peak,fabs(y - (extreme[j] - log(total))));
        }
    }
    printf("tail %.17g %.17g %.17g %.9g\n", probabilities[1], probabilities[2], peak, ns);
}

/* Each row is an independent signed dot. The low bit carries the sign. */
static float matrix[COUNT], vector[WIDTH], scores[COUNT/WIDTH];
static uint16_t packed16[COUNT+WIDTH];
static uint32_t packed32[COUNT+WIDTH];

static void pack_inputs(void) {
    for (int i = 0; i < COUNT+WIDTH; ++i) {
        float x = i < COUNT ? matrix[i] : vector[i-COUNT];
        if (mode >= L16) {
            int bias = mode == L16 ? 1 << 14 : 1 << 30;
            int32_t q = encode(log(fabs(x)));
            require(-bias <= q && q < bias);
            uint32_t u = 2u*(q + bias) + (x < 0);
            if (mode == L16) packed16[i] = (uint16_t)u;
            else packed32[i] = u;
        } else if (mode == HALF || mode == BF16) {
            uint32_t u = bits(narrow(x));
            /* Matrix and vector magnitudes lie in [0.5,1.5]. */
            packed16[i] = (uint16_t)(mode == BF16 ? u >> 16 :
                    (u >> 16 & 0x8000u) | (((u & 0x7fffffffu) >> 13) - (112u << 10)));
        }
    }
}

static float unpack(uint16_t u) {
    return from_bits(mode == BF16 ? (uint32_t)u << 16 :
          ((uint32_t)(u & 0x8000) << 16) | ((uint32_t)((u & 0x7fff) + (112 << 10)) << 13));
}

static float decoded_sum(int32_t *x, int n) {
    return n ? exp2f((float)reduce(x, n)/scale) : 0;
}

static void gemv(void) {
    for (int r = 0; r < COUNT; r += WIDTH) {
        float sum = 0;
        if (mode >= L16) {
            int n = 0, m = 0, bias = mode == L16 ? 1 << 14 : 1 << 30;
            for (int i = 0; i < WIDTH; ++i) {
                uint32_t a = mode == L16 ? packed16[r+i] : packed32[r+i];
                uint32_t b = mode == L16 ? packed16[COUNT+i] : packed32[COUNT+i];
                int32_t q = product((int32_t)(a >> 1)-bias, (int32_t)(b >> 1)-bias);
                if ((a ^ b) & 1) codes[n++] = q;
                else work[m++] = q;
            }
            sum = decoded_sum(work, m) - decoded_sum(codes, n);
        } else {
            float accum[4] = {0};
            for (int i = 0; i < WIDTH; ++i) {
                float a = mode == FP32 ? matrix[r+i] : unpack(packed16[r+i]);
                float b = mode == FP32 ? vector[i] : unpack(packed16[COUNT+i]);
                accum[i%4] = fmaf(a,b,accum[i%4]);
            }
            sum = (accum[0]+accum[1]) + (accum[2]+accum[3]);
        }
        scores[r/WIDTH] = sum;
    }
}

/* Two incoming weighted edges per state. Start both scores at one. */
enum { EDGES = CHAINS * STEPS * 4 };
static float weights[EDGES], linear[EDGES];
static int16_t edge16[EDGES];
static int32_t edge32[EDGES];
static double answer[CHAINS];
static int forward;

static float merge(float x, float y) {
    if (!forward) return x > y ? x : y;
    if (mode == LOGFP) return (x > y ? x : y) + log1pf(expf(-fabsf(x-y)));
    return mode == HALF || mode == BF16 ? narrow(x+y) : x+y;
}

static void paths(void) {
    for (int j = 0; j < CHAINS; ++j) {
        int start = j * STEPS * 4;
        if (mode >= L16) {
            int32_t a = 0, b = 0;
            for (int i = start; i < start + STEPS*4; i += 4) {
                int32_t z[4];
                for (int k = 0; k < 4; ++k)
                    z[k] = product(k % 2 ? b : a, mode == L16 ? edge16[i+k] : edge32[i+k]);
                a = forward ? add(z[0], z[1]) : (z[0] > z[1] ? z[0] : z[1]);
                b = forward ? add(z[2], z[3]) : (z[2] > z[3] ? z[2] : z[3]);
            }
            answer[j] = (forward ? add(a,b) : (a > b ? a : b)) * ln2 / scale;
        } else {
            float a = mode == LOGFP ? 0 : 1, b = a;
            for (int i = start; i < start + STEPS*4; i += 4) {
                float z[4];
                for (int k = 0; k < 4; ++k) {
                    float p = k % 2 ? b : a;
                    if (mode == LOGFP) z[k] = p + weights[i+k];
                    else {
                        z[k] = p * linear[i+k];
                        if (mode == HALF || mode == BF16) z[k] = narrow(z[k]);
                    }
                }
                a = merge(z[0], z[1]);
                b = merge(z[2], z[3]);
                if (mode == SCALED && i % 32 == 28) {
                    a *= 0x1p60f;
                    b *= 0x1p60f;
                }
            }
            float p = merge(a,b);
            answer[j] = mode == LOGFP ? p : (p == 0 ? -INFINITY : logf(p));
            if (mode == SCALED) answer[j] -= (STEPS/8)*60*ln2;
        }
    }
}

static double reference(int j) {
    double a = 1, b = 1;
    for (int i = j*STEPS*4; i < (j+1)*STEPS*4; i += 4) {
        double x = a*exp(weights[i]), y = b*exp(weights[i+1]);
        double u = a*exp(weights[i+2]), v = b*exp(weights[i+3]);
        a = forward ? x+y : fmax(x,y);
        b = forward ? u+v : fmax(u,v);
    }
    return log(forward ? a+b : fmax(a,b));
}

static double time_job(void (*volatile job)(void)) {
    job();
    if (quick) return 0;
    double t[3];
    for (int i = 0; i < 3; ++i) {
        clock_t start = clock();
        for (int k = 0; k < 6; ++k) job();
        t[i] = (clock()-start) * (1e9/(6.0 * CLOCKS_PER_SEC * COUNT));
    }
    return fmax(fmin(t[0], t[1]), fmin(fmax(t[0],t[1]),t[2]));
}

static double random_unit(void) {
    static uint32_t s = 1812;
    s = s*1664525u + 1013904223u;
    return s * 0x1p-32;
}

static float signed_weight(void) {
    double x = random_unit();
    return (float)(x < 0.5 ? -0.5-2*x : 2*x-0.5);
}

static void rows(void) {
    double ns = time_job(softmax), kl = 0, mass = 0, attention = 0;
    for (int j = 0; j < COUNT; j += length) {
        double total = 0, observed = 0, d = 0, diff = 0;
        for (int i = j; i < j+length; ++i) {
            total += exp(logits[i]);
            observed += probabilities[i];
        }
        for (int i = j; i < j+length; ++i) {
            double p = exp(logits[i])/total, q = probabilities[i]/observed;
            require(q > 0 && isfinite(q));
            /* KL in a cancellation-resistant form, both distributions normalized. */
            d += p*log1p((p-q)/q) + (q-p);
            diff += values[i]*(p-probabilities[i]);
        }
        kl = fmax(kl,d);
        mass = fmax(mass,fabs(observed-1));
        attention = fmax(attention,fabs(diff));
    }
    printf("row %d %.17g %.17g %.17g %.9g\n", length, kl, mass, attention, ns);
}

static void run(enum method method, const char *name, int kib) {
    mode = method;
    if (mode >= L16) table(kib);
    printf("method %s %zu\n", name, mode >= L16 ? sizeof(*phi)*(intervals+1) : (size_t)0);
    if (mode != SCALED) extremes();
    if (mode != LOGFP && mode != SCALED) {
        length = 64; rows();
        length = 512; rows();
        length = LENGTH; rows();
    }
    if (mode == FP32 || mode == HALF || mode == BF16 || mode >= L16) {
        pack_inputs();
        double ns = time_job(gemv), peak = 0;
        for (int i = 0; i < COUNT; i += WIDTH) {
            double dot = 0, norm = 0;
            for (int j = 0; j < WIDTH; ++j) {
                double p = (double)matrix[i+j]*vector[j];
                dot += p;
                norm += fabs(p);
            }
            peak = fmax(peak,fabs(scores[i/WIDTH]-dot)/norm);
        }
        printf("gemv %.17g %.9g\n", peak, ns);
    }
    if (mode != POLY) {
        for (int i = 0; i < EDGES; ++i) {
            if (mode == L16) edge16[i] = (int16_t)encode(weights[i]);
            else if (mode == L32) edge32[i] = encode(weights[i]);
            else if (mode != LOGFP) {
                linear[i] = expf(weights[i]);
                if (mode == HALF || mode == BF16) linear[i] = narrow(linear[i]);
            }
        }
        for (forward = 0; forward <= 1; ++forward) {
            double ns = time_job(paths), peak = 0;
            int zero = 0;
            for (int j = 0; j < CHAINS; ++j) {
                double ref = reference(j);
                require(isfinite(ref) && (forward || ref < -300*log(10)));
                require(isfinite(answer[j]) || answer[j] == -INFINITY);
                zero += answer[j] == -INFINITY;
                peak = fmax(peak,fabs(answer[j]-ref));
            }
            printf("%s %.17g %d %.9g\n", forward ? "forward" : "viterbi", peak, zero, ns);
        }
    }
    if (mode >= L16) {
        /* Probe the interpolation at both ends, off-grid and beyond cutoff. */
        for (int i = 0; i <= 8192; ++i) {
            int32_t q = (int32_t)((int64_t)i * 33 * scale / 8192);
            double exact = log1p(exp2(-(double)q/scale))/ln2;
            double step = 32.0/intervals;
            double bound = ln2*step*step/32 + 0x1p-29 + 0.5/scale;
            require(fabs((double)add(0,-q)/scale-exact) <= bound);
            require(add(0,-q) == add(-q,0));
            require(quotient(product(q,7),7) == q);
        }
        require(add(0,0) == scale);
        free(phi);
    }
}

int main(int argc, char **argv) {
    quick = argc == 2 && strcmp(argv[1],"--check") == 0;
    if (argc == 2 && strcmp(argv[1],"--overflow") == 0) {
        mode = L16;
        (void)product(INT16_MAX,1);
        return EXIT_SUCCESS;
    }
    require(argc == 1 || quick);
    for (int i = 0; i < COUNT; ++i) {
        logits[i] = (float)(10*random_unit()-5);
        extreme[i] = i % WIDTH == 0 ? 0 : i % WIDTH == 1 ? -100 :
                     i < WIDTH || i % WIDTH == 2 ? -700 : logits[i];
        values[i] = (float)(2*random_unit()-1);
        matrix[i] = signed_weight();
    }
    for (int i = 0; i < WIDTH; ++i) vector[i] = signed_weight();
    for (int i = 0; i < EDGES; ++i) weights[i] = (float)(-5.4-0.10*random_unit());
    run(FP32, "FP32", 0);
    run(POLY, "poly", 0);
    run(HALF, "FP16", 0);
    run(BF16, "BF16", 0);
    run(SCALED, "scaled", 0);
    run(LOGFP, "logFP32", 0);
    run(L16, "L16-4", 4);
    run(L16, "L16-8", 8);
    run(L16, "L16-16", 16);
    run(L32, "L32-4", 4);
    run(L32, "L32-8", 8);
    run(L32, "L32-16", 16);
    return EXIT_SUCCESS;
}

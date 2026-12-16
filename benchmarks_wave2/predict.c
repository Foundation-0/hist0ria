/* Byte-packed causal codecs. The history for each predictor is local to a stream. */
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <time.h>

enum { D = 32, N = 512, QUERIES = 16, ORDER = 4, FIXTURE = 32 };
enum Method { RTN, HAD, AR, ROPE, LPC2, LPC4, DELTA, OPEN, METHODS };
static const char *const names[] = {
    "RTN", "Had", "AR1", "RoPE", "LPC2", "LPC4", "Delta", "Open"
};
typedef struct {
    int bits, order, rotate;
    enum Method method;
    double cold, step, w[ORDER];
} Plan;

static double noise[N][D], query[QUERIES][D], x[N][D], y[N][D];
static double cosine[ORDER][D/2], sine[ORDER][D/2], mean_cos;
static uint8_t payload[N * D * 4 / 8];

static double uniform(void) {
    static uint32_t state = 23091;
    state = 1664525u * state + 1013904223u;
    return (state + 0.5) / 4294967296.0;
}

static void gaussian(double *row) {
    for (int j = 0; j < D; j += 2) {
        double r = sqrt(-2 * log(uniform()));
        double phase = 2 * acos(-1) * uniform();
        row[j] = r * cos(phase);
        row[j+1] = r * sin(phase);
    }
}

static double frequency(int i) {
    return pow(10000, -2.0 * i / D);
}

static void initialize(void) {
    for (int t = 0; t < N; ++t) gaussian(noise[t]);
    for (int i = 0; i < QUERIES; ++i) gaussian(query[i]);
    for (int lag = 0; lag < ORDER; ++lag) {
        for (int i = 0; i < D/2; ++i) {
            double phase = (lag + 1) * frequency(i);
            cosine[lag][i] = cos(phase);
            sine[lag][i] = sin(phase);
        }
    }
    for (int i = 0; i < D/2; ++i) mean_cos += cosine[0][i] / (D/2);
}

static void generate(double rho, int rope) {
    double v[D] = {0};
    for (int t = 0; t < N; ++t) {
        double scale = t ? sqrt(1 - rho*rho) : 1;
        for (int j = 0; j < D; ++j) v[j] = rho * v[j] + scale * noise[t][j];
        for (int i = 0; i < D/2; ++i) {
            double phase = rope ? t * frequency(i) : 0;
            double c = cos(phase), s = sin(phase);
            x[t][2*i] = c * v[2*i] - s * v[2*i+1];
            x[t][2*i+1] = s * v[2*i] + c * v[2*i+1];
        }
    }
}

/* Fixed Gaussian steps and their integrated squared errors for unit variance. */
static Plan model(enum Method method, int bits, double rho, int rope) {
    const double step[] = {0.99569, 0.58602, 0.33520};
    const double mse[] = {0.118846050389, 0.037439659392, 0.011542884432};
    double c = mse[bits-2];
    Plan p = {.bits = bits, .method = method, .cold = step[bits-2]};
    p.rotate = rope && method >= ROPE;
    p.step = p.cold;
    if (method <= HAD) return p;
    if (rope && !p.rotate) rho *= mean_cos;
    p.order = method == LPC4 ? 4 : method == LPC2 ? 2 : 1;
    double variance = (1 - rho*rho) / (1 - c*rho*rho);
    if (method == DELTA || method == OPEN) {
        p.w[0] = 1;
        variance = 2 * (1 - rho) / (1 - c);
    } else if (p.order == 1) {
        p.w[0] = rho;
    } else {
        /* Scalar filtering recursion for the noisy Yule-Walker equations. */
        double distortion = c * variance;
        variance = 1;
        for (int lag = p.order-1; lag >= 0; --lag) {
            double gain = variance / (variance + distortion);
            for (int j = lag+1; j < p.order; ++j) p.w[j] *= rho * (1 - gain);
            p.w[lag] = rho * gain;
            variance = 1 - rho*rho + rho*rho * (1 - gain) * variance;
        }
    }
    p.step *= sqrt(variance);
    return p;
}

static void hadamard(double v[D]) {
    for (int h = 1; h < D; h *= 2) {
        for (int j = 0; j < D; j += 2*h) {
            for (int i = j; i < j+h; ++i) {
                double a = v[i], b = v[i+h];
                v[i] = a + b;
                v[i+h] = a - b;
            }
        }
    }
    for (int j = 0; j < D; ++j) v[j] /= sqrt(D);
}

/* Add the past samples after advancing each rotary pair by its own lag. */
static void predict(Plan p, int t, double history[][D], double out[D]) {
    memset(out, 0, D * sizeof(double));
    if (t < p.order) return;
    for (int k = 0; k < p.order; ++k) {
        const double *v = history[t-k-1];
        for (int i = 0; i < D/2; ++i) {
            double c = p.rotate ? cosine[k][i] : 1;
            double s = p.rotate ? sine[k][i] : 0;
            out[2*i] += p.w[k] * (c * v[2*i] - s * v[2*i+1]);
            out[2*i+1] += p.w[k] * (s * v[2*i] + c * v[2*i+1]);
        }
    }
}

static void codec(Plan p, int tokens) {
    int levels = 1 << p.bits;
    uint8_t *bytes = payload;
    for (int t = 0; t < tokens; ++t) {
        double pred[D], value[D];
        predict(p, t, p.method == OPEN ? x : y, pred);
        double step = t < p.order ? p.cold : p.step;
        for (int j = 0; j < D; ++j) value[j] = x[t][j] - pred[j];
        if (p.method == HAD) hadamard(value);
        if (p.method == OPEN) predict(p, t, y, pred);
        for (int j = 0; j < D; j += 8) {
            uint32_t word = 0;
            for (int i = 0; i < 8; ++i) {
                int q = (int)floor(value[j+i] / step) + levels/2;
                q = q < 0 ? 0 : q >= levels ? levels-1 : q;
                word |= (uint32_t)q << (p.bits * i);
            }
            for (int i = 0; i < p.bits; ++i) bytes[i] = (uint8_t)(word >> (8*i));
            word = 0;
            for (int i = 0; i < p.bits; ++i) word |= (uint32_t)bytes[i] << (8*i);
            bytes += p.bits;
            for (int i = 0; i < 8; ++i) {
                int q = word & (levels-1);
                y[t][j+i] = (q - levels/2 + 0.5) * step;
                word >>= p.bits;
            }
        }
        if (p.method == HAD) hadamard(y[t]);
        for (int j = 0; j < D; ++j) y[t][j] += pred[j];
    }
}

static double timing(Plan p, int tokens) {
    void (*volatile run)(Plan, int) = codec;
    double times[3];
    int runs = 4 * N / tokens;
    for (int r = 0; r < 3; ++r) {
        clock_t start = clock();
        for (int i = 0; i < runs; ++i) run(p, tokens);
        times[r] = (clock() - start) * 1e9 / CLOCKS_PER_SEC / (runs * tokens * D);
    }
    double a = times[0], b = times[1], c = times[2];
    return fmax(fmin(a,b), fmin(fmax(a,b), c));
}

static void measure(Plan p, int hundredths, int rope, int detailed) {
    codec(p, N);
    double ns = detailed ? timing(p, N) : 0;
    double signal = 0, error = 0, logits = 0;
    for (int t = 0; t < N; ++t) {
        for (int j = 0; j < D; ++j) {
            double e = y[t][j] - x[t][j];
            signal += x[t][j] * x[t][j];
            error += e * e;
        }
        if (!detailed) continue;
        for (int i = 0; i < QUERIES; ++i) {
            double dot = 0;
            for (int j = 0; j < D; ++j) dot += query[i][j] * (y[t][j] - x[t][j]);
            logits += dot * dot / D;
        }
    }
    printf("%d %d %d %s %.17g %.17g %.17g %.17g\n", hundredths, rope, p.bits,
           names[p.method], signal, error, sqrt(logits / (N * QUERIES)), ns);
}

/* Export every code and reconstruction for comparison to a separate implementation. */
static void fixture(void) {
    generate(0.95, 1);
    for (int t = 0; t < FIXTURE; ++t) {
        for (int j = 0; j < D; ++j) printf("%.17g ", x[t][j]);
        putchar('\n');
    }
    for (int b = 2; b <= 4; ++b) {
        for (int m = 0; m < METHODS; ++m) {
            Plan p = model(m, b, 0.95, 1);
            double ns = timing(p, FIXTURE);
            printf("%s %d %.17g %.17g %.17g", names[m], b, ns, p.cold, p.step);
            for (int i = 0; i < p.order; ++i) printf(" %.17g", p.w[i]);
            putchar('\n');
            for (int i = 0; i < FIXTURE * D * b / 8; ++i) printf("%02x", payload[i]);
            putchar('\n');
            for (int t = 0; t < FIXTURE; ++t) {
                for (int j = 0; j < D; ++j) printf("%.17g ", y[t][j]);
                putchar('\n');
            }
        }
    }
}

int main(int argc, char **argv) {
    initialize();
    if (argc == 2 && strcmp(argv[1], "--fixture") == 0) {
        fixture();
        return 0;
    }
    int check = argc == 2 && strcmp(argv[1], "--check") == 0;
    if (argc != 1 && !check) return 1;
    for (int h = 0; h <= 99; ++h) {
        if (check && h != 0 && h != 95) continue;
        int detailed = h == 0 || h == 50 || h == 85 || h == 95 || h == 99;
        for (int rope = 0; rope <= (h != 0); ++rope) {
            generate(h / 100.0, rope);
            for (int b = 2; b <= 4; ++b) {
                for (int m = 0; m < METHODS; ++m) {
                    if (m == ROPE && !rope) continue;
                    if (!detailed && (m > ROPE || (rope && m == AR))) continue;
                    measure(model(m, b, h / 100.0, rope), h, rope, detailed && !check);
                }
            }
        }
    }
    return 0;
}

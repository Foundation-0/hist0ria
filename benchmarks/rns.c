/* The driver proves all bounds and allocates the same buffers for every mode.
   Two limbs store a signed result modulo 2^128, low limb first. */
#include <stdint.h>

typedef struct { uint64_t lo, hi; } Word;
typedef struct {
    unsigned n, k, lanes;
    const int64_t *inputs;             /* rows of A followed by rows of B^T */
    const uint8_t *mod, *inverse;
    const Word *plan;                  /* M, floor(M/2), then M/m_i */
    uint8_t *packed, *residue;
    Word *output;
} Job;

static Word add(Word x, Word y) {
    uint64_t lo = x.lo + y.lo;
    return (Word){lo, x.hi + y.hi + (lo < x.lo)};
}

static Word sub(Word x, Word y) {
    return (Word){x.lo - y.lo, x.hi - y.hi - (x.lo < y.lo)};
}

static int less(Word x, Word y) {
    return x.hi == y.hi ? x.lo < y.lo : x.hi < y.hi;
}

static Word product(uint64_t a, uint64_t b) {
#if defined(__SIZEOF_INT128__)
    __uint128_t p = (__uint128_t)a * b;
    return (Word){(uint64_t)p, (uint64_t)(p >> 64)};
#else
    /* Split each factor at 32 bits and add the shifted partial products. */
    uint64_t al = (uint32_t)a, ah = a >> 32, bl = (uint32_t)b, bh = b >> 32;
    uint64_t u = al * bh, v = ah * bl;
    Word cross = add((Word){u << 32, u >> 32}, (Word){v << 32, v >> 32});
    return add(cross, (Word){al * bl, ah * bh});
#endif
}

static void binary(const Job *job) {
    unsigned n = job->n, k = job->k;
    for (unsigned i = 0; i < n; ++i) {
        const int64_t *a = job->inputs + i*k;
        for (unsigned j = 0; j < n; ++j) {
            const int64_t *b = job->inputs + (n+j)*k;
            Word result;
            if (job->lanes == 8) {
                int64_t sum = 0;
                for (unsigned t = 0; t < k; ++t)
                    sum += a[t] * b[t];
                result = (Word){(uint64_t)sum, sum < 0 ? UINT64_MAX : 0};
            } else {
#if defined(__SIZEOF_INT128__)
                __int128_t sum = 0;
                for (unsigned t = 0; t < k; ++t)
                    sum += (__int128_t)a[t] * b[t];
                result = (Word){(uint64_t)sum, (uint64_t)((__uint128_t)sum >> 64)};
#else
                result = (Word){0, 0};
                for (unsigned t = 0; t < k; ++t) {
                    Word p = product(a[t], b[t]);
                    /* Sign extension subtracts the other operand in the high limb. */
                    if (a[t] < 0) p.hi -= (uint64_t)b[t];
                    if (b[t] < 0) p.hi -= (uint64_t)a[t];
                    result = add(result, p);
                }
#endif
            }
            job->output[i*n+j] = result;
        }
    }
}

static void encode(const Job *job) {
    unsigned size = 2 * job->n * job->k;
    for (unsigned l = 0; l < job->lanes; ++l) {
        int64_t m = job->mod[l];
        for (unsigned t = 0; t < size; ++t) {
            int64_t r = job->inputs[t] % m;
            job->packed[l*size+t] = (uint8_t)(r < 0 ? r + m : r);
        }
    }
}

static void multiply(const Job *job) {
    unsigned n = job->n, k = job->k;
    for (unsigned l = 0; l < job->lanes; ++l) {
        const uint8_t *p = job->packed + l*2*n*k;
        for (unsigned i = 0; i < n; ++i) {
            const uint8_t *a = p + i*k;
            for (unsigned j = 0; j < n; ++j) {
                const uint8_t *b = p + (n+j)*k;
                uint32_t sum = 0;
                for (unsigned t = 0; t < k; ++t)
                    sum += (uint32_t)a[t] * b[t];
                job->residue[(i*n+j)*job->lanes+l] = (uint8_t)(sum % job->mod[l]);
            }
        }
    }
}

static void reconstruct(const Job *job) {
    Word m = job->plan[0];
    for (unsigned q = 0; q < job->n*job->n; ++q) {
        if (job->lanes == 8) {
            uint64_t x = 0;
            for (unsigned l = 0; l < 8; ++l) {
                uint32_t r = job->residue[q*8+l];
                uint32_t c = (r * job->inverse[l]) % job->mod[l];
                uint64_t term = job->plan[l+2].lo * c;
                uint64_t gap = m.lo - term;
                x = x < gap ? x + term : x - gap;
            }
            job->output[q] = job->plan[1].lo < x
                ? (Word){x - m.lo, UINT64_MAX} : (Word){x, 0};
            continue;
        }
        Word x = {0, 0};
        for (unsigned l = 0; l < job->lanes; ++l) {
            uint32_t r = job->residue[q*job->lanes+l];
            uint32_t c = (r * job->inverse[l]) % job->mod[l];
            Word divisor = job->plan[l+2];
            Word term = product(divisor.lo, c);
            term.hi += divisor.hi * c;
            /* x and term are each below M, but their sum can exceed 128 bits. */
            Word gap = sub(m, term);
            x = less(x, gap) ? add(x, term) : sub(x, gap);
        }
        job->output[q] = less(job->plan[1], x) ? sub(x, m) : x;
    }
}

static void complete(const Job *job) {
    encode(job);
    multiply(job);
    reconstruct(job);
}

void repeat(const Job *job, unsigned mode, unsigned times) {
    /* Make every invocation observable to the optimizer, including repeated calls. */
    static void (*volatile kernels[])(const Job *) = {
        binary, encode, multiply, reconstruct, complete
    };
    for (unsigned i = 0; i < times; ++i)
        kernels[mode](job);
}

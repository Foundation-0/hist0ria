/*
 * Pure C11 exact integer oracle for the dead-branch cliff suite.
 *
 * Properties:
 *   - Strictly C11 (-std=c11 -O2 -Wall -Wextra -Werror), zero external libs,
 *     zero -lm, zero GMP, zero LAPACK, zero float/double, zero heap allocation.
 *   - Stack-only 1024-bit signed integer arithmetic (16 x uint64_t limbs) with
 *     fail-closed overflow traps and post-condition verification on integer sqrt.
 *   - Independent algebraic root-count classifier for Ibn al-Haytham's quartic
 *     (exact integer Rees/Sylvester invariants Delta, P, D instead of rational
 *     Sturm remainders) and al-Biruni's nonagon cubic (exact cubic discriminant
 *     and sign-bracket bisection).
 */

#include <inttypes.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define NLIMBS 16

typedef struct {
    uint64_t w[NLIMBS];
    int sign; /* -1, 0, +1 */
} i1024;

static void die(const char *msg) {
    fprintf(stderr, "EXACT_ENGINE_FATAL: %s\n", msg);
    exit(2);
}

static void i1024_norm(i1024 *a) {
    for (int i = NLIMBS - 1; i >= 0; --i) {
        if (a->w[i] != 0) {
            return;
        }
    }
    a->sign = 0;
}

static i1024 i1024_zero(void) {
    i1024 z;
    memset(&z, 0, sizeof(z));
    return z;
}

static i1024 i1024_from_u64(uint64_t v) {
    i1024 a = i1024_zero();
    if (v != 0) {
        a.w[0] = v;
        a.sign = 1;
    }
    return a;
}

static i1024 i1024_from_i64(int64_t v) {
    i1024 a = i1024_zero();
    if (v > 0) {
        a.w[0] = (uint64_t)v;
        a.sign = 1;
    } else if (v < 0) {
        a.w[0] = (uint64_t)(-(v + 1)) + 1ULL;
        a.sign = -1;
    }
    return a;
}

static i1024 i1024_neg(i1024 a) {
    a.sign = -a.sign;
    return a;
}

static int i1024_cmp_abs(const i1024 *a, const i1024 *b) {
    for (int i = NLIMBS - 1; i >= 0; --i) {
        if (a->w[i] > b->w[i]) return 1;
        if (a->w[i] < b->w[i]) return -1;
    }
    return 0;
}

static int i1024_cmp(const i1024 *a, const i1024 *b) {
    if (a->sign != b->sign) return (a->sign > b->sign) ? 1 : -1;
    if (a->sign == 0) return 0;
    int c = i1024_cmp_abs(a, b);
    return (a->sign > 0) ? c : -c;
}

static i1024 i1024_add_abs(const i1024 *a, const i1024 *b) {
    i1024 r = i1024_zero();
    unsigned __int128 carry = 0;
    for (int i = 0; i < NLIMBS; ++i) {
        unsigned __int128 s = (unsigned __int128)a->w[i] + b->w[i] + carry;
        r.w[i] = (uint64_t)s;
        carry = s >> 64;
    }
    if (carry != 0) die("add_abs overflow");
    r.sign = 1;
    i1024_norm(&r);
    return r;
}

/* Requires |a| >= |b|. */
static i1024 i1024_sub_abs(const i1024 *a, const i1024 *b) {
    i1024 r = i1024_zero();
    unsigned __int128 borrow = 0;
    for (int i = 0; i < NLIMBS; ++i) {
        unsigned __int128 ai = a->w[i];
        unsigned __int128 bi = (unsigned __int128)b->w[i] + borrow;
        if (ai >= bi) {
            r.w[i] = (uint64_t)(ai - bi);
            borrow = 0;
        } else {
            r.w[i] = (uint64_t)((((unsigned __int128)1 << 64) + ai) - bi);
            borrow = 1;
        }
    }
    if (borrow != 0) die("sub_abs underflow");
    r.sign = 1;
    i1024_norm(&r);
    return r;
}

static i1024 i1024_add(const i1024 *a, const i1024 *b) {
    if (a->sign == 0) return *b;
    if (b->sign == 0) return *a;
    if (a->sign == b->sign) {
        i1024 r = i1024_add_abs(a, b);
        r.sign = a->sign;
        i1024_norm(&r);
        return r;
    }
    int c = i1024_cmp_abs(a, b);
    if (c == 0) return i1024_zero();
    if (c > 0) {
        i1024 r = i1024_sub_abs(a, b);
        r.sign = a->sign;
        return r;
    } else {
        i1024 r = i1024_sub_abs(b, a);
        r.sign = b->sign;
        return r;
    }
}

static i1024 i1024_sub(const i1024 *a, const i1024 *b) {
    i1024 nb = i1024_neg(*b);
    return i1024_add(a, &nb);
}

static i1024 i1024_mul(const i1024 *a, const i1024 *b) {
    if (a->sign == 0 || b->sign == 0) return i1024_zero();
    uint64_t tmp[2 * NLIMBS];
    memset(tmp, 0, sizeof(tmp));
    for (int i = 0; i < NLIMBS; ++i) {
        if (a->w[i] == 0) continue;
        unsigned __int128 carry = 0;
        for (int j = 0; j < NLIMBS; ++j) {
            unsigned __int128 prod =
                (unsigned __int128)a->w[i] * b->w[j] + tmp[i + j] + carry;
            tmp[i + j] = (uint64_t)prod;
            carry = prod >> 64;
        }
        tmp[i + NLIMBS] = (uint64_t)carry;
    }
    for (int k = NLIMBS; k < 2 * NLIMBS; ++k) {
        if (tmp[k] != 0) die("mul overflow (>1024 bits)");
    }
    i1024 r = i1024_zero();
    memcpy(r.w, tmp, sizeof(r.w));
    r.sign = (a->sign == b->sign) ? 1 : -1;
    i1024_norm(&r);
    return r;
}

static i1024 i1024_mul_i64(const i1024 *a, int64_t m) {
    i1024 bm = i1024_from_i64(m);
    return i1024_mul(a, &bm);
}

static i1024 i1024_shl(const i1024 *a, int shift) {
    if (a->sign == 0 || shift == 0) return *a;
    if (shift < 0 || shift >= NLIMBS * 64) die("shl invalid shift");
    int word_shift = shift / 64;
    int bit_shift = shift % 64;
    i1024 r = i1024_zero();
    for (int i = NLIMBS - 1; i >= 0; --i) {
        uint64_t v = a->w[i];
        if (v == 0) continue;
        if (i + word_shift >= NLIMBS) die("shl overflow");
        if (bit_shift == 0) {
            r.w[i + word_shift] |= v;
        } else {
            uint64_t hi = v >> (64 - bit_shift);
            if (hi != 0) {
                if (i + word_shift + 1 >= NLIMBS) die("shl bit overflow");
                r.w[i + word_shift + 1] |= hi;
            }
            r.w[i + word_shift] |= (v << bit_shift);
        }
    }
    r.sign = a->sign;
    i1024_norm(&r);
    return r;
}

static i1024 i1024_shr_pos(const i1024 *a, int shift) {
    if (a->sign < 0) die("shr_pos negative");
    if (a->sign == 0 || shift == 0) return *a;
    if (shift < 0) die("shr_pos negative shift");
    if (shift >= NLIMBS * 64) return i1024_zero();
    int word_shift = shift / 64;
    int bit_shift = shift % 64;
    i1024 r = i1024_zero();
    for (int i = word_shift; i < NLIMBS; ++i) {
        uint64_t v = a->w[i];
        if (bit_shift == 0) {
            r.w[i - word_shift] = v;
        } else {
            r.w[i - word_shift] = v >> bit_shift;
            if (i + 1 < NLIMBS) {
                r.w[i - word_shift] |= (a->w[i + 1] << (64 - bit_shift));
            }
        }
    }
    r.sign = 1;
    i1024_norm(&r);
    return r;
}

static int i1024_bitlen(const i1024 *a) {
    for (int i = NLIMBS - 1; i >= 0; --i) {
        if (a->w[i] != 0) {
            int lz = __builtin_clzll(a->w[i]);
            return i * 64 + (64 - lz);
        }
    }
    return 0;
}

static bool i1024_get_bit(const i1024 *a, int bit) {
    int w = bit / 64;
    int b = bit % 64;
    return ((a->w[w] >> b) & 1ULL) != 0;
}

static void i1024_set_bit(i1024 *a, int bit) {
    int w = bit / 64;
    int b = bit % 64;
    a->w[w] |= (1ULL << b);
    a->sign = 1;
}

static void i1024_divmod_u64(const i1024 *a, uint64_t d, i1024 *q_out, uint64_t *rem_out) {
    if (a->sign < 0 || d == 0) die("divmod_u64 invalid");
    i1024 q = i1024_zero();
    unsigned __int128 rem = 0;
    for (int i = NLIMBS - 1; i >= 0; --i) {
        unsigned __int128 cur = (rem << 64) | a->w[i];
        q.w[i] = (uint64_t)(cur / d);
        rem = cur % d;
    }
    q.sign = 1;
    i1024_norm(&q);
    if (q_out) *q_out = q;
    if (rem_out) *rem_out = (uint64_t)rem;
}

static void i1024_divmod_pos(const i1024 *a, const i1024 *b, i1024 *q_out, i1024 *r_out) {
    if (a->sign < 0 || b->sign <= 0) die("divmod_pos invalid");
    i1024 q = i1024_zero();
    i1024 r = i1024_zero();
    int nbits = i1024_bitlen(a);
    for (int bit = nbits - 1; bit >= 0; --bit) {
        /* r = (r << 1) | bit(a, bit) */
        if (r.sign != 0) {
            r = i1024_shl(&r, 1);
        }
        if (i1024_get_bit(a, bit)) {
            r.w[0] |= 1ULL;
            r.sign = 1;
        }
        if (r.sign > 0 && i1024_cmp_abs(&r, b) >= 0) {
            r = i1024_sub_abs(&r, b);
            i1024_set_bit(&q, bit);
        }
    }
    i1024_norm(&q);
    i1024_norm(&r);
    if (q_out) *q_out = q;
    if (r_out) *r_out = r;
}

static i1024 i1024_div_ceil_pos(const i1024 *a, const i1024 *b) {
    i1024 q, r;
    i1024_divmod_pos(a, b, &q, &r);
    if (r.sign != 0) {
        i1024 one = i1024_from_u64(1);
        q = i1024_add(&q, &one);
    }
    return q;
}

static i1024 i1024_isqrt(const i1024 *a) {
    if (a->sign < 0) die("isqrt negative");
    if (a->sign == 0) return i1024_zero();
    int bits = i1024_bitlen(a);
    i1024 one = i1024_from_u64(1);
    i1024 x = i1024_shl(&one, (bits + 1) / 2);
    for (int iter = 0; iter < 64; ++iter) {
        i1024 q;
        i1024_divmod_pos(a, &x, &q, NULL);
        i1024 s = i1024_add(&x, &q);
        i1024 nx = i1024_shr_pos(&s, 1);
        if (i1024_cmp(&nx, &x) >= 0) {
            break;
        }
        x = nx;
    }
    /* Strict exactness verification: x^2 <= a < (x+1)^2 */
    i1024 x2 = i1024_mul(&x, &x);
    i1024 xp1 = i1024_add(&x, &one);
    i1024 xp1_2 = i1024_mul(&xp1, &xp1);
    if (i1024_cmp(&x2, a) > 0 || i1024_cmp(&xp1_2, a) <= 0) {
        die("isqrt postcondition failed");
    }
    return x;
}

static void i1024_isqrt_bounds(const i1024 *a, i1024 *lo_out, i1024 *hi_out) {
    i1024 r = i1024_isqrt(a);
    i1024 r2 = i1024_mul(&r, &r);
    *lo_out = r;
    if (i1024_cmp(&r2, a) == 0) {
        *hi_out = r;
    } else {
        i1024 one = i1024_from_u64(1);
        *hi_out = i1024_add(&r, &one);
    }
}

static void i1024_print(const i1024 *a) {
    if (a->sign == 0) {
        putchar('0');
        return;
    }
    if (a->sign < 0) putchar('-');
    i1024 tmp = *a;
    tmp.sign = 1;
    uint64_t chunks[24];
    int n = 0;
    const uint64_t base = 1000000000000000000ULL; /* 10^18 */
    while (tmp.sign != 0) {
        uint64_t rem = 0;
        i1024_divmod_u64(&tmp, base, &tmp, &rem);
        chunks[n++] = rem;
    }
    printf("%" PRIu64, chunks[n - 1]);
    for (int i = n - 2; i >= 0; --i) {
        printf("%018" PRIu64, chunks[i]);
    }
}

/* ============================================================================
 * Domain-specific exact operators
 * ============================================================================ */

static i1024 pow_u64(uint64_t base, int exp) {
    i1024 r = i1024_from_u64(1);
    i1024 b = i1024_from_u64(base);
    for (int i = 0; i < exp; ++i) {
        r = i1024_mul(&r, &b);
    }
    return r;
}

/* Family 1: Sharaf al-Din al-Tusi exact cubic maximum discriminant 4*b^3 - 27*d^2 */
static int eval_tusi_exact(int64_t b_v, int64_t d_v) {
    if (b_v <= 0 || d_v <= 0) die("tusi domain");
    i1024 b = i1024_from_i64(b_v);
    i1024 d = i1024_from_i64(d_v);
    i1024 b2 = i1024_mul(&b, &b);
    i1024 b3 = i1024_mul(&b2, &b);
    i1024 t1 = i1024_mul_i64(&b3, 4);
    i1024 d2 = i1024_mul(&d, &d);
    i1024 t2 = i1024_mul_i64(&d2, 27);
    i1024 delta = i1024_sub(&t1, &t2);
    return delta.sign;
}

/* Family 2: Ibn al-Haytham Weierstrass quartic exact distinct real root count
 * via independent Rees/Sylvester integer invariants (Delta, P, D, Delta0).
 */
static int eval_haytham_exact(int64_t ax_v, int64_t bx_v, int64_t by_v, int sa, int sb) {
    i1024 ax = i1024_from_i64(ax_v);
    i1024 bx = i1024_from_i64(bx_v);
    i1024 by = i1024_from_i64(by_v);

    i1024 S = i1024_mul(&ax, &by);
    i1024 C = i1024_mul(&ax, &bx);
    i1024 ax_sh = i1024_shl(&ax, sb);
    i1024 bx_sh = i1024_shl(&bx, sa);
    i1024 U = i1024_add(&ax_sh, &bx_sh);
    i1024 V = i1024_shl(&by, sa);

    i1024 a = i1024_add(&S, &V);
    i1024 c4 = i1024_mul_i64(&C, 4);
    i1024 u2 = i1024_mul_i64(&U, 2);
    i1024 b = i1024_add(&c4, &u2);
    i1024 c = i1024_mul_i64(&S, -6);
    i1024 d = i1024_sub(&u2, &c4);
    i1024 e = i1024_sub(&S, &V);

    if (a.sign == 0) die("haytham degenerate c4=0");

    /* Powers for invariants */
    i1024 a2 = i1024_mul(&a, &a);
    i1024 a3 = i1024_mul(&a2, &a);
    i1024 b2 = i1024_mul(&b, &b);
    i1024 b3 = i1024_mul(&b2, &b);
    i1024 b4 = i1024_mul(&b2, &b2);
    i1024 c2 = i1024_mul(&c, &c);
    i1024 c3 = i1024_mul(&c2, &c);
    i1024 c4p = i1024_mul(&c2, &c2);
    i1024 d2 = i1024_mul(&d, &d);
    i1024 d3 = i1024_mul(&d2, &d);
    i1024 d4 = i1024_mul(&d2, &d2);
    i1024 e2 = i1024_mul(&e, &e);
    i1024 e3 = i1024_mul(&e2, &e);

    /* P = 8*a*c - 3*b^2 */
    i1024 ac = i1024_mul(&a, &c);
    i1024 p1 = i1024_mul_i64(&ac, 8);
    i1024 p2 = i1024_mul_i64(&b2, 3);
    i1024 P = i1024_sub(&p1, &p2);

    /* D = 64*a^3*e - 16*a^2*c^2 + 16*a*b^2*c - 16*a^2*b*d - 3*b^4 */
    i1024 a3e = i1024_mul(&a3, &e);
    i1024 a2c2 = i1024_mul(&a2, &c2);
    i1024 ab2 = i1024_mul(&a, &b2);
    i1024 ab2c = i1024_mul(&ab2, &c);
    i1024 a2b = i1024_mul(&a2, &b);
    i1024 a2bd = i1024_mul(&a2b, &d);

    i1024 D = i1024_mul_i64(&a3e, 64);
    i1024 tmp;
    tmp = i1024_mul_i64(&a2c2, -16); D = i1024_add(&D, &tmp);
    tmp = i1024_mul_i64(&ab2c, 16);  D = i1024_add(&D, &tmp);
    tmp = i1024_mul_i64(&a2bd, -16); D = i1024_add(&D, &tmp);
    tmp = i1024_mul_i64(&b4, -3);    D = i1024_add(&D, &tmp);

    /* 16-term quartic discriminant Delta */
    i1024 a3e3 = i1024_mul(&a3, &e3);
    i1024 a2bde2 = i1024_mul(&a2bd, &e2);
    i1024 a2c2e2 = i1024_mul(&a2c2, &e2);
    i1024 a2c = i1024_mul(&a2, &c);
    i1024 d2e = i1024_mul(&d2, &e);
    i1024 a2cd2e = i1024_mul(&a2c, &d2e);
    i1024 a2d4 = i1024_mul(&a2, &d4);
    i1024 ab2ce2 = i1024_mul(&ab2c, &e2);
    i1024 ab2d2e = i1024_mul(&ab2, &d2e);
    i1024 ab = i1024_mul(&a, &b);
    i1024 c2d = i1024_mul(&c2, &d);
    i1024 de = i1024_mul(&d, &e);
    i1024 abc2de = i1024_mul(&ab, &c2d);
    abc2de = i1024_mul(&abc2de, &e);
    i1024 cd3 = i1024_mul(&c, &d3);
    i1024 abcd3 = i1024_mul(&ab, &cd3);
    i1024 ac4e = i1024_mul(&a, &c4p);
    ac4e = i1024_mul(&ac4e, &e);
    i1024 ac3d2 = i1024_mul(&a, &c3);
    ac3d2 = i1024_mul(&ac3d2, &d2);
    i1024 b4e2 = i1024_mul(&b4, &e2);
    i1024 b3c = i1024_mul(&b3, &c);
    i1024 b3cde = i1024_mul(&b3c, &de);
    i1024 b3d3 = i1024_mul(&b3, &d3);
    i1024 b2c3 = i1024_mul(&b2, &c3);
    i1024 b2c3e = i1024_mul(&b2c3, &e);
    i1024 b2c2 = i1024_mul(&b2, &c2);
    i1024 b2c2d2 = i1024_mul(&b2c2, &d2);

    i1024 Delta = i1024_mul_i64(&a3e3, 256);
    tmp = i1024_mul_i64(&a2bde2, -192); Delta = i1024_add(&Delta, &tmp);
    tmp = i1024_mul_i64(&a2c2e2, -128); Delta = i1024_add(&Delta, &tmp);
    tmp = i1024_mul_i64(&a2cd2e, 144);  Delta = i1024_add(&Delta, &tmp);
    tmp = i1024_mul_i64(&a2d4, -27);    Delta = i1024_add(&Delta, &tmp);
    tmp = i1024_mul_i64(&ab2ce2, 144);  Delta = i1024_add(&Delta, &tmp);
    tmp = i1024_mul_i64(&ab2d2e, -6);   Delta = i1024_add(&Delta, &tmp);
    tmp = i1024_mul_i64(&abc2de, -80);  Delta = i1024_add(&Delta, &tmp);
    tmp = i1024_mul_i64(&abcd3, 18);    Delta = i1024_add(&Delta, &tmp);
    tmp = i1024_mul_i64(&ac4e, 16);     Delta = i1024_add(&Delta, &tmp);
    tmp = i1024_mul_i64(&ac3d2, -4);    Delta = i1024_add(&Delta, &tmp);
    tmp = i1024_mul_i64(&b4e2, -27);    Delta = i1024_add(&Delta, &tmp);
    tmp = i1024_mul_i64(&b3cde, 18);    Delta = i1024_add(&Delta, &tmp);
    tmp = i1024_mul_i64(&b3d3, -4);     Delta = i1024_add(&Delta, &tmp);
    tmp = i1024_mul_i64(&b2c3e, -4);    Delta = i1024_add(&Delta, &tmp);
    Delta = i1024_add(&Delta, &b2c2d2);

    if (Delta.sign < 0) return 2;
    if (Delta.sign > 0) {
        return (P.sign < 0 && D.sign < 0) ? 4 : 0;
    }

    /* Delta == 0 (caustic tangency): exact Rees subclassification */
    i1024 bd = i1024_mul(&b, &d);
    i1024 ae = i1024_mul(&a, &e);
    i1024 d0a = i1024_mul_i64(&bd, -3);
    i1024 d0b = i1024_mul_i64(&ae, 12);
    i1024 Delta0 = i1024_add(&c2, &d0a);
    Delta0 = i1024_add(&Delta0, &d0b);

    /* R = b^3 + 8*d*a^2 - 4*a*b*c */
    i1024 a2d = i1024_mul(&a2, &d);
    i1024 abc = i1024_mul(&ab, &c);
    i1024 r1 = i1024_mul_i64(&a2d, 8);
    i1024 r2 = i1024_mul_i64(&abc, -4);
    i1024 R = i1024_add(&b3, &r1);
    R = i1024_add(&R, &r2);

    /* Exhaustive Rees (1922) classification of all six real quartic multiplicity
     * types at Delta == 0 (a != 0):
     *   (1) double real + 2 simple real  -> P < 0, D < 0, Delta0 != 0 -> 3
     *   (2) double real + 2 complex      -> D > 0 or (P > 0 and (D != 0 or R != 0)) -> 1
     *   (3) triple real + 1 simple real  -> Delta0 == 0 and D != 0    -> 2
     *   (4) two double real roots        -> D == 0 and P < 0          -> 2
     *   (5) double complex conjugate     -> D == 0, P > 0, R == 0     -> 0
     *   (6) quadruple real root          -> D == 0, P == 0, Delta0==0 -> 1
     * The final die() is a defensive unreachable invariant trap. */
    if (P.sign < 0 && D.sign < 0 && Delta0.sign != 0) return 3;
    if (D.sign > 0 || (P.sign > 0 && (D.sign != 0 || R.sign != 0))) return 1;
    if (Delta0.sign == 0 && D.sign != 0) return 2;
    if (D.sign == 0) {
        if (P.sign < 0) return 2;
        if (P.sign > 0 && R.sign == 0) return 0;
        if (Delta0.sign == 0) return 1;
    }
    die("haytham unreachable Delta==0 state");
    return 0;
}

/* Family 3: Jamshid al-Kashi exact monotone base-60 contraction */
static void kashi_contract(
    const i1024 *s_lo,
    const i1024 *s_hi,
    const i1024 *M,
    const i1024 *M2,
    int steps,
    i1024 *x_lo_out,
    i1024 *x_hi_out
) {
    i1024 x_lo = i1024_zero();
    i1024 x_hi;
    i1024_divmod_u64(M, 16ULL, &x_hi, NULL);
    i1024 three = i1024_from_u64(3);

    for (int st = 0; st < steps; ++st) {
        /* x_lo = floor((s_lo + floor(4*x_lo^3 / M^2)) / 3) */
        i1024 xl2 = i1024_mul(&x_lo, &x_lo);
        i1024 xl3 = i1024_mul(&xl2, &x_lo);
        i1024 xl4 = i1024_mul_i64(&xl3, 4);
        i1024 c_lo;
        i1024_divmod_pos(&xl4, M2, &c_lo, NULL);
        i1024 n_lo = i1024_add(s_lo, &c_lo);
        i1024_divmod_u64(&n_lo, 3ULL, &x_lo, NULL);

        /* x_hi = ceil((s_hi + ceil(4*x_hi^3 / M^2)) / 3) */
        i1024 xh2 = i1024_mul(&x_hi, &x_hi);
        i1024 xh3 = i1024_mul(&xh2, &x_hi);
        i1024 xh4 = i1024_mul_i64(&xh3, 4);
        i1024 c_hi = i1024_div_ceil_pos(&xh4, M2);
        i1024 n_hi = i1024_add(s_hi, &c_hi);
        x_hi = i1024_div_ceil_pos(&n_hi, &three);
    }
    *x_lo_out = x_lo;
    *x_hi_out = x_hi;
}

static void cert_kashi_sin1(const i1024 *M, const i1024 *M2) {
    i1024 m5 = i1024_mul_i64(M2, 5);
    i1024 m6 = i1024_mul_i64(M2, 6);
    i1024 m2v = i1024_mul_i64(M2, 2);
    i1024 s5_lo, s5_hi, s6_lo, s6_hi, s2_lo, s2_hi;
    i1024_isqrt_bounds(&m5, &s5_lo, &s5_hi);
    i1024_isqrt_bounds(&m6, &s6_lo, &s6_hi);
    i1024_isqrt_bounds(&m2v, &s2_lo, &s2_hi);

    i1024 ten_m2 = i1024_mul_i64(M2, 10);
    i1024 two_m = i1024_mul_i64(M, 2);
    i1024 p_lo = i1024_mul(&two_m, &s5_lo);
    i1024 p_hi = i1024_mul(&two_m, &s5_hi);
    i1024 rad_lo = i1024_add(&ten_m2, &p_lo);
    i1024 rad_hi = i1024_add(&ten_m2, &p_hi);
    i1024 a_lo, a_hi, dummy;
    i1024_isqrt_bounds(&rad_lo, &a_lo, &dummy);
    i1024_isqrt_bounds(&rad_hi, &dummy, &a_hi);

    i1024 s5m_lo = i1024_sub(&s5_lo, M);
    i1024 s5m_hi = i1024_sub(&s5_hi, M);
    i1024 s6p2_lo = i1024_add(&s6_lo, &s2_lo);
    i1024 s6p2_hi = i1024_add(&s6_hi, &s2_hi);
    i1024 t1_lo = i1024_mul(&s5m_lo, &s6p2_lo);
    i1024 t1_hi = i1024_mul(&s5m_hi, &s6p2_hi);

    i1024 s6m2_lo = i1024_sub(&s6_lo, &s2_hi);
    i1024 s6m2_hi = i1024_sub(&s6_hi, &s2_lo);
    i1024 t2_lo = i1024_mul(&a_lo, &s6m2_lo);
    i1024 t2_hi = i1024_mul(&a_hi, &s6m2_hi);

    i1024 num_lo = i1024_sub(&t1_lo, &t2_hi);
    i1024 num_hi = i1024_sub(&t1_hi, &t2_lo);
    i1024 den16m = i1024_mul_i64(M, 16);

    i1024 sin3_lo;
    i1024_divmod_pos(&num_lo, &den16m, &sin3_lo, NULL);
    i1024 sin3_hi = i1024_div_ceil_pos(&num_hi, &den16m);

    i1024 x_lo, x_hi;
    kashi_contract(&sin3_lo, &sin3_hi, M, M2, 10, &x_lo, &x_hi);
    printf("CERT_KASHI_SIN1 ");
    i1024_print(&x_lo);
    putchar(' ');
    i1024_print(&x_hi);
    putchar('\n');
}

/* Family 4: al-Biruni nonagon cubic x^3 - 3*x + 1 = 0 exact bisection */
static int nonagon_eval_sign(const i1024 *num, const i1024 *den) {
    i1024 n2 = i1024_mul(num, num);
    i1024 n3 = i1024_mul(&n2, num);
    i1024 d2 = i1024_mul(den, den);
    i1024 d3 = i1024_mul(&d2, den);
    i1024 nd2 = i1024_mul(num, &d2);
    i1024 t3 = i1024_mul_i64(&nd2, 3);
    i1024 v = i1024_sub(&n3, &t3);
    v = i1024_add(&v, &d3);
    return v.sign;
}

static void cert_biruni_nonagon(const i1024 *M) {
    /* Exact discriminant 4*3^3 - 27*1^2 = 81 > 0 => 3 distinct real roots */
    int n_roots = (eval_tusi_exact(3, 1) > 0) ? 3 : 1;
    i1024 lo_n = i1024_zero();
    i1024 hi_n = i1024_from_u64(1);
    i1024 den = i1024_from_u64(1);
    for (int st = 0; st < 80; ++st) {
        lo_n = i1024_shl(&lo_n, 1);
        hi_n = i1024_shl(&hi_n, 1);
        den = i1024_shl(&den, 1);
        i1024 s = i1024_add(&lo_n, &hi_n);
        i1024 mid = i1024_shr_pos(&s, 1);
        if (nonagon_eval_sign(&mid, &den) > 0) {
            lo_n = mid;
        } else {
            hi_n = mid;
        }
    }
    i1024 lo_num = i1024_mul(&lo_n, M);
    i1024 hi_num = i1024_mul(&hi_n, M);
    i1024 lo_m = i1024_shr_pos(&lo_num, 80);
    i1024 hi_m = i1024_div_ceil_pos(&hi_num, &den);

    printf("CERT_BIRUNI_NONAGON %d ", n_roots);
    i1024_print(&lo_m);
    putchar(' ');
    i1024_print(&hi_m);
    putchar('\n');
}

/* Family 4: al-Biruni exact integer half-sine interval at scale 10^24 */
static void eval_biruni_exact(int64_t p_v, int64_t q_v, const i1024 *P10_48, i1024 *lo_out, i1024 *hi_out) {
    if (p_v <= 0 || q_v <= 0) die("biruni domain");
    i1024 p = i1024_from_i64(p_v);
    i1024 q = i1024_from_i64(q_v);
    i1024 p2 = i1024_mul(&p, &p);
    i1024 q2 = i1024_mul(&q, &q);
    i1024 h = i1024_add(&p2, &q2);
    i1024 num = i1024_mul(&p2, P10_48);
    i1024 q_fl;
    i1024_divmod_pos(&num, &h, &q_fl, NULL);
    i1024 r_fl = i1024_isqrt(&q_fl);
    i1024 r2 = i1024_mul(&r_fl, &r_fl);
    i1024 r2h = i1024_mul(&r2, &h);
    *lo_out = r_fl;
    if (i1024_cmp(&r2h, &num) == 0) {
        *hi_out = r_fl;
    } else {
        i1024 one = i1024_from_u64(1);
        *hi_out = i1024_add(&r_fl, &one);
    }
}

int main(void) {
    i1024 M = pow_u64(60ULL, 15);
    i1024 M2 = i1024_mul(&M, &M);
    i1024 P10_24 = pow_u64(1000000ULL, 4); /* 10^24 */
    i1024 P10_48 = i1024_mul(&P10_24, &P10_24);

    char line[256];
    while (fgets(line, sizeof(line), stdin) != NULL) {
        char tag[32];
        if (sscanf(line, "%31s", tag) != 1) continue;

        if (strcmp(tag, "CERT_KASHI_SIN1") == 0) {
            cert_kashi_sin1(&M, &M2);
        } else if (strcmp(tag, "CERT_BIRUNI_NONAGON") == 0) {
            cert_biruni_nonagon(&M);
        } else if (strcmp(tag, "TC") == 0 || strcmp(tag, "TX") == 0) {
            int idx = 0;
            int64_t b = 0, d = 0;
            if (sscanf(line, "%31s %d %" SCNd64 " %" SCNd64, tag, &idx, &b, &d) != 4) {
                die("bad TC/TX line");
            }
            int cls = eval_tusi_exact(b, d);
            printf("%s %d %d\n", tag, idx, cls);
        } else if (strcmp(tag, "HC") == 0 || strcmp(tag, "HX") == 0) {
            int idx = 0, sa = 0, sb = 0;
            int64_t ax = 0, bx = 0, by = 0;
            if (sscanf(line, "%31s %d %" SCNd64 " %" SCNd64 " %" SCNd64 " %d %d",
                       tag, &idx, &ax, &bx, &by, &sa, &sb) != 7) {
                die("bad HC/HX line");
            }
            int rc = eval_haytham_exact(ax, bx, by, sa, sb);
            printf("%s %d %d\n", tag, idx, rc);
        } else if (strcmp(tag, "KC") == 0 || strcmp(tag, "KX") == 0) {
            int idx = 0, sh = 0;
            int64_t m_v = 0;
            if (sscanf(line, "%31s %d %" SCNd64 " %d", tag, &idx, &m_v, &sh) != 4) {
                die("bad KC/KX line");
            }
            i1024 mv = i1024_from_i64(m_v);
            i1024 s_num = i1024_mul(&mv, &M);
            i1024 s_lo = i1024_shr_pos(&s_num, sh);
            i1024 one = i1024_from_u64(1);
            i1024 denom = i1024_shl(&one, sh);
            i1024 s_hi = i1024_div_ceil_pos(&s_num, &denom);
            i1024 x_lo, x_hi;
            kashi_contract(&s_lo, &s_hi, &M, &M2, 12, &x_lo, &x_hi);
            printf("%s %d ", tag, idx);
            i1024_print(&x_lo);
            putchar(' ');
            i1024_print(&x_hi);
            putchar('\n');
        } else if (strcmp(tag, "BC") == 0 || strcmp(tag, "BX") == 0) {
            int idx = 0;
            int64_t p_v = 0, q_v = 0;
            if (sscanf(line, "%31s %d %" SCNd64 " %" SCNd64, tag, &idx, &p_v, &q_v) != 4) {
                die("bad BC/BX line");
            }
            i1024 lo, hi;
            eval_biruni_exact(p_v, q_v, &P10_48, &lo, &hi);
            printf("%s %d ", tag, idx);
            i1024_print(&lo);
            putchar(' ');
            i1024_print(&hi);
            putchar('\n');
        } else {
            die("unknown tag");
        }
    }
    return 0;
}

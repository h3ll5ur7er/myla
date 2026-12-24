/* The inner loops of lib/nn's two matrix products as a runtime could hand
   them out, put into a training by probes.py's `nn`. Compiled four ways:
   scalar, and with vectors (-DVECTORS) of 2 (SSE2) or 4 (AVX2) numbers. The
   additions keep nn's order, so the weights don't change by a bit, whatever
   the width; only a fused multiply-add changes them. */
#include <stdint.h>

/* d += k[0] y[0] + k[a] y[1] + k[2a] y[2] + k[3a] y[3], rows of m numbers */
int64_t axpy4(double *restrict d, const double *restrict y, int64_t m, const double *restrict k, int64_t a)
    __asm__("nn_axpy4");
int64_t axpy4(double *restrict d, const double *restrict y, int64_t m, const double *restrict k, int64_t a) {
    double k0 = k[0], k1 = k[a], k2 = k[2 * a], k3 = k[3 * a];
    const double *y1 = y + m, *y2 = y1 + m, *y3 = y2 + m;
    for (int64_t j = 0; j < m; j++) d[j] += k0 * y[j] + k1 * y1[j] + k2 * y2[j] + k3 * y3[j];
    return 0;
}

/* d[0..4] += x · each of y's four rows of n numbers. With vectors the four
   sums are the lanes, and y is turned a square at a time. */
int64_t dot4(const double *restrict x, const double *restrict y, int64_t n, double *restrict d) __asm__("nn_dot4");
int64_t dot4(const double *restrict x, const double *restrict y, int64_t n, double *restrict d) {
    const double *y1 = y + n, *y2 = y1 + n, *y3 = y2 + n;
    int64_t p = 0;
#if defined(VECTORS) && defined(__AVX2__)
    typedef double v4 __attribute__((vector_size(32), aligned(8)));
    typedef long long i4 __attribute__((vector_size(32)));
    v4 s = {0};
#define PICK(a, b, ...) __builtin_shuffle(a, b, (i4){__VA_ARGS__})
    for (; p + 4 <= n; p += 4) {
        v4 a = *(v4 *)(y + p), b = *(v4 *)(y1 + p), c = *(v4 *)(y2 + p), e = *(v4 *)(y3 + p);
        v4 ab0 = PICK(a, b, 0, 4, 2, 6), ab1 = PICK(a, b, 1, 5, 3, 7);
        v4 ce0 = PICK(c, e, 0, 4, 2, 6), ce1 = PICK(c, e, 1, 5, 3, 7);
        s += PICK(ab0, ce0, 0, 1, 4, 5) * x[p];
        s += PICK(ab1, ce1, 0, 1, 4, 5) * x[p + 1];
        s += PICK(ab0, ce0, 2, 3, 6, 7) * x[p + 2];
        s += PICK(ab1, ce1, 2, 3, 6, 7) * x[p + 3];
    }
    for (; p < n; p++) s += (v4){y[p], y1[p], y2[p], y3[p]} * x[p];
    for (int i = 0; i < 4; i++) d[i] += s[i];
#elif defined(VECTORS)
    typedef double v2 __attribute__((vector_size(16)));
    v2 s = {0}, t = {0};
    for (; p < n; p++) {
        s += (v2){y[p], y1[p]} * x[p];
        t += (v2){y2[p], y3[p]} * x[p];
    }
    d[0] += s[0], d[1] += s[1], d[2] += t[0], d[3] += t[1];
#else
    double s0 = 0, s1 = 0, s2 = 0, s3 = 0;
    for (; p < n; p++) s0 += x[p] * y[p], s1 += x[p] * y1[p], s2 += x[p] * y2[p], s3 += x[p] * y3[p];
    d[0] += s0, d[1] += s1, d[2] += s2, d[3] += s3;
#endif
    return 0;
}

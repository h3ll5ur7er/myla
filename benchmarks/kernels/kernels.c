/* kernels.my's loops in C, operation for operation: run.py builds this with
   several flags and prints the times beside Myla's. -DCHECKED compares every
   index with the length, as Myla does. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

/* Read when the program runs, so that no compiler builds a kernel for its size. */
static volatile int side = 128, width = 256, length = 4096, byte_count = 262144;
#define NOINLINE __attribute__((noinline))
/* Keeps a compiler from seeing that a function's answer can't change, which
   would let it call the function once for all repeats. */
#define OPAQUE __asm__ volatile("" ::: "memory")

#ifdef CHECKED
#define AT(a, i, len) a[index_below((i), (len))]
static inline long index_below(int i, int len) {
    if ((unsigned)i >= (unsigned)len) abort();
    return i;
}
#else
#define AT(a, i, len) a[i]
#endif

static double *values64(int n) {
    double *d = malloc(n * sizeof *d);
    uint32_t s = 1;
    for (int i = 0; i < n; i++) {
        d[i] = (double)(s >> 24) / 256.0;
        s = s * 1664525u + 1013904223u;
    }
    return d;
}

static float *values32(int n) {
    double *v = values64(n);
    float *d = malloc(n * sizeof *d);
    for (int i = 0; i < n; i++) d[i] = (float)v[i];
    free(v);
    return d;
}

NOINLINE static double dot64(const double *a, int n, const double *b, int m) {
    double s = 0;
    OPAQUE;
    for (int i = 0; i < n; i++) s += a[i] * AT(b, i, m);
    return s;
}

NOINLINE static float dot32(const float *a, int n, const float *b, int m) {
    float s = 0;
    OPAQUE;
    for (int i = 0; i < n; i++) s += a[i] * AT(b, i, m);
    return s;
}

#define PRODUCT(name, T)                                                        \
    NOINLINE static void name(T *out, const T *a, const T *b, int n) {          \
        for (int i = 0; i < n * n; i++) out[i] = 0;                             \
        for (int i = 0; i < n; i++)                                             \
            for (int k = 0; k < n; k++) {                                       \
                T x = AT(a, i * n + k, n * n);                                  \
                int r = k * n, to = i * n;                                      \
                for (int j = 0; j < n; j++)                                     \
                    AT(out, to + j, n * n) += x * AT(b, r + j, n * n);          \
            }                                                                   \
    }
PRODUCT(product64, double)
PRODUCT(product32, float)

#define SMOOTH(name, T)                                                         \
    NOINLINE static void name(T *out, const T *a, int len, int w) {             \
        for (int y = 1; y < len / w - 1; y++)                                   \
            for (int x = 1; x < w - 1; x++) {                                   \
                int i = y * w + x;                                              \
                T corners = AT(a, i - w - 1, len) + AT(a, i - w + 1, len)       \
                          + AT(a, i + w - 1, len) + AT(a, i + w + 1, len);      \
                T sides = AT(a, i - w, len) + AT(a, i - 1, len)                 \
                        + AT(a, i + 1, len) + AT(a, i + w, len);                \
                AT(out, i, len) = (T)0.0625 * corners + (T)0.125 * sides        \
                                + (T)0.25 * AT(a, i, len);                      \
            }                                                                   \
    }
SMOOTH(smooth64, double)
SMOOTH(smooth32, float)

NOINLINE static void blur(uint8_t *out, const uint8_t *a, int n) {
    for (int i = 1; i < n - 1; i++)
        AT(out, i, n) = (uint8_t)((AT(a, i - 1, n) + 2 * AT(a, i, n) + AT(a, i + 1, n) + 2) >> 2);
}

NOINLINE static void blend(uint8_t *out, const uint8_t *a, int n, int alpha) {
    for (int i = 0; i < n; i++) {
        int t = AT(a, i, n) * alpha + out[i] * (255 - alpha) + 128;
        out[i] = (uint8_t)((t + (t >> 8)) >> 8);
    }
}

NOINLINE static uint64_t fnv(const uint8_t *a, int n) {
    uint64_t h = 14695981039346656037ull;
    OPAQUE;
    for (int i = 0; i < n; i++) h = (h ^ a[i]) * 1099511628211ull;
    return h;
}

static int64_t now_ns(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec * 1000000000ll + t.tv_nsec;
}

static const char *only = "";
static int given = 0;

/* Runs `code` as kernels.my's `measure` does; it leaves its answer in got. */
#define MEASURE(name, reps, steps, code)                                        \
    if (!*only || !strcmp(only, name)) {                                        \
        int repeats = given ? given : (reps), runs = given ? 1 : 15;            \
        int64_t best = 0;                                                       \
        double got = 0;                                                         \
        for (int r = 0; r < runs; r++) {                                        \
            int64_t t0 = now_ns();                                              \
            for (int k = 0; k < repeats; k++) { code; OPAQUE; }                 \
            int64_t t = now_ns() - t0;                                          \
            if (r == 0 || t < best) best = t;                                   \
        }                                                                       \
        printf("%s %.4f %.6f\n", name, (double)best / repeats / (steps), got);  \
    }

int main(int argc, char **argv) {
    if (argc > 1) only = argv[1];
    if (argc > 2) given = atoi(argv[2]);
    int SIDE = side, WIDTH = width, N = length, BYTES = byte_count;
    double *a64 = values64(N), *b64 = malloc(N * sizeof *b64);
    float *a32 = values32(N), *b32 = malloc(N * sizeof *b32);
    for (int i = 0; i < N; i++) { b64[i] = a64[N - 1 - i]; b32[i] = a32[N - 1 - i]; }
    MEASURE("dot64", 1000, N, got = dot64(a64, N, b64, N))
    MEASURE("dot32", 1000, N, got = dot32(a32, N, b32, N))

    int sq = SIDE * SIDE;
    double *m64 = values64(sq), *c64 = malloc(sq * sizeof *c64);
    float *m32 = values32(sq), *c32 = malloc(sq * sizeof *c32);
    MEASURE("matmul64", 4, SIDE * SIDE * SIDE,
            product64(c64, m64, m64, SIDE); got = 0;
            for (int i = 0; i < sq; i++) got += c64[i])
    MEASURE("matmul32", 4, SIDE * SIDE * SIDE,
            product32(c32, m32, m32, SIDE); got = 0;
            for (int i = 0; i < sq; i++) got += c32[i])

    int area = WIDTH * WIDTH;
    double *i64s = values64(area), *o64 = calloc(area, sizeof *o64);
    float *i32s = values32(area), *o32 = calloc(area, sizeof *o32);
    MEASURE("conv64", 20, area,
            memset(o64, 0, area * sizeof *o64); smooth64(o64, i64s, area, WIDTH);
            got = o64[1000] + o64[40000])
    MEASURE("conv32", 20, area,
            memset(o32, 0, area * sizeof *o32); smooth32(o32, i32s, area, WIDTH);
            got = o32[1000] + o32[40000])

    double *v = values64(BYTES);
    uint8_t *px = malloc(BYTES), *out = malloc(BYTES);
    for (int i = 0; i < BYTES; i++) px[i] = (uint8_t)(v[i] * 256.0);
    MEASURE("blur8", 10, BYTES,
            memset(out, 0, BYTES); blur(out, px, BYTES);
            got = out[1000] + out[200000])
    MEASURE("blend8", 10, BYTES,
            memset(out, 200, BYTES); blend(out, px, BYTES, 77);
            got = out[1000] + out[200000])
    MEASURE("fnv", 10, BYTES, got = (double)(fnv(px, BYTES) >> 32))
    return 0;
}

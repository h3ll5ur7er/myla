/* What a binding would do, for probes.py's `gl`: an EGL context without a
   window, a 16 x 16 texture cleared to a colour, one pixel read back.
   No headers are needed; the numbers are EGL's and GLES's constants. */
#include <stdint.h>
#include <stdio.h>

typedef void *P;
extern P eglGetProcAddress(const char *);
extern unsigned eglInitialize(P, int *, int *), eglBindAPI(unsigned);
extern unsigned eglChooseConfig(P, const int *, P *, int, int *), eglMakeCurrent(P, P, P, P);
extern P eglCreateContext(P, P, P, const int *);

#define GL(type, name, ...) type (*name)(__VA_ARGS__) = eglGetProcAddress(#name)

int64_t gl_probe(int64_t r, int64_t g, int64_t b) __asm__("gl_probe");

/* Myla doesn't keep the stack 16-byte aligned, which C expects */
__attribute__((force_align_arg_pointer)) int64_t gl_probe(int64_t r, int64_t g, int64_t b) {
    P (*platform_display)(unsigned, P, const int *) = eglGetProcAddress("eglGetPlatformDisplayEXT");
    P d = platform_display(0x31DD /* surfaceless */, 0, 0), config = 0;
    int major = 0, minor = 0, n = 0;
    if (!eglInitialize(d, &major, &minor)) return -1;
    eglBindAPI(0x30A0 /* GLES */);
    int wanted[] = {0x3040, 4, 0x3033, 0, 0x3038}, version[] = {0x3098, 2, 0x3038};
    eglChooseConfig(d, wanted, &config, 1, &n);
    P context = eglCreateContext(d, config, 0, version);
    if (!eglMakeCurrent(d, 0, 0, context)) return -2;
    GL(const char *, glGetString, unsigned);
    GL(void, glGenTextures, int, unsigned *);
    GL(void, glBindTexture, unsigned, unsigned);
    GL(void, glTexImage2D, unsigned, int, int, int, int, int, unsigned, unsigned, const void *);
    GL(void, glGenFramebuffers, int, unsigned *);
    GL(void, glBindFramebuffer, unsigned, unsigned);
    GL(void, glFramebufferTexture2D, unsigned, unsigned, unsigned, unsigned, int);
    GL(void, glClearColor, float, float, float, float);
    GL(void, glClear, unsigned);
    GL(void, glReadPixels, int, int, int, int, unsigned, unsigned, void *);
    printf("EGL %d.%d, %s\n", major, minor, glGetString(0x1F01));
    fflush(stdout);
    unsigned texture, frame, pixel = 0;
    glGenTextures(1, &texture);
    glBindTexture(0x0DE1, texture);
    glTexImage2D(0x0DE1, 0, 0x1908, 16, 16, 0, 0x1908, 0x1401, 0);
    glGenFramebuffers(1, &frame);
    glBindFramebuffer(0x8D40, frame);
    glFramebufferTexture2D(0x8D40, 0x8CE0, 0x0DE1, texture, 0);
    glClearColor(r / 255.f, g / 255.f, b / 255.f, 1);
    glClear(0x4000);
    glReadPixels(3, 3, 1, 1, 0x1908, 0x1401, &pixel);
    return pixel;
}

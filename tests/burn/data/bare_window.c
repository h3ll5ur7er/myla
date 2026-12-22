/* What Windows sees of a window without the system's frame (MYLA-1430):
   the window titled "bare" of tests/burn/data/bare_window.my, asked and
   operated from another process, a line each. No C library. Coordinates are
   the client area's; run it with the window at its first size (200 by 120).
   With REAL_INPUT it also drags the window with SendInput, which moves
   nothing under Wine (tests/burn/test_window_bare.py uses X11's pointer
   there). */
typedef void *P;
typedef unsigned short W;
typedef long long L;
struct point { int x, y; };
struct rect { int l, t, r, b; };
struct input { int type, pad; int dx, dy; unsigned data, flags, time, pad2; L extra; };
__declspec(dllimport) P FindWindowW(const W *, const W *);
__declspec(dllimport) int GetWindowRect(P, struct rect *);
__declspec(dllimport) int GetClientRect(P, struct rect *);
__declspec(dllimport) int ClientToScreen(P, struct point *);
__declspec(dllimport) L SendMessageW(P, unsigned, L, L);
__declspec(dllimport) int PostMessageW(P, unsigned, L, L);
__declspec(dllimport) int IsZoomed(P);
__declspec(dllimport) int IsIconic(P);
__declspec(dllimport) int ShowWindow(P, int);
__declspec(dllimport) int SetForegroundWindow(P);
__declspec(dllimport) int SetCursorPos(int, int);
__declspec(dllimport) unsigned SendInput(unsigned, struct input *, int);
__declspec(dllimport) int SetProcessDPIAware(void);
__declspec(dllimport) void Sleep(unsigned);
__declspec(dllimport) P GetStdHandle(unsigned);
__declspec(dllimport) int WriteFile(P, const void *, unsigned, unsigned *, P);
__declspec(dllimport) void ExitProcess(unsigned);

static char out[8192];
static int used;
static void put(const char *s) { while (*s && used < (int)sizeof out) out[used++] = *s++; }
static void num(int n) {
    char t[12]; int i = 11; unsigned u = n < 0 ? -n : n;
    t[i] = 0;
    do { t[--i] = '0' + u % 10; u /= 10; } while (u);
    if (n < 0) t[--i] = '-';
    put(t + i);
}
static void pair(const char *what, int a, int b) { put(what); put(" "); num(a); put(" "); num(b); put("\n"); }
static P w;
static struct point at(int x, int y) { struct point p = {x, y}; ClientToScreen(w, &p); return p; }
static L packed(struct point p) { return (p.x & 0xffff) | ((unsigned)(p.y & 0xffff) << 16); }
static void hit(const char *what, int x, int y) {
    put("hit "); put(what); put(" "); num((int)SendMessageW(w, 0x84, 0, packed(at(x, y)))); put("\n");
}
/* whether `f` came true within five seconds */
static int until(int (*f)(P), int want) {
    for (int i = 0; i < 100 && !f(w) != !want; i++) Sleep(50);
    Sleep(200);
    return f(w);
}
#ifdef REAL_INPUT
static void mouse(int flags) { struct input i = {0}; i.flags = flags; SendInput(1, &i, sizeof i); Sleep(100); }
static void drag(int x0, int y0, int dx, int dy) {
    struct point p = at(x0, y0);
    SetCursorPos(p.x, p.y); Sleep(100);
    mouse(2);
    for (int i = 1; i <= 4; i++) { SetCursorPos(p.x + dx * i / 4, p.y + dy * i / 4); Sleep(50); }
    mouse(4);
    Sleep(300);
}
#endif
static void place(const char *what, struct rect *r) {
    struct rect n;
    GetWindowRect(w, &n);
    pair(what, n.l - r->l, n.t - r->t);
    pair("  size by", (n.r - n.l) - (r->r - r->l), (n.b - n.t) - (r->b - r->t));
    *r = n;
}

void start(void) {
    struct rect r, c;
    SetProcessDPIAware();
    for (int i = 0; i < 200 && !(w = FindWindowW(L"MylaWindow", L"bare")); i++) Sleep(50);
    Sleep(300);
    SetForegroundWindow(w);
    GetWindowRect(w, &r);
    GetClientRect(w, &c);
    pair("client", c.r, c.b);
    pair("above it", at(0, 0).y - r.t, 0);
    hit("content", 100, 60);
    hit("caption", 100, 20);
    hit("content on the caption", 20, 20);
    hit("maximize", 150, 20);
    hit("top", 100, 1);
    hit("top left", 1, 1);
    hit("top right", c.r - 2, 1);
    put("borders ");
    /* outside the client area: the borders Windows (or Wine) gives */
    num((int)SendMessageW(w, 0x84, 0, packed(at(-2, 60)))); put(" ");
    num((int)SendMessageW(w, 0x84, 0, packed(at(c.r + 1, 60)))); put(" ");
    num((int)SendMessageW(w, 0x84, 0, packed(at(100, c.b + 1)))); put("\n");
    /* the maximise button: hovered, pressed, let go, as the client's */
    SendMessageW(w, 0xA0, 9, packed(at(150, 20)));
    SendMessageW(w, 0xA1, 9, packed(at(150, 20)));
    SendMessageW(w, 0xA2, 9, packed(at(150, 20)));
#ifdef REAL_INPUT
    /* the caption dragged, then the top border */
    drag(100, 20, 30, 24);
    place("dragged by", &r);
    drag(100, 1, 0, -12);
    place("resized at the top by", &r);
#endif
    /* the program's own requests: m, then m again, then i */
    PostMessageW(w, 0x100, 'M', 0);
    pair("maximized", until(IsZoomed, 1) != 0, 0);
    pair("  its top on the screen", at(0, 0).y, 0);
    hit("at the very top", 100, 1);
    hit("maximize", 150, 20);
    PostMessageW(w, 0x100, 'M', 0);
    pair("restored", !until(IsZoomed, 0), 0);
    place("back by", &r);
    /* a double click on the caption */
    SendMessageW(w, 0xA3, 2, packed(at(100, 20)));
    pair("double click maximizes", until(IsZoomed, 1) != 0, 0);
    SendMessageW(w, 0x112, 0xF120, 0);
    until(IsZoomed, 0);
    place("back by", &r);
    PostMessageW(w, 0x100, 'I', 0);
    pair("minimized", until(IsIconic, 1) != 0, 0);
    ShowWindow(w, 9);
    pair("shown again", !until(IsIconic, 0), 0);
    PostMessageW(w, 0x100, 'Q', 0);
    unsigned n;
    WriteFile(GetStdHandle(-11), out, used, &n, 0);
    ExitProcess(0);
}

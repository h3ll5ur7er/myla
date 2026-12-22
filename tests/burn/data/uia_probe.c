/* The window's own UI Automation objects called as UI Automation's core
   calls them (MYLA-1591), for tests/burn/test_window_uia.py: on a thread of
   its own in the program under test, straight through their vtables, for
   what Wine 9's uiautomationcore doesn't pass on (the patterns, the hit
   test, the focus, reference counts). Built for Windows with clang, without
   a C library or Windows' headers, twice: a DLL (PROBE defined) and the
   program that has the target load it.

   uia_probe <title> <the DLL's path>
   The steps are the target's environment's UIA_STEPS, separated by |:
     patterns    the elements that have patterns, a line each: name, then
                 each pattern's values
     focus       the element with the focus
     at:<name>   the one under the middle of <name>
     again       every pointer asked for again: the same, and the counts
     press: toggle: open: close: select: show: focus:<name>, set:<name>=<text>,
     slide:<name>=<number>
     wait:<ms>
   What they print goes to the target's standard output, `probe done` last. */
typedef void *P;
typedef unsigned short W;
typedef long HR;
typedef unsigned long long U64;
struct guid { unsigned a; unsigned short b, c; unsigned char d[8]; };
struct variant { unsigned short vt, r1, r2, r3; union { int i; short b; double d; W *s; P p; U64 u; } v; U64 pad; };
#define DLL __declspec(dllimport)
DLL P GetStdHandle(unsigned);
DLL int WriteFile(P, const void *, unsigned, unsigned *, P);
DLL void ExitProcess(unsigned);
DLL P FindWindowW(const W *, const W *);
DLL U64 SendMessageW(P, unsigned, U64, U64);
DLL U64 GetWindowLongPtrW(P, int);
DLL unsigned GetWindowThreadProcessId(P, unsigned *);
DLL void Sleep(unsigned);
DLL W *GetCommandLineW(void);
DLL unsigned GetEnvironmentVariableW(const W *, W *, unsigned);
DLL int WideCharToMultiByte(unsigned, unsigned, const W *, int, char *, int, P, P);
DLL P CreateThread(P, U64, P, P, unsigned, P);
DLL P OpenProcess(unsigned, int, unsigned);
DLL P VirtualAllocEx(P, P, U64, unsigned, unsigned);
DLL int WriteProcessMemory(P, P, const void *, U64, U64 *);
DLL P CreateRemoteThread(P, P, U64, P, P, unsigned, P);
DLL unsigned WaitForSingleObject(P, unsigned);
DLL P GetModuleHandleW(const W *);
DLL P GetProcAddress(P, const char *);
DLL HR SafeArrayGetElement(P, int *, void *);
int _fltused = 0;
#pragma function(memset)
void *memset(void *p, int c, U64 n) { char *q = p; while (n--) *q++ = (char)c; return p; }
#pragma function(memcpy)
void *memcpy(void *p, const void *s, U64 n) { char *q = p; const char *r = s; while (n--) *q++ = *r++; return p; }

static char buf[4096];
static unsigned used;
static void flush(void) { unsigned n; if (used) WriteFile(GetStdHandle((unsigned)-11), buf, used, &n, 0); used = 0; }
static void put(const char *s) { while (*s) { if (used == sizeof buf) flush(); buf[used++] = *s++; } }
static void num(long long n) {
    char t[24]; int i = 24; U64 u = n < 0 ? -n : n;
    t[--i] = 0;
    do { t[--i] = '0' + u % 10; u /= 10; } while (u);
    if (n < 0) t[--i] = '-';
    put(t + i);
}
static void hex(unsigned n) { char t[11] = "0x00000000"; for (int i = 9; i > 1; i--, n >>= 4) t[i] = "0123456789abcdef"[n & 15]; put(t); }
static void wide(const W *s) { char t[1024]; if (s && WideCharToMultiByte(65001, 0, s, -1, t, sizeof t, 0, 0)) put(t); }
static int same(const W *a, const W *b) { while (*a && *a == *b) a++, b++; return *a == *b; }

#ifdef PROBE
#define M(o, k) ((*(P **)(o))[k])
#define CALL(o, k, ...) (((HR (*)(P, ...))M(o, k))((o), ##__VA_ARGS__))
static const struct guid SIMPLE = {0xd6dd68d1, 0x86fd, 0x4332, {0x86, 0x66, 0x9a, 0xbe, 0xde, 0xa2, 0xd2, 0x4c}},
    FRAGMENT = {0xf7063da8, 0x8359, 0x439c, {0x92, 0x97, 0xbb, 0xc5, 0x29, 0x9a, 0x7d, 0x87}},
    ROOT = {0x620ce2a5, 0xab8f, 0x40a9, {0x86, 0xcb, 0xde, 0x3c, 0x75, 0x59, 0x9b, 0x58}},
    NONE = {0x12345678, 0, 0, {0}};
static P root;                  /* the window's IRawElementProviderFragment */

static void said(const char *what, HR hr) { put(what); if (hr) { put(" "); hex(hr); } put("\n"); flush(); }
static P as(P o, const struct guid *id) { P q = (P)1; HR hr = CALL(o, 0, id, &q); if (hr) { if (q) put("a pointer with an error\n"); return 0; } return q; }
static unsigned drop(P o) { return ((unsigned (*)(P))M(o, 2))(o); }
static W *name(P e) {
    static W none[1];
    struct variant v = {0};
    P s = as(e, &SIMPLE);
    CALL(s, 5, 30005, &v);
    drop(s);
    return v.vt == 8 && v.v.s ? v.v.s : none;
}
static P beside(P e, int way) { P to = 0; HR hr = CALL(e, 3, way, &to); if (hr) said("Navigate", hr); return to; }
static P find(P e, const W *n) {
    if (same(name(e), n)) return e;
    for (P k = beside(e, 3); k; k = beside(k, 1)) { P r = find(k, n); if (r) return r; }
    return 0;
}
static P pattern(P e, int id) { P p = (P)1, s = as(e, &SIMPLE); HR hr = CALL(s, 4, id, &p); drop(s); if (hr) said("GetPatternProvider", hr); return p; }
static void whole(const char *what, P p, int slot) { int n = -1; HR hr = CALL(p, slot, &n); put(what); if (hr) hex(hr); else num(n); }
static void real(const char *what, P p, int slot) { double d = -1; HR hr = CALL(p, slot, &d); put(what); if (hr) hex(hr); else num((long long)(d * 1000)); }

static void patterns(P e) {
    P p;
    int any = 0;
    for (int id = 10000; id <= 10017; id++) {
        if (!(p = pattern(e, id))) continue;
        if (!any++) { put("\""); wide(name(e)); put("\""); }
        if (id == 10000) put(" invoke");
        if (id == 10001) {
            P a = 0, s;
            HR hr = CALL(p, 3, &a);
            whole(" selection many=", p, 4); whole(" required=", p, 5); put(" [");
            if (hr) hex(hr);
            for (int i = 0; a && SafeArrayGetElement(a, &i, &s) >= 0; i++) { put(i ? " " : ""); wide(name(s)); }
            put("]");
        }
        if (id == 10002) { W *s = 0; CALL(p, 4, &s); put(" value=\""); wide(s); put("\""); whole(" read-only=", p, 5); }
        if (id == 10003) { real(" range=", p, 4); whole(" read-only=", p, 5); real(" max=", p, 6); real(" min=", p, 7); real(" step=", p, 9); }
        if (id == 10005) whole(" expand=", p, 5);
        if (id == 10010) { P c = 0; whole(" item=", p, 6); CALL(p, 7, &c); put(" of \""); if (c) wide(name(c)); put("\""); }
        if (id == 10015) whole(" toggle=", p, 4);
        if (id == 10017) put(" scroll-item");
        drop(p);
    }
    if (any) put("\n");
    for (P k = beside(e, 3); k; k = beside(k, 1)) patterns(k);
}

/* the same pointers again: an object is itself through every interface, and
   gives back as many references as it handed out */
static void again(P e) {
    P unknown = as(e, &(struct guid){0, 0, 0, {0xc0, 0, 0, 0, 0, 0, 0, 0x46}}), s = as(e, &SIMPLE);
    int more = 0;
    if (unknown != s || as(e, &NONE) || as(e, &FRAGMENT) != e) { put("another object for "); wide(name(e)); put("\n"); }
    drop(e); drop(unknown); drop(s);
    unsigned before = ((unsigned (*)(P))M(e, 1))(e), after = drop(e);
    if (after != before - 1) { put("a count that is off for "); wide(name(e)); put("\n"); }
    for (P k = beside(e, 3), n; k; k = n) {
        P up = beside(k, 0), last;
        if (up != e) { put("another parent for "); wide(name(k)); put("\n"); }
        drop(up);
        n = beside(k, 1);
        if (n) { P b = beside(n, 2); if (b != k) put("not beside each other\n"); drop(b); }
        else { last = beside(e, 4); if (last != k) put("another last child\n"); drop(last); }
        again(k);
        drop(k);
        more++;
    }
}

static unsigned __stdcall probe(P hwnd) {
    static W steps[2048];
    unsigned n = GetEnvironmentVariableW(L"UIA_STEPS", steps, 2048);
    char *record = (char *)GetWindowLongPtrW(hwnd, -21), *port;
    /* the window is there a moment before its bridge is */
    while (!(port = *(char *volatile *)(record + 200))) Sleep(10);
    /* what the system does first: it makes the bridge look at the window */
    SendMessageW(hwnd, 0x3d, 0, (U64)-25);
    P first = *(P *)(port + 56);
    root = as(first, &FRAGMENT);
    P r = as(first, &ROOT);
    for (W *s = steps; *s;) {
        W *end = s, *arg, *text;
        while (*end && *end != '|') end++;
        W *next = *end ? end + 1 : end;
        *end = 0;
        put("> "); wide(s); put("\n"); flush();
        for (arg = s; *arg && *arg != ':'; arg++) {}
        if (*arg) *arg++ = 0;
        for (text = arg; *text && *text != '='; text++) {}
        if (*text) *text++ = 0;
        if (same(s, L"wait")) { int ms = 0; for (; *arg; arg++) ms = ms * 10 + (*arg - '0'); Sleep(ms); }
        else if (same(s, L"patterns")) patterns(root);
        else if (same(s, L"again")) again(root);
        else if (same(s, L"focus") && !*arg) { P f = 0; HR hr = CALL(r, 4, &f); if (hr || !f) said("nothing", hr); else { wide(name(f)); put("\n"); } }
        else {
            P e = find(root, arg), p;
            HR hr = 0;
            if (!e) put("no such element\n");
            else if (same(s, L"at")) {
                double b[4]; P h = 0;
                CALL(e, 5, b);
                hr = ((HR (*)(P, double, double, P *))M(r, 3))(r, b[0] + b[2] / 2, b[1] + b[3] / 2, &h);
                if (hr || !h) said("nothing", hr); else { wide(name(h)); put("\n"); }
            }
            else if (same(s, L"focus")) said("focus asked", CALL(e, 7));
            else {
                int id = same(s, L"press") ? 10000 : same(s, L"toggle") ? 10015 : same(s, L"open") || same(s, L"close") ? 10005
                    : same(s, L"select") ? 10010 : same(s, L"show") ? 10017 : same(s, L"set") ? 10002 : 10003;
                if (!(p = pattern(e, id))) put("no such pattern\n");
                else if (id == 10003) { double d = 0; for (; *text; text++) d = d * 10 + (*text - '0'); said("asked", ((HR (*)(P, double))M(p, 3))(p, d)); }
                else said("asked", id == 10002 ? CALL(p, 3, text) : CALL(p, same(s, L"close") ? 4 : 3));
            }
        }
        flush();
        s = next;
    }
    put("probe done\n");
    flush();
    return 0;
}

int __stdcall start(P module, unsigned why, P reserved) {
    /* (not under the loader's lock: the bridge loads its functions) */
    if (why == 1) CreateThread(0, 0, probe, FindWindowW(L"MylaWindow", 0), 0, 0);
    return 1;
}
#else
void start(void) {
    static W args[3][512];
    int n = 0;
    W *c = GetCommandLineW();
    while (*c && n < 3) {
        int k = 0, q = 0;
        while (*c == ' ') c++;
        while (*c && (q || *c != ' ')) { if (*c == '"') q = !q; else if (k < 511) args[n][k++] = *c; c++; }
        n++;
    }
    P w = 0;
    unsigned pid = 0;
    for (int i = 0; i < 600 && !w; i++) { w = FindWindowW(L"MylaWindow", args[1]); if (!w) Sleep(100); }
    if (!w) ExitProcess(1);
    GetWindowThreadProcessId(w, &pid);
    P h = OpenProcess(0x1fffff, 0, pid);
    P there = VirtualAllocEx(h, 0, sizeof args[2], 0x3000, 4);
    if (!WriteProcessMemory(h, there, args[2], sizeof args[2], 0)) ExitProcess(2);
    P t = CreateRemoteThread(h, 0, 0, GetProcAddress(GetModuleHandleW(L"kernel32.dll"), "LoadLibraryW"), there, 0, 0);
    ExitProcess(t && WaitForSingleObject(t, 20000) == 0 ? 0 : 3);
}
#endif

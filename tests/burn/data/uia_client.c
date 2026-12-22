/* A UI Automation client (MYLA-1591) for tests/burn/test_window_uia.py, built
   for Windows with clang, without a C library or Windows' headers (what it
   uses of them is declared here, a COM method by its place in its
   interface). It is made of what Wine 9 implements: the tree through the
   node functions (UiaNodeFromHandle, UiaNavigate, UiaGetPropertyValue), the
   events through IUIAutomation.

   uia_client <title> [step ...], each step's output as it is done:
     tree       the window's raw view, an element a line: its control type,
                its name, its states, its box on the screen; "raw" what
                isn't in the control view; once the window has elements,
                for ten seconds
     now        the same, whatever is there
     hear       the focus moving, items selected, menus and windows opened
                and live regions changed, printed as they come from now on
                ("hearing": it does)
     until:<name>  until an event of the element of that name was heard,
                for thirty seconds
     wait:<ms>
   Exit status 1: no such window, or a call that failed (its HRESULT). */
typedef void *P;
typedef unsigned short W;
typedef long HR;
typedef unsigned long long U64;
struct guid { unsigned a; unsigned short b, c; unsigned char d[8]; };
struct variant { unsigned short vt, r1, r2, r3; union { int i; short b; double d; W *s; P p; U64 u; } v; U64 pad; };
struct rect { int l, t, r, b; };
#define DLL __declspec(dllimport)
DLL P GetStdHandle(unsigned);
DLL int WriteFile(P, const void *, unsigned, unsigned *, P);
DLL void ExitProcess(unsigned);
DLL P FindWindowW(const W *, const W *);
DLL void Sleep(unsigned);
DLL W *GetCommandLineW(void);
DLL int WideCharToMultiByte(unsigned, unsigned, const W *, int, char *, int, P, P);
DLL HR CoInitializeEx(P, unsigned);
DLL HR CoCreateInstance(const struct guid *, P, unsigned, const struct guid *, P *);
DLL W *SysAllocString(const W *);
DLL void VariantInit(struct variant *);
DLL HR SafeArrayGetElement(P, int *, void *);
DLL HR UiaNodeFromHandle(P, P *);
DLL HR UiaGetPropertyValue(P, int, struct variant *);
DLL HR UiaNavigate(P, int, const void *, const void *, P *, W **);
DLL HR UiaHUiaNodeFromVariant(struct variant *, P *);
DLL int UiaNodeRelease(P);
int _fltused = 0;
#pragma function(memset)
void *memset(void *p, int c, U64 n) { char *q = p; while (n--) *q++ = (char)c; return p; }

#define M(o, k) ((*(P **)(o))[k])
#define CALL(o, k, ...) (((HR (*)(P, ...))M(o, k))((o), ##__VA_ARGS__))

static char buf[1 << 16];
static unsigned used;
static void flush(void) { unsigned n; WriteFile(GetStdHandle((unsigned)-11), buf, used, &n, 0); used = 0; }
static void put(const char *s) { while (*s) { if (used == sizeof buf) flush(); buf[used++] = *s++; } }
static void num(long long n) {
    char t[24]; int i = 24; U64 u = n < 0 ? -n : n;
    t[--i] = 0;
    do { t[--i] = '0' + u % 10; u /= 10; } while (u);
    if (n < 0) t[--i] = '-';
    put(t + i);
}
static void hex(unsigned n) { char t[11] = "0x00000000"; for (int i = 9; i > 1; i--, n >>= 4) t[i] = "0123456789abcdef"[n & 15]; put(t); }
static void wide(const W *s) { char t[1024]; if (!s) return; if (WideCharToMultiByte(65001, 0, s, -1, t, sizeof t, 0, 0)) put(t); }
static int same(const W *a, const W *b) { while (*a && *a == *b) a++, b++; return *a == *b; }
static int starts(const W *s, const char *with) { while (*with && *s == (W)*with) s++, with++; return !*with; }
static void die(const char *what, HR hr) { put(what); put(": "); hex(hr); put("\n"); flush(); ExitProcess(1); }

static void tried(const char *what, HR hr) { if (hr < 0) { put(what); put(" "); hex(hr); put("\n"); } }
static P uia, root, wanted, node, every;

static struct variant prop(P e, int id) {
    struct variant v;
    VariantInit(&v);
    HR hr = UiaGetPropertyValue(e, id, &v);
    if (hr < 0) { put(" (property "); num(id); put(" "); hex(hr); put(")"); v.vt = 0; }
    return v;
}
static int truth(P e, int id) { struct variant v = prop(e, id); return v.vt == 11 && v.v.b; }

static void line(P e) {
    static const struct { int id; const char *name; } flags[] = {
        {30008, " focused"}, {30009, " focusable"}, {30019, " password"}, {30022, " offscreen"}, {30174, " dialog"}, {0, 0}};
    static const struct { int id; const char *name; } vals[] = {
        {30173, " heading="}, {30152, " place="}, {30153, " of="}, {30154, " level="}, {30135, " live="}, {30013, " help="}, {30011, " id="}, {30015, " culture="}, {0, 0}};
    struct variant v = prop(e, 30003);
    num(v.v.i);
    put(" \""); v = prop(e, 30005); if (v.vt == 8) wide(v.v.s); put("\"");
    for (int i = 0; flags[i].id; i++) if (truth(e, flags[i].id)) put(flags[i].name);
    if (!truth(e, 30010)) put(" disabled");
    for (int i = 0; vals[i].id; i++) {
        v = prop(e, vals[i].id);
        if (v.vt == 3 && v.v.i) { put(vals[i].name); num(v.v.i); }
        if (v.vt == 8 && v.v.s && *v.v.s) { put(vals[i].name); wide(v.v.s); }
    }
}
static int box(P e, double *r) {
    struct variant v = prop(e, 30001);
    for (int i = 0; i < 4; i++) if (v.vt != (0x2000 | 5) || SafeArrayGetElement(v.v.p, &i, &r[i]) < 0) return 0;
    return 1;
}
/* the element beside `e`: 1 its next sibling, 3 its first child, in the raw view */
static P beside(P e, int direction) {
    static const int every_node = 0;
    static const struct { const int *view; int scope; P props; int nprops; P patterns; int npatterns, mode; } request = {&every_node, 1, 0, 0, 0, 0, 1};
    P data = 0, to = 0;
    W *shape = 0;
    HR hr = UiaNavigate(e, direction, &every_node, &request, &data, &shape);
    if (hr < 0) die("UiaNavigate", hr);
    if (data) {
        int at[2] = {0, 0};
        struct variant v;
        VariantInit(&v);
        hr = SafeArrayGetElement(data, at, &v);
        if (hr >= 0) hr = UiaHUiaNodeFromVariant(&v, &to);
        if (hr < 0) die("the node", hr);
    }
    return to;
}
static void walk(P e, int depth) {
    double r[4];
    for (int i = 0; i < depth; i++) put("  ");
    line(e);
    if (!truth(e, 30016)) put(" raw");
    if (box(e, r)) { put(" ["); for (int i = 0; i < 4; i++) { if (i) put(" "); num((long long)r[i]); } put("]"); }
    put("\n");
    for (P k = beside(e, 3); k;) {
        walk(k, depth + 1);
        P n = beside(k, 1);
        UiaNodeRelease(k);
        k = n;
    }
}

/* the event handlers: one object a kind, each a vtable of QueryInterface,
   AddRef, Release and its method */
static HR __stdcall qi(P me, const struct guid *id, P *out) {
    /* IUnknown and the handlers' interfaces by their first words; not IMarshal, which COM asks for */
    int ok = id->a == 0 || id->a == 0x146c3c17 || id->a == 0xc270f6b5;
    *out = ok ? me : 0;
    return ok ? 0 : 0x80004002;
}
static unsigned __stdcall ref(P me) { return 1; }
static const W *until;          /* the name whose event ends `until` */
static volatile int met;
static void heard(P e) {
    int kind = 0; W *name = 0;
    tried("get_CachedControlType", CALL(e, 53, &kind));
    tried("get_CachedName", CALL(e, 55, &name));
    num(kind); put(" \""); wide(name); put("\"");
    if (until && name && same(name, until)) met = 1;
}
static HR __stdcall on_event(P me, P sender, int id) { put("heard event "); num(id); put(" "); heard(sender); put("\n"); return 0; }
static HR __stdcall on_focus(P me, P sender) { put("heard focus "); heard(sender); put("\n"); return 0; }
static P t_event[] = {qi, ref, ref, on_event}, t_focus[] = {qi, ref, ref, on_focus};
static P o_event = t_event, o_focus = t_focus;
static void hear(void) {
    static int evs[] = {20003, 20007, 20012, 20016, 20024};
    for (int i = 0; i < 5; i++) tried("AddAutomationEventHandler", CALL(uia, 32, evs[i], root, 7, wanted, &o_event));
    tried("AddFocusChangedEventHandler", CALL(uia, 39, wanted, &o_focus));
    put("hearing\n");
    flush();
}

void start(void) {
    static const struct guid clsid = {0xff48dba4, 0x60ef, 0x4201, {0xaa, 0x87, 0x54, 0x10, 0x3e, 0xef, 0x59, 0x4e}};
    static const struct guid iid = {0x30cbe57d, 0xd9d0, 0x452a, {0xab, 0x13, 0x7a, 0xc5, 0xac, 0x48, 0x25, 0xee}};
    static W args[32][256];
    int n = 0;
    W *c = GetCommandLineW();
    while (*c && n < 32) {
        int k = 0, q = 0;
        while (*c == ' ') c++;
        while (*c && (q || *c != ' ')) { if (*c == '"') q = !q; else if (k < 255) args[n][k++] = *c; c++; }
        if (k || n == 0) n++;
    }
    for (int i = 2; i < n; i++) if (starts(args[i], "until:")) until = args[i] + 6;
    P w = 0;
    for (int i = 0; i < 600 && !w; i++) { w = FindWindowW(L"MylaWindow", args[1]); if (!w) Sleep(100); }
    if (!w) die("no window", 0);
    HR hr = CoInitializeEx(0, 0);
    if (hr < 0) die("CoInitializeEx", hr);
    hr = CoCreateInstance(&clsid, 0, 1, &iid, &uia);
    if (hr < 0) die("CUIAutomation", hr);
    static const int props[] = {30003, 30005};
    P view = 0, bare = 0;
    CALL(uia, 21, &every);
    hr = CALL(uia, 20, &wanted);
    if (hr < 0) die("CreateCacheRequest", hr);
    for (int i = 0; i < 2; i++) tried("AddProperty", CALL(wanted, 3, props[i]));
    for (int i = 2; i < n; i++) {
        W *s = args[i];
        put("> "); wide(s); put("\n");
        if (starts(s, "wait:")) { int ms = 0; for (s += 5; *s; s++) ms = ms * 10 + (*s - '0'); flush(); Sleep(ms); continue; }
        if (starts(s, "until:")) {
            for (int i = 0; i < 300 && !met; i++) Sleep(100);
            Sleep(200);
            continue;
        }
        /* the window is there a moment before its elements are */
        for (int tries = 0; tries < 100; tries++) {
            if ((hr = UiaNodeFromHandle(w, &node)) < 0) die("UiaNodeFromHandle", hr);
            if (starts(s, "now") || beside(node, 3)) break;
            Sleep(100);
        }
        if ((hr = CALL(uia, 6, w, &root)) < 0) die("ElementFromHandle", hr);
        if (starts(s, "tree") || starts(s, "now")) walk(node, 0);
        else if (starts(s, "hear")) hear();
        else die("no such step", 0);
    }
    flush();
    ExitProcess(0);
}

"""Burn test: lib/ui's accessibility bridge on Windows, UI Automation
(MYLA-1591, docs/Architecture/UI/Windows-accessibility.md), on the window of
`data/uia_window.my`.

- `UnderWine` (Wine 9 on Xvfb, a prefix of its own): the tree as another
  process reads it through uiautomationcore, and the focus, selection and
  menu events it hears (`data/uia_client.c`); the patterns, the hit test, the
  actions and the reference counts, called straight through the objects'
  vtables on a foreign thread of the program (`data/uia_probe.c`), as Wine
  doesn't pass patterns on; the property, structure and notification events
  as Wine's own trace names the calls; nothing served with
  MYLA_UI_ACCESSIBILITY=off, and nothing loaded before a client asks.
- `OnWindows` (Windows itself, CI's burn-windows job, D296; skipped
  elsewhere): Windows' UI Automation client (`data/uia_client.cs`, through
  Windows PowerShell) walks the window, reads and uses the patterns and hears
  the events. What only it checks: that the real uiautomationcore takes the
  providers, passes patterns, property and structure events on, and maps the
  refusals.

What a screen reader says is nobody's test: MYLA-1592 is the owner's check."""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
import threading
import time
import unittest
from collections.abc import Callable

from ._native import CAN_BUILD_NATIVE, ON_WINDOWS, SKIP_REASON, wine, wine_server
from ._tools import STDLIB_ROOT, selfhost_tool
from .test_window import xvfb_display
from .test_window_windows import HAVE_TOOLS, QUIET

_DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")

# the system's functions the C programs call, by DLL
CLIENT_IMPORTS = {
    "kernel32": ["GetStdHandle", "WriteFile", "ExitProcess", "Sleep", "GetCommandLineW", "WideCharToMultiByte"],
    "user32": ["FindWindowW"],
    "ole32": ["CoInitializeEx", "CoCreateInstance"],
    "oleaut32": ["VariantInit", "SafeArrayGetElement"],
    "uiautomationcore": ["UiaNodeFromHandle", "UiaGetPropertyValue", "UiaNavigate", "UiaHUiaNodeFromVariant", "UiaNodeRelease"],
}
PROBE_IMPORTS = {
    "kernel32": ["GetStdHandle", "WriteFile", "ExitProcess", "Sleep", "GetCommandLineW", "WideCharToMultiByte",
                 "GetEnvironmentVariableW", "CreateThread", "OpenProcess", "VirtualAllocEx", "WriteProcessMemory",
                 "CreateRemoteThread", "WaitForSingleObject", "GetModuleHandleW", "GetProcAddress"],
    "user32": ["FindWindowW", "SendMessageW", "GetWindowLongPtrW", "GetWindowThreadProcessId"],
    "oleaut32": ["SafeArrayGetElement"],
}

# The window as another process reads it, boxes left out: control types
# (50020 a text, 50004 an edit, ...), names, states; "raw": not in the
# control view, which is what a screen reader walks.
TREE = """50032 "Form"
  50026 "" raw
    50020 "Form" heading=80051
    50004 "Name" focusable id=name
    50004 "Password" focusable password id=secret
    50002 "Wrap" focusable id=wrap
    50015 "Level" focusable help=How loud id=level
    50026 "Size" focusable
      50026 "" raw
        50020 "Size"
        50026 "" offscreen raw
        50026 "" raw
          50013 "S"
          50013 "M"
          50013 "L"
    50012 "Upload"
    50026 "" raw
      50000 "Save" focusable id=save
      50000 "Never" disabled id=never
      50026 "" id=more raw
        50000 "More" focusable
    50020 "0 saved" live=1 id=saved
    50020 "Grüezi" id=greeting culture=2055
    50008 "" focusable id=rows
      50007 "Row a" place=1 of=6
        50020 "Row a"
      50007 "Row b" place=2 of=6
        50020 "Row b"
      50007 "Row c" place=3 of=6
        50020 "Row c"
      50007 "Row d" place=4 of=6
        50020 "Row d"
      50007 "Row e" offscreen place=5 of=6
        50020 "Row e" offscreen
      50007 "Row f" offscreen place=6 of=6
        50020 "Row f" offscreen
"""

PATTERNS = """"Name" value="Ada" read-only=0
"Password" value="•••" read-only=0
"Wrap" toggle=0
"Level" value="2" read-only=1 range=2000 read-only=0 max=10000 min=0 step=500
"Size" selection many=0 required=1 [M] value="M" read-only=1
"S" item=0 of "Size"
"M" item=1 of "Size"
"L" item=0 of "Size"
"Upload" value="25%" read-only=1 range=250 read-only=1 max=1000 min=0 step=0
"Save" invoke
"Never" invoke
"More" invoke expand=0
"" selection many=0 required=0 []
"Row a" item=0 of "" scroll-item
"Row a" scroll-item
"""


class Stuck(Exception):
    """A client in another process that got no answer in a minute."""


def again_when_stuck(test: Callable[["UnderWine"], None]) -> Callable[["UnderWine"], None]:
    """Three more tries for a test whose client talks to the program through
    Wine's COM. Wine 9 now and then never answers a proxy's release: the
    server's RpcServerUnregisterIf waits for a call that has ended, and the
    client for it (combase's stub_manager_delete, seen in winedbg about once
    in forty walks of the tree; each walk makes and releases thousands of
    proxies). No thread is in a routine of ours then."""
    def run(self: "UnderWine") -> None:
        for _ in range(3):
            try:
                return test(self)
            except Stuck:
                self.stop()
        test(self)
    run.__name__, run.__doc__ = test.__name__, test.__doc__
    return run


def build_program(name: str, out: str) -> None:
    built = subprocess.run([selfhost_tool("main"), "build", os.path.join(_DATA, name), "-o", out, "--stdlib", STDLIB_ROOT,
                            "--target", "x86_64-windows"], capture_output=True, text=True)
    if built.returncode != 0:
        raise AssertionError(built.stderr)


@unittest.skipIf(ON_WINDOWS, "OnWindows checks it on Windows itself")
@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
@unittest.skipUnless(HAVE_TOOLS, "the Windows builds need clang, llvm-dlltool and lld-link")
@unittest.skipUnless(wine() and shutil.which("Xvfb"), "a window of Wine's needs Wine and Xvfb")
class UnderWine(unittest.TestCase):
    maxDiff = None

    @classmethod
    def setUpClass(cls) -> None:
        cls.dir = tempfile.mkdtemp(prefix="myla_uia_")
        cls.addClassCleanup(shutil.rmtree, cls.dir, True)
        display = f":{xvfb_display()}"
        # (TMPDIR: `_native.wine_env`)
        cls.env = {k: v for k, v in os.environ.items() if k not in ("MYLA_WINDOW", "MYLA_UI_ACCESSIBILITY", "TMPDIR")}
        cls.env |= {"WINEPREFIX": os.path.join(cls.dir, "wine"), "WINEDEBUG": "-all", "DISPLAY": display, "LC_ALL": "C.UTF-8"}
        xvfb = subprocess.Popen(["Xvfb", display, "-screen", "0", "800x600x24", "-nolisten", "tcp", "-noreset"], **QUIET)
        cls.addClassCleanup(xvfb.wait)
        cls.addClassCleanup(xvfb.terminate)
        for _ in range(200):
            if os.path.exists(f"/tmp/.X11-unix/X{display[1:]}"):
                break
            time.sleep(0.05)
        subprocess.run([*wine(), "wineboot", "-i"], env=cls.env, timeout=300, **QUIET)
        if wine_server():
            cls.addClassCleanup(subprocess.run, [wine_server(), "-k"], env=cls.env, timeout=60, **QUIET)
        cls.program = os.path.join(cls.dir, "form.exe")
        build_program("uia_window.my", cls.program)
        cls.client = cls.build_c("uia_client.c", "client.exe", CLIENT_IMPORTS)
        cls.probe = cls.build_c("uia_probe.c", "probe.exe", PROBE_IMPORTS)
        cls.build_c("uia_probe.c", "probe.dll", PROBE_IMPORTS, "-DPROBE")

    @classmethod
    def build_c(cls, source: str, out: str, imports: dict[str, list[str]], *flags: str) -> str:
        libs = []
        for dll, names in imports.items():
            definition = os.path.join(cls.dir, f"{out}.{dll}.def")
            with open(definition, "w", encoding="utf-8") as fh:
                fh.write(f"LIBRARY {dll}.dll\nEXPORTS\n" + "".join(f"  {n}\n" for n in names))
            libs.append(definition[:-4] + ".lib")
            subprocess.run(["llvm-dlltool", "-m", "i386:x86-64", "-d", definition, "-l", libs[-1]], check=True, timeout=60)
        exe = os.path.join(cls.dir, out)
        subprocess.run(["clang", "--target=x86_64-pc-windows-msvc", "-O1", "-fshort-wchar", "-fno-builtin", "-w", *flags, "-c",
                        os.path.join(_DATA, source), "-o", exe + ".obj"], check=True, timeout=60)
        kind = ["/dll"] if out.endswith(".dll") else ["/subsystem:console"]
        subprocess.run(["lld-link", "/nologo", *kind, "/entry:start", "/nodefaultlib", f"/out:{exe}", exe + ".obj", *libs],
                       check=True, timeout=60, stdout=subprocess.DEVNULL)
        return exe

    def setUp(self) -> None:
        self.procs: list[subprocess.Popen] = []
        self.addCleanup(self.stop)

    def spawn(self, words: list[str], err: object = subprocess.DEVNULL, **env: str) -> subprocess.Popen:
        proc = subprocess.Popen([*wine(), *words], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=err, text=True,
                                encoding="utf-8", env=self.env | env)
        self.procs.append(proc)
        return proc

    def stop(self) -> None:
        """What the test started, ended."""
        for proc in self.procs:
            proc.kill()
            proc.wait()
            proc.stdout.close()
        self.procs = []

    def start(self, **env: str) -> subprocess.Popen:
        """The program under test, its window open in a while (the clients
        wait for it)."""
        self.err = open(os.path.join(self.dir, "stderr"), "w+", encoding="utf-8", errors="replace")
        self.addCleanup(self.err.close)
        return self.spawn([self.program], self.err, **env)

    def lines(self, proc: subprocess.Popen, last: str | None = None) -> list[str]:
        """What `proc` prints up to the line `last` (None: to its end)."""
        late = threading.Event()

        def end() -> None:
            late.set()
            proc.kill()

        clock = threading.Timer(60, end)
        clock.start()
        got = []
        try:
            for line in proc.stdout:
                got.append(line.rstrip("\n"))
                if got[-1] == last:
                    return got
        finally:
            clock.cancel()
        if late.is_set():
            raise Stuck("\n".join(got))
        if last is not None:
            self.fail(f"no {last!r}:\n" + "\n".join(got))
        return got

    def read(self, *steps: str) -> str:
        """What the client in another process prints for `steps`."""
        client = self.spawn([self.client, "Form", *steps])
        got = "\n".join(self.lines(client)) + "\n"
        self.assertEqual(client.wait(60), 0, got)
        return got

    def operate(self, proc: subprocess.Popen) -> list[str]:
        """The probe loaded into `proc` (started with UIA_STEPS), and the
        lines its steps and the program printed."""
        r = subprocess.run([*wine(), self.probe, "Form", "Z:" + os.path.join(self.dir, "probe.dll").replace("/", "\\")],
                           env=self.env, timeout=180, **QUIET)
        self.assertEqual(r.returncode, 0)
        return self.lines(proc, "probe done")

    @again_when_stuck
    def test_the_tree_from_another_process(self) -> None:
        self.start()
        got = self.read("tree").split("\n", 1)[1]
        # (the culture of every line but one is the language Wine runs in)
        plain = re.sub(r" culture=(?!2055)\d+", "", re.sub(r" \[[-\d ]+\]\n", "\n", got))
        self.assertEqual(plain, TREE)
        # boxes: the window's client area, and the elements inside it
        boxes = [tuple(map(int, b.split())) for b in re.findall(r"\[([-\d ]+)\]\n", got)]
        x, y, w, h = boxes[0]
        self.assertEqual((w, h), (360, 480))
        save = next(tuple(map(int, line[line.index("[") + 1:-1].split())) for line in got.splitlines() if '"Save"' in line)
        self.assertTrue(x < save[0] and y < save[1] and save[0] + save[2] < x + w and save[1] + save[3] < y + h, (boxes[0], save))

    def test_patterns_actions_and_references(self) -> None:
        steps = ["patterns", "again", "at:Save", "press:Save", "wait:200", "toggle:Wrap", "wait:200", "focus:Name", "wait:200",
                 "focus", "set:Name=Grüße", "wait:200", "slide:Level=7", "wait:200", "slide:Level=11", "select:L", "wait:200",
                 "select:Row b", "wait:200", "focus:Row b", "wait:200", "focus", "press:Never", "open:More", "wait:300",
                 "press:Rename", "wait:1000", "again"]
        lines = self.operate(self.start(UIA_STEPS="|".join(steps)))
        text = "\n".join(lines)
        self.assertIn(PATTERNS, text)
        # each step's answer, then what reached the program
        after: dict[str, list[str]] = {}
        for line in lines:
            if line.startswith("> "):
                step = line[2:]
                if step == "again" or step not in after:
                    after.setdefault(step, [])
            else:
                after[step].append(line)
        self.assertEqual(after["again"], ["probe done"], "an object, its parent, its siblings or its count is off")
        self.assertEqual(after["at:Save"], ["Save"])
        said = [line for line in lines if re.match(r"(saved|wrap|name|level|size|pick|rename)\b", line)]
        self.assertEqual(said, ["saved 1", "wrap true", "name Grüße", "level 7", "size L", "pick b", "rename"])
        self.assertEqual(after["slide:Level=11"], ["asked 0x80070057"])
        self.assertEqual(after["press:Never"], ["asked 0x80040200"])
        foci = [lines[i + 1] for i, line in enumerate(lines) if line == "> focus"]
        self.assertEqual(foci, ["Name", "Row b"])

    @again_when_stuck
    def test_events_reach_another_process(self) -> None:
        proc = self.start(UIA_STEPS="focus:Name|wait:300|select:L|wait:300|select:Row b|focus:Row b|wait:300|open:More|wait:300")
        client = self.spawn([self.client, "Form", "hear", "until:Rename"])
        self.lines(client, "hearing")
        self.operate(proc)
        heard = [line for line in self.lines(client) if line.startswith("heard")]
        self.assertEqual(heard, ['heard focus 50004 "Name"', 'heard event 20012 50013 "L"', 'heard event 20012 50007 "Row b"',
                                 'heard focus 50007 "Row b"', 'heard event 20003 50009 ""', 'heard focus 50011 "Rename"'])

    def test_what_is_raised_that_wine_does_not_pass_on(self) -> None:
        """Wine's uiautomationcore has no property, structure and
        notification events; its trace says what it was called with."""
        proc = self.start(UIA_STEPS="press:Save|wait:300|toggle:Wrap|wait:300|slide:Level=7|wait:300|open:More|wait:1500",
                          WINEDEBUG="-all,fixme+uiautomation")
        self.operate(proc)
        self.err.seek(0)
        trace = self.err.read()
        for call in [r'PropertyChangedEvent \(\w+, 30005, \w+ {VT_BSTR: L"0 saved"}, \w+ {VT_BSTR: L"1 saved"}\)',
                     r'NotificationEvent \(\w+, 4, 2, L"Saved", L"myla.announcement"\)',
                     r"PropertyChangedEvent \(\w+, 30086, \w+ {VT_I4: 0}, \w+ {VT_I4: 1}\)",
                     r"PropertyChangedEvent \(\w+, 30047, \w+ {VT_R8: 2\.0+}, \w+ {VT_R8: 7\.0+}\)",
                     r"PropertyChangedEvent \(\w+, 30070, \w+ {VT_I4: 0}, \w+ {VT_I4: 1}\)",
                     r"StructureChangedEvent \(\w+, 2, 0+, 0\)"]:
            self.assertRegex(trace, call)

    @again_when_stuck
    def test_off_there_is_no_bridge(self) -> None:
        self.start(MYLA_UI_ACCESSIBILITY="off")
        tree = self.read("wait:3000", "now").splitlines()[2:]
        # the window's own provider, Wine's: nothing inside
        self.assertEqual(len(tree), 1, tree)

    def test_nothing_is_loaded_before_a_client_asks(self) -> None:
        proc = self.start(WINEDEBUG="-all,+loaddll", UIA_STEPS="wait:1")
        time.sleep(3)
        self.err.seek(0)
        before = self.err.read().lower()
        self.assertIn("user32.dll", before)
        self.assertNotIn("uiautomationcore.dll", before)
        self.operate(proc)
        self.err.seek(0)
        self.assertIn("uiautomationcore.dll", self.err.read().lower())


# What Windows' client says of the window: its control view, the title bar
# left out.
ON_WINDOWS_TREE = """Window "Form"
  Text "Form"
  Edit "Name" id=name
  Edit "Password" password id=secret
  CheckBox "Wrap" id=wrap toggle=Off
  Slider "Level" id=level range=2
  Group "Size"
    Text "Size"
    RadioButton "S" selected=False
    RadioButton "M" selected=True
    RadioButton "L" selected=False
  ProgressBar "Upload" range=0.25
  Button "Save" id=save invoke
  Button "Never" disabled id=never invoke
  Button "More" invoke expand=Collapsed
  Text "0 saved" id=saved
"""


@unittest.skipUnless(ON_WINDOWS and CAN_BUILD_NATIVE, "UI Automation's own client needs Windows itself (CI's burn-windows job, D296)")
class OnWindows(unittest.TestCase):
    def test_windows_client_reads_operates_and_hears(self) -> None:
        import ctypes
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            exe = os.path.join(tmp, "form.exe")
            build_program("uia_window.my", exe)
            env = {k: v for k, v in os.environ.items() if k not in ("MYLA_WINDOW", "MYLA_UI_ACCESSIBILITY")}
            proc = subprocess.Popen([exe], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                    encoding="utf-8", env=env)
            try:
                user32 = ctypes.windll.user32
                user32.FindWindowW.restype = ctypes.c_void_p
                user32.FindWindowW.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p]
                hwnd = None
                for _ in range(200):
                    hwnd = user32.FindWindowW("MylaWindow", "Form")
                    if hwnd:
                        break
                    time.sleep(0.05)
                self.assertTrue(hwnd, "no window")
                script = ("[Console]::OutputEncoding = [Text.Encoding]::UTF8; $ErrorActionPreference = 'Stop'; "
                          "Add-Type -ReferencedAssemblies UIAutomationClient,UIAutomationTypes,WindowsBase -TypeDefinition "
                          f"(Get-Content -Raw -Encoding UTF8 '{os.path.join(_DATA, 'uia_client.cs')}'); [UiaClient]::Run({hwnd})")
                r = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", script],
                                   stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", timeout=300)
                got = r.stdout
            finally:
                proc.kill()
                said, err = proc.communicate(timeout=60)
        report = f"{got}\n{r.stderr}\n--- the program:\n{said}{err}"
        self.assertEqual(r.returncode, 0, report)
        self.assertIn(ON_WINDOWS_TREE, got, report)
        self.assertIn('ListItem "Row b" selected=False', got, report)
        self.assertNotIn("not heard", got, report)
        self.assertIn("refused", got, report)
        self.assertEqual(said.splitlines(), ["saved 1", "wrap true", "name Grüße", "level 7", "pick b"], report)


if __name__ == "__main__":
    unittest.main()

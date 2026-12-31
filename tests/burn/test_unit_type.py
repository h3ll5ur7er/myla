"""Burn test: the unit type `()` (D138, MYLA-278).

`()` is a type with one value, also written `()`: what `Result<(), E>` gives
when a function succeeds with nothing to give. It takes no memory, so a list of
units holds only its length. The self-hosted interpreter and native code agree."""
import os
import subprocess
import tempfile
import unittest

from tests.burn._native import CAN_BUILD_NATIVE, SKIP_REASON, run_source_both_now
from tests.burn._tools import STDLIB_ROOT, selfhost_tool

PROGRAM = """fun save(ok: bool) -> Result<(), str> {
    if !ok {
        return Err("refused")
    }
    return Ok(())
}

fun twice(ok: bool) -> Result<int, str> {
    save(ok)?
    save(ok)?
    return Ok(2)
}

fun same<T>(x: T) -> T {
    return x
}

#derive(Eq)
struct Mark {
    seen: (),
    n: int,
}

enum Step {
    Done(()),
    More(int),
}

fun nothing() -> () {
    return ()
}

async fun job(ok: bool) -> Result<(), str> {
    return save(ok)
}

fun shown(r: Result<(), str>) -> str {
    return match r {
        Ok(()) => "ok"
        Err(e) => "err " + e
    }
}

#main
async fun main() {
    let u: () = ()
    print(u == ())
    print(u != nothing())
    print(shown(save(true)))
    print(shown(save(false)))
    print(match twice(true) { Ok(n) => n, Err(_) => -1 })
    print(match twice(false) { Ok(n) => n, Err(_) => -1 })
    var xs: [()] = [(), ()]
    xs.push(())
    print(xs.len())
    let set: [str: ()] = ["a": (), "b": ()]
    print(set.len())
    print(set.contains("b"))
    let o: Option<()> = Some(())
    if let Some(()) = o {
        print("some")
    }
    let pair = ((), 7)
    print(pair.1)
    let ((), seven) = pair
    print(seven)
    print(same(()) == ())
    print(Mark { seen: (), n: 1 } == Mark { seen: (), n: 1 })
    let steps = [Step.Done(()), Step.More(3)]
    for s in steps {
        match s {
            Done(()) => print("done")
            More(k) => print(k)
        }
    }
    let f: (int) -> () = (x: int) => ()
    print(f(1) == ())
    async let a = job(true)
    async let b = job(false)
    print(shown(await a))
    print(shown(await b))
}
"""

WANT = ("true\nfalse\nok\nerr refused\n2\n-1\n3\n2\ntrue\nsome\n7\n7\ntrue\ntrue\ndone\n3\ntrue\nok\nerr refused\n")


# D140: a function without a result type returns `()`
VOID = """fun log(s: str) {
    print(s)
}

fun shout(s: str) -> () {
    print(s + "!")
    return ()
}

fun twice(f: (str) -> (), s: str) {
    f(s)
    f(s)
    return
}

fun wrap(ok: bool) -> Result<(), str> {
    if !ok {
        return Err("no")
    }
    return Ok(log("wrapped"))
}

fun pick(k: int) -> (str) -> () {
    if k > 0 {
        return log
    }
    return shout
}

fun main() {
    let u = log("a")
    print(u == ())
    print(shout("b") == log("c"))
    twice(log, "d")
    twice(shout, "e")
    let f: (str) -> () = (s: str) => print("[" + s + "]")
    twice(f, "f")
    pick(0)("g")
    pick(1)("h")
    match wrap(true) {
        Ok(()) => print("ok")
        Err(e) => print(e)
    }
    let xs: [()] = [log("i"), ()]
    print(xs.len())
}
"""

VOID_WANT = "a\ntrue\nb!\nc\ntrue\nd\nd\ne!\ne!\n[f]\n[f]\ng!\nh\nwrapped\nok\ni\n2\n"


AWAITED = """struct Box { n: int }

impl Box {
    async fun show(self) { print(f"box {self.n}") }
    async fun again(self, times: int) {
        if times > 0 { return await self.show() }
        print("not shown")
    }
}

actor Tally { n: int }

impl Tally {
    fun add(var self, k: int) { self.n += k }
    fun get(self) -> int { return self.n }
}

async fun down(n: int) {
    defer { print(f"left {n}") }
    if n > 0 { return await down(n - 1) }
    print("bottom")
}

async fun count(t: Tally) { return await t.add(2) }

async fun same<T>(f: async () -> T) -> T { return await f() }

async fun child() {
    async let c = down(0)
    return await c
}

fun took(u: ()) -> int { return if u == () { 1 } else { 0 } }

async fun main() {
    await down(2)
    await Box { n: 3 }.again(1)
    await Box { n: 3 }.again(0)
    let t = Tally { n: 1 }
    await count(t)
    let u = await count(t)
    print(took(u) + took(await count(t)) + await t.get())
    let f = async () => { return await count(t) }
    await f()
    let g = async () => await count(t)
    await g()
    let v = if await t.get() > 0 { await count(t) } else { () }
    let w = match await t.get() { 0 => (), _ => await count(t) }
    print([v, w, await count(t)].len() + await t.get())
    print(await same<()>(async () => await count(t)) == ())
    await child()
}
"""

AWAITED_WANT = ("bottom\nleft 0\nleft 1\nleft 2\nbox 3\nnot shown\n9\n20\ntrue\nbottom\nleft 0\n")


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class UnitType(unittest.TestCase):
    def test_a_function_without_a_result_returns_unit(self):
        self.assertEqual(run_source_both_now(VOID), (VOID_WANT, "", 0))

    def test_in_the_interpreter_and_natively(self):
        self.assertEqual(run_source_both_now(PROGRAM), (WANT, "", 0))

    def test_a_unit_test_names_the_value(self):
        src = ("#test(true)[Ok(())]\n#test(false)[Err(\"no\")]\nfun f(ok: bool) -> Result<(), str> {\n"
               "    if ok {\n        return Ok(())\n    }\n    return Err(\"no\")\n}\n\nfun main() {\n}\n")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "t.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(src)
            proc = subprocess.run([selfhost_tool("main"), "test", path, "--stdlib", STDLIB_ROOT],
                                  capture_output=True, text=True, timeout=120)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("2 passed", proc.stdout + proc.stderr)

    def test_a_unit_test_on_a_function_without_a_result(self):
        # D138: `#test(...)[()]` names the value of a function without a result
        src = ("#test()[()]\nfun g() -> () {\n    return ()\n}\n\n#test(1)[()]\nfun h(n: int) {\n    print(n)\n}\n\n"
               "#test(2)[1]\nfun wrong(n: int) {\n    print(n)\n}\n\nfun main() {\n}\n")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "t.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(src)
            proc = subprocess.run([selfhost_tool("main"), "check", path, "--stdlib", STDLIB_ROOT],
                                  capture_output=True, text=True, timeout=120)
            self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
            self.assertIn("'#test' on a function without a result expects '[()]'", proc.stderr)
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(src.replace("#test(2)[1]\n", ""))
            proc = subprocess.run([selfhost_tool("main"), "test", path, "--stdlib", STDLIB_ROOT],
                                  capture_output=True, text=True, timeout=120)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("2/2 passed", proc.stdout + proc.stderr)

    def test_a_call_without_a_result_as_a_branch_value(self):
        # D140: a call of a function without a result is the value `()` in a
        # branch of an `if` or a `match` too
        src = ("fun nothing() {\n}\n\nfun main() {\n    let c = true\n    let b = if c { nothing() } else { () }\n"
               "    print(b == ())\n    let m = match 1 {\n        1 => nothing(),\n        _ => (),\n    }\n    print(m == ())\n}\n")
        self.assertEqual(run_source_both_now(src), ("true\ntrue\n", "", 0))

    def test_an_awaited_call_without_a_result(self):
        # MYLA-2545: `return await f()` ends a function without a result, as
        # `return f()` does (D140), and `await f()` is `()` wherever a value stands
        self.assertEqual(run_source_both_now(AWAITED), (AWAITED_WANT, "", 0))

    def test_errors(self):
        cases = {
            "not_a_number": ("fun main() {\n    let u = ()\n    print(u + 1)\n}\n", "type error"),
            "ordered": ("fun main() {\n    print(() < ())\n}\n", "comparison requires numeric or char operands"),
            "not_an_int": ("fun main() {\n    let x: int = ()\n}\n", "type error"),
        }
        myla = selfhost_tool("main")
        with tempfile.TemporaryDirectory() as tmp:
            for name, (src, want) in cases.items():
                with self.subTest(case=name):
                    path = os.path.join(tmp, name + ".my")
                    with open(path, "w", encoding="utf-8") as fh:
                        fh.write(src)
                    proc = subprocess.run([myla, "check", path, "--stdlib", STDLIB_ROOT], capture_output=True,
                                          text=True)
                    self.assertEqual(proc.returncode, 1, proc.stderr)
                    self.assertIn(want, proc.stderr)


if __name__ == "__main__":
    unittest.main()

"""Burn test: `await task.yield()` (D107, MYLA-228).

`task.yield()` is a suspension point and nothing else: the other ready tasks
run, and a task that a failure stopped notices it there (D97). A sibling that
loops for ever without one keeps a failing task from ending the program on one
worker (the documented limit, MYLA-170); with `await task.yield()` in its loop
the failure ends the program at once, in the self-hosted interpreter and
natively on any number of workers. Like any async function it must be awaited.

And which awaited calls give the others a turn: an actor's method does, a
plain method awaited for its trait's sake (D942) and a function value in a
field don't (MYLA-2488), nor does an actor's plain method that the actor itself
awaits (MYLA-2489). Behind an object it is the same: the value inside says
(MYLA-2491)."""
import os
import subprocess
import tempfile
import unittest

from tests.burn._native import CAN_BUILD_NATIVE, SKIP_REASON
from tests.burn._tools import STDLIB_ROOT, selfhost_tool

_SPIN = """import std.task as task

async fun spin() -> int {
    var i = 0
    while true {
        i = i + 1
        await task.yield()
    }
    return i
}

async fun fail_soon() -> int {
    panic("failure beside a spinning sibling")
    return 0
}

#main
async fun main() {
    // the spinning task the newer, so it runs first on one worker (D110)
    async let b = fail_soon()
    async let a = spin()
    print(await a + await b)
}
"""

_TURNS = """import std.task as task

async fun count(name: str, n: int) -> int {
    for i in 0..n {
        print(f"{name} {i}")
        await task.yield()
    }
    return n
}

#main
async fun main() {
    async let a = count("a", 3)
    async let b = count("b", 3)
    print(await a + await b)
}
"""

_WHO_GIVES_A_TURN = """import std.task as task
trait Step {
    async fun step(var self) -> int
    async fun start(n: int) -> Self
}
struct Plain { n: int }
impl Step for Plain {
    fun step(var self) -> int {
        self.n += 1
        return self.n
    }
    fun start(n: int) -> Plain { return Plain { n: n } }
}
struct Never { n: int }
impl Step for Never {
    async fun step(var self) -> int {
        self.n += 1
        return self.n
    }
    async fun start(n: int) -> Never { return Never { n: n } }
}
struct Waits { n: int }
impl Step for Waits {
    async fun step(var self) -> int {
        await task.yield()
        self.n += 1
        return self.n
    }
    async fun start(n: int) -> Waits { return Waits { n: n } }
}
actor Counter { n: int }
impl Counter {
    fun add(var self, k: int) -> int {
        self.n += k
        return self.n
    }
}
impl Step for Counter {
    fun step(var self) -> int { return self.add(1) }
    fun start(n: int) -> Counter { return Counter { n: n } }
}
impl Counter {
    async fun both(var self) -> int { return await self.step() + await self.step() }
}
impl Plain { fun size(self) -> int { return self.n } }
struct Hooked { hook: async (int) -> int }
async fun other() -> int {
    print("  other")
    return 0
}
async fun steps<S: Step>(name: str) -> int {
    print(name)
    async let o = other()
    var s: S = await S.start(1)
    print(f"  {await s.step()}")
    print(f"  {await s.step()}")
    return await o
}
async fun main() {
    print(await steps<Plain>("plain"))
    print(await steps<Never>("never waits"))
    print(await steps<Waits>("waits"))
    print(await steps<Counter>("an actor"))
    print("an actor's own")
    async let q = other()
    print(f"  {await Counter { n: 1 }.both()}")
    print("  end")
    print(await q)
    // an actor's method still gives a turn, with a plain method among its arguments
    print("actor")
    async let o = other()
    let c = Counter { n: 0 }
    print(f"  {await c.add(Plain { n: 4 }.size())}")
    print("  end")
    print(await o)
    print("a function value in a field")
    async let p = other()
    let h = Hooked { hook: async (k: int) => k + 1 }
    print(f"  {await h.hook(1)}")
    print("  end")
    print(await p)
}
"""

_BEHIND_AN_OBJECT = """import std.task as task
trait Step {
    async fun step(self, n: int) -> int
    async fun change(var self, n: int) -> int
}
struct Plain { n: int }
impl Step for Plain {
    fun step(self, n: int) -> int { return self.n + n }
    fun change(var self, n: int) -> int {
        self.n += n
        return self.n
    }
}
struct Never { n: int }
impl Step for Never {
    async fun step(self, n: int) -> int { return self.n + n }
    async fun change(var self, n: int) -> int {
        self.n += n
        return self.n
    }
}
struct Waits { n: int }
impl Step for Waits {
    async fun step(self, n: int) -> int {
        await task.yield()
        return self.n + n
    }
    async fun change(var self, n: int) -> int {
        await task.yield()
        self.n += n
        return self.n
    }
}
actor Counter { n: int }
impl Step for Counter {
    fun step(self, n: int) -> int { return self.n + n }
    fun change(var self, n: int) -> int {
        self.n += n
        return self.n
    }
}
actor Slow { n: int }
impl Step for Slow {
    async fun step(self, n: int) -> int { return self.n + n }
    async fun change(var self, n: int) -> int {
        self.n += n
        return self.n
    }
}
struct Held { inner: any Step }
impl Step for Held {
    async fun step(self, n: int) -> int { return await self.inner.step(n) }
    async fun change(var self, n: int) -> int { return await self.inner.change(n) }
}
async fun other(k: int) -> int {
    print(f"  other {k}")
    return 0
}
async fun steps(name: str, s0: any Step) {
    print(name)
    var s = s0
    async let o = other(1)
    print(f"  {await s.step(1)}")
    print(f"  {await s.step(await s.step(2))}")
    let a = await o
    async let p = other(2)
    print(f"  {await s.change(1)}")
    print(f"  {await s.change(2)}")
    let b = await p
}
async fun bound<S: Step>(name: str, s: S) {
    print(name)
    async let o = other(3)
    print(f"  {await s.step(1)}")
    print("  end")
    let a = await o
}
// an actor that holds an object with itself inside, or a plain value
actor Hub { inner: [any Step], n: int }
impl Step for Hub {
    fun step(self, n: int) -> int { return self.n + n }
    async fun change(var self, n: int) -> int {
        self.n += n
        async let o = other(4)
        let a = await self.inner[0].step(1)
        print(f"  {a}")
        return self.n + await o
    }
}
impl Hub { fun hold(var self, s: any Step) { self.inner = [s] } }
async fun main() {
    await steps("plain", Plain { n: 1 })
    await steps("never waits", Never { n: 1 })
    await steps("waits", Waits { n: 1 })
    await steps("an actor", Counter { n: 1 })
    await steps("an actor's async one", Slow { n: 1 })
    await steps("a struct with an actor", Held { inner: Counter { n: 1 } })
    await steps("a struct with a struct", Held { inner: Plain { n: 1 } })
    await bound("an object by a bound", Plain { n: 1 } as any Step)
    await bound("an actor's by a bound", Counter { n: 1 } as any Step)
    let h = Hub { inner: [], n: 1 }
    print("itself")
    await h.hold(h)
    var me: any Step = h
    print(f"  {await me.change(1)}")
    print("a value it holds")
    await h.hold(Plain { n: 8 })
    print(f"  {await me.change(1)}")
}
"""

_UNAWAITED = """import std.task as task

#main
async fun main() {
    task.yield()
}
"""


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class TaskYield(unittest.TestCase):
    def setUp(self) -> None:
        self.myla = selfhost_tool("main")
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def write(self, name: str, src: str) -> str:
        path = os.path.join(self.tmp.name, name)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(src)
        return path

    def both(self, path: str, workers: list[str]):
        """(stdout, stderr's first line, exit) of the interpreter, then of the
        native binary on each number of workers."""
        runs = []
        proc = subprocess.run([self.myla, "interp", path, "--stdlib", STDLIB_ROOT], capture_output=True,
                              text=True, timeout=30)
        runs.append(("interpreter", proc))
        exe = path[:-3]
        subprocess.run([self.myla, "build", path, "-o", exe, "--stdlib", STDLIB_ROOT], check=True,
                       capture_output=True)
        for w in workers:
            runs.append((f"{w} workers", subprocess.run([exe], capture_output=True, text=True, timeout=30,
                                                         env=dict(os.environ, MYLA_THREADS=w))))
        return [(name, (p.stdout, p.stderr.split("\n")[0], p.returncode)) for name, p in runs]

    def test_a_spinning_sibling_that_yields_lets_a_failure_end_the_program(self):
        path = self.write("spin.my", _SPIN)
        for name, got in self.both(path, ["1", "4"]):
            with self.subTest(runner=name):
                self.assertEqual(got, ("", "runtime error: failure beside a spinning sibling", 1))

    def test_tasks_take_turns_at_each_yield(self):
        # one worker: the order of the interpreter, depth first (D110)
        path = self.write("turns.my", _TURNS)
        results = dict(self.both(path, ["1"]))
        self.assertEqual(results["interpreter"], results["1 workers"])
        out = results["interpreter"][0].split("\n")
        self.assertEqual(sorted(out[:6]), ["a 0", "a 1", "a 2", "b 0", "b 1", "b 2"])
        self.assertEqual(out[6:], ["6", ""])
        # the two tasks interleave: neither runs all its turns first
        self.assertNotIn(out[:3], (["a 0", "a 1", "a 2"], ["b 0", "b 1", "b 2"]))

    def test_which_awaited_calls_give_a_turn(self):
        want = (
            'plain\n  2\n  3\n  other\n0\n'
            'never waits\n  2\n  3\n  other\n0\n'
            'waits\n  other\n  2\n  3\n0\n'
            'an actor\n  other\n  2\n  3\n0\n'
            "an actor's own\n  5\n  end\n  other\n0\n"
            'actor\n  other\n  4\n  end\n0\n'
            'a function value in a field\n  2\n  end\n  other\n0\n')
        for name, got in self.both(self.write("who.my", _WHO_GIVES_A_TURN), ["1"]):
            with self.subTest(runner=name):
                self.assertEqual(got, (want, "", 0))

    def test_which_methods_of_objects_give_a_turn(self):
        def steps(name: str, turn: bool) -> str:
            other = [f"  other {k}\n" for k in (1, 2)]
            return name + "\n" + "".join(o + "  2\n  4\n" if turn else "  2\n  4\n" + o for o in other)
        want = (steps("plain", False) + steps("never waits", False) + steps("waits", True) + steps("an actor", True)
                + steps("an actor's async one", False) + steps("a struct with an actor", True) + steps("a struct with a struct", False)
                + "an object by a bound\n  2\n  end\n  other 3\nan actor's by a bound\n  other 3\n  2\n  end\n"
                "itself\n  other 4\n  3\n  2\na value it holds\n  9\n  other 4\n  3\n")
        for name, got in self.both(self.write("behind.my", _BEHIND_AN_OBJECT), ["1"]):
            with self.subTest(runner=name):
                self.assertEqual(got, (want, "", 0))

    def test_it_must_be_awaited(self):
        path = self.write("unawaited.my", _UNAWAITED)
        proc = subprocess.run([self.myla, "check", path, "--stdlib", STDLIB_ROOT], capture_output=True,
                              text=True)
        self.assertEqual(proc.returncode, 1)
        self.assertIn("needs 'await'", proc.stderr)


if __name__ == "__main__":
    unittest.main()

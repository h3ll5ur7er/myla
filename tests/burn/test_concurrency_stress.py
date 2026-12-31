"""Burn tests: the concurrency stress tests (MYLA-144), Myla's answers to the
language-neutral plan in docs/Development/Concurrency-stress-tests.md.

Each program in tests/burn/concurrency_stress/ states what Myla guarantees
for its example; it must print the same on the self-hosted interpreter and
natively on 1, 4 and 16 workers (several runs each), under a watchdog (and on
the Python interpreter until it was retired, MYLA-219), and in other orders
of its tasks: on one worker, the interpreter and native code alike, oldest
first and in the orders of a few seeds (MYLA_SCHED, D110, MYLA-231), each
reproducible. `scripts/test-target.py <target>` runs the native half built for
that target, under its emulator (MYLA-2521; on one worker on wasm32, which has
no other). The examples Myla
rejects at compile time are in the error corpus (examples/errors/), the
documented limits on the Concurrency page."""
import os
import shutil
import subprocess
import tempfile
import unittest

from tests.burn._hang import run_watched
from tests.burn._native import CAN_BUILD_NATIVE, EXE, SKIP_REASON, TEST_TARGET, Program, linux_only, native_build, run_argv
from tests.burn._targets import program_excuse
from tests.burn._tools import STDLIB_ROOT
_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "concurrency_stress")
_WATCHDOG = 120 if TEST_TARGET else 60    # (an emulator's runs are slower)
_WORKERS = ["1"] if TEST_TARGET == "wasm32-wasi" else ["1", "4", "16"]
_INTERPRETED = "the interpreter's runs are the host's"

# program -> (stdout, exit code): what Myla guarantees for it
EXPECTED = {
    # 1. a shared counter is an actor: its methods run one at a time
    "t01_shared_counter_actor": ("200000\n", 0),
    # 2. check-then-act in one synchronous actor method is one step
    "t02_check_then_act": ("1 20\n", 0),
    # 3. an invariant over two parts kept in one actor holds
    "t03_invariant_in_one_actor": ("invariant true\n", 0),
    # 4. no locks, reentrant actors whose executors never block a worker: no
    # deadlock, the total kept, a self-transfer leaves the balance
    "t04_transfers_both_ways": ("11000 -9000 total 2000\n", 0),
    # 5. a child may await an earlier sibling (MYLA-148): no cycle can form
    "t05_child_awaits_sibling": ("2\n", 0),
    "t05_siblings_share_a_result": ("60780\n", 0),
    # ... but channels (MYLA-351) can wait for each other: a time limit on
    # the waits is the program's way out, the values taken back
    "t05_channels_wait_for_each_other": (
        "send timed out, send timed out, left 0 0\ngot world, got hello\n", 0),
    # 6. an actor's state checked again after an `await` (without the second
    # check a warning says it may have changed, D95)
    "t06_recheck_after_the_await": ("successes 1 stock 0\n", 0),
    # 7. a cancelled worker gives back what it holds, wherever it was asked to
    # stop: cancellation is a flag it checks (D96)
    "t07_cancelled_holder_gives_back": (
        "0: stopped before taking, available 1, duplicates 0\n"
        "1: stopped holding, gave back, available 1, duplicates 0\n"
        "2: stopped using, gave back, available 1, duplicates 0\n"
        "3: stopped using, gave back, available 1, duplicates 0\n"
        "4: stopped using, gave back, available 1, duplicates 0\n"
        "5: stopped done using, gave back, available 1, duplicates 0\n"
        "6: stopped after giving back, available 1, duplicates 0\n", 0),
    # 8. a failure cancels the failing task's other children, which stop at
    # their next suspension point; it waits for them, then ends the program
    # (D94), where it used to wait forever for a looping sibling
    "t08_failure_cancels_a_looping_sibling": ("", 1),
    # ... and a failing child's own children, looping on an actor that the
    # rest of the program uses for ever; the failure reaches the program at
    # once, so the entry stops at its next call of the actor (D97), as does a
    # parent waiting for another child
    "t08_failing_child_cancels_its_children": ("", 1),
    "t08_failure_reaches_a_waiting_parent": ("", 1),
    "t08_group_fails_fast": ("", 1),
    # ... reported at once while a sibling computes without a suspension
    # point, which ends the program once it reaches one (MYLA-170)
    "t15_failure_beside_a_busy_sibling": ("", 1),
    # 9. "latest request wins" is the program's to say: a request number
    "t09_latest_request_wins": ("ui shows cats\n", 0),
    # ... or by cancelling the old request, which checks before publishing
    "t09_cancel_the_stale_request": ("ui shows cats\n", 0),
    # 14. an awaited `var self` method of a struct in an actor's field works on
    # a copy and writes it back when it returns (D99, MYLA-169): changes made
    # one after the other are kept, a change made while it waits is replaced
    "t14_struct_method_in_actor": ("101000\n1 1 1\n", 0),
    # 13. a child task of an actor method works on what the method read into
    # a `let` (reaching `self` is rejected, MYLA-168)
    "t13_child_of_an_actor_method": ("true\n", 0),
    # ... and a loop or match over a field of `self` across an `await` holds
    # its own references (MYLA-198: native code hung on 4 workers)
    "t13_actor_state_across_an_await": ("true\n", 0),
    # 16. lines longer than a pipe keeps whole, printed in the parent's order
    # from what its children returned (MYLA-173)
    "t16_long_lines": ("".join(c * 6000 + "\n" for c in "abcd") + "24000\n", 0),
    # 10. what an actor publishes is seen whole
    "t10_publication_through_an_actor": ("42\n", 0),
    # 12. every worker and every single request make progress
    "t12_progress_under_contention": ("workers done 8 of 8\nsingles done 50, greedy stopped\n", 0),
    # 17. cancelling a child doesn't make its parent look cancelled, after
    # the parent's frames changed (MYLA-162: natively it did)
    "t17_cancelled_after_an_await": ("false\n2\n", 0),
    # 18. closures handed to children and shared between siblings
    "t18_closures_cross_tasks": ("1125570\n", 0),
    # 19-21. t18's three parts on their own (found by the arm64 hardware run,
    # MYLA-267): closures deep-copied into children; siblings cloning a
    # finished child's closure (MYLA-148); a composition into a child
    "t19_closures_to_children": ("1564000\n", 0),
    "t20_siblings_clone_a_closure": ("429570\n", 0),
    "t21_composition_to_a_child": ("632000\n", 0),
    # 22. a deadline set after its child ended is not set at all: none fires
    # later into freed memory (the review of 2026-11-06, R1)
    "t22_timeout_of_a_quick_child": ("0 timed out\n", 0),
    # 23-27. litmus programs for the runtime's lock-free protocols, small
    # enough to run 1,000 times on arm64 hardware (MYLA-301): a child's
    # result seen by its awaiter, cancelled sleepers woken, timers armed and
    # fired from every worker, tasks yielding through the ready queue, child
    # processes' pipes watched by the poller
    "t23_results_seen_by_their_awaiter": ("33554346\n", 0),
    "t24_cancelled_sleepers": ("200\n", 0),
    "t25_timers_fire": ("128\n", 0),
    "t26_tasks_yield": ("6400\n", 0),
    "t27_children_read_as_they_write": ("86\n", 0),
    # 28-29. tasks parked on notifiers (MYLA-387): thousands of park and wake
    # rounds lose no wake-up; parked tasks count for the stuck detection
    # only once nobody is left to wake them
    "t28_parked_and_woken": ("16000\n3200\n1600\n", 0),
    "t29_nobody_left_to_wake": ("200\nfalse\n", 1),
    # 30. a generic actor is an actor (MYLA-386): each instance serves its
    # callers one at a time from 32 tasks, and a list sent in is a copy
    "t30_generic_actor_from_many_tasks": ("32 200000 200000 19999900000 0\n8000 8000 41240\n", 0),
    # 31-34. std.task's channels, pools and time limits (MYLA-351), a generic
    # actor whose waiters park on notifiers: every value through a channel
    # between many producers and consumers received exactly once, also when
    # some of them are cancelled in the middle or time out over and over
    # (receivers and senders); a pool's results in order, a cancelled one's
    # every job done once or left; the first of several, the rest
    # cancelled; and waits that park, so a program whose every task waits on
    # a channel ends with "every task waits for another one"
    "t31_channel_many_to_many": ("3200 sent, 3200 received, 0 twice, 0 missing\n" * 4, 0),
    "t32_channel_cancelled_midway": (
        "capacity 2: the others sent all true, received as sent true\n"
        "capacity 0: the others sent all true, received as sent true\n"
        "capacity -1: the others sent all true, received as sent true\n", 0),
    "t33_pools_and_the_first": (
        "pool in order true\n"
        "cancelled workers, every job once true\n"
        "timing out receivers, every value once true\n"
        "timing out senders, received as sent true true\n"
        "function 11 gave 110\n", 0),
    # (its stderr isn't in EXPECTED_STDERR: on several workers more than one
    # idle worker may report "every task waits for another one", see MYLA-387)
    "t34_channels_nobody_left": ("4950\n1 1\n", 1),
    # 35. task groups (MYLA-992): tasks added while the group runs, by its
    # body and by its tasks, each result once; cancels that reach the task
    # they name, wherever it is; a limit kept; the group's own task
    # cancelled ends everything at once; "the latest wins" by key
    "t35_task_group": (
        "2000 results, 0 twice, 0 missing, 0 with another id\n"
        "600 results, 0 wrong, quick true\n"
        "8 spawners, 500 ended by the group's end\n"
        "at most 4 at once true, 300 ran\n"
        "510 results, all cancelled true, quick true\n"
        "results for cat\n", 0),
    # 36. trait objects are values (D900): copies of their own for children,
    # an actor's callers and a channel's receivers, however deep
    "t36_objects_between_tasks": (
        "1 101 1 right 32\n1 101 1 right 32\n1 202 2 right 32\n1 101 1 right 32\n"
        "1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 100 200 300 400\n"
        "channel true 25250\n200000\n", 0),
    # 37 to 42. an actor's state shares no plain count with what runs beside
    # it (MYLA-2485): passed to an async function, to another actor's methods
    # of both kinds, through function values, as a receiver that changes
    # itself; nor does the variable an actor is made of. Without the copy each
    # hangs or crashes on 4 workers, not in every run
    "t37_state_to_an_async_function": ("138000 4\n" * 3, 0),
    "t38_state_to_another_actor": ("138000 4\n" * 3, 0),
    "t39_state_to_another_actors_async_method": ("138000 4\n" * 3, 0),
    "t40_state_through_a_function_value": ("270000 4\n" * 3, 0),
    "t41_a_copy_of_state_changes_itself": ("280000 4\n" * 3, 0),
    "t42_an_actor_made_of_a_variable": ("300000 4 3\n" * 3, 0),
    # ... nor does what a method of either kind returns, by a `become` too
    # (the call makes the copy, MYLA-2486)
    "t43_a_result_shared_with_the_state": ("208000\n" * 3, 0),
    # 44. async methods through a bound (MYLA-2488), met by plain and by
    # waiting ones: each task's receiver and its copies its own, every read
    # counted once
    "t44_async_methods_through_a_bound": ("32 right\n3200 rows, 15680 bytes\n", 0),
    # 45. an actor and a struct behind one bound (MYLA-2489): what crosses is
    # a copy, and an actor's awaits of its own plain methods are one step
    "t45_actors_and_structs_behind_one_bound": (
        "actor: 640 right\na struct with an actor: 640 right\ntwo of them: 320 right\n"
        "1 keys, 801 rows, 0 torn\n200\nall\ncached: 320 right\n100\n", 0),
    # 46. async methods of objects, in an actor's state and the clients' own
    # (MYLA-2490)
    "t46_async_methods_of_objects": ("480\n", 0),
    # 47. an actor behind an object is a shared service (MYLA-2449, MYLA-2491),
    # and a struct's plain methods behind one change the holder's value
    "t47_a_shared_service_behind_an_object": (
        'an actor: 320 right, 320 in all\n9 keys, 640 rows, 640 saves\na struct with an actor: 320 right, 320 in all\ntwo of them: 160 right, 160 in all\nan actor over an actor: 100 right, 100 in all\n2 2\nhub: 320 steps, 320 rows, true\n', 0),
    # 48. what starts, ends and is left over, counted behind gates instead of
    # timed (MYLA-2595): a group and a pool run as many at once as their
    # limits say, no fewer, and with a limit of one in the order they were
    # spawned; whoever loses to `first`, `timeout` or `cancel_all` was
    # cancelled and has ended; every permit ends one wait, every `close`
    # every wait, and what was sent before is still there
    "t48_what_ends_and_what_is_left": (
        "group of 40, limit 0: sum 780, 40 came, at most 40 at once\n"
        "group of 100, limit 4: sum 4950, 100 came, at most 4 at once\n"
        "group of 50, limit 1: sum 1225, 50 came, at most 1 at once, in order true\n"
        "cancel_all: 200 results, 200 ended, 200 cancelled\n"
        "first: 50 right, 50 with the others cancelled and ended\n"
        "timeout: 40 late, 40 in time, 80 ended, 40 cancelled\n"
        "pool of 8: 8 jobs, at most 8 at once, results in order true\n"
        "pool of 3: 60 jobs, at most 3 at once, results in order true\n"
        "pool of 100: 7 jobs, at most 7 at once, results in order true\n"
        "permits: 1600 waits woken, one left false\n"
        "closed: 75 waits ended, 5 values left, then 0\n", 0),
}

# program -> what it writes to standard error (the others write nothing
# there that is checked)
EXPECTED_STDERR = {
    "t29_nobody_left_to_wake": "runtime error: every task waits for another one\n",
    # once, however many idle workers see it (exec_stuck claims the report)
    "t34_channels_nobody_left": "runtime error: every task waits for another one\n",
}


# the orders other than the default (newest first) each program is run in
SCHEDULES = ["fifo", "seed:1", "seed:2", "seed:3"]


def _run(cmd, env=None):
    # a hang leaves its stacks and a core (`_hang`, MYLA-418)
    try:
        p = run_watched(cmd, timeout=_WATCHDOG, env=env)
        return p.stdout, p.returncode
    except subprocess.TimeoutExpired as e:
        return f"TIMEOUT: {e}", -1


def _build(name: str, directory: str) -> list[str]:
    """The program `name` built for the target; the command that runs it."""
    exe = os.path.join(directory, name + EXE)
    native_build(Program(os.path.join(_DIR, name + ".my")), exe)
    # (its path as its argv[0]: a hang's core and stacks are named after it)
    return run_argv(exe, exe)[0]


def _excuse(name: str) -> str | None:
    # (a machine's own run has none: Windows itself has an `echo` for t27)
    return program_excuse(name) if TEST_TARGET else None


class ConcurrencyStress(unittest.TestCase):
    def test_every_program_has_its_expectation(self):
        programs = sorted(f[:-3] for f in os.listdir(_DIR) if f.endswith(".my"))
        self.assertEqual(programs, sorted(EXPECTED))

    @unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
    def test_what_they_report(self):
        from ._tools import selfhost_tool
        for name, want in EXPECTED_STDERR.items():
            src = os.path.join(_DIR, name + ".my")
            with self.subTest(program=name), tempfile.TemporaryDirectory() as tmp:
                if not TEST_TARGET:
                    p = subprocess.run([selfhost_tool("interp_main"), src, STDLIB_ROOT], capture_output=True, text=True, timeout=_WATCHDOG)
                    self.assertEqual(p.stderr, want, "interpreted")
                cmd = _build(name, tmp)
                for workers in _WORKERS:
                    p = subprocess.run(cmd, capture_output=True, text=True, timeout=_WATCHDOG,
                                       env=dict(os.environ, MYLA_THREADS=workers))
                    self.assertEqual(p.stderr, want, f"{workers} workers")

    @unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
    @unittest.skipIf(TEST_TARGET, "the watchdog's own test, on the host")
    @linux_only("a hang's stacks come from gdb, its core from SIGQUIT")
    def test_a_hang_leaves_its_stacks_and_a_core(self):
        # MYLA-418: the watchdog's timeout keeps where the program was
        from ._hang import Hung, cores_land_here
        from ._tools import selfhost_tool
        source = "fun main() {\n    var i = 0\n    while true {\n        i = (i + 1) % 7\n    }\n}\n"
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "spin.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(source)
            exe = os.path.join(tmp, "spin")
            subprocess.run([selfhost_tool("main"), "build", path, "-o", exe, "--symbols", "--stdlib", STDLIB_ROOT], check=True)
            kept = os.path.join(tmp, "hangs")
            os.environ["MYLA_HANG_DIR"] = kept
            try:
                with self.assertRaises(Hung) as hung:
                    run_watched([exe], timeout=1)
            finally:
                del os.environ["MYLA_HANG_DIR"]
            self.assertIn("kept in " + kept, str(hung.exception))
            [d] = os.listdir(kept)
            files = os.listdir(os.path.join(kept, d))
            self.assertIn("stacks.txt", files)
            with open(os.path.join(kept, d, "stacks.txt"), encoding="utf-8") as fh:
                stacks = fh.read()
            # gdb may not attach where ptrace is limited to a process's
            # ancestors (Yama's ptrace_scope 1, as on GitHub's runners); it
            # says so in the file, and the core below still holds the stacks
            if shutil.which("gdb") and "Could not attach" not in stacks:
                self.assertIn("myla_main", stacks)
            # a native core is a file only where the kernel writes one in the
            # program's directory; elsewhere a handler takes it
            if cores_land_here():
                self.assertTrue(any("core" in f for f in files), files)

    @unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
    @unittest.skipIf(TEST_TARGET, _INTERPRETED)
    def test_the_self_hosted_interpreter(self):
        from ._tools import selfhost_tool
        interp = selfhost_tool("interp_main")
        for name, want in EXPECTED.items():
            with self.subTest(program=name):
                got = _run([interp, os.path.join(_DIR, name + ".my"), STDLIB_ROOT])
                self.assertEqual(got, want)

    @unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
    def test_natively_on_any_number_of_workers(self):
        for name, want in EXPECTED.items():
            with self.subTest(program=name), tempfile.TemporaryDirectory() as tmp:
                if why := _excuse(name):
                    self.skipTest(why)
                cmd = _build(name, tmp)
                for workers in _WORKERS:
                    for _ in range(3):
                        got = _run(cmd, dict(os.environ, MYLA_THREADS=workers))
                        self.assertEqual(got, want, f"{workers} workers")
                for sched in SCHEDULES:
                    got = _run(cmd, dict(os.environ, MYLA_THREADS="1", MYLA_SCHED=sched))
                    self.assertEqual(got, want, f"MYLA_SCHED={sched}")

    @unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
    @unittest.skipIf(TEST_TARGET, _INTERPRETED)
    def test_the_self_hosted_interpreter_in_other_orders(self):
        from ._tools import selfhost_tool
        interp = selfhost_tool("interp_main")
        for name, want in EXPECTED.items():
            for sched in SCHEDULES:
                with self.subTest(program=name, sched=sched):
                    got = _run([interp, os.path.join(_DIR, name + ".my"), STDLIB_ROOT],
                               dict(os.environ, MYLA_SCHED=sched))
                    self.assertEqual(got, want)


if __name__ == "__main__":
    unittest.main()

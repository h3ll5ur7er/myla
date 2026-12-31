"""Suites for `test_test_target`, which runs them through
`scripts/test-target.py`: one that measures and passes, one that
fails, two that skip in every way. No
`test_` in the file's name, so no run of the burn suites takes them."""
import sys
import unittest

from ._tools import log_figures


class Passes(unittest.TestCase):
    def test_measures(self):
        sys.stderr.write("\nnot a figure\n")
        log_figures("Sample: 1.5 µs, limit 2 µs")


class Fails(unittest.TestCase):
    def test_measures(self):
        log_figures("Sample: 2.5 µs, limit 2 µs")
        self.fail("too slow")


class Skips(unittest.TestCase):
    def test_runs(self):
        pass

    @unittest.skip("a decorator")
    def test_by_a_decorator(self):
        pass

    def test_in_its_body(self):
        self.skipTest("its body")

    def test_in_a_part(self):
        for k in range(3):
            with self.subTest(k=k):
                if k:
                    self.skipTest(f"part {k}")


class SkipsWhole(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raise unittest.SkipTest("its set-up")

    def test_one(self):
        pass

    def test_two(self):
        pass

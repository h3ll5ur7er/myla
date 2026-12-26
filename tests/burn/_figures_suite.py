"""Two suites for `test_test_target`, which runs them through
`scripts/test-target.py`: one that measures and passes, one that fails. No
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

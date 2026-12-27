"""The standard library's modules' own cases: the second half of them (see `test_std_modules`)."""
from __future__ import annotations

import unittest

from . import test_std_modules


class StdModuleCases(test_std_modules.Part, unittest.TestCase):
    PART = 1

    def test_interpreted(self) -> None:
        self.interpreted()

    @unittest.skipUnless(test_std_modules.CAN_BUILD_NATIVE, test_std_modules.SKIP_REASON)
    def test_native(self) -> None:
        self.natively()

    @unittest.skipUnless(test_std_modules.CAN_BUILD_NATIVE, test_std_modules.SKIP_REASON)
    @unittest.skipIf(test_std_modules.TEST_TARGET, test_std_modules.TARGETS_REPORT)
    def test_the_native_report_is_the_interpreters(self) -> None:
        self.the_reports_are_the_same()


if __name__ == "__main__":
    unittest.main()

"""The UI framework's own tests, natively, in one run (see `test_ui`)."""
from __future__ import annotations

import unittest

from . import test_ui
from ._native import CAN_BUILD_NATIVE, SKIP_REASON


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class UiCases(test_ui.Part, unittest.TestCase):
    PART, OF = 0, 1

    def test_native(self) -> None:
        self.native()


if __name__ == "__main__":
    unittest.main()

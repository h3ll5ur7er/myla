"""The UI framework's own tests, interpreted: the second half of the files (see `test_ui`)."""
from __future__ import annotations

import unittest

from . import test_ui


class UiCases(test_ui.Halves, unittest.TestCase):
    HALF = 1

    def test_interpreted(self) -> None:
        self.interpreted()


if __name__ == "__main__":
    unittest.main()

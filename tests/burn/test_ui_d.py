"""The UI framework's own tests, interpreted: the last quarter of the files (see `test_ui`)."""
from __future__ import annotations

import unittest

from . import test_ui


class UiCases(test_ui.Part, unittest.TestCase):
    PART, OF = 3, 4

    def test_interpreted(self) -> None:
        self.interpreted()


if __name__ == "__main__":
    unittest.main()

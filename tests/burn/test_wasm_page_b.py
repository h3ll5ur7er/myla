"""The page API of the playground: the second half of the examples (see `test_wasm_page`)."""
from __future__ import annotations

import unittest

from . import test_wasm_page


@unittest.skipUnless(test_wasm_page.CAN_BUILD_NATIVE, test_wasm_page.SKIP_REASON)
@unittest.skipUnless(test_wasm_page.HAVE_WASM, test_wasm_page.WASM_SKIP)
@unittest.skipUnless(test_wasm_page.EVERY_EXAMPLE, "x86-64 Linux runs every example, this machine test_wasm_page's few (D652)")
class WasmPage(test_wasm_page.Part, unittest.TestCase):
    PART = 1

    def test_run_gives_what_the_interpreter_gives(self) -> None:
        self.runs_and_tests(test_wasm_page.part_of(self.PART, self.OF), "b")


if __name__ == "__main__":
    unittest.main()

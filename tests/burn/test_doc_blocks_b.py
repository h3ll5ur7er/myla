"""The Myla code in the documentation: the second third of the blocks (see `test_doc_blocks`)."""
from __future__ import annotations

import unittest

from . import test_doc_blocks


@unittest.skipUnless(test_doc_blocks.CAN_BUILD_NATIVE, test_doc_blocks.SKIP_REASON)
class DocBlocks(test_doc_blocks.Part, unittest.TestCase):
    PART = 1

    def test_every_block_checks_runs_and_prints_its_output(self) -> None:
        self.every_block_of_the_part()


if __name__ == "__main__":
    unittest.main()

"""Burn test: every example, compiled natively, prints the same as the interpreter.

This is the core v0.0.3 guarantee — the x86-64 compiler and the tree-walking
interpreter agree on observable output. Both are held to the same hard
expectation, test_examples_run.EXPECTED (MYLA-288: the retired Python
toolchain's recorded answers can't cover a new or changed example).
"""
import os
import unittest

from tests.burn._native import CAN_BUILD_NATIVE, SKIP_REASON, build_and_run
from tests.burn.test_examples_run import EXPECTED

EXAMPLES_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), os.pardir, os.pardir, "examples")
)

EXAMPLES = [
    "hello.my", "variables.my", "functions.my", "loops.my",
    "control_flow.my", "structs.my", "attributes.my", "tuples.my", "enums.my", "unicode.my",
    "types_and_aliases.my", "recursion.my", "regressions.my", "generics.my",
    "generic-types.my", "option-result.my", "operators.my", "constants.my",
    "lists.my", "maps.my", "strings.my", "methods.my", "closures.my",
    "pipelines.my", "traits.my", "floats.my", "chars.my",
    "generic_traits.my", "interpolation.my", "traits_on_builtins.my", "semicolons.my",
    "slices_and_formats.my", "branches_and_defaults.my", "time_and_math.my", "iterators.my", "trait_functions.my", "transforms.my",
    "book_api.my", "binary_data.my", "lzw_and_packbits.my", "images.my", "draw_chart.my", "edges.my", "gif_animation.my", "image_files.my", "png_badge.my", "tiff_files.my", "font_text.my", "text_field.my", "page_scan.my", "jpeg_decode.my", "image_formats.my", "jpeg_encode.my", "window_counter.my", "text_wrap_unicode.my",
    "calls.my",
    "nn_xor.my",
    "ui_counter.my", "ui_todo.my", "ui_converter.my", "ui_settings.my", "ui_timer.my", "ui_notes.my", "ui_title_bar.my", "ui_animation.my",
    "concurrency.my", "async_tail_calls.my",
]
# Examples the compiler doesn't build yet (concurrency.my builds since
# MYLA-137 and prints what the interpreter prints on any number of workers).
NOT_YET: set[str] = set()


class TestExamplesCompileCoverage(unittest.TestCase):
    """Platform-independent: the compile list must track the examples dir."""

    def test_compile_list_matches_examples(self):
        on_disk = {f for f in os.listdir(EXAMPLES_DIR) if f.endswith(".my")}
        listed = set(EXAMPLES) | NOT_YET
        self.assertEqual(
            listed, on_disk,
            f"compile coverage out of sync: missing {sorted(on_disk - listed)}, "
            f"stale {sorted(listed - on_disk)}",
        )


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class TestExamplesCompile(unittest.TestCase):
    pass


def _make(name: str):
    def test(self):
        with open(os.path.join(EXAMPLES_DIR, name), encoding="utf-8") as fh:
            source = fh.read()
        native_out, code = build_and_run(source)
        self.assertEqual(code, 0, f"{name} exited with {code}")
        self.assertEqual(native_out, EXPECTED[name])
    return test


for _name in EXAMPLES:
    setattr(TestExamplesCompile, f"test_{_name.replace('.', '_')}", _make(_name))


if __name__ == "__main__":
    unittest.main()

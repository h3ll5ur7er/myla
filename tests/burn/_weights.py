"""How long the burn suites take, for scripts/test-target.py's schedule
(MYLA-2053): seconds on CI's native aarch64 runner, the slowest, each beside
three others. Only their proportions matter, and roughly: a suite that isn't
here (under 10 s there, or new) counts as DEFAULT, and a stale number costs
balance, never a test. Taken again from CI's logs with

    python3 scripts/ci_times.py --last 5 --weights --job "aarch64 (native"

These are the medians of the three runs of 2026-12-23, but for test_http,
test_test_native, test_wasm (and its page test) and test_ui's thirds: those changed since (MYLA-2051,
MYLA-2052, MYLA-2053), and theirs are worked out from the times before."""

DEFAULT = 5

WEIGHTS = {
    "test_std_modules": 935,
    "test_genbeya_lite": 881,
    "test_wasm_page": 810,
    "test_ui_c": 719,
    "test_ui": 635,
    "test_lsp": 591,
    "test_doc_blocks": 583,
    "test_ui_native": 574,
    "test_ui_native_b": 571,
    "test_ui_b": 496,
    "test_std_cache": 410,
    "test_test_native": 360,
    "test_images": 283,
    "test_wasm": 270,
    "test_compiler_parity": 268,
    "test_examples_run": 261,
    "test_font": 214,
    "test_concurrency_stress": 191,
    "test_nn": 145,
    "test_http": 155,
    "test_examples_compile": 123,
    "test_lazy_std": 123,
    "test_preview": 123,
    "test_selfhost_codegen": 120,
    "test_jpeg_encode": 111,
    "test_archive": 107,
    "test_atspi": 89,
    "test_window": 88,
    "test_ui_automation": 84,
    "test_ui_library": 73,
    "test_error_corpus": 70,
    "test_generated_extremes": 70,
    "test_regex": 68,
    "test_selfhost_parser": 63,
    "test_generated_writes": 58,
    "test_selfhost_cases": 58,
    "test_examples_tests": 55,
    "test_async_place_writes": 47,
    "test_allow": 46,
    "test_binary_size": 43,
    "test_compress": 43,
    "test_selfhost_coverage": 43,
    "test_vscode_preview": 43,
    "test_term": 42,
    "test_features": 35,
    "test_generated_widths": 35,
    "test_dbus": 33,
    "test_net": 33,
    "test_ui_motion": 32,
    "test_selfhost_interp": 31,
    "test_ui_input_method": 31,
    "test_imageio": 30,
    "test_router": 29,
    "test_window_bare": 29,
    "test_ui_wake": 28,
    "test_grammar": 27,
    "test_time": 27,
    "test_window_wayland": 27,
    "test_overflow": 26,
    "test_unit_programs": 26,
    "test_website": 26,
    "test_linalg": 25,
    "test_implicit_imports": 24,
    "test_window_mirror": 20,
    "test_selfhost_checker": 19,
    "test_embedded_std": 18,
    "test_generated_deep_copies": 17,
    "test_i18n": 16,
    "test_registers": 20,
    "test_part_moves": 25,
    "test_slot_scopes": 15,
    "test_register_args": 16,
    "test_reactor_scaling": 15,
    "test_benchmarks": 13,
    "test_unicode": 13,
    "test_native_runtime": 12,
    "test_fs": 10,
    "test_lzw": 10,
    "test_stdio": 10,
}

# The suites that do little or nothing on aarch64, on the machines that run
# them: their seconds there, times 2.4 (Linux) and 1.3 (Windows), what aarch64
# takes for the others.
ELSEWHERE = {
    "x86_64-linux": {
        "test_aarch64": 700,
        "test_windows": 365,
        "test_window_uia": 65,
        "test_debug_info": 55,
        "test_window_windows": 40,
    },
    "x86_64-windows": {
        "test_windows": 185,
    },
}


def on(machine: str) -> dict[str, int]:
    """The weights on `machine` (`_native.HOST_TARGET`'s names)."""
    return WEIGHTS | ELSEWHERE.get(machine, {})

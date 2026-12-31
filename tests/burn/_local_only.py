"""The tests of tests/burn that none of CI's machines runs, each with what
holds the same on CI, or that nothing does (MYLA-2558). CI has no emulator
(D940): what needs qemu-user or Wine runs on a developer's machine alone.

CI's last job, scripts/ci_ran.py, puts what every machine ran together and
fails for a test that ran nowhere and isn't here, and for an entry here whose
tests ran or are gone. A key is a test or a class. Before an entry goes here,
look for a way to run it on the machine it is about: aarch64 and Windows have
their own (`_native.HOST_TARGET`)."""
from __future__ import annotations

_QEMU = "under qemu-aarch64; on CI "
_WINE = "under Wine; on CI "
_WASI = "WASI can't, and test_time has it on the other machines"

LOCAL_ONLY = {
    # -- aarch64 programs on an x86-64 machine
    "test_aarch64.Aarch64Parity.test_examples": _QEMU + "test_examples_run runs the examples on the aarch64 machine",
    "test_aarch64.Aarch64Parity.test_compiler": _QEMU + "scripts/play-module.py holds the assembly each machine's compiler writes to x86-64's",
    "test_aarch64.Aarch64Tasks": _QEMU + "test_concurrency_stress and scripts/stress-native.py run the programs on the aarch64 machine",
    "test_aarch64.Aarch64StackOverflow": _QEMU + "test_native_runtime overflows both stacks on the aarch64 machine",
    "test_aarch64.Aarch64Time": _QEMU + "test_time runs on the aarch64 machine",
    "test_harness_set.OtherTargets.test_aarch64_under_qemu": _QEMU + "the suite's native reports are made on the aarch64 machine",
    "test_i18n.TestTargets.test_aarch64": _QEMU + "test_wasm holds the example's wasm build to the native one on the aarch64 machine",
    "test_implicit_imports.ImplicitModules.test_build_aarch64": _QEMU + "test_build builds and runs the program on the aarch64 machine",
    "test_selfhost_parser.SelfHostedParserParity.test_the_aarch64_tools_hold_a_long_chain":
        _QEMU + "test_a_long_chain_of_operators_is_a_parse_error asks the aarch64 machine's own tools",
    # -- Windows programs on Linux
    "test_i18n.TestTargets.test_windows": _WINE + "test_wasm holds the example's wasm build to the native one on Windows",
    "test_debug_info.TestWindowsDebugInfo.test_gdb_on_the_running_program_under_wine":
        _WINE + "lldb reads the program's DWARF without running it",
    "test_ui_input_method.UnderWine": _WINE + "nothing composes on Windows yet (MYLA-1878)",
    "test_window_bare.Windows.test_under_wine": _WINE + "test_on_windows",
    "test_window_uia.UnderWine": _WINE + "OnWindows",
    "test_window_windows.UnderWine": _WINE + "OnWindows",
    "test_windows.WinePrefix": "it is about Wine itself",
    "test_windows.Console": _WINE + "RUNNER_CASES, which the windows job runs in Windows' own console",
    "test_windows.ControlHandler": _WINE + "RUNNER_CASES' `readline`",
    "test_windows.PlatformFollowUps.test_the_rings_are_reserved_not_committed":
        _WINE + "the windows job's process/a-child-s-commit bounds what Windows committed",
    "test_windows.PlatformFollowUps.test_the_heap_is_committed_as_it_is_used":
        _WINE + "the windows job's process/a-child-s-commit bounds what Windows committed",
    "test_windows.Workers.test_big_cells_go_back_whole_with_tasks": _WINE + "nothing holds it (MYLA-2576)",
    # -- test_time's cases a wasm program has no way to run
    **{f"test_wasm.WasmTime.{t}": _WASI for t in (
        "test_an_async_read_lets_the_other_tasks_run", "test_a_time_limit_around_a_read",
        "test_a_child_process_waited_for_without_blocking_the_worker",
        "test_child_processes_waited_for_by_programs_running_at_once", "test_the_virtual_clock_takes_no_time")},
}

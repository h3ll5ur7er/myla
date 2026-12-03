---
id: MYLA-888
title: "test_windows and windows-runner's --wine runs read programs' output through pipes Wine's services may hold"
type: bug
status: done
priority: low
labels: [windows, wine, testing]
---
Found by [[MYLA-759]]: the first program of a Wine server starts the prefix's services, which hold its standard error as long as the server lives, so a test that reads the program's output through pipes waits for them. `_native.run_argv` and `scripts/test-target.py`'s `MYLA_EMULATOR` now run programs behind `tests/burn/_wine_run.py`, which ends with the program. `tests/burn/test_windows.py` still runs most of its programs with `[*wine(), …]` and `capture_output`, and `scripts/windows-runner.py run --wine` with Wine alone. Both start the services quietly first (`wine_env`), so they only meet it when the server is started again meanwhile: a pause past `wine_env`'s 60 s in a plain `unittest` run, or another run on the same prefix stopping its server.

- [x] test_windows' runs through `wine_run()` where they read a program's output (not where a test reads the program's own `/proc`, which `wine_run` keeps: it `exec`s the program)
- [x] windows-runner's `--wine` runs the same way, or its prefix's server checked before each case

## Evidence

(lane N, round 8 wave 2, 2026-12-02)

- `tests/burn/test_windows.py`: every run of a built program, `subprocess.run` and `Popen` alike, is `[*wine_run(), exe, …]` (10 runs and 4 `Popen`s were `[*wine(), …]`); `_wine_run.py` `exec`s Wine, so a test that reads the program's pid (`/proc/<pid>/maps`) still reads the program's. Left as `wine()`: the prefix's `wineboot --init` and `ConsolePty`, whose streams are a terminal, not pipes. On Windows `wine_run()` is [] as `wine()` was.
- `scripts/windows-runner.py run --wine`: the cases run behind the checkout's `tests/burn/_wine_run.py` (`behind_wine_run`; Wine alone when the bundle is run without the checkout, and nothing on Windows).
- Under Wine 9.0: `env -u TMPDIR -u TEMP -u TMP python3 scripts/test-target.py x86_64-windows test_windows` OK (169 s, skipped=1); `python3 scripts/windows-runner.py run <bundle> --wine`: 190 passed, 0 failed, 19 skipped of 209; `test_windows_runner` OK. (Run here without `TMPDIR`: this container sets `TMPDIR=/tmp`, which Wine passes on and `fs.temp_root` takes first on Windows, so four temporary-directory cases fail with it set, before this change too.)

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).

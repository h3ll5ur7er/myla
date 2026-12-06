#!/usr/bin/env bash
#
# bootstrap.sh — build the self-hosted Myla compiler and verify the
# three-stage fixpoint (the definition of "self-hosted", per docs/Project/Roadmap.md).
#
#   stage0: the seed for this machine (bootstrap/seed.s on x86-64,
#           bootstrap/seed-aarch64.s on aarch64, bootstrap/seed-windows.s
#           on Windows: the compiler's own assembly, D101, D127,
#           MYLA-709) is assembled and linked                       -> stage0
#   stage1: stage0 compiles the Myla-written compiler            -> gen_tool
#   stage2: gen_tool compiles the compiler                         -> stage2(.s)
#   stage3: stage2 compiles the compiler                           -> stage3(.s)
#   check : assert stage2.s == stage3.s  (byte-identical fixed point)
#   cli   : stage3 compiles the `myla` command-line tool          -> myla
#
# A seed older than the sources is an older compiler: stage1 is the current
# compiler built by it, and stage2 the first one the current compiler built,
# so stage2.s and stage3.s are both the current compiler's output.
#
# Usage:
#   scripts/bootstrap.sh [OUT_DIR]
#
# OUT_DIR defaults to ./build (gitignored). Until MYLA-219 the Python toolchain
# could build stage1 instead (the branch backup/python-toolchain-final).
#
# Runs on x86-64 and aarch64 Linux (a Raspberry Pi 4 with a 64-bit OS, say:
# `just bootstrap`), found by `uname -m` (scripts/host.sh, MYLA-276), and on
# x86-64 Windows under Git Bash, found by `uname -s` (MYLA-709, D214), where
# each program is a .exe (build/stage3.exe, build/myla.exe); the tools it
# builds target that machine by default.
#
# Requires: GNU as + ld (no third-party deps, no libc — decisions D1/D2); on
# Windows LLVM's clang, llvm-dlltool and lld-link (D211).

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

OUT_DIR="${1:-build}"
. scripts/host.sh
SEED="$HOST_SEED"
ENTRY="selfhost/gen_main.my"   # amalgamating front end + codegen entry point
STDLIB_ROOT="lib"              # where the bundled `std/` package lives

mkdir -p "$OUT_DIR"

if [ ! -f "$SEED" ]; then
    echo "FAIL: no $SEED (it is committed; restore it from Git)" >&2
    exit 1
fi
echo "==> stage0: the seed for $HOST_TARGET ($SEED), assembled and linked"
asm_to_bin "$SEED" "$OUT_DIR/stage0$EXE"
# the seed is updated only when it can't bootstrap the sources (D207): when
# it can't, the stages it builds fail here, and this says what to do
seed_hint() {
    echo "FAIL: $SEED can't build these sources; if they use something it doesn't know (a primitive, a runtime variable, an attribute), run scripts/update-seed.sh and commit the seeds, as a \`Stage:\` commit before that use (D207)" >&2
}
set -E    # the trap in the functions too (run_tool, asm_to_bin)
trap 'seed_hint' ERR
echo "==> embed: the standard library the toolchain carries (MYLA-243)"
# stage0 builds tools/embed, which writes selfhost/embedded_std.my from lib/
# when it changed, so every stage below carries the same library
run_tool "$OUT_DIR/stage0$EXE" tools/embed/main.my "$STDLIB_ROOT" > "$OUT_DIR/embed.s"
asm_to_bin "$OUT_DIR/embed.s" "$OUT_DIR/embed$EXE"
run_tool "$OUT_DIR/embed$EXE" "$STDLIB_ROOT" selfhost/embedded_std.my

echo "==> stage1: stage0 compiles the self-hosted compiler (gen_tool)"
run_tool "$OUT_DIR/stage0$EXE" "$ENTRY" "$STDLIB_ROOT" > "$OUT_DIR/gen_tool.s"
asm_to_bin "$OUT_DIR/gen_tool.s" "$OUT_DIR/gen_tool$EXE"

echo "==> stage2: gen_tool compiles the compiler"
run_tool "$OUT_DIR/gen_tool$EXE" "$ENTRY" "$STDLIB_ROOT" > "$OUT_DIR/stage2.s"
asm_to_bin "$OUT_DIR/stage2.s" "$OUT_DIR/stage2$EXE"

echo "==> stage3: stage2 compiles the compiler"
run_tool "$OUT_DIR/stage2$EXE" "$ENTRY" "$STDLIB_ROOT" > "$OUT_DIR/stage3.s"
asm_to_bin "$OUT_DIR/stage3.s" "$OUT_DIR/stage3$EXE"
trap - ERR
set +E

echo "==> fixpoint: comparing stage2.s and stage3.s"
if cmp -s "$OUT_DIR/stage2.s" "$OUT_DIR/stage3.s"; then
    bytes="$(wc -c < "$OUT_DIR/stage2.s")"
    echo "OK: byte-identical fixpoint reached (${bytes} bytes)"
    echo "Self-hosted compiler: $OUT_DIR/stage3$EXE"
else
    echo "FAIL: stage2.s and stage3.s differ" >&2
    diff "$OUT_DIR/stage2.s" "$OUT_DIR/stage3.s" | head -40 >&2
    exit 1
fi

echo "==> cli: stage3 builds the myla command-line tool"
run_tool "$OUT_DIR/stage3$EXE" selfhost/main.my "$STDLIB_ROOT" > "$OUT_DIR/myla.s"
asm_to_bin "$OUT_DIR/myla.s" "$OUT_DIR/myla$EXE"
echo "Self-hosted CLI: $OUT_DIR/myla$EXE (run / interp / test / build)"

echo "==> cli: it reports a type error with exit status 1"
# (MYLA-80: `build` crashed here, as only the self-compiled CLI handles `?` in
# its own code generator, which no other test runs)
err_file=examples/errors/type_str_index_assign.my
for cmd in build interp; do
    set +e
    if [ "$cmd" = build ]; then
        run_tool "$OUT_DIR/myla$EXE" build "$err_file" -o "$OUT_DIR/err_out$EXE" > /dev/null 2> "$OUT_DIR/err.txt"
    else
        run_tool "$OUT_DIR/myla$EXE" interp "$err_file" > /dev/null 2> "$OUT_DIR/err.txt"
    fi
    code=$?
    set -e
    if [ "$code" != 1 ] || ! grep -q "^type error:" "$OUT_DIR/err.txt"; then
        echo "FAIL: myla $cmd on a type error exited with $code" >&2
        cat "$OUT_DIR/err.txt" >&2
        exit 1
    fi
done
echo "OK: build and interp report it and exit with 1"

echo "==> lsp: stage3 builds the language server (MYLA-80)"
run_tool "$OUT_DIR/stage3$EXE" tools/lsp/main.my "$STDLIB_ROOT" > "$OUT_DIR/myla-lsp.s"
asm_to_bin "$OUT_DIR/myla-lsp.s" "$OUT_DIR/myla-lsp$EXE"
frame() { printf 'Content-Length: %d\r\n\r\n%s' "${#1}" "$1"; }
reply="$({ frame '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"capabilities":{}}}'
           frame '{"jsonrpc":"2.0","id":2,"method":"shutdown"}'
           frame '{"jsonrpc":"2.0","method":"exit"}'; } | run_tool "$OUT_DIR/myla-lsp$EXE")"
if ! printf '%s' "$reply" | grep -q '"id":2,"result":null'; then
    echo "FAIL: the language server did not answer initialize and shutdown" >&2
    printf '%s\n' "$reply" >&2
    exit 1
fi
echo "Language server: $OUT_DIR/myla-lsp$EXE"

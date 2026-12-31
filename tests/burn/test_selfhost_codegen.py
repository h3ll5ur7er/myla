"""Differential burn test for the self-hosted code generator (self-hosting v0.9).

`selfhost/codegen.my` is the Myla-written x86-64 backend and
`selfhost/gen_main.my` the thin driver: it loads and links a program's modules,
type-checks it (with the same `Option`/`Result` prelude the Python `run`
injects), generates GAS assembly, and writes that assembly to
stdout. A host wrapper then runs `as`/`ld` over it to produce a real ELF binary
(see docs/Development/Testing.md).

This test closes the v0.9 *codegen* parity gate: for every runnable example in
the corpus, the binary produced by the self-hosted backend must have the same
(stdout, exit code) as the Python oracle (`myla run`, the tree-walking
interpreter).

How the assembly is produced. The self-hosted compiler is itself a Myla
program: `gen_main.my` is compiled once natively (cached by
`_tools.selfhost_tool`) and that binary is invoked per example, so the
*assembly under test* is emitted by the Myla-written backend.

The Python oracle's answers (its interpreter's output, its CLI's diagnostics)
are recorded (`tests/burn/_golden.py`, MYLA-219): the oracle functions below
run the retired Python toolchain only when recording. The comparisons with the
Python backend's binaries went with it.

Scope. The corpus gate covers the single-file top-level examples (`floats.my`
included since MYLA-29). Multi-module programs (`examples/modules` and the
projects in MODULE_PROJECTS) go through the self-hosted module loader (MYLA-30)
and are compared with the Python `link` + interpreter; MODULE_ERRORS pins the
loader's diagnostics to the Python loader's.
"""
from __future__ import annotations

import glob
import io
import os
import re
import subprocess
import sys
import tempfile
import unittest

from ._golden import NoGolden, answered_or_recorded, golden, recorded_examples
from ._native import (CAN_BUILD_NATIVE, ON_WINDOWS, READS_X86, SKIP_REASON, TEST_TARGET, X86_REASON, assemble,
                      run_argv, shown, target_flags)
from ._targets import program_excuse
from ._tools import EXE, STDLIB_ROOT, measure_script, measured, selfhost_tool

_REPO = os.path.abspath(
    os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)
)

# Examples outside the v0.9 codegen gate's scope (see module docstring).
EXCLUDED: set[str] = set()

# Programs of the Python backend's parity suite (test_compiler_parity.PROGRAMS)
# for bugs both backends had: the value of a store is evaluated before the
# container is touched, so `?` and `push(xs, pop(xs))` see no half-made slot
# (MYLA-4); an assignment to any place unshares the containers on its path
# (MYLA-3); a match binding keeps its value when the arm writes to the
# scrutinee's variable (MYLA-2); destructuring reads boxed enum leaves through
# their pointer (MYLA-21); closure environments own their captures (MYLA-22);
# floats (MYLA-29); `?` in a lambda checked against the lambda (MYLA-72); a
# `panic` arm of a match that yields an aggregate (MYLA-28); const references
# (MYLA-27), `remove` on a shared map (MYLA-25), partial application of
# aggregates (MYLA-26), derived `Eq` on recursive enums (MYLA-23), integer
# literals of 2^63 and above (MYLA-73), the int64 minimum divided by -1 (MYLA-5),
# saturating float -> integer casts (MYLA-6), left-to-right evaluation (MYLA-8),
# partial application evaluating its arguments once (MYLA-75), derived Eq on
# char and float fields (MYLA-13), a match statement ending an arm block (MYLA-59),
# distinct names for generic instantiations (MYLA-9, MYLA-33), byte-range
# appends (MYLA-85), `?` on an operand larger than the result (MYLA-80).
PARITY_PROGRAMS = (
    "try_inside_push_leaves_the_list_intact",
    "try_inside_map_insert_leaves_the_map_intact",
    "try_inside_append_byte_leaves_the_builder_intact",
    "push_evaluates_its_value_before_the_list",
    "assign_replaces_map_and_builder_elements",
    "assign_heap_owning_struct_to_any_place",
    "assign_heap_owning_struct_to_itself",
    "method_arguments_survive_the_receivers_writes",
    "var_self_method_on_a_shared_element_copies_it",
    "heap_free_arguments_survive_the_receivers_writes",
    "borrowed_lets_survive_a_moved_value",
    "become_keeps_the_stack_flat",
    "become_passes_aggregates_by_value",
    "derived_eq_called_by_name",
    "strings_and_keys_around_eight_bytes",
    "assign_to_a_field_of_a_shared_element_copies_it",
    "match_binding_survives_writes_to_the_scrutinee",
    "destructure_boxed_enum_and_list_leaves",
    "closure_environments_own_their_captures",
    "floats_in_depth",
    "try_in_lambdas_checks_against_the_lambda",
    "diverging_arm_of_an_aggregate_match",
    "consts_fold_through_references",
    "remove_leaves_map_copies_alone",
    "partial_application_of_aggregates",
    "derived_eq_on_recursive_enums",
    "big_integer_literals",
    "int64_min_divided_by_minus_one",
    "float_to_int_casts_saturate",
    "evaluation_order_is_left_to_right",
    "partial_application_evaluates_its_arguments_once",
    "derived_eq_on_char_and_float_fields",
    "match_statement_ending_an_arm_block",
    "generic_instantiations_get_distinct_names",
    "pop_a_boxed_enum",
    "remove_many_distinct_keys",
    "string_builder_append_range",
    "try_with_a_larger_success_payload",
    "derived_eq_on_plain_enums",
    "const_string_concatenation_in_functions",
    "local_closure_shadows_a_function",
    "local_closure_shadows_a_builtin",
    "plain_aggregates",
    "strings_through_the_ir",
    "lists_through_the_ir",
    "maps_and_builders_through_the_ir",
    "recursive_enums_through_the_ir",
    "try_through_the_ir",
    "function_values_through_the_ir",
    "logical_results_as_values",
    "aggregates_built_in_place",
    "format_renders_chars",
)

# The Python backend's arena-reclaim stress programs (test_compiler_parity),
# with their expected output. The self-hosted arena is 4 GiB, so rather than
# "doesn't run out", each program must also stay under PEAK_LIMIT_MB: they
# allocate and drop millions of cells, and without `free` they need 34 MB to
# over 4 GiB (with it, 8 to 18 MB) (MYLA-22).
STRESS_PROGRAMS = {
    "STRESS_SRC": "354000000",
    "STRESS_STR_OWNERSHIP_SRC": "4650000",
    "STRESS_TRY_SRC": "100000",
    "STRESS_TRY_AFTER_STAGED_VALUE_SRC": "7500000",
    "STRESS_TRY_IN_LITERAL_SRC": "1200000",
    "STRESS_LOOPCTL_SRC": "200001\n133333",
    "STRESS_LIST_SRC": "0",
    "STRESS_MAP_SRC": "0",
    "STRESS_MAP_REMOVE_SRC": "2399994",
    "STRESS_SB_SRC": "0",
    "STRESS_CLOSURE_SRC": "0",
    "STRESS_PARTIAL_SRC": "0",
    "STRESS_TRAIT_DISPATCH_SRC": "600000",
    "STRESS_FRAGMENTED_FREE_SRC": "38000",
    "STRESS_MATCH_RESULT_SRC": "120000000",
    "STRESS_MATCH_EARLY_EXIT_SRC": "270000000",
    "STRESS_CONDITION_TEMPS_SRC": "20100000",
    "STRESS_STR_SRC": "1800000",
    "STRESS_FOR_EARLY_RETURN_SRC": "6999999",
    "STRESS_LARGE_SIZES_SRC": "60002",
    "STRESS_MAP_OVERWRITE_SRC": "1090910",
    "STRESS_BOXED_MEMBERS_SRC": "3840000",
    "STRESS_MAP_COMPOUND_KEY_SRC": "226667",
}
PEAK_LIMIT_MB = 30

# Module programs changed since the recordings (so they have none), with
# what they print: D138 made `write_to_file` and `make_dir` return
# `Result<(), IoError>`, so `io_through_the_ir` matches `Ok(())` (it prints what
# was recorded before).
MODULE_OUTPUTS_SINCE = {
    "io_through_the_ir": "start\ntrue\ntrue\nno file\nnot written\nno dir\nnot made\ntrue\ntrue\nfalse\n3\n",
}

# Multi-module programs (MYLA-30): the self-hosted loader links modules the way
# the Python one does: per-module names (`id$name`), `pub` exports and
# re-exports, module aliases, nested modules and packages. Each project is
# written to a temporary directory; `main.my` is the entry.
MODULE_PROJECTS = {
    # `#test` cases in an imported module name its declarations (MYLA-11)
    "test_attributes_name_module_declarations": {
        "main.my": "from .lib import double\nfun main() {\n    print(double(4))\n}\n",
        "lib.my": (
            "pub const LIMIT: int = 10\nstruct P { x: int }\nenum E { A(int), B }\n"
            "fun val(e: E) -> int {\n    return match e { A(n) => n, B => 0 }\n}\n"
            "#test(LIMIT)[20]\n#test(P { x: LIMIT }.x)[val(E.A(20))]\n"
            "pub fun double(x: int) -> int {\n    return x * 2\n}\n"),
    },
    # MYLA-30's repro: a user `collect` next to std.process's private one
    "private_std_helper_name": {
        "main.my": (
            "from std.process import args\n"
            "fun collect(n: int) -> int {\n    return n * 2\n}\n"
            "fun main() {\n    print(collect(args().len() as int))\n}\n"),
    },
    # MYLA-105: the I/O intrinsics behind std.fs, std.process and std.io,
    # with results that don't depend on the machine
    "io_through_the_ir": {
        "main.my": (
            "from std.fs import read_to_string, write_to_file, current_dir, list_dir, make_dir, exists, is_dir, is_file\n"
            "from std.process import args, run\n"
            "from std.io import println, eprintln\n"
            "fun main() {\n"
            '    println("start")\n'
            '    eprintln("to stderr")\n'
            "    print(args().len() > 0)\n"
            "    match current_dir() {\n"
            "        Ok(d) => { print(d.len() > 0) },\n"
            "        Err(e) => { print(false) },\n"
            "    }\n"
            '    match read_to_string("/nonexistent/file") {\n'
            "        Ok(s) => { print(s) },\n"
            '        Err(e) => { print("no file") },\n'
            "    }\n"
            '    match write_to_file("/nonexistent/dir/file", "x") {\n'
            '        Ok(()) => { print("written") },\n'
            '        Err(e) => { print("not written") },\n'
            "    }\n"
            '    match list_dir("/nonexistent") {\n'
            "        Ok(names) => { print(names.len()) },\n"
            '        Err(e) => { print("no dir") },\n'
            "    }\n"
            '    match make_dir("/nonexistent/a/b") {\n'
            '        Ok(()) => { print("made") },\n'
            '        Err(e) => { print("not made") },\n'
            "    }\n"
            '    print(exists("/"))\n'
            '    print(is_dir("/"))\n'
            '    print(is_file("/"))\n'
            '    match run("/bin/echo", ["hi"]) {\n'
            "        Ok(o) => { print(o.stdout.len()) },\n"
            '        Err(e) => { print("not run") },\n'
            "    }\n"
            "}\n"),
    },
    # the same private name in three modules
    "private_names_per_module": {
        "main.my": (
            "from .a import fa\nfrom .b import fb\n"
            "fun helper() -> int {\n    return 100\n}\n"
            "fun main() {\n    print(fa() + fb() + helper())\n}\n"),
        "a.my": "fun helper() -> int {\n    return 1\n}\npub fun fa() -> int {\n    return helper()\n}\n",
        "b.my": "fun helper() -> int {\n    return 2\n}\npub fun fb() -> int {\n    return helper() * 10\n}\n",
    },
    # aliases, nested modules, a package, enum constructors through an alias
    "aliases_and_packages": {
        "main.my": (
            "import .shapes as sh\n"
            "from .util.mathx import square, Pair\n"
            "import .util.mathx as mx\n"
            "import .geo as g\n"
            "fun main() {\n"
            "    let p = Pair { a: 3, b: 4 }\n"
            "    print(square(p.a) + mx.square(p.b))\n"
            "    print(sh.area(sh.Shape.Rect(2, 5)))\n"
            "    let s = sh.unit()\n"
            "    print(match s { Rect(w, h) => w * h, Circle(r) => r })\n"
            "    print(g.dist(g.origin()))\n}\n"),
        "shapes.my": (
            "pub enum Shape { Circle(int), Rect(int, int) }\n"
            "pub fun area(s: Shape) -> int {\n"
            "    return match s { Circle(r) => 3 * r * r, Rect(w, h) => w * h }\n}\n"
            "pub fun unit() -> Shape {\n    return Shape.Circle(1)\n}\n"),
        "util/mathx.my": (
            "pub struct Pair { a: int, b: int }\n"
            "pub fun square(x: int) -> int {\n    return x * x\n}\n"),
        "geo/geo.my": (
            "pub struct P { x: int, y: int }\n"
            "pub fun origin() -> P {\n    return P { x: 0, y: 0 }\n}\n"
            "pub fun dist(p: P) -> int {\n    return p.x + p.y + 42\n}\n"),
    },
    # types, methods, traits, generics and consts across modules, re-exports
    "types_methods_traits_generics": {
        "main.my": (
            "from .lib import Point, Shape, first, LIMIT, Area, deep\n"
            "fun total(xs: [Point]) -> int {\n"
            "    var n = 0\n    for x in xs { n = n + x.area() }\n    return n\n}\n"
            "fun main() {\n"
            "    let p = Point { x: 1, y: 2 }\n"
            "    print(p.sum())\n"
            "    let s = Shape.Line(p, Point { x: 5, y: 5 })\n"
            "    print(match s { Dot(q) => q.x, Line(a, b) => a.x + b.y })\n"
            "    print(first([LIMIT, 1]))\n"
            "    print(total([p, Point { x: 3, y: 3 }]))\n"
            "    print(deep())\n"
            "    let q = p + Point { x: 10, y: 20 }\n"
            "    print(q.y)\n}\n"),
        "lib/lib.my": (
            "pub from .inner import deep\n"
            "pub trait Area {\n    fun area(self) -> int\n}\n"
            "pub struct Point { x: int, y: int }\n"
            "impl Point {\n    fun sum(self) -> int {\n        return self.x + self.y\n    }\n}\n"
            "impl Area for Point {\n    fun area(self) -> int {\n        return self.x * self.y\n    }\n}\n"
            "impl Add for Point {\n    fun add(self, other: Point) -> Point {\n"
            "        return Point { x: self.x + other.x, y: self.y + other.y }\n    }\n}\n"
            "pub enum Shape { Dot(Point), Line(Point, Point) }\n"
            "pub fun first<T>(xs: [T]) -> T {\n    return xs[0]\n}\n"
            "pub const LIMIT: int = 7\n"),
        "lib/inner.my": "pub fun deep() -> int {\n    return 99\n}\n",
    },
    # locals, parameters, loop variables, match and lambda bindings and type
    # parameters shadow module-level names (in a non-entry module, where the
    # module names are qualified)
    "locals_shadow_module_names": {
        "main.my": (
            'import .lib\n'
            'from .lib import Box\n'
            'fun local_alias() -> int {\n'
            '    let lib = Box { v: 4 }\n'
            '    return lib.v\n'
            '}\n'
            'fun main() {\n'
            '    print(lib.shadowing(1))\n'
            '    print(lib.captures())\n'
            '    print(lib.generic(9))\n'
            '    print(lib.unbox(Box { v: 6 }))\n'
            '    print(local_alias())\n'
            '}\n'
        ),
        "lib.my": (
            'pub struct Box { v: int }\n'
            'fun helper() -> int {\n'
            '    return 1000\n'
            '}\n'
            'fun count() -> int {\n'
            '    return 5\n'
            '}\n'
            'fun one() -> int {\n'
            '    return 1\n'
            '}\n'
            'fun two() -> int {\n'
            '    return 2\n'
            '}\n'
            'pub fun shadowing(count: int) -> int {\n'
            '    let helper = 3\n'
            '    var total = count + helper\n'
            '    for count in 0..3 {\n'
            '        total = total + count\n'
            '    }\n'
            '    let f = (helper: int) => helper * 2\n'
            '    total = total + f(10)\n'
            '    let o: Option<int> = Some(7)\n'
            '    total = total + match o {\n'
            '        Some(count) => count,\n'
            '        None => 0,\n'
            '    }\n'
            '    let (one, two) = (100, 200)\n'
            '    return total + one + two\n'
            '}\n'
            'pub fun captures() -> int {\n'
            '    let add = (x: int) => x + count() + helper()\n'
            '    return add(1)\n'
            '}\n'
            'pub fun generic<Box>(x: Box) -> Box {\n'
            '    return x\n'
            '}\n'
            'pub fun unbox(b: Box) -> int {\n'
            '    return b.v\n'
            '}\n'
        ),
    },
}

# Programs the loader rejects (MYLA-30), and lex, parse and type errors in
# imported modules (MYLA-28): the self-hosted compiler prints the Python CLI's
# diagnostic (message, file, position, source line and the carets underlining
# the error's range, MYLA-65).
MODULE_ERRORS = {
    "parse_error_in_module": {
        "main.my": "import lib\nfun main() {\n    print(lib.f())\n}\n",
        "lib.my": "pub fun f() -> int {\n    return 1 +\n}\n",
    },
    "lex_error_in_module": {
        "main.my": "from .lib import f\nfun main() {\n    print(f())\n}\n",
        "lib.my": "pub fun f() -> int {\n    return 0x\n}\n",
    },
    "parse_error_in_entry": {"main.my": "fun main() {\n    let x = \n}\n"},
    # type errors (MYLA-28): attributed to the file of the declaration
    "type_error_in_entry": {"main.my": "fun main() {\n    let x: int = \"s\"\n}\n"},
    "type_error_in_module": {
        "main.my": "import lib\nfun main() {\n    print(lib.f())\n}\n",
        "lib.my": "pub fun f() -> int {\n    return \"s\"\n}\n",
    },
    "type_error_in_method_of_module": {
        "main.my": "from .lib import P\nfun main() {\n    print(P { x: 1 }.get())\n}\n",
        "lib.my": "pub struct P { x: int }\nimpl P {\n    fun get(self) -> int {\n        return self.y\n    }\n}\n",
    },
    "field_type_error_in_module": {
        "main.my": "from .lib import P\nfun main() {}\n",
        "lib.my": "pub struct P { x: Nope }\n",
    },
    "const_error_in_module": {
        "main.my": "from .lib import N\nfun main() {\n    print(N)\n}\n",
        "lib.my": "pub const N: int = 1 / 0\n",
    },
    "recursive_struct_in_module": {
        "main.my": "from .lib import P\nfun main() {}\n",
        "lib.my": "pub struct P { next: P }\n",
    },
    "trait_error_in_module": {
        "main.my": "from .lib import P\nfun main() {}\n",
        "lib.my": "pub struct P { x: int }\ntrait T {\n    fun f(self) -> int\n}\nimpl T for P {\n}\n",
    },
    "private_name": {
        "main.my": "from .lib import secret\nfun main() {\n    print(secret())\n}\n",
        "lib.my": "fun secret() -> int {\n    return 1\n}\n",
    },
    "unresolved": {"main.my": "fun f() {}\nimport nothere\nfun main() {}\n"},
    # an error at a module member: positioned at the module's name, the whole
    # member underlined (MYLA-65)
    "error_at_module_member": {
        "main.my": "import lib\nfun main() {\n    for x in lib.N {\n    }\n}\n",
        "lib.my": "pub const N: int = 1\n",
    },
    "module_as_value": {
        "main.my": "import lib\nfun main() {\n    let x = lib\n}\n",
        "lib.my": "pub fun f() -> int {\n    return 1\n}\n",
    },
    "nested_module_as_value": {
        "main.my": "import lib.inner\nfun main() {\n    let x = lib.inner\n}\n",
        "lib.my": "pub fun f() -> int {\n    return 1\n}\n",
        "lib/inner.my": "pub fun g() -> int {\n    return 2\n}\n",
    },
    "member_not_exported": {
        "main.my": "import lib\nfun main() {\n    print(lib.g())\n}\n",
        "lib.my": "fun g() -> int {\n    return 1\n}\n",
    },
    "import_collision": {
        "main.my": "from .lib import f\nfun f() -> int {\n    return 2\n}\nfun main() {}\n",
        "lib.my": "pub fun f() -> int {\n    return 1\n}\n",
    },
    "ambiguous_package": {
        "main.my": "import pkg\nfun main() {}\n",
        "pkg.my": "pub fun f() -> int {\n    return 1\n}\n",
        "pkg/pkg.my": "pub fun f() -> int {\n    return 2\n}\n",
    },
    # several errors (MYLA-65, D80): each printed in its own file
    "parse_errors_in_module": {
        "main.my": "import lib\nfun main() {\n    print(lib.f())\n}\n",
        "lib.my": "pub fun f() -> int {\n    return 1 +\n}\npub fun g( {\n}\nfun h() {\n    let = 2\n}\n",
    },
    "type_errors_in_two_modules": {
        "main.my": "import lib\nfun main() {\n    let x: int = lib.f()\n    let y: str = 1\n}\n",
        "lib.my": "pub fun f() -> str {\n    return 1\n}\nfun g() {\n    print(nope)\n}\n",
    },
}

# A child's peak RSS counts its parent's memory at fork time, so the program
# is started from this minimal helper (a few MB) rather than from the test
# process, and the helper reports the program's exit code and peak (KB).
_MEASURE = measure_script(exe_first=False, newline_first=False)   # (Windows' own there, MYLA-926)


# Diagnostics whose ranges are not plain one-line ASCII (MYLA-65).
DIAGNOSTICS = {
    "declaration_spanning_lines": "fun größe(n: int) -> int {\n    print(n)\n}\nfun main() {}\n",
    "characters_beyond_ascii": "fun main() {\n    let x = \"äö😀\" + 1\n}\n",
    "in_an_interpolation": "fun main() {\n    print(f\"é {nope(1)}!\")\n}\n",
    "unterminated_comment": "fun main() {}\n/* not\nclosed\n",
    "unterminated_string": "fun main() {\n    let s = \"ü\n}\n",
    "call_spanning_lines": "fun f(a: int, b: int) -> int {\n    return a\n}\nfun main() {\n    print(f(1,\n        \"x\"))\n}\n",
    "chain_starting_on_an_earlier_line": "struct P { x: int }\nfun main() {\n    let p = [P { x: 1 },\n        P { x: 2 }][0].nope()\n}\n",
    "newline_token": "fun main() {\n    let x = 1 +\n    print(x)\n}\n",
    "end_of_input": "fun main() {\n    let x = (1",
    # several errors (MYLA-65, D80), then the summary line
    "several_parse_errors": "fun main() {\n    let = 1\n    print(1 +)\n}\nfun g(a int) {}\nstruct S {\n    a: int b: int\n}\n",
    "several_type_errors": ("fun f() -> int {\n    return \"ä\"\n}\n#test(1)\nfun g(x: int) -> int {\n    return x\n}\n"
                            "fun main() {\n    let x: int = true\n}\n"),
    # notes (MYLA-65): on a later error, and in an imported module's file
    "notes_on_several_errors": ("fun f() {\n    let n = 1\n    n = 2\n}\n"
                                "fun main() {\n    let count = 1\n    print(cuont)\n}\n"),
    "note_in_an_imported_module": {
        "main.my": "from .util import label\nfun main() {\n    print(label(1))\n}\n",
        "util.my": "pub fun label(n: int) -> str {\n    return n * 2\n}\n",
    },
}


def _write_project(root: str, files: dict[str, str]) -> str:
    """Write a multi-module project under `root`; the path of its entry."""
    for rel, text in files.items():
        path = os.path.join(root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
    return os.path.join(root, "main.my")


def _corpus() -> list[str]:
    """Every single-file top-level example the recordings cover (one added
    since is held to test_examples_compile's expectation, MYLA-288). The
    import-driven multi-file packages live in subdirectories."""
    return [f for f in recorded_examples() if os.path.basename(f) not in EXCLUDED]


def _modules(entry: str) -> list[str]:
    """The files of the project whose entry is `entry` besides the entry, so
    that a recorded answer is keyed by every module of the program."""
    root = os.path.dirname(entry)
    files = glob.glob(os.path.join(root, "**", "*.my"), recursive=True)
    return sorted(f for f in files if f != entry)


@golden("selfhost_codegen.run")
def _oracle(path: str) -> tuple[str, int]:
    """(stdout, exit code) from the Python interpreter for `path`."""
    from myla.interpreter import Interpreter
    from myla.lexer import tokenize
    from myla.parser import parse
    from myla.types import check

    with open(path, "r", encoding="utf-8") as fh:
        source = fh.read()
    out = io.StringIO()
    code = Interpreter(check(parse(tokenize(source))), out).run()
    return out.getvalue(), code


@golden("selfhost_codegen.linked_run")
def _linked_oracle(path: str, modules: list[str]) -> tuple[str, int]:
    """(stdout, exit code) of the Python `link` + interpreter for the program
    whose entry is `path`; `modules` (its other files) only key the recorded
    answer."""
    from myla.interpreter import Interpreter
    from myla.loader import default_stdlib_root, link
    from myla.types import check

    out = io.StringIO()
    checker = check(link(path, stdlib_root=default_stdlib_root()))
    code = Interpreter(checker, out, argv=[path]).run()
    return out.getvalue(), code


@golden("selfhost_codegen.cli_run")
def _cli_oracle(entry: str) -> tuple[str, str, int]:
    """(stdout, stderr, exit code) of the Python `myla run` for `entry` (a
    single module): its output, then a runtime error rendered as the CLI
    prints it (as `test_selfhost_interp._cli_oracle`)."""
    from myla.errors import MylaError
    from myla.interpreter import Interpreter
    from myla.loader import default_stdlib_root, link
    from myla.types import check

    out = io.StringIO()
    try:
        code = Interpreter(check(link(entry, stdlib_root=default_stdlib_root())), out,
                           argv=[entry]).run()
        return out.getvalue(), "", code
    except MylaError as err:
        path = err.path or entry
        source = None
        if err.line is not None:
            with open(path, encoding="utf-8") as fh:
                source = fh.read()
        return out.getvalue(), err.render(source, path) + "\n", 1


@golden("selfhost_codegen.runtime_error")
def _runtime_error_oracle(path: str) -> tuple[str, int, int] | None:
    """The Python interpreter's stdout and the line and column of the runtime
    error it stops `path` with (None if it doesn't)."""
    from myla.errors import MylaRuntimeError
    from myla.interpreter import Interpreter
    from myla.loader import default_stdlib_root, link
    from myla.types import check

    out = io.StringIO()
    try:
        Interpreter(check(link(path, stdlib_root=default_stdlib_root())), out).run()
    except MylaRuntimeError as err:
        return out.getvalue(), err.line, err.column
    return None


@golden("selfhost_codegen.diagnostic")
def _diagnostic_oracle(entry: str, modules: list[str]) -> str | None:
    """The Python CLI's diagnostic for `entry` (None if it accepts the
    program); `modules` (the program's other files) only key the recorded
    answer."""
    from myla.errors import MylaError
    from myla.loader import default_stdlib_root, link
    from myla.types import check

    try:
        check(link(entry, stdlib_root=default_stdlib_root()))
    except MylaError as err:
        # every error in its file, then a summary line (MYLA-65, D80)
        shown = []
        for e in (err, *err.more):
            path = e.path or entry
            with open(path, encoding="utf-8") as fh:
                shown.append(e.render(fh.read(), path))
        if err.more:
            shown.append(f"error: aborting due to {len(shown)} previous errors")
        return "\n\n".join(shown)
    return None


# A plain enum's derived `eq` (MYLA-87) and the reader of a function's
# instructions, as the Python backend's tests have them (tests/unit/
# test_compiler.py, which needs the retired toolchain).
PLAIN_ENUM_EQ = (
    "#derive(Eq)\nenum K { " + ", ".join(f"V{i}" for i in range(40)) + " }\n"
    "#derive(Eq)\nenum P { A(int), B }\n"
    "fun main() {\n    print(K.V3.eq(K.V39))\n    print(P.A(1) == P.B)\n}\n"
)


def function_body(asm: str, label: str) -> list[str]:
    """The instruction lines of the function at `label`, up to its `ret`
    (`ret $n` where the callee pops its arguments, MYLA-126)."""
    lines = asm.splitlines()
    start = lines.index(label + ":")
    body = []
    for line in lines[start + 1:]:
        line = line.strip()
        if not line or line.startswith("."):
            continue
        body.append(line)
        if line == "ret" or line.startswith("ret $"):
            return body
    raise AssertionError(f"no ret after {label}")


# MYLA-121: a loop, recursion keeping a value across a call, and a method
# reading `self` in a loop with a call inside
REGISTER_SAMPLE = (
    "fun sum_squares(n: int) -> int {\n"
    "    var total = 0\n"
    "    var i = 0\n"
    "    while i < n {\n"
    "        total = total + i * i\n"
    "        i = i + 1\n"
    "    }\n"
    "    return total\n"
    "}\n"
    "fun fib(n: int) -> int {\n"
    "    if n < 2 { return n }\n"
    "    return fib(n - 1) + fib(n - 2)\n"
    "}\n"
    "struct Acc { base: int, step: int }\n"
    "impl Acc {\n"
    "    fun run(self, n: int) -> int {\n"
    "        var s = self.base\n"
    "        var k = 0\n"
    "        while k < n {\n"
    "            s = s + self.step + fib(k % 3)\n"
    "            k = k + 1\n"
    "        }\n"
    "        return s\n"
    "    }\n"
    "}\n"
    "fun main() {\n"
    "    print(sum_squares(10))\n"
    "    print(fib(15))\n"
    "    let a = Acc { base: 100, step: 3 }\n"
    "    print(a.run(7))\n"
    "}\n")


# Diagnostics that line continuation (D104 (3), MYLA-224) changed from the
# retired Python CLI's recording: `1 +` at the end of a line goes on to the
# next one, so the error names the `}` there (or, in `newline_token`, the
# statement reads `1 + print(x)`). `{dir}` is the program's directory.
SUPERSEDED: dict[str, str] = {
    "parse_error_in_module": "parse error: expected an expression, found '}'\n  --> {dir}/lib.my:3:1\n  |\n3 | }\n  | ^",
    "parse_error_in_entry": "parse error: expected an expression, found '}'\n  --> {dir}/main.my:3:1\n  |\n3 | }\n  | ^",
    "parse_errors_in_module": (
        "parse error: expected an expression, found '}'\n  --> {dir}/lib.my:3:1\n  |\n3 | }\n  | ^\n\n"
        "parse error: expected parameter name, found '{'\n  --> {dir}/lib.my:4:12\n  |\n4 | pub fun g( {\n  |            ^\n\n"
        "parse error: expected variable name, found '='\n  --> {dir}/lib.my:7:9\n  |\n7 |     let = 2\n  |         ^\n\n"
        "error: aborting due to 3 previous errors"),
    "newline_token": "type error: unknown name 'x'\n  --> {dir}/main.my:3:11\n  |\n3 |     print(x)\n  |           ^",
    # MYLA-417 (the owner's decision, 2026-11-11): the message names the module,
    # as the type and bound positions' do; the recording's said "module does not export"
    "member_not_exported": ("module error: module 'lib' does not export 'g' (declarations are private unless marked 'pub')\n"
                            "  --> {dir}/main.my:3:11\n  |\n3 |     print(lib.g())\n  |           ^^^"),
    # D171: `for` loops over strings, ranges and iterators too, and says so
    "error_at_module_member": ("type error: `for ... in` requires a list, a map, a string, a range or an Iterator, found 'int32'\n"
                               "  --> {dir}/main.my:3:14\n  |\n3 |     for x in lib.N {\n  |              ^^^^^"),
}

@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
class SelfHostedCodegenParity(unittest.TestCase):
    _binary: str

    @classmethod
    def setUpClass(cls) -> None:
        # The Myla compiler, built natively by the self-hosted compiler
        # (cached), so emitting the assembly under test is a fast subprocess
        # call.
        cls._binary = selfhost_tool("gen_main")

    def _emit_asm(self, path: str, stdlib_root: str | None = None, flags: tuple = ()) -> str:
        """Assembly for `path`, produced by the self-hosted backend."""
        # (programs that call the raw-memory primitives too: `--primitives`)
        extra = ([stdlib_root] if stdlib_root is not None else []) + list(flags) + ["--primitives"] + target_flags()
        proc = subprocess.run(
            [self._binary, path, *extra], capture_output=True, text=True
        )
        self.assertEqual(
            proc.returncode, 0,
            f"self-hosted compile failed: {proc.stderr}",
        )
        return proc.stdout

    def _build_and_run(self, asm: str) -> tuple[str, int]:
        """Assemble + link `asm` with the system toolchain, run it, return
        (stdout, exit code)."""
        out, code, _peak = self._build_and_measure(asm)
        return out, code

    def _build_and_measure(self, asm: str) -> tuple[str, int, float]:
        """Like `_build_and_run`, plus the program's peak memory in MB."""
        with tempfile.TemporaryDirectory() as tmp:
            asm_path = os.path.join(tmp, "out.s")
            bin_path = os.path.join(tmp, "out")
            with open(asm_path, "w", encoding="utf-8") as fh:
                fh.write(asm)
            assemble(asm_path, bin_path)
            argv, exe = run_argv(bin_path, bin_path)
            if TEST_TARGET == "wasm32-wasi":
                # the program's linear memory at its end, its peak: Node's
                # own RSS would measure Node (MYLA-297)
                mem = os.path.join(tmp, "memory")
                proc = subprocess.run(argv, capture_output=True, text=True,
                                      env=dict(os.environ, MYLA_WASM_MEMORY_OUT=mem))
                with open(mem, encoding="utf-8") as fh:
                    return proc.stdout, proc.returncode, int(fh.read()) / (1024 * 1024)
            proc = subprocess.run(
                [sys.executable, "-I", "-S", "-c", _MEASURE, *argv],
                capture_output=True, text=True,
            )
            code, peak_kb = measured(proc.stderr)
            return proc.stdout, code, peak_kb / 1024

    @unittest.skipUnless(READS_X86, X86_REASON)
    def test_derived_eq_on_a_plain_enum_compares_tags(self) -> None:
        # MYLA-87: a few instructions, however many variants
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "eq.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(PLAIN_ENUM_EQ)
            asm = self._emit_asm(path)
        body = function_body(asm, "myla_K.eq")
        self.assertLess(len(body), 16, "\n".join(body))
        # a payload's variant compares it too (the routine built as IR, MYLA-162)
        p_eq = "\n".join(function_body(asm, "myla_P.eq"))
        self.assertIn("cmpq 8(", p_eq, p_eq)

    def test_corpus_codegen_parity(self) -> None:
        checked = 0
        for path in _corpus():
            rel = os.path.relpath(path, _REPO)
            with self.subTest(file=rel):
                got = self._build_and_run(self._emit_asm(path))
                self.assertEqual(got, answered_or_recorded(path, _oracle)[0])
                checked += 1
        # Guard against the corpus silently going empty.
        self.assertGreater(checked, 20)

    def test_runtime_errors_match_the_python_backend(self) -> None:
        # Every runtime error of the error corpus: stderr `runtime error:
        # <message>` and `  --> file:line:col`, at the interpreter's position,
        # exit status 1 (MYLA-65, MYLA-66), after what the interpreter printed.
        # (It also compared stdout and stderr with the Python backend's
        # binary, retired with it, MYLA-219.)
        runtime = sorted(glob.glob(os.path.join(_REPO, "examples", "errors", "runtime_*.my")))
        self.assertGreater(len(runtime), 8)
        for path in runtime:
            with self.subTest(file=os.path.basename(path)), tempfile.TemporaryDirectory() as tmp:
                try:
                    interp = _runtime_error_oracle(path)
                except NoGolden:
                    # added since (D175's overflows): test_error_corpus holds
                    # it to the self-hosted CLI, natively too
                    continue
                self.assertIsNotNone(interp, "the interpreter ran it without a runtime error")
                want_out, line, column = interp
                asm = os.path.join(tmp, "self.s")
                with open(asm, "w", encoding="utf-8") as fh:
                    fh.write(self._emit_asm(path))
                assemble(asm, asm + ".bin")
                argv, exe = run_argv(asm + ".bin", asm + ".bin")
                sh = subprocess.run(argv, executable=exe, capture_output=True, text=True)
                self.assertEqual((sh.stdout, sh.returncode), (want_out, 1))
                self.assertTrue(sh.stderr.startswith("runtime error: "), sh.stderr)
                self.assertTrue(sh.stderr.endswith(f"\n  --> {shown(path)}:{line}:{column}\n"),
                                sh.stderr)

    def test_module_programs_match_the_oracle(self) -> None:
        stdlib = STDLIB_ROOT
        entries = {"examples/modules": os.path.join(_REPO, "examples", "modules", "main.my")}
        with tempfile.TemporaryDirectory() as tmp:
            for name, files in MODULE_PROJECTS.items():
                entries[name] = _write_project(os.path.join(tmp, name), files)
            for name, entry in entries.items():
                with self.subTest(program=name):
                    if program_excuse(name):
                        self.skipTest(program_excuse(name))
                    out, code = self._build_and_run(self._emit_asm(entry, stdlib))
                    if name in MODULE_OUTPUTS_SINCE:
                        expected = MODULE_OUTPUTS_SINCE[name]
                    else:
                        expected, _ = _linked_oracle(entry, _modules(entry))
                    self.assertEqual((out, code), (expected, 0))

    def _assert_diagnostic_matches(self, entry: str, stdlib: str, modules: list[str], name: str = "",
                                   recorded_only: bool = False) -> None:
        """The self-hosted compiler rejects `entry` with exactly the Python
        CLI's diagnostic, carets included (or the one pinned in SUPERSEDED);
        `modules` are the program's other files."""
        if name in SUPERSEDED:
            expected = SUPERSEDED[name].replace("{dir}", shown(os.path.dirname(entry)))
        elif recorded_only:
            # a corpus file added since has no recording: test_error_corpus
            # holds it to the self-hosted CLI
            try:
                expected = _diagnostic_oracle(entry, modules)
            except NoGolden:
                return
        else:
            expected = _diagnostic_oracle(entry, modules)
        self.assertIsNotNone(expected, "the Python toolchain accepted the program")
        # MYLA-383: a module's names are written as the program writes them
        # (`lib.P`), where the recordings show the loader's (`lib$P`)
        expected = re.sub(r"\b([A-Za-z_][A-Za-z0-9_]*)\$(?=[A-Za-z_])", r"\1.", expected)
        proc = subprocess.run(
            [self._binary, entry, stdlib], capture_output=True, text=True
        )
        self.assertEqual((proc.returncode, proc.stderr), (1, expected + "\n"))

    def test_module_errors_match_the_python_loader(self) -> None:
        stdlib = STDLIB_ROOT
        with tempfile.TemporaryDirectory() as tmp:
            for name, files in MODULE_ERRORS.items():
                with self.subTest(program=name):
                    entry = _write_project(os.path.join(tmp, name), files)
                    self._assert_diagnostic_matches(entry, stdlib, _modules(entry), name)

    def test_diagnostics_match_the_python_cli(self) -> None:
        # every lex, parse, module and type error of the corpus, and ranges
        # that run past their line, hold other characters or sit in an
        # f-string: the same text, the same carets (MYLA-65)
        stdlib = STDLIB_ROOT
        cases = {os.path.basename(p): p for p in glob.glob(os.path.join(_REPO, "examples", "errors", "*.my"))
                 if not os.path.basename(p).startswith("runtime_")}
        self.assertGreater(len(cases), 100)
        with tempfile.TemporaryDirectory() as tmp:
            for name, source in DIAGNOSTICS.items():
                files = source if isinstance(source, dict) else {"main.my": source}
                cases[name] = _write_project(os.path.join(tmp, name), files)
            for name, entry in sorted(cases.items()):
                with self.subTest(case=name):
                    # the examples are single files; each case of DIAGNOSTICS
                    # has a directory of its own
                    modules = _modules(entry) if name in DIAGNOSTICS else []
                    self._assert_diagnostic_matches(entry, stdlib, modules, name, recorded_only=name not in DIAGNOSTICS)

    def test_stress_programs_reclaim_memory(self) -> None:
        from . import test_compiler_parity

        for name, expected in STRESS_PROGRAMS.items():
            with self.subTest(program=name), tempfile.TemporaryDirectory() as tmp:
                path = os.path.join(tmp, name.lower() + ".my")
                with open(path, "w", encoding="utf-8") as fh:
                    fh.write(getattr(test_compiler_parity, name))
                out, code, peak = self._build_and_measure(self._emit_asm(path))
                self.assertEqual((out.strip(), code), (expected, 0))
                self.assertLess(peak, PEAK_LIMIT_MB, "memory was not reclaimed")

    def test_the_ir_text_form(self) -> None:
        # every function goes through the IR (D79, MYLA-107); `--emit-ir`
        # prints it
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "prog.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(IR_SAMPLE)
            proc = subprocess.run([self._binary, path, "--emit-ir", "--no-inline"], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        start = proc.stdout.index("fun myla_scale")
        self.assertEqual(proc.stdout[start:proc.stdout.index("}\n", start) + 2], IR_SAMPLE_TEXT)

    def test_a_method_taking_self_writes_nothing(self) -> None:
        # MYLA-542: `self.f(self.g(k))` in a `var self` method staged a copy
        # of the receiver for `f`, `g` counting as a write of `self` though
        # neither takes `var self`; now as `let j = self.g(k)` then
        # `self.f(j)`. A `var self` method in the argument still stages one
        source = (
            "struct S { names: [str], n: int }\n"
            "impl S {\n"
            "    fun g(self, k: int) -> int { return k + self.names.len() }\n"
            "    fun f(self, k: int) -> int { return k * 2 + self.n }\n"
            "    fun bump(var self, k: int) -> int {\n        self.n += k\n        return k\n    }\n"
            "    fun nested(var self, k: int) -> int {\n        self.n += 1\n        return self.f(self.g(k))\n    }\n"
            "    fun writes(var self, k: int) -> int {\n        self.n += 1\n        return self.f(self.bump(k))\n    }\n"
            "}\n"
            "fun main() {\n    var s = S { names: [\"a\"], n: 1 }\n"
            "    print(s.nested(3))\n    print(s.writes(3))\n}\n")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "prog.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(source)
            proc = subprocess.run([self._binary, path, "--emit-ir", "--no-inline"], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)

        def body(name: str) -> str:
            start = proc.stdout.index(f"fun myla_S.{name}")
            return proc.stdout[start:proc.stdout.index("\n}", start)]
        self.assertNotIn("__staged", body("nested"))
        self.assertIn("__staged", body("writes"))

    def test_lets_of_fixed_variables_borrow(self) -> None:
        # MYLA-122: a `let` of a part of a variable nothing writes while it
        # lives (a parameter, a `let`, a loop's element), and a `for` over
        # one, take no reference of their own; a `var`, or a `let` of one,
        # still does
        source = (
            "struct P { name: str, tags: [str] }\n"
            "fun borrowing(p: P) -> int {\n"
            "    let n = p.name\n"
            "    let t = p.tags\n"
            "    let first = t[0]\n"
            "    var total = n.len() + first.len()\n"
            "    for x in t {\n"
            "        let y = x\n"
            "        total = total + y.len()\n"
            "    }\n"
            "    return total\n"
            "}\n"
            "fun owning(p: P) -> int {\n"
            "    var q = p\n"
            "    let n = q.name\n"
            "    q.name = \"z\"\n"
            "    return n.len()\n"
            "}\n"
            "fun main() {\n"
            "    let p = P { name: \"ab\", tags: [\"x\", \"yz\"] }\n"
            "    print(borrowing(p))\n"
            "    print(owning(p))\n"
            "}\n")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "prog.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(source)
            self.assertEqual(self._build_and_run(self._emit_asm(path)), ("6\n2\n", 0))
            proc = subprocess.run([self._binary, path, "--emit-ir"], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)

        def ir_of(name: str) -> str:
            start = proc.stdout.index(f"fun myla_{name} ")
            return proc.stdout[start:proc.stdout.index("}\n", start)]

        borrowing = ir_of("borrowing")
        self.assertNotIn("retain", borrowing, borrowing)
        self.assertNotIn("drop", borrowing, borrowing)
        owning = ir_of("owning")
        self.assertIn(" q: P (16 bytes) owns\n", owning)
        self.assertIn(" n: str owns\n", owning)

    def test_a_last_use_moves(self) -> None:
        # MYLA-127: a value taken from an owning variable that nothing reads
        # afterwards moves (no retain, and no drop of the variable); one read
        # again, or read through after it is taken, is retained
        source = (
            "struct Box2 { name: str, tags: [str] }\n"
            "fun make_list(n: int) -> [int] {\n"
            "    var out: [int] = []\n"
            "    for i in 0..n { out.push(i) }\n"
            "    return out\n"
            "}\n"
            "fun boxed(s: str) -> Box2 {\n"
            "    var b = Box2 { name: s + \"!\", tags: [] }\n"
            "    b.tags.push(s)\n"
            "    return b\n"
            "}\n"
            "fun again(s: str) -> [str] {\n"
            "    var t = s + \"?\"\n"
            "    var xs: [str] = []\n"
            "    xs.push(t)\n"
            "    print(t)\n"
            "    return xs\n"
            "}\n"
            "fun main() {\n"
            "    print(make_list(5).len())\n"
            "    let b = boxed(\"x\")\n"
            "    print(b.name)\n"
            "    print(b.tags.len())\n"
            "    print(again(\"y\").len())\n"
            "}\n")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "prog.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(source)
            self.assertEqual(self._build_and_run(self._emit_asm(path)), ("5\nx!\n1\ny?\n1\n", 0))
            proc = subprocess.run([self._binary, path, "--emit-ir"], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)

        def ir_of(name: str) -> str:
            start = proc.stdout.index(f"fun myla_{name} ")
            return proc.stdout[start:proc.stdout.index("}\n", start)]

        made = ir_of("make_list")
        self.assertNotIn("retain", made, made)
        self.assertIn("moved $1\n", made, made)
        boxed = ir_of("boxed")
        self.assertNotIn("retain Box2", boxed, boxed)
        # `t` is printed after it is pushed: retained for the list
        self.assertIn("retain str", ir_of("again"))

    def test_only_reachable_functions_are_emitted(self) -> None:
        # MYLA-108: from the entry point, through calls, function values and
        # partial applications
        source = (
            "fun unused() -> int { return 1 }\n"
            "fun called() -> int { return 2 }\n"
            "fun as_value(x: int) -> int { return x }\n"
            "fun partly(a: int, b: int) -> int { return a + b }\n"
            "fun main() {\n"
            "    let f = as_value\n"
            "    let g = partly(1, _)\n"
            "    print(called() + f(3) + g(4))\n"
            "}\n")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "prog.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(source)
            asm = self._emit_asm(path, flags=("--no-inline",))
            self.assertEqual(self._build_and_run(asm), ("10\n", 0))
        self.assertNotIn("myla_unused:", asm)
        for name in ("called", "as_value", "partly", "main"):
            self.assertIn(f"myla_{name}:", asm)

    def test_a_condition_on_constants_keeps_its_side_alone(self) -> None:
        # MYLA-1731: what only another target's side of an `if` calls isn't
        # in the program, nor what follows a side taken that leaves the block
        source = (
            "from std.platform import TARGET\n"
            "const ON: bool = true\n"
            "const NAMED: bool = TARGET == \"x86_64-linux\" || TARGET != \"x86_64-linux\"\n"
            "fun gone1(n: int) -> int { return n + 1 }\n"
            "fun gone2(n: int) -> int { return n + 2 }\n"
            "fun gone3(n: int) -> int { return n + 3 }\n"
            "fun gone4(n: int) -> int { return n + 4 }\n"
            "fun gone5(n: int) -> int { return n + 5 }\n"
            "fun gone6() -> bool { return false }\n"
            "fun gone7(n: int) -> int { return n + 7 }\n"
            "fun gone8(n: int) -> int { return n + 8 }\n"
            "fun kept1(n: int) -> int { return n + 10 }\n"
            "fun kept2() -> bool { print(\"asked\"); return true }\n"
            "fun early(n: int) -> int {\n"
            "    if TARGET != \"a machine\" {\n"
            "        if !NAMED { return gone8(n) } else { return kept1(n) }\n"
            "    }\n"
            "    let f = (k: int) => gone1(k)\n"
            "    return gone2(n) + f(n)\n"
            "}\n"
            "fun shadowed(ON: bool) -> int {\n"
            "    if ON { return 1 }\n"
            "    return 2\n"
            "}\n"
            "fun main() {\n"
            "    print(early(1))\n"
            "    let v = if NAMED { 5 } else { gone3(5) }\n"
            "    if TARGET == \"a machine\" { print(gone4(v)) } else if !ON { print(gone5(v)) } else { print(v) }\n"
            "    let either = ON || gone6()\n"
            "    if kept2() && ON && either { print(\"both\") }\n"
            "    if kept2() || ON { print(\"or\") }\n"
            "    for i in 0..3 {\n"
            "        if ON {\n"
            "            if i == 1 { continue }\n"
            "            print(i)\n"
            "        }\n"
            "        if ON { continue }\n"
            "        print(gone7(i))\n"
            "    }\n"
            "    while ON { break }\n"
            "    print(shadowed(false) + shadowed(true))\n"
            "}\n")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "prog.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(source)
            asm = self._emit_asm(path, flags=("--no-inline",))
            self.assertEqual(self._build_and_run(asm), ("11\n5\nasked\nboth\nasked\nor\n0\n2\n3\n", 0))
        for k in range(1, 9):
            self.assertNotIn(f"myla_gone{k}:", asm)
        for name in ("kept1", "kept2", "shadowed"):
            self.assertIn(f"myla_{name}:", asm)

    def test_a_derived_eq_is_emitted_once_it_is_called(self) -> None:
        # MYLA-1731: directly, through another's, a list's or a generic
        # function's; every derived one was in the program before
        source = (
            "#derive(Eq)\nstruct Unused { a: int, b: str }\n"
            "#derive(Eq)\nenum Inner { A, B(str) }\n"
            "#derive(Eq)\nstruct Outer { x: int, i: Inner }\n"
            "#derive(Eq)\nstruct Held { x: int }\n"
            "#derive(Eq)\nstruct Passed { x: int }\n"
            "#derive(Eq, Hash)\nstruct Key { x: int, s: str }\n"
            "fun same<T: Eq>(a: T, b: T) -> bool { return a == b }\n"
            "fun main() {\n"
            "    let u = Unused { a: 1, b: \"x\" }\n"
            "    print(u.a)\n"
            "    print(Outer { x: 1, i: Inner.B(\"q\") } == Outer { x: 1, i: Inner.B(\"q\") })\n"
            "    print([Held { x: 1 }] == [Held { x: 2 }])\n"
            "    print(same(Passed { x: 3 }, Passed { x: 3 }))\n"
            "    let m: [Key: int] = [Key { x: 1, s: \"k\" }: 7]\n"
            "    print(m[Key { x: 1, s: \"k\" }])\n"
            "}\n")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "prog.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(source)
            asm = self._emit_asm(path)
            self.assertEqual(self._build_and_run(asm), ("1\ntrue\nfalse\ntrue\n7\n", 0))
        self.assertNotIn("myla_Unused.eq:", asm)
        for name in ("Outer", "Inner", "Held", "Passed"):
            self.assertIn(f"myla_{name}.eq:", asm)

    def _x86_only(self) -> None:
        """Ends the test, skipped, on another target than x86-64 (MYLA-268):
        what follows reads the x86-64 code, and what ran before holds there
        too."""
        if not READS_X86:
            self.skipTest("it reads the x86-64 assembly")

    def _function_asm(self, asm: str, name: str) -> str:
        """The lines of `myla_<name>`, up to its `ret`. On another target
        (MYLA-268) the test ends here, skipped: what it reads is the x86-64
        code, and what ran before (the program's run) holds there too."""
        self._x86_only()
        lines = asm.split("\n")
        start = lines.index(f"myla_{name}:")
        end = next(i for i in range(start, len(lines)) if lines[i].strip().split(" ")[0] == "ret")
        return "\n".join(lines[start:end + 1])

    def assertLoops(self, asm: str, name: str) -> None:
        """`myla_<name>`'s tail calls of itself jump back to its entry block
        (MYLA-250): no call of itself, no jump to its start."""
        body = self._function_asm(asm, name)
        entry = re.search(r"^(\.L[^\s:]+_\d+):$", body, re.M).group(1)
        self.assertIn(f"jmp {entry}\n", body)
        self.assertNotIn(f"call myla_{name}\n", body)
        self.assertNotIn(f"jmp myla_{name}\n", body)
    @unittest.skipUnless(READS_X86, X86_REASON)
    def test_a_comparison_feeding_a_branch_is_a_conditional_jump(self) -> None:
        # MYLA-120: no bool is made for an integer comparison whose only use
        # is the branch after it; each condition and operand kind still works
        source = (
            "fun pick(a: int, b: int, c: uint8, d: char, e: bool) -> int {\n"
            "    var n = 0\n"
            "    if a < b { n = n + 1 }\n"
            "    if a >= b { n = n + 2 }\n"
            "    if c > 200u8 { n = n + 4 }\n"
            "    if d == 'x' { n = n + 8 }\n"
            "    if e != true { n = n + 16 }\n"
            "    var i = 0\n"
            "    while i <= b {\n"
            "        i = i + 1\n"
            "    }\n"
            "    let keep = a > b\n"
            "    if keep { n = n + 32 }\n"
            "    return n + i\n"
            "}\n"
            "fun main() {\n"
            "    print(pick(1, 2, 250u8, 'x', false))\n"
            "    print(pick(-3, -5, 7u8, 'y', true))\n"
            "}\n")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "prog.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(source)
            asm = self._emit_asm(path)
            self.assertEqual(self._build_and_run(asm), ("32\n34\n", 0))
        body = self._function_asm(asm, "pick")
        # only `let keep = a > b` makes a bool
        self.assertEqual(body.count("\tset"), 1, body)
        self.assertNotIn("movzbq %al", body.replace("setg %al\n\tmovzbq %al", ""), body)

    def test_logical_conditions_are_branches(self) -> None:
        # MYLA-162: `&&`, `||` and `!` in the condition of an `if`, a `while`
        # or a match guard jump straight to where the result leads, with no
        # bool made in between (no 0/1 constant, no setcc)
        source = (
            "fun pick(a: int, b: int) -> int {\n"
            "    var n = 0\n"
            "    if a > 0 && !(b > 0) || a == 7 { n = n + 5 }\n"
            "    if !(a > 2 || b > 2) { n = n + 20 }\n"
            "    var i = a\n"
            "    while i < 9 && (i != 4 || b == 3) { i = i + 2 }\n"
            "    match b {\n"
            "        3 if a < 0 || a > 6 => { n = n + 300 },\n"
            "        _ => {},\n"
            "    }\n"
            "    return n * 16 + i\n"
            "}\n"
            "fun main() {\n"
            "    print(pick(1, 0))\n"
            "    print(pick(7, 3))\n"
            "    print(pick(0, 0))\n"
            "    print(pick(-2, 3))\n"
            "    print(pick(2, 5))\n"
            "}\n")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "prog.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(source)
            asm = self._emit_asm(path)
            self.assertEqual(self._build_and_run(asm), ("409\n4889\n324\n4810\n4\n", 0))
        body = self._function_asm(asm, "pick")
        self.assertNotIn("\tset", body, body)
        self.assertNotIn("$1, %", body, body)

    @unittest.skipUnless(READS_X86, X86_REASON)
    def test_small_leaf_functions_are_inlined(self) -> None:
        # MYLA-162: a small function of the same module that calls nothing and
        # takes and gives scalars is copied into its callers: no call, the
        # same results, and a trap in the copy reports the callee's line
        source = (
            "fun slot(base: int64, n: int64) -> int64 {\n"
            "    return base + ((n & 7) << 3)\n"
            "}\n"
            "fun ratio(a: int64, b: int64) -> int64 {\n"
            "    return a / b\n"
            "}\n"
            "fun total(k: int64) -> int64 {\n"
            "    var s: int64 = 0\n"
            "    var i: int64 = 0\n"
            "    while i < k {\n"
            "        s += slot(1000, i) + ratio(i, 3)\n"
            "        i += 1\n"
            "    }\n"
            "    return s + ratio(k, k - 20)\n"
            "}\n"
            "fun main() {\n"
            "    print(total(10))\n"
            "    print(total(20))\n"
            "}\n")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "prog.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(source)
            asm = self._emit_asm(path)
            with tempfile.TemporaryDirectory() as tmp2:
                asm_path = os.path.join(tmp2, "out.s")
                bin_path = os.path.join(tmp2, "out")
                with open(asm_path, "w", encoding="utf-8") as fh:
                    fh.write(asm)
                assemble(asm_path, bin_path)
                argv, exe = run_argv(bin_path, bin_path)
                run = subprocess.run(argv, executable=exe, capture_output=True, text=True, timeout=30)
            self.assertEqual((run.stdout, run.returncode), ("10243\n", 1))
            self.assertIn("division by zero", run.stderr)
            self.assertIn("prog.my:5:", run.stderr)
            plain = self._emit_asm(path, flags=("--no-inline",))
        body = self._function_asm(asm, "total")
        self.assertNotIn("call myla_slot", body, body)
        self.assertNotIn("call myla_ratio", body, body)
        self.assertNotIn("myla_slot:", asm)
        self.assertIn("call myla_slot", self._function_asm(plain, "total"))

    def test_a_builtin_types_method_inlines_its_modules_functions(self) -> None:
        # MYLA-526: a method of a built-in type (`impl [int]`, `impl<T> [T]`)
        # is named after its type (`__list.first_bumped`), not its module,
        # and still counts as its module's: it inlines the module's small
        # functions as a struct's method does, and a trap in the copy reports
        # the callee's own file and line
        module = (
            "fun bump(n: int) -> int {\n"
            "    if n > 100 { return n }\n"
            "    return n + 1\n"
            "}\n"
            "fun ratio(a: int, b: int) -> int {\n"
            "    return a / b\n"
            "}\n"
            "pub struct Box {\n"
            "    v: int,\n"
            "}\n"
            "impl Box {\n"
            "    fun bumped(self) -> int {\n"
            "        return bump(self.v)\n"
            "    }\n"
            "}\n"
            "impl [int] {\n"
            "    fun first_bumped(self) -> int {\n"
            "        return bump(self[0])\n"
            "    }\n"
            "    fun per_first(self) -> int {\n"
            "        return ratio(100, self[0])\n"
            "    }\n"
            "}\n"
            "impl<T> [T] {\n"
            "    fun len_bumped(self) -> int {\n"
            "        return bump(self.len())\n"
            "    }\n"
            "}\n")
        main = (
            "from .pkg.m import Box\n"
            "fun main() {\n"
            "    print(Box { v: 3 }.bumped() + [5].first_bumped() + [1, 2].len_bumped())\n"
            "    print([4].per_first())\n"
            "    print([0].per_first())\n"
            "}\n")
        with tempfile.TemporaryDirectory() as tmp:
            os.mkdir(os.path.join(tmp, "pkg"))
            with open(os.path.join(tmp, "pkg", "m.my"), "w", encoding="utf-8") as fh:
                fh.write(module)
            path = os.path.join(tmp, "main.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(main)
            asm = self._emit_asm(path, STDLIB_ROOT)
            with tempfile.TemporaryDirectory() as tmp2:
                asm_path = os.path.join(tmp2, "out.s")
                bin_path = os.path.join(tmp2, "out")
                with open(asm_path, "w", encoding="utf-8") as fh:
                    fh.write(asm)
                assemble(asm_path, bin_path)
                argv, exe = run_argv(bin_path, bin_path)
                run = subprocess.run(argv, executable=exe, capture_output=True, text=True, timeout=30)
            self.assertEqual((run.stdout, run.returncode), ("13\n25\n", 1))
            self.assertIn("division by zero", run.stderr)
            self.assertIn("m.my:6:", run.stderr)
        self._x86_only()
        # (a method small enough is itself copied into `main` with what it
        # inlined, MYLA-947, and then isn't emitted at all)
        for name in ("pkg$m$Box.bumped", "__list.first_bumped", "__list.len_bumped__4.i32", "main"):
            if f"myla_{name}:" in asm:
                body = self._whole_function_asm(asm, name)
                self.assertNotIn("myla_pkg$m$bump\n", body, body)
        self.assertNotIn("myla_pkg$m$ratio", self._whole_function_asm(asm, "__list.per_first"))

    @unittest.skipUnless(READS_X86, X86_REASON)
    def test_small_methods_of_another_module_are_inlined(self) -> None:
        # MYLA-947: a small `var self` method of a struct in another module
        # (its receiver and its `Option` result by address, a call of a
        # method on its slow path) is copied into its caller, as a reader's
        # `bits` in a decoder's loop; so is one that divides, and the error
        # in its copy still names its own file (MYLA-2392)
        module = (
            "pub struct Bits {\n"
            "    acc: uint64,\n"
            "    n: int,\n"
            "    left: int,\n"
            "}\n"
            "pub fun bits_of(k: int) -> Bits {\n"
            "    return Bits { acc: 0, n: 0, left: k }\n"
            "}\n"
            "impl Bits {\n"
            "    fun refill(var self) {\n"
            "        while self.n < 56 && self.left > 0 {\n"
            "            self.acc = (self.acc << 8u64) | 0xA5u64\n"
            "            self.n += 8\n"
            "            self.left -= 1\n"
            "        }\n"
            "    }\n"
            "    fun take(var self, k: int) -> Option<uint32> {\n"
            "        if self.n < k {\n"
            "            self.refill()\n"
            "            if self.n < k { return None }\n"
            "        }\n"
            "        self.n -= k\n"
            "        return Some(((self.acc >> (self.n as uint64)) & ((1u64 << (k as uint64)) - 1u64)) as uint32)\n"
            "    }\n"
            "    fun per(var self, k: int) -> int {\n"
            "        return self.n / k\n"
            "    }\n"
            "    fun most(self, k: int) -> int {\n"
            "        return if self.n > k { self.n } else { k }\n"
            "    }\n"
            "    fun per_most(self, k: int) -> int {\n"
            "        return 100 / (if self.n > k { self.n } else { k })\n"
            "    }\n"
            "}\n")
        main = (
            "from .pkg.m import bits_of\n"
            "fun main() {\n"
            "    var r = bits_of(1000)\n"
            "    var s: uint32 = 0\n"
            "    var c = 0\n"
            "    while let Some(v) = r.take(13) {\n"
            "        s = s.wrapping_add(v)\n"
            "        c += 1\n"
            "    }\n"
            "    print(f\"{c} {s}\")\n"
            "    print(r.per(1))\n"
            "    print(f\"{r.most(c)} {r.per_most(c)}\")\n"
            "    print(r.per(0))\n"
            "}\n")
        with tempfile.TemporaryDirectory() as tmp:
            os.mkdir(os.path.join(tmp, "pkg"))
            with open(os.path.join(tmp, "pkg", "m.my"), "w", encoding="utf-8") as fh:
                fh.write(module)
            path = os.path.join(tmp, "main.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(main)
            asm = self._emit_asm(path, STDLIB_ROOT)
            with tempfile.TemporaryDirectory() as tmp2:
                asm_path = os.path.join(tmp2, "out.s")
                bin_path = os.path.join(tmp2, "out")
                with open(asm_path, "w", encoding="utf-8") as fh:
                    fh.write(asm)
                assemble(asm_path, bin_path)
                run = subprocess.run([bin_path], capture_output=True, text=True, timeout=30)
            self.assertEqual((run.stdout, run.returncode), ("615 2521383\n5\n615 0\n", 1))
            self.assertIn("division by zero", run.stderr)
            self.assertIn("m.my:26:", run.stderr)
        body = self._whole_function_asm(asm, "main")
        self.assertNotIn("call myla_pkg$m$Bits.take", body)
        self.assertIn("call myla_pkg$m$Bits.refill", body)
        for name in ("per", "most", "per_most"):
            self.assertNotIn(f"call myla_pkg$m$Bits.{name}", body)

    def test_plain_fills_and_slices_copy_blocks(self) -> None:
        # MYLA-949, MYLA-951: `list.filled` and a slice of elements that hold
        # no heap cell are one cell and block copies (std.list's
        # `filled_bytes`, std.slice's `take_bytes`), not a push an element;
        # elements that hold cells keep the generic loop; the lists are the
        # same either way
        src = (
            "import std.list as list\n"
            "struct P { x: int, y: float32 }\n"
            "fun main() {\n"
            "    let a = list.filled(5000, 3u8)\n"
            "    let b = list.filled(3, P { x: 1, y: 2.5f32 })\n"
            "    let c = list.filled(2, \"s\")\n"
            "    let z = list.filled(0, 1i64)\n"
            "    let n = list.filled(-3, 1i64)\n"
            "    let w = list.filled(1000, 7i64)\n"
            "    var d = a[1:]\n"
            "    d.push(9u8)\n"
            "    let e = b[1:2]\n"
            "    let f = c[::-1]\n"
            "    let g = w[^3:]\n"
            "    let h = w[10:2]\n"
            "    let k = w[::-300]\n"
            "    print(a.len() + b.len() + c.len() + z.len() + n.len() + d.len() + e.len() + f.len() + g.len() + h.len() + k.len())\n"
            "    print(a[4999] as int + b[2].x + d[4999] as int + g[2] as int + k[3] as int)\n"
            "    print(e[0].y)\n"
            "    print(f[0] + c[1])\n"
            "}\n")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "main.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(src)
            asm = self._emit_asm(path, STDLIB_ROOT)
            self.assertEqual(self._build_and_run(asm), ("10015\n27\n2.5\nss\n", 0))
        self._x86_only()
        body = self._whole_function_asm(asm, "main")
        for name in ("std$list$filled_bytes__3.u8", "std$list$filled_bytes__1P", "std$list$filled_bytes__4.i64",
                     "std$slice$take_bytes__3.u8", "std$slice$take_bytes__1P", "std$slice$take_bytes__4.i64"):
            self.assertIn(f"myla_{name}", body)
        self.assertIn("myla_std$list$filled__4.str", body)
        self.assertIn("myla_std$slice$take__4.str", body)

    def test_plain_moves_within_a_list_copy_blocks(self) -> None:
        # MYLA-1225: `copy_within` of elements that hold no heap cell is
        # std.list's `copy_within_bytes` (the runtime's block copy, from the
        # end in pieces or through a copy where the ranges overlap upwards);
        # elements that hold cells keep the generic loop; the lists are the
        # same either way, and a bad range fails at the call
        src = (
            "struct P { x: int, y: float32 }\n"
            "fun main() {\n"
            "    var a: [uint8] = []\n"
            "    for i in 0..3000 { a.push((i % 251) as uint8) }\n"
            "    var b = a\n"
            "    b.copy_within(1000, 0, 2000)\n"
            "    var c = a\n"
            "    c.copy_within(0, 7, 2993)\n"
            "    var d = a\n"
            "    d.copy_within(2, 0, 2998)\n"
            "    var p = [P { x: 1, y: 1.5f32 }, P { x: 2, y: 2.5f32 }, P { x: 3, y: 3.5f32 }]\n"
            "    p.copy_within(1, 0, 2)\n"
            "    var s = [\"a\", \"b\", \"c\"]\n"
            "    s.copy_within(0, 1, 2)\n"
            "    var w: [int64] = [1, 2, 3, 4, 5]\n"
            "    w.copy_within(2, 0, 3)\n"
            "    print(a[1000] as int + b[1000] as int + b[2999] as int + c[0] as int + c[2992] as int + d[2] as int + d[2999] as int)\n"
            "    print(f\"{p[0].x}{p[1].x}{p[2].x} {p[2].y} {s[0]}{s[1]}{s[2]} {w[2]}{w[3]}{w[4]}\")\n"
            "    w.copy_within(3, 0, 3)\n"
            "}\n")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "main.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(src)
            asm = self._emit_asm(path, STDLIB_ROOT)
            out = self._build_and_run(asm)
        # 247 + 0 + 242 + 7 + 238 + 0 + 236; then the bad range's exit
        self.assertEqual(out, ("970\n112 2.5 bcc 123\n", 1))
        self._x86_only()
        body = self._whole_function_asm(asm, "main")
        for name in ("__list.copy_within_bytes__3.u8", "__list.copy_within_bytes__1P", "__list.copy_within_bytes__4.i64"):
            self.assertIn(f"myla_{name}", body)
        self.assertIn("myla___list.copy_within__4.str", body)

    def _whole_function_asm(self, asm: str, name: str) -> str:
        """The lines of `myla_<name>`, up to the next function's label (its
        tail calls too, which `_function_asm`, stopping at a `ret`, can miss)."""
        lines = asm.split("\n")
        start = lines.index(f"myla_{name}:")
        end = next((i for i in range(start + 1, len(lines)) if re.match(r"^[A-Za-z_][^ \t]*:$", lines[i])), len(lines))
        return "\n".join(lines[start:end])

    @unittest.skipUnless(READS_X86, X86_REASON)
    def test_constant_operands_fold(self) -> None:
        # MYLA-162: an operator on two constants (literals, `const`s) is one
        # constant, wrapped as at run time
        source = (
            "const CAP: int64 = 1048576\n"
            "const BIG: int32 = 2147483647\n"
            "fun main() {\n"
            "    var x: int64 = 5000000\n"
            "    print(x & (CAP - 1))\n"
            "    print(BIG + 1)\n"
            "    print((CAP << 4) - 3)\n"
            "    print(-7 >> 1)\n"
            "}\n")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "prog.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(source)
            asm = self._emit_asm(path)
            self.assertEqual(self._build_and_run(asm), ("805696\n-2147483648\n16777213\n-4\n", 0))
        body = self._function_asm(asm, "main")
        self.assertIn("$1048575", body, body)
        self.assertIn("$16777213", body, body)
        self.assertNotIn("subq $1,", body, body)

    @unittest.skipUnless(READS_X86, X86_REASON)
    def test_the_branches_of_an_if_share_frame_cells(self) -> None:
        # MYLA-183 (D112): the locals of an `if`'s branches, an `else if`
        # chain's and a match's arms share cells, two 64-byte structs per
        # branch taking two cells, not one per `let` (the review of
        # 2026-11-06, R18)
        big = "struct Big { a: int64, b: int64, c: int64, d: int64, e: int64, f: int64, g: int64, h: int64 }\n"
        mk = "fun mk(k: int64) -> Big {\n    return Big { a: k, b: k, c: k, d: k, e: k, f: k, g: k, h: k }\n}\n"
        two = "        let x{0} = mk(k + {0})\n        let y{0} = mk(k + {0} + 1)\n        return x{0}.a + y{0}.h\n"
        source = (
            big + mk
            + "fun branches(c: bool, k: int64) -> int64 {\n    if c {\n" + two.format(0)
            + "    } else {\n" + two.format(2) + "    }\n}\n"
            + "fun chain(c: int64, k: int64) -> int64 {\n    if c == 0 {\n" + two.format(0)
            + "    } else if c == 1 {\n" + two.format(2) + "    } else {\n" + two.format(4) + "    }\n}\n"
            + "fun arms(c: bool, k: int64) -> int64 {\n    match c {\n        true => {\n" + two.format(0).replace("        ", "            ")
            + "        },\n        false => {\n" + two.format(2).replace("        ", "            ") + "        },\n    }\n}\n"
            + "fun main() {\n    print(branches(true, 1))\n    print(chain(2, 1))\n    print(arms(false, 1))\n}\n")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "prog.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(source)
            asm = self._emit_asm(path)
            self.assertEqual(self._build_and_run(asm), ("3\n11\n7\n", 0))
        sizes = {}
        for name in ("branches", "chain", "arms"):
            body = self._function_asm(asm, name)
            m = re.search(r"subq \$(\d+), %rsp", body)
            self.assertIsNotNone(m, body)
            sizes[name] = int(m.group(1))
        # two cells of 64 bytes and the saved registers; one cell per `let`
        # would be 256 bytes for the `if` and 384 for the chain
        self.assertLess(max(sizes.values()), 3 * 64, sizes)
        self.assertEqual(sizes["branches"], sizes["arms"], sizes)

    @unittest.skipUnless(READS_X86, X86_REASON)
    def test_a_scaled_index_and_a_compare_with_memory(self) -> None:
        # MYLA-162: `p + ((i & 3) << 3)` loaded or stored is one addressing
        # mode with a scaled index; a value just loaded and compared once is
        # the compare's memory operand
        source = (
            "fun pick(p: int64, i: int64) -> int64 {\n"
            "    if __load64(p + 8) != __load64(p + 16) {\n"
            "        __store64(p + ((i & 3) << 3), i * 100)\n"
            "        return __load64(p + (((i + 1) & 3) << 3))\n"
            "    }\n"
            "    return -1\n"
            "}\n"
            "fun main() {\n"
            "    let p = __alloc(32)\n"
            "    __store64(p, 10)\n"
            "    __store64(p + 8, 20)\n"
            "    __store64(p + 16, 30)\n"
            "    __store64(p + 24, 40)\n"
            "    print(pick(p, 5))\n"
            "    print(__load64(p + 8))\n"
            "    print(pick(p, 6))\n"
            "    __store64(p + 16, 500)\n"
            "    print(pick(p, 0))\n"
            "}\n")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "prog.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(source)
            asm = self._emit_asm(path, flags=("--no-inline",))
            self.assertEqual(self._build_and_run(asm), ("30\n500\n40\n-1\n", 0))
        body = self._function_asm(asm, "pick")
        self.assertRegex(body, r"\(%r\w+,%r\w+,8\)", body)
        self.assertRegex(body, r"movq %r\w+, 0\(%r\w+,%r\w+,8\)", body)
        self.assertRegex(body, r"cmpq 16\+0\(%r\w+\), %r\w+", body)

    @unittest.skipUnless(READS_X86, X86_REASON)
    def test_a_runtime_variable_is_its_own_operand(self) -> None:
        # MYLA-162: the address of a runtime variable (`__rt_addr`) that only
        # loads and stores read is no instruction: they name the variable
        # (a first cell maps the arena, D106)
        source = (
            "fun main() {\n"
            "    let first = __alloc(8)\n"
            "    let before = __load64(__rt_addr(\"__heap_ptr\"))\n"
            "    let p = __alloc(64)\n"
            "    print(__load64(__rt_addr(\"__heap_ptr\")) - before)\n"
            "}\n")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "prog.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(source)
            asm = self._emit_asm(path)
            self.assertEqual(self._build_and_run(asm), ("80\n", 0))
        body = self._function_asm(asm, "main")
        self.assertRegex(body, r"movq __heap_ptr\(%rip\), %r", body)
        self.assertNotIn("leaq __heap_ptr", body, body)

    def test_a_library_without_the_runtime_gets_the_embedded_one(self) -> None:
        # MYLA-162: the runtime is std.rt, so a standard library folder
        # without `std/rt.my` compiles against the copy the tools carry
        source = (
            "fun main() {\n"
            "    var xs = [\"a\"]\n"
            "    xs.push(f\"b{xs.len()}\")\n"
            "    print(xs[1])\n"
            "}\n")
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(os.path.join(tmp, "lib", "std"))
            path = os.path.join(tmp, "prog.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(source)
            asm = self._emit_asm(path, os.path.join(tmp, "lib"))
            self.assertIn("myla_std$rt$alloc:", asm)
            self.assertEqual(self._build_and_run(asm), ("b1\n", 0))

    @unittest.skipUnless(READS_X86, X86_REASON)
    def test_a_float_rounds_to_the_nearest_integer(self) -> None:
        # MYLA-162: `__f64_round(x)` is one `cvtsd2si`: the nearest int64,
        # ties to even (the float formatting in std.rt rounds so)
        source = (
            "fun main() {\n"
            "    let xs = [2.5, 3.5, -1.5, 1.4999, -0.5, 1e15 + 0.5, 7.0]\n"
            "    for x in xs { print(__f64_round(x)) }\n"
            "}\n")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "prog.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(source)
            asm = self._emit_asm(path)
            self.assertEqual(self._build_and_run(asm), ("2\n4\n-2\n1\n0\n1000000000000000\n7\n", 0))
        self.assertIn("cvtsd2si", self._function_asm(asm, "main"))

    @unittest.skipUnless(READS_X86, X86_REASON)
    def test_atomics_and_pause_are_inline(self) -> None:
        # MYLA-162: the runtime's atomics are single instructions in place,
        # without a call: `__cas64` a `lock cmpxchg`, `__xchg64` an `xchg`,
        # `__fetch_add64` a `lock xadd` giving the value before, and
        # `__pause()` a `pause`
        source = (
            "fun spin(p: int64) -> int64 {\n"
            "    let a = __fetch_add64(p, 5)\n"
            "    let b = __fetch_add64(p, -2)\n"
            "    __pause()\n"
            "    let c = __xchg64(p, 40)\n"
            "    var d: int64 = 0\n"
            "    if __cas64(p, 40, 41) { d = 1 }\n"
            "    if __cas64(p, 40, 42) { d += 10 }\n"
            "    return a * 1000000 + b * 10000 + c * 100 + d + __load64(p) * 1000000000\n"
            "}\n"
            "fun main() {\n"
            "    let p = __alloc(8)\n"
            "    __store64(p, 7)\n"
            "    print(spin(p))\n"
            "}\n")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "prog.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(source)
            asm = self._emit_asm(path)
            self.assertEqual(self._build_and_run(asm), ("41007121001\n", 0))
        body = self._function_asm(asm, "spin")
        for ins in ["lock xaddq", "pause", "xchgq", "lock cmpxchgq"]:
            self.assertIn(ins, body, body)
        self.assertNotIn("call", body, body)
        # a compare-and-swap a branch tests: its flag, no value made of it
        self.assertRegex(body, r"lock cmpxchgq %rdx, \(%rcx\)\n\tj(n)?e ", body)

    @unittest.skipUnless(READS_X86, X86_REASON)
    def test_a_product_by_a_constant_is_one_imul(self) -> None:
        # MYLA-162: `a * k` from a register is one three-operand `imul`, into
        # the result's register, into %rax, or in place for `x = x * k`; each
        # width wraps as before
        source = (
            "fun scale(a: int64, b: int, c: uint32, n: int) -> int64 {\n"
            "    var p: int64 = 1\n"
            "    var i = 0\n"
            "    while i < n {\n"
            "        p = p * 10\n"
            "        i = i + 1\n"
            "    }\n"
            "    let q = a * 7 + p\n"
            "    let r = b * -3\n"
            "    let s = c * 3000000u32\n"
            "    return q + r as int64 + s as int64\n"
            "}\n"
            "fun main() {\n"
            "    print(scale(5, 4, 2u32, 3))\n"
            "    print(scale(-9223372036854775807, 1000000000, 1500u32, 18))\n"
            "}\n")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "prog.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(source)
            asm = self._emit_asm(path)
            self.assertEqual(self._build_and_run(asm), ("6001023\n-8223372035354775801\n", 0))
        body = self._function_asm(asm, "scale")
        for k in ["10", "7", "-3", "3000000"]:
            self.assertRegex(body, r"imul[lq] \$" + k + r", %[er][0-9a-z]+, %[er][0-9a-z]+\n", body)
        self.assertNotIn(", %rax, %rax", body, body)

    @unittest.skipUnless(READS_X86, X86_REASON)
    def test_shifts_widenings_and_sums_as_addresses(self) -> None:
        # MYLA-162: a shift by a constant is an immediate (not through %cl),
        # a widening cast of an unsigned value or to a signed type re-extends
        # nothing, and each still wraps as before; std.rt's `str_chars`
        # (`chars()`) loads its bytes through a sum folded into the address
        source = (
            "fun mix(a: int64, b: uint8, c: int8, d: uint32) -> int64 {\n"
            "    let x = (a << 6) ^ (a >> 3) ^ ((d >> 31) as int64)\n"
            "    let y = b as uint32 + 1\n"
            "    let z = c as int64 * 3\n"
            "    let w = c as uint16\n"
            "    return x + y as int64 + z + w as int64\n"
            "}\n"
            "fun main() {\n"
            "    print(mix(5, 255u8, -7i8, 4294967295u32))\n"
            "    print(mix(-9223372036854775807, 0u8, 127i8, 7u32))\n"
            "    print(\"héλ€😀\".chars().len())\n"
            "}\n")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "prog.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(source)
            asm = self._emit_asm(path)
            self.assertEqual(self._build_and_run(asm), ("66085\n-1152921504606846403\n5\n", 0))
        body = self._function_asm(asm, "mix")
        self.assertNotIn("%cl", body, body)
        for shift in ["shlq $6, %rax", "sarq $3, %rax", "shrq $31, %rax"]:
            self.assertIn(shift, body, body)
        self.assertNotIn("movzbl %al, %eax\n\tmovl %eax, %eax", body, body)
        chars = self._function_asm(asm, "std$rt$str_chars")
        # (into the temporary's register when it has one, MYLA-263)
        self.assertRegex(chars, r"movzbl 0\(%r[0-9a-z]+,%r[0-9a-z]+\), %(eax|r[0-9]+d|e[a-z]{2})\n", chars)

    @unittest.skipUnless(READS_X86, X86_REASON)
    def test_a_leaf_loop_keeps_six_values_in_caller_saved_registers(self) -> None:
        # MYLA-162: %rsi and %rdi hold values too (no call or copy in their
        # interval), so a loop of six values touches no frame cell
        source = (
            "fun spin(n: int64, a0: int64, b0: int64) -> int64 {\n"
            "    var a = a0\n"
            "    var b = b0\n"
            "    var c: int64 = 3\n"
            "    var d: int64 = 5\n"
            "    var i: int64 = 0\n"
            "    while i < n {\n"
            "        a = a + b\n"
            "        b = b ^ c\n"
            "        c = c + d\n"
            "        d = d - a\n"
            "        i += 1\n"
            "    }\n"
            "    return a + b + c + d\n"
            "}\n"
            "fun main() {\n"
            "    print(spin(10, 1, 2))\n"
            "    print(spin(1000, -5, 9))\n"
            "}\n")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "prog.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(source)
            asm = self._emit_asm(path)
            self.assertEqual(self._build_and_run(asm), ("-578\n2717256091452271059\n", 0))
        body = self._function_asm(asm, "spin")
        # the loop: from its first block to the jump back to it
        loop = ""
        for m in re.finditer(r"\tj[a-z]+ (\.L[^\s:]+_\d+)\n", body):
            at = body.find(m.group(1) + ":")
            if 0 <= at < m.start():
                loop = body[at:m.start()]
        self.assertNotEqual(loop, "", body)
        self.assertNotIn("(%rbp)", loop, body)
        self.assertRegex(loop, r"%r[sd]i", body)

    def test_a_while_loop_tests_at_its_end(self) -> None:
        # MYLA-162: `while c { body }` tests `c` on the way in and at the end
        # of each turn, jumping back to the body: no `jmp` a turn, and
        # `continue` goes to the test
        source = (
            "fun sum(n: int64) -> int64 {\n"
            "    var s: int64 = 0\n"
            "    var i: int64 = 0\n"
            "    while i < n {\n"
            "        s += i\n"
            "        i += 1\n"
            "    }\n"
            "    return s\n"
            "}\n"
            "fun odd(n: int64) -> int64 {\n"
            "    var s: int64 = 0\n"
            "    var i: int64 = 0\n"
            "    while i < n {\n"
            "        i += 1\n"
            "        if i % 2 == 0 { continue }\n"
            "        s += i\n"
            "    }\n"
            "    return s\n"
            "}\n"
            "fun main() {\n"
            "    print(sum(10))\n"
            "    print(sum(0))\n"
            "    print(odd(10))\n"
            "}\n")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "prog.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(source)
            asm = self._emit_asm(path, flags=("--no-inline",))
            self.assertEqual(self._build_and_run(asm), ("45\n0\n25\n", 0))
        body = self._function_asm(asm, "sum")
        self.assertNotIn("\tjmp ", body, body)

    def test_while_true_tests_nothing(self) -> None:
        # MYLA-162: `while true` jumps back to its body, with no constant
        # made and tested on each turn
        source = (
            "fun count(n: int) -> int {\n"
            "    var i = 0\n"
            "    while true {\n"
            "        i = i + 3\n"
            "        if i > n { break }\n"
            "    }\n"
            "    return i\n"
            "}\n"
            "fun main() {\n"
            "    print(count(10))\n"
            "}\n")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "prog.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(source)
            asm = self._emit_asm(path, flags=("--no-inline",))
            self.assertEqual(self._build_and_run(asm), ("12\n", 0))
        body = self._function_asm(asm, "count")
        self.assertNotIn("testq", body, body)
        self.assertNotIn("$1, %", body, body)

    def test_arguments_are_moved_as_if_at_once(self) -> None:
        # MYLA-162: a value may sit in an argument register up to the call
        # that reads it, so the arguments are one parallel move: swapped and
        # rotated parameters reach the callee in their new places
        source = (
            "fun g(a: int64, b: int64, c: int64) -> int64 {\n"
            "    return a * 100 + b * 10 + c\n"
            "}\n"
            "fun swap(x: int64, y: int64, z: int64) -> int64 {\n"
            "    return g(y, x, z)\n"
            "}\n"
            "fun rotate(x: int64, y: int64, z: int64) -> int64 {\n"
            "    return g(z, x, y) + g(y, z, x) * 1000\n"
            "}\n"
            "fun twice(x: int64, y: int64) -> int64 {\n"
            "    return g(y, y, x)\n"
            "}\n"
            "fun main() {\n"
            "    print(swap(1, 2, 3))\n"
            "    print(rotate(1, 2, 3))\n"
            "    print(twice(4, 5))\n"
            "}\n")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "prog.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(source)
            asm = self._emit_asm(path)
            self.assertEqual(self._build_and_run(asm), ("213\n231312\n554\n", 0))

    def test_a_call_in_a_block_that_returns_crosses_nothing_after(self) -> None:
        # MYLA-257: lifetimes have holes, so values read after a block that
        # leaves through a call aren't live across that call: they stay in
        # caller-saved registers, and the function needs no frame at all
        source = (
            "fun g(v: int64) -> int64 {\n"
            "    return v * 7\n"
            "}\n"
            "fun f(a: int64, b: int64) -> int64 {\n"
            "    let x = a * 3\n"
            "    let y = a + b\n"
            "    if b < 0 {\n"
            "        return g(b) + 1\n"
            "    }\n"
            "    return x * y + b\n"
            "}\n"
            "fun main() {\n"
            "    print(f(2, 5))\n"
            "    print(f(4, -1))\n"
            "}\n")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "prog.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(source)
            asm = self._emit_asm(path)
            self.assertEqual(self._build_and_run(asm), ("47\n-6\n", 0))
        body = self._function_asm(asm, "f")
        self.assertNotIn("%rbp", body, body)

    @unittest.skipUnless(READS_X86, X86_REASON)
    def test_scalars_live_in_callee_saved_registers(self) -> None:
        # MYLA-121: a loop's variables, a value kept across a call and a
        # parameter read in a loop live in %rbx and %r12-%r15, which each
        # function saves before writing and restores before returning
        source = REGISTER_SAMPLE
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "prog.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(source)
            asm = self._emit_asm(path, flags=("--no-inline",))
            self.assertEqual(self._build_and_run(asm), ("285\n610\n125\n", 0))
        saved = r"%(rbx|r12|r13|r14|r15)"
        scratch = r"%(r8|r9|r10|r11)"
        # the frame is touched only to save and restore those registers (the
        # parameters come in registers, D119); a value no call or runtime
        # helper comes between the uses of lives in %r8-%r11, which need no
        # save (MYLA-134)
        for name in ("sum_squares", "Acc.run"):
            body = self._function_asm(asm, name)
            frame = [l.strip() for l in body.split("\n") if "(%rbp)" in l]
            for line in frame:
                self.assertRegex(line, rf"^movq ({saved}, -\d+\(%rbp\)|-\d+\(%rbp\), {saved})$", body)
        squares = self._function_asm(asm, "sum_squares")
        self.assertRegex(squares, scratch)
        # the parameter that nothing calls over is read where it came (MYLA-2604)
        self.assertRegex(squares, r"cmpq %rdi, %r")
        self.assertNotIn("movq %rdi, ", squares)
        self.assertRegex(self._function_asm(asm, "Acc.run"), rf"movq %rdi, {saved}")
        self.assertNotRegex(squares, rf"movq {saved}, -\d+\(%rbp\)")
        # the loop of `Acc.run` calls `fib`: what lives across it stays in
        # the callee-saved registers
        self.assertRegex(self._function_asm(asm, "Acc.run"), rf"movq {saved}, -\d+\(%rbp\)")
        self.assertEqual(self._unsaved_callee_saved(asm), [])

    @unittest.skipUnless(READS_X86, X86_REASON)
    def test_division_by_a_constant_tests_nothing(self) -> None:
        # MYLA-125: a divisor known not to be 0 or -1 needs neither test; an
        # unsigned power of two is a shift or a mask
        source = (
            "fun f(x: int, y: uint32, z: int64) -> int64 {\n"
            "    let a = x / 7 + x % 7\n"
            "    let b = y / 8u32 + y % 8u32\n"
            "    let c = z / -3 + z % 1000000\n"
            "    return (a as int64) + (b as int64) + c\n"
            "}\n"
            "fun g(x: int, n: int) -> int { return x / n + x % -1 }\n"
            "fun main() {\n"
            "    print(f(-100, 4000000003u32, -9876543210))\n"
            "    print(g(-2147483648, -1))\n"
            "}\n")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "prog.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(source)
            expected = _oracle(path)
            asm = self._emit_asm(path, flags=("--no-inline",))
            self.assertEqual(self._build_and_run(asm), expected)
        body = self._function_asm(asm, "f")
        self.assertNotIn("testq %rcx, %rcx", body, body)
        self.assertNotIn("cmpq $-1, %rcx", body, body)
        self.assertNotIn("divq", body.replace("idivq", ""), body)   # unsigned by 8: shift and mask
        # a divisor that may be 0 or -1 keeps both tests
        g = self._function_asm(asm, "g")
        self.assertIn("testq %rcx, %rcx", g, g)

    def test_a_signed_division_by_a_power_of_two_shifts(self) -> None:
        # MYLA-368: `(lo + hi) / 2` and other signed divisions by 2^k are a
        # rounding toward zero and an arithmetic shift, not `cqto; idiv`;
        # negative dividends, the smallest values and narrow widths give
        # what the interpreter gives
        source = (
            "fun mid(a: int, b: int) -> int { return (a + b) / 2 }\n"
            "fun q(x: int64) -> int64 { return x / 1024 + x / 1073741824 }\n"
            "fun n8(x: int8) -> int8 { return x / 4 }\n"
            "fun main() {\n"
            "    for v in [-7, -8, -1, 0, 1, 7, -2147483647, 2147483647] { print(mid(v, 0)) }\n"
            "    for v in [-1025i64, -1024i64, -1i64, 1023i64, -9223372036854775807i64 - 1i64, 9223372036854775807i64] { print(q(v)) }\n"
            "    for v in [-128i8, -5i8, -4i8, -3i8, 127i8] { print(n8(v)) }\n"
            "}\n")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "prog.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(source)
            ran = subprocess.run([selfhost_tool("main"), "interp", path, "--stdlib", STDLIB_ROOT],
                                 capture_output=True, text=True)
            self.assertEqual(ran.returncode, 0, ran.stderr)
            asm = self._emit_asm(path, flags=("--no-inline",))
            self.assertEqual(self._build_and_run(asm), (ran.stdout, 0))
        for name in ("mid", "q", "n8"):
            body = self._function_asm(asm, name)
            self.assertNotIn("idiv", body, body)
            self.assertIn("sarq $", body, body)

    def test_narrow_integers_divide_in_32_bits(self) -> None:
        # MYLA-974: operands of at most 32 bits divide with the 32-bit
        # instruction, which is the faster one; only 64-bit ones need idivq/divq
        source = (
            "fun s32(a: int, b: int) -> int { return a / b * 1000 + a % b }\n"
            "fun u32(a: uint32, b: uint32) -> uint32 { return a / b + a % b }\n"
            "fun s8(a: int8, b: int8) -> int8 { return a / b + a % b }\n"
            "fun u16(a: uint16, b: uint16) -> uint16 { return a / b + a % b }\n"
            "fun s64(a: int64, b: int64) -> int64 { return a / b + a % b }\n"
            "fun k32(a: int) -> int { return a / 7 * 10 + a % 7 }\n"
            "fun main() {\n"
            "    print(s32(-2147483647, 46341))\n"
            "    print(s32(2147483647, -2))\n"
            "    let lo = -2147483648\n"
            "    let m1 = -1\n"
            "    print(lo / m1)\n"
            "    print(lo % m1)\n"
            "    print(lo / 3)\n"
            "    print(lo % 3)\n"
            "    print(u32(4294967295u32, 3u32))\n"
            "    print(u32(4000000003u32, 4000000001u32))\n"
            "    print(s8(-128i8, 5i8))\n"
            "    let lo8: int8 = -128\n"
            "    let m8: int8 = -1\n"
            "    print(lo8 / m8)\n"
            "    print(lo8 % m8)\n"
            "    print(u16(65535u16, 256u16))\n"
            "    print(s64(-9876543210123, 4294967297))\n"
            "    print(k32(-2147483648))\n"
            "    print(k32(2147483647))\n"
            "}\n")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "prog.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(source)
            asm = self._emit_asm(path, flags=("--no-inline",))
            # truncating division; the minimum by -1 wraps (MYLA-5)
            expected = "%s\n" % "\n".join(str(v) for v in (
                -46381707, 1001, -2147483648, 0, -715827882, -2, 1431655765, 3, -28, -128, 0, 510, -2413396619, 1227133514, -1227133515))
            self.assertEqual(self._build_and_run(asm), (expected, 0))
        for name, wanted in (("s32", "idivl %ecx"), ("u32", "divl %ecx"), ("s8", "idivl %ecx"), ("u16", "divl %ecx"),
                             ("k32", "idivl %ecx")):
            body = self._function_asm(asm, name)
            self.assertIn(wanted, body, body)
            self.assertNotIn("divq", body, body)
        self.assertIn("idivq %rcx", self._function_asm(asm, "s64"))

    def test_loads_go_straight_into_registers(self) -> None:
        # MYLA-125: a value loaded for a temporary or variable in a register
        # isn't loaded into %rax first and moved
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "prog.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(REGISTER_SAMPLE)
            asm = self._emit_asm(path)
            self.assertEqual(self._build_and_run(asm), ("285\n610\n125\n", 0))
        # in the compiled functions (the runtime is written by hand)
        lines, routine = [], ""
        for line in asm.split("\n"):
            if re.match(r"^[A-Za-z_][\w$.]*:", line):
                routine = line
            elif routine.startswith("myla_"):
                lines.append(line.strip())
        pairs = [(a, b) for a, b in zip(lines, lines[1:])
                 if re.fullmatch(r"(movq|leaq) (.*), %rax", a)
                 and not re.search(r"%(r|e)?ax\b|%al\b", a.rsplit(",", 1)[0])
                 and re.fullmatch(r"movq %rax, %(rbx|r12|r13|r14|r15)", b)]
        self.assertEqual(pairs, [])

    @unittest.skipUnless(READS_X86, X86_REASON)
    def test_calls_in_tail_position_reuse_the_frame(self) -> None:
        # MYLA-126: a call whose result is returned at once jumps, so deep
        # recursion runs in constant stack (ten million frames would overflow
        # it), also between functions taking more or fewer arguments; a call
        # passing an address in the caller's frame, or followed by a drop,
        # stays a call
        source = (
            "struct P { a: int, b: int }\n"
            "fun count_down(n: int, acc: int64) -> int64 {\n"
            "    if n == 0 { return acc }\n"
            "    return count_down(n - 1, acc + (n as int64))\n"
            "}\n"
            "fun is_even(n: int) -> bool {\n"
            "    if n == 0 { return true }\n"
            "    return is_odd(n - 1)\n"
            "}\n"
            "fun is_odd(n: int) -> bool {\n"
            "    if n == 0 { return false }\n"
            "    return is_even(n - 1)\n"
            "}\n"
            "fun spread(n: int) -> int64 {\n"
            "    if n == 0 { return 0 }\n"
            "    return gather(n - 1, n, 2)\n"
            "}\n"
            "fun gather(n: int, a: int, b: int) -> int64 {\n"
            "    if n == 0 { return (a + b) as int64 }\n"
            "    return spread(n - 1)\n"
            "}\n"
            "fun sum(p: P) -> int { return p.a + p.b }\n"
            "fun via_local(x: int) -> int {\n"
            "    let p = P { a: x, b: 2 }\n"
            "    return sum(p)\n"
            "}\n"
            "fun label(n: int, s: str) -> str {\n"
            "    if n == 0 { return s }\n"
            "    let t = s + \"x\"\n"
            "    return label(n - 1, t)\n"
            "}\n"
            "fun main() {\n"
            "    print(count_down(10000000, 0))\n"
            "    print(is_even(1000001))\n"
            "    print(spread(10000001))\n"
            "    print(via_local(40))\n"
            "    print(label(3, \"a\"))\n"
            "    let f = count_down\n"
            "    print(f(10, 0))\n"
            "    let g = ((x: int) => x + 1) >> ((y: int) => y * 2)\n"
            "    print(g(3))\n"
            "}\n")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "prog.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(source)
            asm = self._emit_asm(path)
            self.assertEqual(self._build_and_run(asm), ("50000005000000\nfalse\n3\n42\naxxx\n55\n8\n", 0))
        self.assertLoops(asm, "count_down")
        self.assertIn("jmp myla_is_odd", self._function_asm(asm, "is_even"))
        self.assertIn("call myla_sum", self._function_asm(asm, "via_local"))
        self.assertIn("call myla_label", self._function_asm(asm, "label"))

    @unittest.skipUnless(READS_X86, X86_REASON)
    def test_tail_calls_hand_over_owned_arguments(self) -> None:
        # MYLA-127, MYLA-126: a parameter passed owned lets a call in tail
        # position take a value the caller owns, and the caller's other owners
        # are dropped before the jump, so a recursion threading a list runs in
        # constant stack (and the list isn't copied); an argument borrowed from
        # an owner dropped after the call keeps the call
        source = (
            "fun collect(n: int, acc: [int]) -> [int] {\n"
            "    if n == 0 { return acc }\n"
            "    var next = acc\n"
            "    next.push(n)\n"
            "    return collect(n - 1, next)\n"
            "}\n"
            "fun label(n: int, s: str) -> str {\n"
            "    if n == 0 { return s }\n"
            "    let t = s + \"x\"\n"
            "    return label(n - 1, t)\n"
            "}\n"
            "fun first_of(xs: [str]) -> str { return xs[0] }\n"
            "fun maybe(n: int) -> Option<[str]> {\n"
            "    if n > 0 { return Some([\"m\" + \"n\"]) }\n"
            "    return None\n"
            "}\n"
            "fun through_match(n: int) -> str {\n"
            "    match maybe(n) {\n"
            "        Some(rest) => { return first_of(rest) },\n"
            "        None => {},\n"
            "    }\n"
            "    return \"\"\n"
            "}\n"
            "fun borrowed(n: int) -> str {\n"
            "    let t = [\"a\" + \"b\"]\n"
            "    return first_of(t)\n"
            "}\n"
            "fun main() {\n"
            "    let xs = collect(1000000, [])\n"
            "    print(xs.len())\n"
            "    print(xs[999999])\n"
            "    print(label(3, \"q\" + \"r\"))\n"
            "    print(borrowed(1))\n"
            "    print(through_match(1))\n"
            "}\n")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "prog.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(source)
            asm = self._emit_asm(path)
            self.assertEqual(self._build_and_run(asm), ("1000000\n1\nqrxxx\nab\nmn\n", 0))
        self.assertLoops(asm, "collect")
        self.assertLoops(asm, "label")
        self.assertIn("call myla_first_of", self._function_asm(asm, "borrowed"))
        # `rest` borrows from the match's value, dropped after the call
        self.assertIn("call myla_first_of", self._function_asm(asm, "through_match"))

    @unittest.skipUnless(READS_X86, X86_REASON)
    def test_become_replaces_the_frame(self) -> None:
        # MYLA-128, D87: every `become` of the parity program jumps, so it runs
        # a million calls deep in the default stack (a `return` of the same
        # calls overflows it), and so it does built with -g
        from .test_compiler_parity import PROGRAMS
        source = (PROGRAMS["become_keeps_the_stack_flat"]
                  .replace("let deep = 20000", "let deep = 1000000")
                  .replace("0..1000 {", "0..1000000 {"))
        expected = ("1784293664\ntrue\ntrue\n3000000\n3000000\n2000000\n459109\n3\n"
                    "1000001\n1000000\n2999997\n2999997\n1000\nc\nabc\n42\n789\ndone\n")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "prog.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(source)
            asm = self._emit_asm(path)
            self.assertEqual(self._build_and_run(asm), (expected, 0))
            if target_flags():
                self.skipTest("-g and the code read are x86-64's (Language/Targets)")
            proc = subprocess.run([self._binary, path, "-g"], capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(self._build_and_run(proc.stdout), (expected, 0))
            ir = subprocess.run([self._binary, path, "--emit-ir"], capture_output=True, text=True).stdout
        self.assertLoops(asm, "count")
        self.assertLoops(asm, "Counter.run")
        self.assertLoops(asm, "Walker.walk")
        self.assertLoops(asm, "fib")
        self.assertLoops(asm, "label")
        self.assertIn("jmp *%r11", self._function_asm(asm, "spin"))
        self.assertIn("jmp *%r11", self._function_asm(asm, "via"))
        # the IR's text form: the call, then the terminator
        self.assertRegex(ir, r"call myla_count\(%t\d+, %t\d+\)\n  become\n")
        # MYLA-130: the list `total` passes on is handed over (read before
        # its drop, not retained), and a word already in place stays there
        total_ir = ir[ir.index("fun myla_total"):]
        total_ir = total_ir[:total_ir.index("\n}")]
        self.assertNotIn("retain", total_ir)
        self.assertIn("moved $0", total_ir)
        self.assertNotIn("popq 16(%rbp)", self._function_asm(asm, "fib"))

    @unittest.skipUnless(READS_X86, X86_REASON)
    def test_become_passes_aggregates_by_value(self) -> None:
        # MYLA-131, D88: the parity program a million deep, with and without
        # -g; the parameters a `become` hands an aggregate over to hold it in
        # their argument words; each step's copy is released (kept, the
        # strings would take more than 1 GiB)
        from .test_compiler_parity import PROGRAMS
        source = PROGRAMS["become_passes_aggregates_by_value"].replace("let deep = 20000", "let deep = 1000000")
        expected = ("counted 1000000\n3000000\nrs\n2\n1001\n1000\n3000000\n5\ntext!\n"
                    "1000004\n11\n10\n13\nk\n")
        leak = (
            "struct Named { name: str, steps: [int] }\n"
            "fun rename(t: Named, n: int) -> Named {\n"
            "    if n == 0 { return t }\n"
            "    become rename(Named { name: t.name + \"x\", steps: t.steps }, n - 1)\n"
            "}\n"
            "fun main() {\n"
            "    print(rename(Named { name: \"\", steps: [1] }, 50000).name.len())\n"
            "}\n")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "prog.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(source)
            asm = self._emit_asm(path)
            self.assertEqual(self._build_and_run(asm), (expected, 0))
            if target_flags():
                self.skipTest("-g and the code read are x86-64's (Language/Targets)")
            proc = subprocess.run([self._binary, path, "-g"], capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(self._build_and_run(proc.stdout), (expected, 0))
            ir = subprocess.run([self._binary, path, "--emit-ir"], capture_output=True, text=True).stdout
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(leak)
            out, code, peak = self._build_and_measure(self._emit_asm(path))
        self.assertEqual((out, code), ("50000\n", 0))
        self.assertLess(peak, 64)
        self.assertLoops(asm, "walk")
        self.assertRegex(ir, r"\$\d+ p: Pos \(argument 1, 16 bytes by value\)\n")
        self.assertRegex(ir, r"\$\d+ s: State \(argument 0, 16 bytes by value\) owns\n")

    @unittest.skipUnless(READS_X86, X86_REASON)
    def test_payload_free_enums_compare_tags(self) -> None:
        # MYLA-133: `==` on an enum without payloads whose `eq` is derived is
        # a compare of the tags, no call
        source = (
            "#derive(Eq)\nenum Light { Red, Green }\n"
            "#derive(Eq)\nenum Shape { Dot, Box(int) }\n"
            "fun red(l: Light) -> bool {\n    return l == Light.Red\n}\n"
            "fun dot(s: Shape) -> bool {\n    return s == Shape.Dot\n}\n"
            "fun main() {\n"
            "    print(red(Light.Red))\n    print(red(Light.Green))\n"
            "    print(dot(Shape.Dot))\n    print(dot(Shape.Box(1)))\n}\n")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "prog.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(source)
            asm = self._emit_asm(path)
            self.assertEqual(self._build_and_run(asm), ("true\nfalse\ntrue\nfalse\n", 0))
        self.assertNotIn("call myla_Light.eq", self._function_asm(asm, "red"))
        self.assertIn("call myla_Shape.eq", self._function_asm(asm, "dot"))

    @unittest.skipUnless(READS_X86, X86_REASON)
    def test_partial_application_thunks_jump(self) -> None:
        # MYLA-130: a partial application's thunk jumps to its function (or
        # through its function value), so a `become` through one runs in
        # constant stack too
        source = (
            "struct Machine { step: int, next: (Machine, int, int) -> int }\n"
            "struct Big { a: int, b: int, c: int }\n"
            "fun hop(k: int, m: Machine, n: int, acc: int) -> int {\n"
            "    if n == 0 { return acc }\n"
            "    become m.next(m, n - 1, acc + k)\n"
            "}\n"
            "fun weigh(big: Big, s: str, x: int) -> Big {\n"
            "    return Big { a: big.a + x, b: s.len(), c: big.c }\n"
            "}\n"
            "fun main() {\n"
            "    let m = Machine { step: 0, next: hop(3, _, _, _) }\n"
            "    print(m.next(m, 1000000, 0))\n"
            "    let w = weigh(Big { a: 1, b: 2, c: 3 }, \"ab\" + \"c\", _)\n"
            "    let r = w(4)\n"
            "    print(r.a + r.b + r.c)\n"
            "    let f = (a: int, b: int) => a * b\n"
            "    let g = f(_, 7)\n"
            "    print(g(6))\n"
            "}\n")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "prog.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(source)
            asm = self._emit_asm(path)
            self.assertEqual(self._build_and_run(asm), ("3000000\n11\n42\n", 0))
        self._x86_only()
        thunks = [line for line in asm.split("\n") if line.startswith("\tjmp myla_hop") or line == "\tjmp *%r11"]
        self.assertGreaterEqual(len(thunks), 2)
        self.assertNotIn("call myla_hop", asm)

    def _unsaved_callee_saved(self, asm: str) -> list:
        """The routines of `asm` writing %rbx or %r12-%r15 without saving it
        first (a push, or a store into the frame)."""
        names = {"rbx": ("%rbx", "%ebx", "%bx", "%bl")}
        for r in ("r12", "r13", "r14", "r15"):
            names[r] = tuple(f"%{r}{suffix}" for suffix in ("", "d", "w", "b"))
        bad, fn, kept = set(), None, set()
        for line in asm.split("\n"):
            if re.match(r"^[A-Za-z_][\w$.]*:", line):
                fn, kept = line.split(":")[0], set()
                continue
            s = line.strip()
            m = re.match(r"(?:pushq %(\w+)|movq %(\w+), -?\d+\(%rbp\))$", s)
            if m:
                kept.add(m.group(1) or m.group(2))
                continue
            if s.startswith(("popq", "push", "cmp", "test", "call", "j")):
                continue
            parts = s.split(None, 1)
            if len(parts) < 2:
                continue
            dest = parts[1].rsplit(",", 1)[-1].strip()
            for r, forms in names.items():
                if dest in forms and r not in kept:
                    bad.add((fn, r))
        return sorted(bad)

    def test_concurrency_programs_match_the_interpreter(self) -> None:
        """Every concurrency parity program (D89) and the actor programs,
        natively (D90, D91: tasks taking turns on one thread), print and exit
        as the Python interpreter does; a program without `async let` also
        with its async functions on frames (`--async-frames`)."""
        from .test_selfhost_interp import CONCURRENCY_PROGRAMS

        cases = dict(ACTOR_PROGRAMS)
        cases.update(CONCURRENCY_PROGRAMS)
        stdlib = STDLIB_ROOT
        for name, src in cases.items():
            modes = [()] if "async let" in src or "task." in src else [(), ("--async-frames",)]
            for flags in modes:
                with self.subTest(program=name, flags=flags), tempfile.TemporaryDirectory() as tmp:
                    path = os.path.join(tmp, name + ".my")
                    with open(path, "w", encoding="utf-8") as fh:
                        fh.write(src)
                    out, code, peak = self._build_and_measure(self._emit_asm(path, stdlib, flags))
                    want = _cli_oracle(path)
                    self.assertEqual((out, code), (want[0], want[2]))
                    # 200,000 actors made and released: their cells are reused
                    self.assertLess(peak, 64, f"{name}: peak {peak:.1f} MB")

    def test_deep_task_trees_and_awaits(self) -> None:
        """3,000 children through `task.all`, each calling an actor, and an
        async recursion 100,000 deep: every await is a tail call, so the
        stack stays flat, and the frames are freed as they end."""
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "deep.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(DEEP_TASKS)
            out, code, peak = self._build_and_measure(self._emit_asm(path, STDLIB_ROOT))
            self.assertEqual((out, code), ("8997000\n3000\n100000\n", 0))
            self.assertLess(peak, 64, f"peak {peak:.1f} MB")

    def test_actor_calls_from_outside_run_in_bounded_memory(self) -> None:
        """MYLA-576: a million calls of an actor's method from outside take
        no more memory than the first few. Each call moved a worker's ready
        queue a slot along its ring, so the ring's 8 MiB were touched in time
        (7.9 MB more resident after 10^6 calls on one worker); a queue
        emptied goes back to its ring's start. The program reads its own
        resident size (a peak through the harness counts its parent's
        memory before the exec); on wasm32 the ring is part of the linear
        memory from the start, whose peak is bounded. Three callers at once
        keep the queue from draining: a short queue that drifted is moved
        back to its ring's start (MYLA-791)."""
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "calls.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(ACTOR_CALLS)
            asm = self._emit_asm(path, STDLIB_ROOT)
            for threads in ("1", "4"):
                with self.subTest(workers=threads):
                    old = os.environ.get("MYLA_THREADS")
                    os.environ["MYLA_THREADS"] = threads
                    try:
                        out, code, peak = self._build_and_measure(asm)
                    finally:
                        if old is None:
                            del os.environ["MYLA_THREADS"]
                        else:
                            os.environ["MYLA_THREADS"] = old
                    total, grown, three, grown3 = out.split()
                    self.assertEqual((total, three, code), ("1000000", "1000000", 0))
                    if TEST_TARGET == "wasm32-wasi":
                        # (/proc there is Node's own)
                        self.assertLess(peak, 64, f"peak {peak:.1f} MB")
                    else:
                        self.assertLess(int(grown), 1024, f"{threads} workers: {grown} kB more resident")
                        self.assertLess(int(grown3), 1024, f"{threads} workers, 3 callers: {grown3} kB more resident")

    def test_deep_values_are_released_in_a_bounded_stack(self) -> None:
        """MYLA-389: a value nested 100,000 deep through an enum held in a
        list, a struct's list, recursive enums and a map is released without
        running out of stack, and its cells are reused (ten rounds in the
        memory of one); in tasks too, on several workers."""
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "deep.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(DEEP_RELEASE)
            out, code, peak = self._build_and_measure(self._emit_asm(path))
            self.assertEqual((out, code), ("2000040\n", 0))
            self.assertLess(peak, 64, f"peak {peak:.1f} MB")
            path = os.path.join(tmp, "tasks.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(DEEP_RELEASE_TASKS)
            out, code = self._build_and_run(self._emit_asm(path, STDLIB_ROOT))
            self.assertEqual((out, code), ("800044\n", 0))

    def test_child_failures_end_the_program_at_once(self) -> None:
        """A panic or `exit` in a child task ends the program at once: every
        other task stops at its next suspension point, then the failure is
        reported (D97; it used to wait for the parent's `await` or scope end,
        D89). On one thread the order is fixed: the self-hosted interpreter
        prints the same; the Python interpreter's threads may interleave."""
        stdlib = STDLIB_ROOT
        for name, (src, want_out, want_code, want_err) in CHILD_FAILURES.items():
            with self.subTest(program=name), tempfile.TemporaryDirectory() as tmp:
                path = os.path.join(tmp, name + ".my")
                with open(path, "w", encoding="utf-8") as fh:
                    fh.write(src)
                exe = os.path.join(tmp, name)
                with open(exe + ".s", "w", encoding="utf-8") as fh:
                    fh.write(self._emit_asm(path, stdlib))
                assemble(exe + ".s", exe)
                # one worker: the order the self-hosted interpreter has (D92,
                # D110)
                env = dict(os.environ, MYLA_THREADS="1")
                argv, bin_exe = run_argv(exe, exe)
                proc = subprocess.run(argv, executable=bin_exe, capture_output=True, text=True, timeout=60, env=env)
                self.assertEqual((proc.stdout, proc.returncode), (want_out, want_code))
                self.assertTrue(proc.stderr.startswith(want_err), proc.stderr)

    def test_tasks_on_any_number_of_workers(self) -> None:
        """The concurrency programs with child tasks print and exit alike on
        1 to 16 workers (D92), run several times each: tasks on other threads,
        actors entered from several at once, cells freed on another worker's
        heap, values copied deeply as they cross."""
        from .test_selfhost_interp import CONCURRENCY_PROGRAMS

        cases = {n: s for n, s in CONCURRENCY_PROGRAMS.items() if "async let" in s or "task." in s}
        cases["values_cross_deeply"] = ACTOR_PROGRAMS["values_cross_deeply"]
        cases["deep_task_trees"] = DEEP_TASKS
        cases["task_tree"] = TASK_TREE
        stdlib = STDLIB_ROOT
        for name, src in cases.items():
            with self.subTest(program=name), tempfile.TemporaryDirectory() as tmp:
                path = os.path.join(tmp, name + ".my")
                with open(path, "w", encoding="utf-8") as fh:
                    fh.write(src)
                exe = os.path.join(tmp, name)
                with open(exe + ".s", "w", encoding="utf-8") as fh:
                    fh.write(self._emit_asm(path, stdlib))
                assemble(exe + ".s", exe)
                argv, bin_exe = run_argv(exe, exe)
                want = None
                for workers in ["1", "2", "4", "8", "16"]:
                    for _ in range(4):
                        env = dict(os.environ, MYLA_THREADS=workers)
                        proc = subprocess.run(argv, executable=bin_exe, capture_output=True, text=True, timeout=60, env=env)
                        got = (proc.stdout, proc.returncode)
                        if want is None:
                            want = got
                        self.assertEqual(got, want, f"{workers} workers")

    def test_children_run_in_parallel(self) -> None:
        """Eight CPU-bound children on as many workers as CPUs: several of
        the process's threads did a share of the work, and they ended well
        before they do on one worker (D89 (3))."""
        if (os.cpu_count() or 1) < 2:
            self.skipTest("one CPU")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "par.my")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(PARALLEL_WORK)
            exe = os.path.join(tmp, "par" + EXE)
            with open(exe + ".s", "w", encoding="utf-8") as fh:
                fh.write(self._emit_asm(path, STDLIB_ROOT))
            assemble(exe + ".s", exe)
            many = dict(os.environ)
            many.pop("MYLA_THREADS", None)
            one = dict(os.environ, MYLA_THREADS="1")
            # a count, whatever the load: the CPU time of each of the
            # process's threads once the work is done (the program waits
            # for a line then); a tenth of it at least on two of them
            argv, bin_exe = run_argv(exe, exe, ["hold"])
            held = subprocess.Popen(argv, executable=bin_exe, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                    text=True, env=many)
            try:
                self.assertEqual(held.stdout.readline(), "1\n")
                ticks = _thread_cpu_times(held.pid)
            finally:
                held.stdin.close()
                held.wait(timeout=120)
            busy = [t for t in ticks if t * 10 >= sum(ticks)]
            self.assertGreaterEqual(len(busy), 2, f"the threads' CPU ticks: {sorted(ticks, reverse=True)}")
            if TEST_TARGET == "aarch64-linux":
                # (under qemu the times say little: its threads gave 1.3
                # CPUs to the 8 children where one worker took 3.6 s,
                # 2026-11-18 under load)
                return
            # its twin on one worker, the two run in turn, the best of three
            # each, less the time of each with no work (its start: under
            # Wine most of a run): a share of the CPU time beside the wall
            # time failed when a full run's other processes took the CPUs
            # (MYLA-745), while the children still ran on many workers
            runs = {"one": (one, []), "many": (many, []), "one0": (one, ["0"]), "many0": (many, ["0"])}
            walls: dict[str, list[float]] = {name: [] for name in runs}

            def work(name: str) -> float:
                return min(walls[name]) - min(walls[name + "0"])

            for _ in range(3):
                for name, (env, args) in runs.items():
                    proc = subprocess.run(
                        [sys.executable, "-I", "-S", "-c", _CPU_AND_WALL, *run_argv(exe, exe, args)[0]],
                        capture_output=True, text=True, env=env,
                    )
                    self.assertEqual(proc.stdout, "1\n")
                    walls[name].append(float(proc.stderr.split()[-1]))
                if work("one") > 1.5 * work("many"):
                    break
            self.assertGreater(work("one"), 1.5 * work("many"),
                               f"{work('many'):.2f} s on every worker, {work('one'):.2f} s on one, each less its "
                               f"start ({min(walls['many0']):.2f} s, {min(walls['one0']):.2f} s; best of "
                               f"{len(walls['one'])})")

    def test_parity_programs_match_the_oracle(self) -> None:
        from .test_compiler_parity import PINNED, PROGRAMS

        for name in PARITY_PROGRAMS:
            with self.subTest(program=name), tempfile.TemporaryDirectory() as tmp:
                if program_excuse(name):
                    self.skipTest(program_excuse(name))
                path = os.path.join(tmp, name + ".my")
                with open(path, "w", encoding="utf-8") as fh:
                    fh.write(PROGRAMS[name])
                got = self._build_and_run(self._emit_asm(path))
                self.assertEqual(got, (PINNED[name], 0) if name in PINNED else _oracle(path))



# Actors and concurrency natively (D89, D91, MYLA-138): one task so far, so
# async functions are ordinary ones; an actor is a handle to a cell holding its
# fields, shared by its copies and released with the last.
_ACTOR_COUNTER = ("actor Counter {\n    count: int,\n    log: [str],\n}\n"
                  "impl Counter {\n"
                  "    fun bump(var self, by: int) -> int {\n        self.count = self.count + by\n"
                  "        self.log.push(f\"+{by}\")\n        return self.count\n    }\n"
                  "    fun get(self) -> int {\n        return self.count\n    }\n"
                  "    fun entries(self) -> [str] {\n        return self.log\n    }\n}\n")
ACTOR_PROGRAMS = {
    "actor_handles_are_shared": _ACTOR_COUNTER + (
        "struct Holder { c: Counter, tag: str }\n"
        "async fun bump_all(cs: [Counter]) {\n    for c in cs {\n        let x = await c.bump(10)\n    }\n}\n"
        "#main\nasync fun main() {\n    let c = Counter { count: 0, log: [] }\n    let d = c\n"
        "    let h = Holder { c: d, tag: \"h\" }\n    let x = await h.c.bump(1)\n"
        "    await bump_all([c, d, h.c])\n    print(await c.get())\n"
        "    var es = await c.entries()\n    es.push(\"local\")\n    print(es.len())\n"
        "    print((await d.entries()).len())\n}\n"),
    "actors_are_released": _ACTOR_COUNTER + (
        "async fun churn(n: int) -> int {\n    var total = 0\n    var i = 0\n    while i < n {\n"
        "        let c = Counter { count: i, log: [\"start\"] }\n        let k = c\n"
        "        total = total + await k.bump(1) % 7\n        i = i + 1\n    }\n    return total\n}\n"
        "#main\nasync fun main() {\n    print(await churn(200000))\n}\n"),
    "actor_reentrancy_one_task": (
        "actor A {\n    n: int\n}\nactor B {\n    m: int\n}\n"
        "impl A {\n    async fun ping(self, b: B) -> int {\n        return await b.pong(self)\n    }\n"
        "    fun val(self) -> int {\n        return self.n\n    }\n}\n"
        "impl B {\n    async fun pong(self, a: A) -> int {\n        return await a.val() + self.m\n    }\n}\n"
        "#main\nasync fun main() {\n    let a = A { n: 1 }\n    let b = B { m: 2 }\n"
        "    print(await a.ping(b))\n    print(await a.ping(b) + await b.pong(a))\n}\n"),
    "recursive_actors": (
        "actor Node {\n    val: int,\n    next: Option<Node>,\n}\n"
        "impl Node {\n    async fun sum(self) -> int {\n        return match self.next {\n"
        "            Some(n) => self.val + await n.sum(),\n            None => self.val,\n        }\n    }\n"
        "    fun link(var self, n: Node) {\n        self.next = Some(n)\n    }\n}\n"
        "#main\nasync fun main() {\n    var head = Node { val: 0, next: None }\n    var i = 1\n"
        "    while i <= 20 {\n        let n = Node { val: i, next: Some(head) }\n        head = n\n        i = i + 1\n    }\n"
        "    print(await head.sum())\n    let tail = Node { val: 1000, next: None }\n    await tail.link(head)\n"
        "    print(await tail.sum())\n}\n"),
    # awaited `var self` methods on list elements and on a field's element
    # (MYLA-142): the element's index computed once, the method's final
    # `self` written back there; a copy of the list keeps its own (MYLA-143)
    "var_self_on_elements": 'struct Counter {\n    n: int,\n    log: [str],\n}\n\nimpl Counter {\n    async fun bump(var self, by: int) -> int {\n        self.n = self.n + by\n        self.log.push(f"+{by}")\n        return self.n\n    }\n}\n\nstruct Board {\n    rows: [Counter],\n}\n\n\nfun pick(i: int) -> int {\n    print(f"pick {i}")\n    return i\n}\n\n#main\nasync fun main() {\n    var cs = [Counter { n: 0, log: [] }, Counter { n: 10, log: [] }]\n    let a = await cs[1].bump(5)\n    let b = await cs[pick(0)].bump(2)\n    var i = 0\n    while i < 3 {\n        let c = await cs[i % 2].bump(1)\n        i = i + 1\n    }\n    var board = Board { rows: [Counter { n: 100, log: [] }] }\n    let d = await board.rows[0].bump(7)\n    let copy = cs\n    let e = await cs[0].bump(1000)\n    print(f"{a} {b} {d} {e}")\n    print(f"{cs[0].n} {cs[1].n} {cs[0].log.len()} {cs[1].log.len()} {board.rows[0].n} {copy[0].n}")\n}\n',
    # every kind of value crossing into children and actors and back (D92):
    # copied deeply where it crosses (lists, maps, strings, builders, a
    # boxed and a list-recursive enum, tuples, closures with captures), an
    # actor handle shared; what the children and the actor change never shows
    # in the parent
    "values_cross_deeply": 'import std.task as task\n\nenum Tree {\n    Leaf(str),\n    Node([Tree]),\n}\n\nenum Ex {\n    Num(int),\n    Neg(Ex),\n    Add(Ex, Ex),\n}\n\nfun eval(e: Ex) -> int {\n    return match e {\n        Ex.Num(n) => n,\n        Ex.Neg(x) => 0 - eval(x),\n        Ex.Add(a, b) => eval(a) + eval(b),\n    }\n}\n\nstruct Rec {\n    ex: Ex,\n    sb: StringBuilder,\n    name: str,\n    tags: [str],\n    scores: [str: int],\n    tree: Tree,\n    pair: (str, [int]),\n}\n\nactor Store {\n    items: [Rec],\n    names: [str: int],\n}\n\nimpl Store {\n    fun put(var self, r: Rec, extra: [str]) -> int {\n        self.items.push(r)\n        for e in extra {\n            self.names[e] = self.items.len()\n        }\n        return r.tags.len() + extra.len()\n    }\n    fun find(self, name: str) -> Rec {\n        var i = self.items.len() - 1\n        while i >= 0 {\n            if self.items[i].name == name {\n                return self.items[i]\n            }\n            i = i - 1\n        }\n        return self.items[0]\n    }\n    async fun summary(self, prefix: str) -> [str] {\n        var out: [str] = []\n        for r in self.items {\n            out.push(prefix + r.name)\n        }\n        return out\n    }\n    fun clear(var self) {\n        self.items = []\n    }\n}\n\nfun count(t: Tree) -> int {\n    return match t {\n        Tree.Leaf(s) => s.len(),\n        Tree.Node(ts) => {\n            var n = 0\n            for c in ts {\n                n = n + count(c)\n            }\n            n\n        },\n    }\n}\n\nfun make(i: int) -> Rec {\n    var scores: [str: int] = [:]\n    scores[f"s{i}"] = i\n    let tree = Tree.Node([Tree.Leaf(f"leaf{i}"), Tree.Node([Tree.Leaf("x"), Tree.Leaf(f"{i}")])])\n    var sb = StringBuilder()\n    sb.append(f"sb{i}")\n    return Rec { ex: Ex.Add(Ex.Num(i), Ex.Neg(Ex.Num(2))), sb: sb, name: f"rec{i}", tags: [f"t{i}", "u"], scores: scores, tree: tree, pair: (f"p{i}", [i, i + 1]) }\n}\n\nasync fun work(r: Rec, s: Store, f: (int) -> int) -> int {\n    let k = await s.put(r, r.tags)\n    let back = await s.find(r.name)\n    var sb = StringBuilder()\n    sb.append(back.name)\n    var bsb = back.sb\n    bsb.append("!")\n    let text = sb.build() + bsb.build()\n    return k + eval(back.ex) + count(back.tree) + text.len() + f(back.pair.1.len())\n}\n\n#main\nasync fun main() {\n    let s = Store { items: [], names: [:] }\n    var total = 0\n    var round = 0\n    while round < 300 {\n        let base = round * 3\n        let add = (x: int) => x + base\n        var r = make(round)\n        async let a = work(r, s, add)\n        r.name = "changed"\n        r.tags.push("parent")\n        async let b = work(make(round + 1), s, add)\n        var fs: [async () -> int] = []\n        for j in 0..3 {\n            let rj = make(j)\n            fs.push(async () => count(rj.tree) + rj.name.len())\n        }\n        let rs = await task.all(fs)\n        for x in rs {\n            total = total + x\n        }\n        total = total + await a + await b + r.tags.len()\n        let sm = await s.summary("> ")\n        var chars = 0\n        for line in sm {\n            chars = chars + line.len()\n        }\n        total = total + sm.len() * 1000 + chars\n        if round % 50 == 49 {\n            await s.clear()\n        }\n        round = round + 1\n    }\n    print(total)\n}\n',
    # an awaited `var self` method of a struct on a frame: its final `self`
    # goes back to the receiver, a variable or a field of one, releasing the
    # old value
    "var_self_write_back": (
        "struct Log { lines: [str], name: str }\n"
        "impl Log {\n    async fun add(var self, s: str) -> int {\n        self.lines.push(s)\n"
        "        self.name = self.name + \".\"\n        return self.lines.len()\n    }\n"
        "    async fun reset(var self) {\n        self.lines = []\n    }\n}\n"
        "struct Box { log: Log, n: int }\n"
        "async fun run() -> int {\n    var b = Box { log: Log { lines: [], name: \"x\" }, n: 0 }\n"
        "    var total = 0\n    var i = 0\n    while i < 20000 {\n"
        "        let k = await b.log.add(f\"line {i}\")\n        total = total + k\n"
        "        if k == 50 { await b.log.reset() }\n        i = i + 1\n    }\n"
        "    var l = Log { lines: [\"a\"], name: \"y\" }\n    let m = await l.add(\"b\")\n"
        "    print(f\"{m} {l.lines.len()} {l.name.len()} {b.log.lines.len()} {b.log.name.len()}\")\n"
        "    return total\n}\n"
        "#main\nasync fun main() {\n    print(await run())\n}\n"),
}


_HELD_COUNTER = ("actor C { n: int }\nimpl C {\n    fun bump(var self) -> int {\n"
                 "        self.n = self.n + 1\n        return self.n\n    }\n}\n")
# (program, stdout, exit code, the start of stderr)
CHILD_FAILURES = {
    # main stops at its next call of the actor, before `await b` (D97)
    "held_panic": (_HELD_COUNTER + (
        "async fun boom(c: C) -> int {\n    let x = await c.bump()\n    panic(\"boom\")\n    return 0\n}\n"
        "async fun fine(c: C) -> int {\n    return await c.bump() * 10\n}\n"
        "#main\nasync fun main() {\n    let c = C { n: 0 }\n    async let a = boom(c)\n    async let b = fine(c)\n"
        "    var i = 0\n    while i < 5 {\n        print(await c.bump())\n        i = i + 1\n    }\n"
        "    print(await b)\n    print(\"before a\")\n    print(await a)\n    print(\"never\")\n}\n"),
        "1\n", 1, "runtime error: boom\n"),
    # a grandchild's `exit` ends the program before main is done counting
    # (depth first, D110: main's second count yields to `inner`, which ends,
    # then to `leave`; oldest first main printed 3 before `leave` went on)
    "held_exit": ("from std.process import exit\n" + _HELD_COUNTER + (
        "async fun leave(c: C) {\n    let x = await c.bump()\n    exit(4)\n}\n"
        "async fun inner(c: C) -> int {\n    async let l = leave(c)\n    let y = await c.bump()\n"
        "    print(\"inner goes on\")\n    return y\n}\n"
        "#main\nasync fun main() {\n    let c = C { n: 0 }\n    async let a = inner(c)\n"
        "    for i in 0..4 {\n        print(await c.bump())\n    }\n    print(\"waiting\")\n"
        "    print(await a)\n    print(\"never\")\n}\n"),
        "1\ninner goes on\n", 4, ""),
    # children of synchronous calls are tasks too: they run when the parent
    # waits, here at its `await`, which their failure stops
    "held_sync_child": (
        "fun noisy(i: int) -> int {\n    print(f\"noisy {i}\")\n    return i * 2\n}\n"
        "fun pick(xs: [int], i: int) -> int {\n    return xs[i]\n}\n"
        "#main\nasync fun main() {\n    async let a = noisy(1)\n    print(\"parent\")\n    print(await a)\n"
        "    async let b = pick([1, 2], 5)\n    print(\"between\")\n    print(await b)\n}\n",
        "parent\nnoisy 1\n2\nbetween\n", 1, "runtime error: list index 5 out of bounds (len 2)\n"),
    # an out-of-bounds index in a child that is never awaited: its scope's end
    "held_trap": (
        "async fun pick(xs: [int], i: int) -> int {\n    return xs[i]\n}\n"
        "#main\nasync fun main() {\n    if true {\n        async let a = pick([1, 2], 5)\n"
        "        print(\"in scope\")\n    }\n    print(\"never\")\n}\n",
        "in scope\n", 1, "runtime error: list index 5 out of bounds (len 2)\n"),
}


# A binary tree of 4,096 small child tasks: workers steal the oldest frames,
# the biggest pieces of the tree (MYLA-140).
TASK_TREE = """\
fun work(n: int) -> int {
    var x = n
    var i = 0
    while i < 200 {
        x = (x * 17 + 5) % 1009
        i = i + 1
    }
    return x
}

async fun tree(depth: int, n: int) -> int {
    if depth == 0 {
        return work(n)
    }
    async let a = tree(depth - 1, n * 2)
    async let b = tree(depth - 1, n * 2 + 1)
    return (await a + await b) % 1000003
}

#main
async fun main() {
    print(await tree(12, 1))
}
"""

# Eight children each crunching numbers for a while; prints 1 when the results
# agree with one another.
PARALLEL_WORK = """\
import std.task as task
from std.process import args
from std.io import stdin

fun crunch(seed: int64, n: int) -> int64 {
    var x: int64 = seed
    var acc: int64 = 0
    var i = 0
    while i < n {
        x = (x * 48271) % 2147483647
        acc = (acc + x % 7) % 1000000007
        i = i + 1
    }
    return acc - acc + 1
}

#main
async fun main() {
    // (`0`: no work, the start and the tasks alone; `hold`: the work, then
    // a line of the input waited for, while the test looks at the threads)
    let a = args()
    let n = if a.len() > 1 && a[1] == "0" { 0 } else { 15000000 }
    var fs: [async () -> int64] = []
    for k in 0..8 {
        let seed: int64 = (k + 1) as int64
        fs.push(async () => crunch(seed, n))
    }
    var ones: int64 = 0
    for r in await task.all(fs) {
        ones = ones + r
    }
    print(ones / 8)
    if a.len() > 1 && a[1] == "hold" {
        var r = stdin()
        let line = r.read_line()
    }
}
"""

# The program's CPU time (user and system; -1 on Windows, which has no
# getrusage) and wall time, on stderr.
_CPU_AND_WALL = (
    "import subprocess, sys, time\n"
    "t = time.time()\n"
    "p = subprocess.run(sys.argv[1:], capture_output=True, text=True)\n"
    "wall = time.time() - t\n"
    "try:\n"
    "    import resource\n"
    "    u = resource.getrusage(resource.RUSAGE_CHILDREN)\n"
    "    cpu = u.ru_utime + u.ru_stime\n"
    "except ImportError:\n"
    "    cpu = -1\n"
    "sys.stdout.write(p.stdout)\n"
    "sys.stderr.write(f'{cpu} {wall}')\n"
)


def _thread_cpu_times(pid: int) -> list[int]:
    """The CPU time (user and system) each thread of the process `pid` has
    used so far, in the system's units: Linux's /proc clock ticks, or on
    Windows (MYLA-926) GetThreadTimes' 100 ns of each thread a snapshot of
    the system's threads names the process's."""
    if not ON_WINDOWS:
        ticks = []
        for tid in os.listdir(f"/proc/{pid}/task"):
            try:
                with open(f"/proc/{pid}/task/{tid}/stat", encoding="ascii") as fh:
                    fields = fh.read().rsplit(")", 1)[1].split()
            except OSError:
                continue
            ticks.append(int(fields[11]) + int(fields[12]))
        return ticks
    import ctypes
    from ctypes import wintypes

    class ThreadEntry(ctypes.Structure):   # THREADENTRY32
        _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD), ("th32ThreadID", wintypes.DWORD),
                    ("th32OwnerProcessID", wintypes.DWORD), ("tpBasePri", wintypes.LONG),
                    ("tpDeltaPri", wintypes.LONG), ("dwFlags", wintypes.DWORD)]

    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    k32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
    k32.Thread32First.argtypes = k32.Thread32Next.argtypes = [wintypes.HANDLE, ctypes.POINTER(ThreadEntry)]
    k32.OpenThread.restype = wintypes.HANDLE
    k32.OpenThread.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    k32.GetThreadTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
    k32.CloseHandle.argtypes = [wintypes.HANDLE]
    snap = k32.CreateToolhelp32Snapshot(0x4, 0)           # TH32CS_SNAPTHREAD
    if snap is None or snap == wintypes.HANDLE(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    times = []
    try:
        entry = ThreadEntry()
        entry.dwSize = ctypes.sizeof(entry)
        more = k32.Thread32First(snap, ctypes.byref(entry))
        while more:
            if entry.th32OwnerProcessID == pid:
                thread = k32.OpenThread(0x0800, False, entry.th32ThreadID)   # THREAD_QUERY_LIMITED_INFORMATION
                if thread:
                    ft = [wintypes.FILETIME() for _ in range(4)]          # created, exited, kernel, user
                    if k32.GetThreadTimes(thread, *(ctypes.byref(t) for t in ft)):
                        times.append(sum(t.dwHighDateTime << 32 | t.dwLowDateTime for t in ft[2:]))
                    k32.CloseHandle(thread)
            more = k32.Thread32Next(snap, ctypes.byref(entry))
    finally:
        k32.CloseHandle(snap)
    return times


DEEP_TASKS = """\
import std.task as task

actor Counter {
    count: int
}

impl Counter {
    fun add(var self, n: int) -> int {
        self.count = self.count + 1
        return self.count
    }
    fun get(self) -> int {
        return self.count
    }
}

async fun work(c: Counter, i: int) -> int {
    let x = await c.add(i)
    return i * 2
}

async fun down(n: int) -> int {
    if n == 0 {
        return 0
    }
    return 1 + await down(n - 1)
}

#main
async fun main() {
    let c = Counter { count: 0 }
    var fs: [async () -> int] = []
    for i in 0..3000 {
        fs.push(async () => await work(c, i))
    }
    let rs = await task.all(fs)
    var sum = 0
    for r in rs {
        sum = sum + r
    }
    print(sum)
    print(await c.get())
    print(await down(100000))
}
"""


# MYLA-576: a million calls of an actor's method from outside, in one task,
# and the resident size they added in kB (-1 without /proc/self/status)
ACTOR_CALLS = """\
import std.fs as fs
import std.num as num

fun resident_kb() -> int {
    return match fs.read_to_string("/proc/self/status") {
        Ok(s) => {
            var kb = -1
            for l in s.lines() {
                if l.starts_with("VmRSS:") {
                    kb = num.parse_int(l[6:].trim().split(" ")[0]).unwrap_or(-1) as int
                }
            }
            kb
        }
        Err(e) => -1
    }
}

actor Box {
    n: int,
}

impl Box {
    fun get(self) -> int {
        return self.n
    }
}

async fun calls(b: Box, n: int) -> int {
    var t = 0
    for i in 0..n {
        t += await b.get()
    }
    return t
}

#main
async fun main() {
    let b = Box { n: 1 }
    async let first = calls(b, 1000)
    var t = await first
    let before = resident_kb()
    for i in 0..999000 {
        t += await b.get()
    }
    let after = resident_kb()
    print(t)
    print(if before < 0 || after < 0 { -1 } else { after - before })
    // three callers at once: the queue never drains (MYLA-791)
    async let x = calls(b, 333000)
    async let y = calls(b, 333000)
    async let z = calls(b, 334000)
    let three = await x + await y + await z
    let after3 = resident_kb()
    print(three)
    print(if after < 0 || after3 < 0 { -1 } else { after3 - after })
}
"""


# MYLA-389: values nested 100,000 deep, released ten times over; the
# release of a type that can nest itself defers past a depth, so the stack
# stays bounded on every target (wasm32's engine stack ran out at 1,840
# levels of the `Node` path, 3,911 of `Box`'s), and the cells are reused
DEEP_RELEASE = """\
// MYLA-389: values nested 100,000 deep released in a bounded stack, many
// times over, their memory reused: through an enum held inline in a list,
// a struct's list, recursive enums and a map
enum Node { Elem(El), Text(str) }
struct El { name: str, kids: [Node] }
struct Box { kids: [Box] }
enum Chain { Link(int, Chain), End }
enum Tree { Leaf, Fork(Pair) }
struct Pair { v: int, l: Tree, r: Tree }
struct Dir { files: [str: Dir] }

fun nest(n: int) -> El {
    var b = El { name: "a", kids: [Node.Text("x")] }
    for k in 0..n { b = El { name: "a", kids: [Node.Text("t"), Node.Elem(b)] } }
    return b
}

fun boxes(n: int) -> Box {
    var b = Box { kids: [] }
    for k in 0..n { b = Box { kids: [b, Box { kids: [] }] } }
    return b
}

fun chain(n: int) -> Chain {
    var c = Chain.End
    for k in 0..n { c = Chain.Link(k, c) }
    return c
}

fun lefts(n: int) -> Tree {
    var t = Tree.Leaf
    for k in 0..n { t = Tree.Fork(Pair { v: k, l: t, r: Tree.Leaf }) }
    return t
}

fun dirs(n: int) -> Dir {
    var d = Dir { files: [:] }
    for k in 0..n { d = Dir { files: ["sub": d, "leaf": Dir { files: [:] }] } }
    return d
}

fun main() {
    var total = 0
    for round in 0..10 {
        let e = nest(100000)
        total += e.kids.len()
        let b = boxes(100000)
        total += b.kids.len()
        match chain(100000) {
            Link(v, rest) => { total += v }
            End => {}
        }
        match lefts(100000) {
            Fork(p) => { total += p.v }
            Leaf => {}
        }
        total += dirs(20000).files.len()
    }
    print(total)
}
"""

# MYLA-389: the same released on the workers' 8 MiB stacks, each worker
# deferring on its own (`__drop_depth`, `__drop_defer` in its block)
DEEP_RELEASE_TASKS = """\
import std.task as task

enum Node { Elem(El), Text(str) }
struct El { name: str, kids: [Node] }

fun nest(n: int) -> El {
    var b = El { name: "a", kids: [Node.Text("x")] }
    for k in 0..n { b = El { name: "a", kids: [Node.Text("t"), Node.Elem(b)] } }
    return b
}

async fun grow(n: int) -> int {
    await task.yield()
    let e = nest(n)
    await task.yield()
    return e.kids.len() + n
}

#main
async fun main() {
    var fs: [async () -> int] = []
    for i in 0..8 { fs.push(async () => await grow(100000 + i)) }
    let rs = await task.all(fs)
    var t = 0
    for r in rs { t += r }
    print(t)
}
"""


IR_SAMPLE = """\
fun scale(x: int32, by: int32) -> int32 {
    if x > 100 {
        return x
    }
    return x * by
}

fun main() {
    print(scale(7, 6))
}
"""

IR_SAMPLE_TEXT = """\
fun myla_scale -> int32 {
  $0 x: int32 (argument 0)
  $1 by: int32 (argument 1)
L0:
  bind x $0
  bind by $1
  scope open
  loc 2 5
  %t0 = load $0
  %t1 = const int32 100
  %t2 = cmp > int32 %t0, %t1
  br %t2, L1, L2
L1:
  scope open
  loc 3 9
  %t3 = load $0
  ret %t3
L3:
  scope close
  jmp L2
L2:
  loc 5 5
  %t4 = load $0
  %t5 = load $1
  %t6 = * int32 %t4, %t5 @5:14
  ret %t6
L4:
  scope close
  ret
}
"""


if __name__ == "__main__":
    unittest.main()

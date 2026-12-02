---
id: MYLA-181
title: "One builtin table for the self-hosted checker, interpreter and lowering"
type: improvement
status: in-progress
priority: medium
labels: [architecture, builtins]
---
Found by the October 2026 review of the whole project ([[Project/Review-2026-10]]). Every builtin is dispatched by name in three separate switch statements (`_infer_call` in `src/myla/types.py`, 311 lines; `_eval_call` in `src/myla/interpreter.py`; `_gen_call` in `src/myla/compiler/codegen_x86.py`) plus `_BUILTIN_FUNCS`; adding `__getcwd` touched four Python files and the self-hosted compiler. The checker's annotations on AST nodes are dynamic attributes read with `getattr(node, "x", None)` at about 90 sites, so a missing one silently becomes `None`, which is how [[MYLA-174]] stayed hidden. Both matter before an LLVM backend ([[MYLA-160]]) adds a fourth consumer.

- [x] ~~A table `name → (signature check, interpreter, code generator)` or a `Builtin` enum, used by all three~~ — no longer applies: the Python toolchain is gone (D101, [[MYLA-219]])
- [x] ~~Every checker annotation declared on its dataclass with a default, the `getattr` idiom gone~~ — no longer applies, for the same reason
- [ ] The same shape considered for [[selfhost/checker.my]], [[selfhost/interp.my]] and [[selfhost/lower.my]] (`eval_name_call` is an if-chain on names)

D101 ([[MYLA-201]]) freezes the Python toolchain and removes it ([[MYLA-219]]), so the first two items are moot; what is left is the third, for the self-hosted checker, interpreter and lowering, before new backends ([[MYLA-62]]).

## Where things stand (2026-11-04)

What is left is the self-hosted side. A builtin is still added in three if-chains on its name: [[selfhost/checker.my]], [[selfhost/interp.my]] (`eval_name_call`) and [[selfhost/lower.my]]. Two more consumers came with the backends: each one recognises the lowering's runtime operations by name (`Inst.Rt`, 19 names), and [[MYLA-264]] turns those into a typed intrinsic. One table for the builtins — name, signature, interpreter, lowering to an intrinsic or a call — fits beside that.

- [ ] A builtin table (or a `Builtin` enum) used by the self-hosted checker, interpreter and lowering, the lowering producing [[MYLA-264]]'s typed intrinsics

*Historical paths ([[MYLA-800]]): the `src/myla/` and `tests/unit/` files this task names were the Python toolchain's, removed by D101 ([[MYLA-219]]); the tag `python-toolchain-final` keeps them.*

## Design (round 8, wave 2, lane K, 2026-12-02)

**Measured at 60d4b8e6, before any change.** 155 builtin names (17 functions and methods, 4 wrapping methods, 134 `__` primitives). Each is named as a string in 5.29 functions of `checker.my`, `interp.my`, `lower.my` and `codegen.my` on average (820 places), and is a member of 2.79 lists that only say *what* it is (432 entries: `is_builtin_func`, the family predicates `is_raw_memory_primitive` / `is_platform_primitive` / `is_net_primitive` / `is_lot_primitive` / `is_term_primitive` / `is_notify_primitive` / `is_wrapping_method`, `builtin_method_name`, `builtin_func_names`, the interpreter's `builtin_codes` and `primitive_group`, the lowering's `is_builtin_call_name` and `myla_runtime_function`); a primitive is in at least two, the checker's and the interpreter's, and `__stat` in five. The checker's `is_builtin_func` compares a name with up to 155 strings, and costs 585,766 instructions of a hello world's `myla check` (2.6 %, callgrind); its family predicates another 330,000. `myla check` of a hello world: 22,547,575 instructions; `myla run`: 23,897,168 (bounds 23,500,000 and 25,300,000, `tests.burn.test_check_cost`).

**The table.** `selfhost/builtins.my` holds every builtin once: `builtin_codes()`, a map from the name to a *code* (an `int32`), and the codes as constants. The interpreter has worked from such a map since [[MYLA-605]]; it moves out of `interp.my` and becomes everybody's. A code names either one builtin (`B_PRINT`, `B_STAT`) or a family whose members one function implements (`G_RAW_MEMORY`, `G_NET`, `G_LOT`, `G_TERM`, `G_NOTIFY`, `G_WRAPPING`); everything else about a builtin is a function of its code in `builtins.my`: its family (`is_raw_memory_code`, `is_platform_code`, `is_net_code`, `is_term_code`, `is_notify_code`, `is_wrapping_code`), whether it is a method too (`is_method_code`), whether only the standard library may call it (the `__` primitives). The map is built once, by `new_checker` (`Checker.bcodes`), and shared, not rebuilt, by the interpreter (`new_interp`) and the code generator (`new_codegen`): a lookup is one hash of the name instead of a walk through the lists, so the table makes `check` cheaper, not dearer.

A record per builtin with its signature was considered and not done: the signatures are not data. `print` takes a printable type or one with `Format`, `push` a list's element or a builder's piece, `format` a format string and its holes, `__rt_get` a constant string, and each has messages the error corpus pins; they stay the checker's code, reached by the name inside the builtin's branch. So do the interpreter's implementations (`net_primitive`, `term_primitive`, … dispatch on the name inside their family) and the lowering's (an `Intr`, a `Global`, a call of std.rt's function). What the table removes is the *membership* lists: the question "is this a builtin, and of which kind" gets one answer in one place, and a new primitive is one line in `builtin_codes()` plus its typing, its two implementations and std.rt's function.

**Order of migration**, each step its own commit with the fixed point, `check-seed.sh` and the suites: (1) `builtins.my` with the interpreter's table moved into it; (2) the checker's `is_builtin_func` and the family predicates answered from `Checker.bcodes`; (3) the interpreter's `primitive_group` fallback and its own copies gone; (4) the lowering's `is_builtin_call_name` and the builtin part of `myla_runtime_function` from the code; (5) the checker's chain of builtin branches in `infer_call` entered only for a builtin's code.

Proposed decision (lane K's number):

| D346 | 2026-12-02 | **The builtins are one table** (`selfhost/builtins.my`): a builtin's name maps to a code, and what kind of builtin it is (family, method, std-only, lowered as std.rt's function) is a function of that code; the checker builds the map once and the interpreter and the code generator share it. Each builtin's typing and its two implementations stay code of their own runner, reached by the code or the name within it. | A new builtin or primitive was a line in up to six lists of names (2.79 on average) that had to agree, and the checker's `is_builtin_func` walked 155 strings for every name it asked about; signatures can't be data without a second type language, and the messages are pinned |

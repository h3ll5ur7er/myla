# Notes on the language

What [[Architecture/Reference-notes]] describes, for the pages named below.

[TOC]

## Language

From [[Language]].

**Language**

- The reference for Myla (version 1.0). These pages and the decisions on [[Project/Decisions]] define the language; the self-hosted toolchain implements it, and where it behaves differently, the difference is a bug ([[Project/Known-issues]]). Until November 2026 the Python toolchain was the language's definition (D71, replaced by D101), and the tests still compare with its recorded answers ([[Development/Testing]]).

**Design in brief**

- **Statically typed, explicitly sized.** Integers are `int8` … `int64` and `uint8` … `uint64`, with `int` an alias for `int32`. There is no implicit conversion between numeric types; arithmetic that overflows the type's width is a runtime error where programs are run and tested, and wraps in a plain build (D175; `x.wrapping_add(y)` wraps everywhere). Use `as` to convert.
- **Newlines end statements.** A `;` may replace that line break to put several statements on one line (D61). Blocks use braces; indentation doesn't matter.

**Pages**

- [[Language/UI-library]]: `lib/ui`, the declarative UI framework beside the standard library: views, modifiers, controls, bindings, themes, the app loop, the test driver; the `view` declaration with its `state`, action blocks and `$` bindings (D419 to D426)
- [[Language/Concurrency]]: D89 to D97, D107, D110, D124: `async`/`await`, `async let`, actors, `std.task` (`all`, `cancel`, `yield`, `sleep`, `timeout`), the scheduling order

## Lexical structure

From [[Language/Lexical-structure]].

**Lexical structure**

- How source text becomes tokens. The lexer is [[selfhost/lexer.my]]; token kinds and keywords are in [[selfhost/tokens.my]].

**Whitespace, newlines, semicolons and comments**

- A **`;`** may stand for that newline (D61): between the statements of a block, between top-level declarations, between the methods of an `impl` or a trait, and after a bare `return`. A run of `;` and newlines is one separator, so a trailing `;` is harmless. Line breaks stay the normal style; `;` is for short code that reads better on one line. Anywhere else, including between call arguments, list elements, struct fields and match arms, `;` is a syntax error.
- A statement goes on across a line break (D104 (3), [[MYLA-224]]):
- after a line that ends with `=`, `=>`, `->` or a `,` outside brackets, none of which can end a statement (D315, [[MYLA-589]]): `let x =⏎ long()`, `(x) =>⏎ body`, `.Red =>⏎ 1`, `fun f() ->⏎ int`, `return a,⏎ b`, `from m import a,⏎ b`;
- before a line that starts with `.` and a name or a tuple's index (a method chain: `xs⏎ .map(f)⏎ .len()`), or with a binary operator that can't begin an expression: `+ * / % && || == != < <= << > >= >> & | ^ |>` or `as` (D315, [[MYLA-589]]). Blank lines and comments may stand between the two lines.
- A line that starts with `-`, `!`, `(`, `[`, `..` or a compound assignment (`+=`) still starts a new statement: `- 2` is an expression of its own, so **`let x = 1⏎ - 2` leaves `x == 1`**; put a `-` at the end of the line. The checker warns of such a line (`warning: a line that starts with '-' is a statement of its own: …`, [[MYLA-994]]): a statement that is a unary `-` alone, right after a line that ends in a value, indented deeper than it. A line after `{` or `;` starts a statement whatever it starts with. A line inside brackets that starts with a word only a statement or declaration starts (`let`, `return`, `fun`, `while`, `for`, …) ends the bracket that was never closed, so a missing `)` gives one error and the parser goes on; so does a line held open by any of the rules above, and after a trailing `,` also a line that starts with `async` or an attribute (`from m import a,⏎ async fun main()`).
- A trailing comma may follow the last element of every comma-separated list (D104 (4), [[MYLA-225]]): call and attribute arguments, the parameters of functions, methods and lambdas, list, map and tuple literals, struct fields and literals, enum variants and their payloads, generic arguments and parameters, tuple and function types, patterns and import lists. A one-element tuple needs its comma: `(1,)` is a tuple, `(1)` the number in parentheses, and `()` the unit value ([[Language/Types]], D138).

**Identifiers and keywords**

- An identifier follows Unicode's identifier syntax: it starts with `_` or an XID_Start character (a letter of any script, or a letter number such as `Ⅻ`) and continues with XID_Continue characters (those, digits of any script, combining marks such as the accent in a decomposed `é`, `_` and a few others such as `·`): `größe`, `π`, `日本`. Identifiers aren't normalized, so a precomposed and a decomposed `é` make different names. Keywords and number literals stay ASCII (`١` is no digit of a literal). The lexer uses a generated table (`selfhost/unicode.my`, written by `scripts/gen_unicode_tables.py`, D72). They are case-sensitive. By convention types are `PascalCase` and everything else `snake_case`. Names starting with `__myla_` are the toolchain's, for the code it generates (D399, [[MYLA-1485]]): a program can't declare a function, method, type, trait or constant so named (`cannot declare '__myla_eq_0': names starting with '__myla_' are the toolchain's`), as the native test harness's helpers have such names and reach every field ([[Language/Modules#private-fields-and-methods]]).
- `defer`, `priv`, `view`, `state`, `body`, `key` and `action` are *soft* keywords: identifiers the parser takes as the keyword only in their place, `defer` before a statement's block (D135), `priv` before a field's name or a method's `fun` (D395, [[Language/Modules#private-fields-and-methods]]), `view` before a declaration's name and `(`, `state`, `body` and `key` among a view's members (D419, D422), `action` before a block (D421, [[Language/UI-library#state-that-belongs-to-a-view]]), so `let defer = 1`, `let priv = 2` and `let state = view.body` are still names. `$` is a token of its own, before a view's state field (`$draft`, D424).
- The list is the grammar description's `@keywords` ([[grammar/myla.ebnf]]), which the lexer's lists in [[selfhost/tokens.my]] follow, checked both ways by the grammar tool and `test_grammar` ([[MYLA-583]], D337). A new hard keyword is added there on purpose, with what it costs: every program that uses the word as a name stops parsing, so the repository's own uses are renamed first; a word that can't take that cost is soft (`@soft`, `soft_keywords()`). The steps are in `tests/burn/test_grammar.py`'s docstring.

**Integer literals**

- There are no negative literals: `-5` is unary minus applied to `5`, but a negated literal is checked as the value it denotes: `-128i8` and `let a: int8 = -128` work, `128i8` and `let b: uint8 = -1` are type errors, and so is `let c: uint8 = -'a'` (a char literal where an integer is expected is its code, so `-'a'` is -97; [[MYLA-417]], [[MYLA-544]]).
- An unsuffixed literal takes the integer type its context expects (an annotation, a parameter, the other operand on either side, `5000000000 + big` and `-1 + big` as `big + 5000000000` with `big: int64`, a range's other bound, another arm of an `if` or a `match`), defaulting to `int`. It must fit that type, or it is a type error ([[MYLA-544]]). One that doesn't fit `int` waits for that type, in either arm: `if c { big } else { 5000000000 }` and `match c { true => -5000000000, false => big }` are `int64`s ([[MYLA-609]]). A literal *pattern* is checked as the value it denotes, so `128` or `-1` can't match an `int8` or `uint8` ([[MYLA-7]]).

**Float literals**

- A decimal number with a fraction (`1.5`), an exponent (`2e10`, `1.5e-3`) or a float suffix (`2f32`, `0.1f64`) is a float. Hex, binary and octal literals are always integers. `2..10` stays a range and `t.0` a tuple index, because a fraction needs a digit after the dot; a number right after a `.` is always a tuple index, with no fraction or exponent, so `v.0.0` is two of them ([[MYLA-545]]).
- An unsuffixed float literal takes the float type its context expects, defaulting to `float64` (the `float` alias, D102; it was `float32` until November 2026, D19).

**Character literals**

- A character literal has type `char`, except that an **ASCII** literal also fits an integer type when one is expected, so byte comparisons read naturally: `s[i] == 'a'` compares a `uint8` with 97 (D42).

**String literals**

- `"…"` with the escapes characters take (D72): `\n`, `\t`, `\r`, `\0`, `\\`, `\"`, `\'` and `\u{…}`, so `"\r\n"` is a protocol's line ending and `"\u{20AC}"` is `€` (stored as its UTF-8 bytes). A `\u{…}` naming a surrogate or a value above `10FFFF` is a lex error, as in a character. A string can't span lines.

**Interpolated strings**

- The lexer rewrites an f-string into a call `format("… {} …", expr, …)`: each hole is cut out by counting braces (skipping nested string and char literals) and lexed again as an expression. So holes accept any expression, and the checker treats the result exactly like `format` ([[Language/Collections-and-strings]]). F-strings are single-line, an empty hole `{}` is an error, and a hole may carry a format spec after a colon, `{x:>8.3}` (D139, [[Language/Collections-and-strings]]). Their text takes the escapes of strings; an escaped brace such as `\u{7B}` is text, not a hole.

**Operators and punctuation**

- `<<` and `>>` are not tokens. The parser reads two `<` or two `>` tokens that touch (no space between them) as a shift, so that nested generics such as `Option<List<int>>` close normally (D44). Consequently `a > > b` is not a shift. `>=` is one token, but where it would close type arguments (`let x: Option<int>= None`) the parser splits it into `>` and `=` ([[MYLA-15]]).

## Types

From [[Language/Types]].

**Types**

- Every expression has a type known before the program runs. Types are resolved by the checker in [[selfhost/checker.my]] (the enum `Type` at the top of the file).

**Scalars**

- `int8` `int16` `int32` `int64`: two's-complement signed: Overflow is an error where it is checked, else it wraps at the width (D175)
- `uint8` `uint16` `uint32` `uint64`: unsigned: Overflow is an error where it is checked, else it wraps modulo 2^width (D175); printed without sign
- `float32` `float64`: IEEE-754: `float` is an alias of `float64`, the default for float literals (D102)
- A function without `-> T` returns the unit value `()` (D140, see the unit type below): there is no separate `void`.

**Tuples**

- `(int, str)` with literals `(1, "a")`. A 1-tuple is written `(int,)` / `(1,)` (D35). Elements are read with `t.0`, `t.1` (a constant index) or destructured with `let (a, b) = t`. Tuples of `Eq` elements compare with `==` and `!=`, element by element, and those of `Eq` and `Hash` elements are map keys (D163); they have no ordering (`<`).

**The unit type**

- `()` is a type with one value, also written `()` (D138, [[MYLA-278]]): what a function gives back when it succeeds or fails with nothing to give.
- A function without a result type returns `()` (D140): `fun f()` and `fun f() -> ()` are the same, `return` and `return ()` too, and a call of it is the value `()` (`let u = log("hi")`, `Ok(log("hi"))`), an awaited one too (`return await f()`, [[MYLA-2545]]). Its type is written `(str) -> ()`.

**Lists and maps**

- `[K: V]`: a hash map. The key type is any type that is `Eq` and `Hash`: an integer type, `char`, `bool`, `str`, a tuple or list of such, or a struct or enum deriving or implementing both, a recursive one too (D163, D194; D37 had the primitives only).

**Function types**

- `(int, str) -> bool`, `() -> int`. A function value is any top-level non-generic `fun`, a lambda, or a partial application; closures and plain functions share the type ([[Language/Functions-and-closures]]). A function type in source needs a result type; for a function without one it is `()`: `(str) -> ()` (D140).

**Option and Result**

- Every program has this prelude (`prelude_src` in [[selfhost/checker.my]]):
- (`Format`: [[Language/Collections-and-strings]]; `Hasher` and `Hash`: D163, [[Language/Methods-and-traits#hash]]; `Iterator`, which `for` loops over: D171, [[Language/Methods-and-traits#iterators]]. A map's `m.get(k) -> Option<V>` is a method of [[Language/Standard-library/Map]]; the prelude's free `get(m, k)` went with [[MYLA-393]].)
- Both derive `Eq` ([[MYLA-379]]): `==` and `!=` compare an `Option<T>` when `T` is `Eq`, a `Result<T, E>` when `T` and `E` are, the variant and then its payload, so `m.get(k) == Some(3)`, `r == Err(ParseIntError.Empty)` and a struct with an `Option` field that derives `Eq` work. An `Option` of a map, or of a struct without `Eq`, has none: `operator '==' is not defined for 'Option<Pos>': 'Pos' isn't Eq (it needs 'impl Eq for Pos' or '#derive(Eq)')`. Both derive `Hash` too (D182): an `Option<T>` is a map key when `T` is `Eq` and `Hash`, a `Result<T, E>` when `T` and `E` are, so `[Option<int>: str]`, a key `(str, Option<int>)` and a struct with an `Option` field that derives `Eq` and `Hash` work; `Option<float64>` isn't one.

**Equality and printing by type**

- `str`: yes (bytes): yes (bytes, MYLA-318): yes: yes
- struct, enum: with `Eq` (`impl Eq` or `#derive(Eq)`; a generic one's when its arguments meet the impl's bounds, MYLA-379): with `Ord`: no: with `Eq` and `Hash` (D163)
- `Option`, `Result`: when the payloads are `Eq` (MYLA-379): no: no: when the payloads are `Eq` and `Hash` (D182)
- tuple, list: when the elements are `Eq` (D163): no: no: when the elements are `Eq` and `Hash`

## Expressions and operators

From [[Language/Expressions-and-operators]].

**Expressions and operators**

- The parser implements precedence by one function per level (`pipe` down to `unary` in [[selfhost/parser.my]]); the operator typing rules are in `Checker.infer_binary` ([[selfhost/checker.my]]).

**Typing rules**

- **Arithmetic** `+ - * / %`: both operands have the same integer or float type, and so does the result. An unsuffixed literal adopts the other operand's type. On a struct or enum, the operator calls the type's operator trait, whose type arguments allow another type on the right and another result (`v * 2.0`, `m * v`, and `2.0 * v` by an impl on the number, D200); unary `-` calls `Neg`, `x[i]` `Index` and `x[i] = v` `IndexSet` ([[Language/Methods-and-traits#operator-overloading]]). There a literal operand takes the type of the only impl of its kind (D257: `2.0 * v` by `impl Mul<Vec3, Vec3> for float32`), and a tuple, list or `Some` of literals left of `==` takes the other side's type, as a literal does (`Some(1) == Some(x)` with `x: int64`).
- **Float arithmetic** follows IEEE-754: dividing by zero gives ±inf or NaN; `%` is `fmod`, exact (the remainder of the true quotient truncated). A NaN prints as `nan`. Which NaN an operation gives (its sign and payload) isn't observable: `std.math`'s `to_bits`, `copysign` and the other functions that read a float's sign or payload see every NaN as `0x7FF8000000000000` (D128): the processors differ (x86-64's `0.0 / 0.0` is `0xFFF8…`, aarch64's `0x7FF8…`), and `copysign(1.0, 0.0 / 0.0)` is `1` on both.
- **Overflow** (D175, refining D4): an integer `+`, `-`, `*`, unary `-` or `/` whose result doesn't fit the operands' type is the runtime error `integer overflow`, at the operator, where programs are run and tested: in the interpreter (`myla interp`, `myla repl`), under `myla test` (interpreted and `--native`), and in a build with `myla build --checked`, which `myla run` builds. A plain `myla build` wraps (two's complement at the width) with no check, so the release build pays nothing. `uint8` `0 - 1` overflows as `int32` `2147483647 + 1` does, and so does `-x` of an unsigned `x` other than 0. A negative literal is a literal, not a negation (`-128i8` fits). Code that means to wrap says so with the builtin methods `x.wrapping_add(y)`, `wrapping_sub`, `wrapping_mul` and `x.wrapping_neg()` of every integer type ([[Language/Standard-library/Int]]), which wrap everywhere and are the plain operator's one instruction natively; `std.int`'s `checked_*`, `saturating_*` and `overflowing_*` say the other intents. A `const` whose value overflows is a compile-time error (`const integer overflow`), as a constant division by zero is. Casts (`as`) and the bitwise operators never overflow. `int` stays `int32` (D6).
- **Characters** (D165, [[MYLA-318]]): `c - d` on two `char`s is the distance between their code points, an `int32` (`'p' - 'a' == 15`); `c + n` and `c - n`, with `c` a `char` and `n` an `int32`, are the `char` that far from `c`, checked as a cast to `char` is: one that isn't a Unicode scalar (below 0, a surrogate, past U+10FFFF) is the runtime error `invalid char` where the operator stands. The `char` is the left operand (`n + c` isn't one of them), the integer an `int32` (another type is converted with `as int32`: D4 mixes no types), and two `char`s can't be added. A char literal of at most 127 is still an integer where one is expected, and beside an integer it doesn't move, as before: `s[i] - 'a'` and `'0' + d` with `d: uint8` are `uint8`s, `n + 'a'` with `n: int` an `int32`, and `let k: int = 'a' + 1` is 98; but `'a' + 1` and `'a' + n` with `n: int` are chars now (they were `int32`s).
- **Comparison** `< <= > >=`: same numeric type, two `char`s, or two strings, byte by byte: the first byte that differs decides, unsigned, and a string that begins another comes first, the order `list_dir` sorts in (D165, [[MYLA-318]]). On structs and enums: through `Ord` (`a.cmp(b) < 0`). `str` is `Ord`, as the numbers and `char` are, so a generic `T: Ord` takes it (`xs.sort()` on a `[str]`, a `Heap<str>`).
- **Equality** `== !=`: same type, one of integer, float, `char`, `bool` or `str`; structs and enums through `Eq` (a generic one's when its type arguments meet its impl's bounds: `Pair<int, str>` of `#derive(Eq) struct Pair<A, B>`); `Option` and `Result` when their payloads are `Eq`, the right side typed by the left one and `None == opt` by the right one ([[MYLA-379]]); tuples and lists of `Eq` elements, element by element (D163). Maps can't be compared.
- **Shifts** `<<` `>>`: the result has the left operand's type; the amount may be any integer type. A constant amount outside `0 … width-1` is a type error; a run-time amount outside it is the runtime error `shift amount out of range` where overflow is checked (D175), and masked to the width (`n & (width - 1)`) in a plain build. The bits shifted out are lost without an error (`1 << 31` is the `int32` minimum): a shift is a bit operation. `>>` is arithmetic on signed types and logical on unsigned ones (D44).
- **String concatenation** `str + str` makes a new string (D41).

**Casts**

- `x as T` converts between numeric types and `char` (D26, D59):
- float → integer: Truncates toward zero and saturates: out-of-range values and ±inf clamp to the target's minimum or maximum, NaN gives `0` (D59)
- integer ↔ `char`: Integer to `char`: the codepoint if it is a Unicode scalar (at most `0x10FFFF`, not a surrogate `0xD800`…`0xDFFF`), else a runtime error at the cast (`invalid char: 55296 is not a Unicode scalar value`; D98, [[MYLA-177]]); every `uint8` is one. `char` to integer: the codepoint, wrapped to the width

**Pipelines, composition, partial application**

- `x |> f` is `f(x)`, and `x |> f(a, b)` is `f(x, a, b)`. It is rewritten by the parser (D50).
- `f >> g` with two one-argument function values is `(x) => g(f(x))`; `f`'s result type must equal `g`'s parameter type. With integer operands `>>` is the shift (D24). Both operands are functions or both are integers; anything else is an error (`shift amount for '>>' must be an integer`).
- A call with `_` arguments is a lambda over the holes, left to right. The other arguments (and a method's receiver) are evaluated once, left to right, when the partial is made, and every call reuses those values (D51, D60): `let p = g(f(1), _)` runs `f(1)` right there, not at each `p(…)`. Every parameter must be listed: there is no automatic currying. It works on functions, methods and function values bound to a name, not on generic functions.

**The `?` operator**

- `expr?` on an `Option<T>` or `Result<T, E>` evaluates to the `Some`/`Ok` payload, or returns `None`/`Err(e)` from the enclosing function. The function must return the same carrier, and for `Result` the same error type: there is no conversion (D36).

**Evaluation order**

- Subexpressions evaluate left to right, in the interpreter and in native code alike ([[MYLA-8]]):
- A `var self` method writes into its receiver, so it takes the receiver's place first (its indices, once) and its value only after the arguments, as `push` does: in `c.add(c.bump_get())` the change `bump_get` makes to `c` is kept ([[MYLA-238]]). A read-only receiver's value, and every argument's, is taken when it is evaluated: a later argument that writes the same variable (`c.plus(c.bump_get())`, `f(d, d.bump_get())`) doesn't change what was passed ([[MYLA-237]]).
- Struct, tuple, list and enum literals evaluate their elements in the order written (a struct literal in the order of its fields as written, not as declared). A map literal evaluates each key, then its value, and only then hashes the key and puts it in (a written `hash` and `eq` run after the value, in a nested literal too, [[MYLA-546]]).
- An operand's value is the one it had when it was evaluated, whatever a later operand of the same expression does to the variable it was read from: in `h.xs[0] + h.repl()`, where `repl` replaces `h.xs`, the left operand is the old element; likewise the base of an index or a slice (`h.g[0][h.k()]`, `h.xs[h.k():]`), each hole of an f-string or `format`, a map literal's key before its value, and a function value read from a list before its arguments (`h.fs[0](h.k())`) ([[MYLA-543]], B2).
- A partial application `f(a, _)` evaluates its receiver and filled arguments when it is made (D60). `_` stands only as a call argument (`'_' placeholder is only valid as a call argument`).
- An assignment evaluates the value first, then the place: `xs[i] = v` evaluates `v`, then `xs`, then `i`. `xs.push(v)`, `sb.append_byte(b)` and the other writes into a container likewise evaluate the value before they touch the container (MYLA-4). Every key, index and argument of such a write is computed before the container is written: in `m.remove(k())`, `m[k()] = v`, `xs[f()] = v`, `sb.append(g())` and `h.xs.put_at(h.grow(1), 5)` a call that copies the container keeps the copy as it was, and one that grows it sees the write land in the grown one ([[MYLA-415]], H4); the indices of a place go left to right, `g[h.bump()][h.bump()]`. A method call on a place takes the place first, its indices and keys once, then its arguments, then writes (D193): `c.g[c.k()].push(c.v())` runs `k`, then `v`, as `c.g[c.k()].insert(0, c.v())` and a `var self` method do. The element at the place's last index is found after the arguments: in `g[5].put(val(7))` with no `g[5]`, `val(7)` runs before the error, and an element before that index (`gg[5]` of `gg[5][0].put(val(7))`) is found when the place is taken, before them ([[MYLA-791]]). The same holds in an async function, where an `await` among the indices or the arguments doesn't make the method write a copy of the place ([[MYLA-809]]).

## Statements

From [[Language/Statements]].

**Statements**

- Statement checking is `Checker.check_stmt` in [[selfhost/checker.my]].
- Statements are separated by line breaks, or by `;` to put several on one line: `let t = a; let u = b` (D61, [[Language/Lexical-structure]]). A long statement goes on over several lines inside brackets, after a line that ends with a binary operator, `=`, `=>`, `->` or `,`, and before a line that starts with `.name` or a binary operator other than `-` (D104 (3), D315): [[Language/Lexical-structure]] has the rules.

**Bindings**

- Every binding is initialised. `let` can't be reassigned, and nothing inside it can be changed (deep immutability, D14): no `p.x = …`, no `push`, no `var self` method calls on a `let`.

**Assignment**

- `target = value`, where the target is a variable, a field chain or an index chain rooted at a `var`: `p.x = 1`, `grid[i][j] = 0`, `m["k"] = v`, `self.items[0].name = n`. A tuple element (`t.0 = …`) can't be assigned. Assignment is a statement, so `a = b = c` doesn't parse. `self` itself can't be reassigned in a struct's method; in a `var self` method of a builtin type `self = v` writes the receiver (D144).
- Compound assignment (D104 (2), [[MYLA-223]]): `+=`, `-=`, `*=`, `/=`, `%=`, `&=`, `|=`, `^=`, `<<=` and `>>=` mean `place = place op value`. The place is a `var`, a field or an element of one, as for `=`, and it is evaluated once: in `xs[next()] += 1` `next()` runs once. The operator is the binary one, so a struct's `+=` uses its `Add` impl and `f >>= g` composes two functions. It is checked as `place = place op value` is: an index computed once still expects the place's key type, so `r[Ok("a")] += 1` with `r: [Result<str, int>: int]` and `w[2 * n] += 1` with `w: [int64: int]` check ([[MYLA-448]]), and an operator the place's type lacks is the error (`xs += ys` on lists: `operator '+' requires numeric or string operands`). When the value calls nothing (`m[k] += 1`, `m[k] -= n * 2`) and the place holds a number, a `bool`, a `char` or a string, the place is found once for the read and the write, so a map key's written `hash` runs once; with a call in the value (`m[k] += f()`), which could change the map, it is found again for the write. Both runners do the same ([[MYLA-506]]).

**if / else**

- The condition must be `bool`. Used as a value (D104 (1), [[MYLA-222]]), `if c { a } else { b }` is an expression: each branch block ends in an expression, its value; the `else` is required, an `else if` chains, and the branches have one type, as a `match`'s arms do. There is no `?:` operator.

**if let / while let**

- `if let P = e { … } else { … }` runs its block when `e` matches the pattern `P`, with `P`'s bindings in scope there only; `while let P = e { … }` runs its body while `e` (evaluated before each round) matches (D104 (5), [[MYLA-226]]). They are sugar over `match`: `match e { P => { … }, _ => { … } }`, and `while true { match e { P => { … }, _ => { break } } }`. An `if let` chains with `else if`, and gives a value as an `if` does. A pattern that always matches (a name, a tuple of names) is an error: write `let`.

**let-else**

- `let P = e else { … }` matches `e` against a pattern `P` that can fail, such as a variant (`Some(x)`, `Ok(v)`, `Shape.Rect(w, h)`), optionally with alternatives (`|`). When it matches, `P`'s bindings are in scope for the rest of the block. When it doesn't, the `else` block runs, and that block must leave: end it with `return`, `become`, `break`, `continue` or a call that never returns (`panic`, `unreachable`, `exit`). One that can fall through is an error, and so is a pattern that always matches (D137, [[MYLA-256]]). The pattern is one variant pattern: a tuple of patterns, `let (Some(a), b) = t else { … }`, is a parse error (a `let (…)` binds names), so write that as a `match` or an `if let`. It is sugar over `match`: `match e { P => { the rest of the block }, _ => { … } }`, so a function may also end in a `match` whose every arm returns. It keeps the expected case unindented where `if let` would nest it:

**Loops**

- Iterating a list visits its elements; iterating a map visits its keys in the order they were first inserted (D105); iterating a string visits its characters, each a `char`, as `s.chars()` gives them (U+FFFD for a byte that isn't part of a well-formed UTF-8 sequence), without making that list (D165, [[MYLA-318]]). A string's bytes are `s[i]` for `i` in `0..s.len()`.
- Iterating a value whose type implements the prelude's `Iterator<T>` calls its `next` until it gives `None`: `for x in e` is `var it = e; while let Some(x) = it.next() { … }`, so it loops over a copy of `e`, and the loop variable is a `T` (D171, [[Language/Methods-and-traits#iterators]]). A type parameter loops so with the bound `I: Iterator<T>`. Any other type is an error (`` `for ... in` requires a list, a map, a string, a range or an Iterator ``).
- In place of the loop variable, a tuple of names binds the parts of each element, as `let` destructures (`for (k, v) in m.items()`, nested tuples, `_` for a part it drops; [[MYLA-390]]): `for (k, v) in e { … }` is `for kv in e { let (k, v) = kv; … }`, so the elements must be tuples of that shape (`cannot destructure non-tuple value`). Other patterns, which can fail (`Some(x)`), don't go in a `for` head: write `while let` or a `match` in the body.
- The loop variable is immutable. The loop works on a snapshot: the body may change the list, map or string it walks, and the loop still walks what it began with (values are values, D3; a change copies what the loop holds, [[MYLA-496]]). A `push` in `for x in xs` adds no step, and `xs[0] = 99` doesn't change a later `x`. A `for k in m` visits the keys the map had when the loop began, in their order: a key the body inserts isn't visited, and one it removes still is, so in the body `m.get(k)` is the safe read of a key's value (`m[k]` of a key the body removed is the missing-key error). A range's bounds are evaluated once, so `for i in 0..n` takes `n` as it was. Both runners do the same:

**return**

- A function with a result type must return on every path. The check is deliberately simple (`block_returns` in [[selfhost/checker.my]]): a block returns if it contains a `return`, a call to `panic`/`unreachable`/`std.process.exit`, or an `if` whose every branch (including a final `else`) returns. Loops never count, and neither does a `match` statement. End such functions with `unreachable()` or return the `match` as a value:

**become**

- `become f(args)` ends the function like `return f(args)`, but the call runs in place of the function: its frame is gone by the time the call starts. However long a chain of `become`s runs (a recursion, functions calling each other, a state machine), the stack doesn't grow. Every implementation guarantees it, also with `-g` (D87, [[MYLA-128]]). A `return` of a call stays an ordinary return. The self-hosted compiler still turns it into a jump when it can ([[MYLA-126]]), but nothing guarantees it.
- The checker accepts a `become` that can run without the function's frame (`Checker.check_become` in [[selfhost/checker.my]]):
- Scalars pass freely. A function or a method takes what else `become` passes as a value of its own: a string, list, map or builder owned (the compiler passes such a parameter owned, D86), a struct, tuple or enum (or a value of a type parameter) by value, copied into its argument words (D88). A function value may be made in the function that ends (D947): it goes to a second entry that owns it ([[Architecture/Native-backend#become-and-second-entries]]). A method called on an object or through a bound takes over what it gets as well (D945).
- It passes no more argument words on the stack than the function received there (D119; on every target, D131). Each argument is a word (a struct, tuple or enum handed over by value as many as it has fields, a nested recursive enum counting one, D88), and so is an aggregate result's address; the first six words travel in registers, so a `become` passing six or fewer is always accepted. Past six, the callee's words go where the function's own came, as its caller pops them (`check_become_words`). A value of a type parameter takes the words of the type it is in each instance, which the checker can't know: a generic function's `become` is counted again for each instance where it is built, and one that passes too many is the same type error, at the `become`, with a note naming the type arguments (`myla build`; `myla run` and `myla check` don't build instances, [[MYLA-272]]).

**defer**

- `defer { … }` runs its block when the block it stands in ends (D135, D141, [[MYLA-229]]): at its end, and at each way out of it that runs: `return` (after the returned value is computed), `?`, `break`, `continue`, and a `become` (after its arguments, before its call). Several run the last one met first. A `defer` that wasn't reached doesn't run.
- A failure (a runtime error, `exit`) ends the program and runs none (D97, D141), except inside a `#test` case under `myla test`, which it ends instead: the case unwinds through its deferred blocks, innermost first, as a `return` would (D162, [[Language/Attributes-and-testing#when-a-case-fails]]).
- A failure (a panic, a runtime error, `exit`) runs none: it ends the program at once (D97). They run on every way out the program survives (D141); a cancellation only asks a task to stop (D96), so it stops nothing itself.

**Expression statements**

- Any expression can stand alone; usually it's a call. A `match` used as a statement may have arms without a value. Its value is dropped; when that value is a `Result`, the error it may hold goes with it, which is the warning `warning[unused_result]` (D322, [[Language/Attributes-and-testing#a-dropped-result]]): handle it, or write `let _ = f()` to drop it on purpose. `let _ = …` binds nothing, so a block may say it more than once.

**The entry point**

- A runnable program has one entry function: the function marked `#main`, or else the one named `main`. Having both, or two `#main`s, is an error. Only the entry file's count: in a module the program imports, a `#main` function, or one named `main`, is an ordinary function, as that module's `#test` cases aren't the program's ([[MYLA-1191]], D362). The entry takes no parameters and returns nothing; read arguments with `std.process.args()` and set the exit status with `std.process.exit(code)` ([[Language/Standard-library]]). A program without an entry type-checks, but can't run: `myla interp` says `runtime error: no entry point: define '#main' or a function named 'main'`, and `myla build` (and `myla run`, which builds) refuses it as an error of its own kind, `error: no entry point: define '#main' or a function named 'main'`, on every target, writing nothing ([[MYLA-415]], D188). Once Myla has a foreign function interface, such a file will build into a library instead ([[MYLA-505]]).

## Structs enums and match

From [[Language/Structs-enums-and-match]].

**Enums**

- Variants have no payload or a positional payload (D32); named-field variants don't exist.
- Construct with the enum's name: `Expr.Num(1)`, `Color.Red`. Only the prelude's `Some`, `None`, `Ok` and `Err` work without it (D31), and [an implicit variant](#a-variant-by-its-name-alone) where the enum is expected.

**A variant by its name alone**

- Where an expression starts and the context expects an enum, `.Name` and `.Name(args)` are that enum's variant (D318, [[MYLA-989]]): `Font.Title` is `.Title` as an argument for a `Font` parameter, in a `let` or `var` annotated `Font`, as a struct literal's `Font` field, after `return` in a function that returns a `Font`, assigned to a `Font` place, as an element of a `[Font]`, beside a `Font` on the other side of `==` or `!=`, and as a branch's value where another branch says the type.
- **Not at the start of a line:** a line that starts with `.` and a name continues the line before it (D315, [[MYLA-589]]), so `let f: Font =⏎ .Title` is one statement and `x⏎ .Title` is the field `x.Title`, never a variant. A block's first line has no line before it to continue (D315 keeps the line break after `{` and `;`), and a statement that starts there with `.` is the parse error `a statement can't start with '.'` (it would be a useless statement anyway). On one line, a block's value may be one: `if c { .Body } else { .Sized(2) }`. A match arm's line `.Red => …` is a pattern, as before.
- **Implementation:** the parser builds `GetField(Name("%implicit"), Name)`; the checker renames the marker to the expected enum, which `fill_in` puts in place, so the interpreter and the backends see `E.Name`.

**A variant as a function value**

- Where a function type is expected, a variant with a payload named without arguments is the function that builds it (D319, [[MYLA-991]]): `Msg.Rename` where a `(str) -> Msg` is expected is `(s) => Msg.Rename(s)`. That holds for an argument, an annotated `let` or `var` and a struct literal's field, for the implicit form (`.Rename`, its enum the function type's result) and for the prelude's `Some`, `Ok` and `Err`, whose type arguments come from the function type.
- **In a generic call** the variant has its own function type, `(payload) -> Enum`, as a named function has, so it solves the call's type parameters where its parameter's function type is still open (D363, [[MYLA-1192]]): with `fun sender<T>(f: (T) -> Msg) -> Sender<T>`, `sender(Msg.Progress)` is a `Sender<int>`; so do `xs.map(Msg.Progress)`, a generic method's `cx.sender(.Progress)` (the enum read from the result the receiver fixed), a generic struct's field and a generic variant's payload. A generic enum's variant takes its type arguments from what the parameter's type knows (`apply(1, Some)` with `apply<T, U>(x: T, f: (T) -> U)`: `T` is `int`, so `Some` is `(int) -> Option<int>`); what it leaves open is the error `cannot infer type argument(s) E for 'Result.Ok' as a function: the '(int32) -> U' expected here leaves them open; …`, at the variant.
- **Implementation:** the checker puts the lambda `(%v0) => Msg.Rename(%v0)` in the variant's place (`variant_value`, through `fill_in`'s `rewrites`), so the runners see an ordinary lambda.

**match**

- `match` is an expression (D30):
- The arms of a `match` used as a statement need no value: an arm block may end in another `match` statement or a call ([[MYLA-59]]). In a `match` used as a value, the last expression statement of a block arm is its value.

**Patterns**

- Literal: `42`, `-1`, `'a'`, `"go"`, `true`: Equal integer, `char`, `str` or `bool` (no float literals). An integer literal must be a value of the scrutinee's type: `-1` on a `uint8` or `128` on an `int8` is a type error ([[MYLA-7]])

**Exhaustiveness and redundancy**

- A match must cover every value, and every arm must be able to match something that the arms before it don't ([[MYLA-14]]). The checker works on the patterns as a whole, so nesting, or-patterns, tuples and structs count:

## Functions and closures

From [[Language/Functions-and-closures]].

**Functions**

- Parameter and result types are always written; a function without `-> T` returns the unit value `()`, the same as one declared `-> ()` (D140): its type is `(…) -> ()`, and `return ()` may end it.

**Default values**

- A function's or method's trailing parameters may have default values (`port: int = 80`), and a call may leave out a suffix of them (D136, [[MYLA-255]]). The caller evaluates each default it leaves out, at each call, so a default may be any expression of the parameter's type that doesn't name another parameter: a constant, a call, a literal. A positional call leaves out only the last parameters; with [named arguments](#named-arguments) any parameter with a default can be left out.
- A default of a parameter whose type is a type parameter (D530, [[MYLA-1701]]): the checker types each before any body (`solve_default_types`), as a call may come before the declaration; a default that calls a function with such a default waits for that one's, and those that wait for each other are errors. A call that leaves it out takes that type (`left_out`), before what the call expects; nothing else may fix the type parameter, so a call can't disagree unless it writes the type argument.
- **Implementation:** once the program is checked, every call that leaves arguments out gets its defaults (the checker's `fill_in`), so the interpreter and every backend see each call whole; `become`'s word rule counts them (D131).

**Named arguments**

- An argument may be written `name: value`, with its parameter's name (D317, [[MYLA-987]]). Positional arguments come first, named ones after them in any order, and a parameter with a default may be left out wherever the arguments after it are named.
- **Implementation:** the parser keeps a named argument as `Binary("%named", name, value)`; the checker, which knows the callee, records the call in its parameters' order (`positional_args`) and `fill_in` puts that call in its place, so the interpreter and the backends never see a name.

**A trailing block**

- A block on the call's line after its argument list is the call's last argument (D320, [[MYLA-990]]). Where the last parameter has a function type, `f(args) { body }` is `f(args, () => body)`: a block that is one expression is the lambda's value, any other block its body (with `return` for a value), and an async function type makes it an async lambda. A function type with parameters takes a block that is one lambda, which names them: `each(xs) { (x) => print(x) }`. Without other arguments the parentheses may be left out, `twice { 3 }`.
- **The last parameter's:** with defaults before it, the block still goes to the last parameter and the defaults are filled (`later("t") { "made" }` with `fun later(tag: str, sep: str = ": ", make: () -> str = nothing)`). Where a named argument gives the last parameter, the block is the last parameter no argument gives: `alert_button("Yes", role: .Default) { … }` gives `alert_button(title, action, role)` its action (D421).
- **A method's:** `x.on_tap { … }` calls a method with only a trailing block, its parentheses left out as a name's are (D430). `{ name: …` after `x.name` is no block but a struct literal after a qualified name, which Myla hasn't: the error says to import the type's name.
- **An action block:** where the parameter is lib/ui's `Action`, the block is an action block, `action { … }` ([[Language/UI-library#state-that-belongs-to-a-view]], D421): `button("+") { cx.send(.Add) }`; in a `view`, it assigns the view's state.
- **A generic function's:** where the arguments before it leave type parameters open, the annotated parameters of the block's lambda solve them (as a lambda's in the parentheses do), and what they solve reaches its result: `cache.recursive() { (n: int, known: [int: int]) => { return Ok(n) } }` knows its `Err`'s type. Else the error names what is open ([[MYLA-1112]], `annotated` and `open_block_text`).
- A block's lambda captures as any lambda does (by value, D93): it can't assign the caller's variables.
- **Implementation:** the parser keeps the block as the argument `Binary("%block", _, lambda)`; the checker, which knows the parameter's type, makes it the lambda (`infer_block_arg`) and `fill_in` puts it in place, so the interpreter and the backends see an ordinary call with a lambda.

**A collecting block**

- Where the last parameter is a list `[T]`, a trailing block collects (D321, [[MYLA-990]]): each expression statement of type `T` is added to the list, one of type `[T]` adds its elements, one without a value (`print(…)`) stays a statement, and `let`, `var`, assignments, `if`, `for`, `while` and `match` are ordinary statements whose blocks collect too. The list is the argument.
- **Not a function's body:** `return` and `become` in a collecting block are errors (`a collecting block can't 'return'`), so the rule that every path of a value-returning function returns is untouched by it; `?`, `await`, and a `break` or `continue` aimed at a loop around the call can't leave it either (`a collecting block can't use '?': it gives the list, not a function's result`, `a collecting block can't 'await': …`, `a collecting block can't 'break' out of a loop around it`, [[MYLA-1000]]). A `defer` inside runs when its block ends, as anywhere.
- **It reads, it doesn't assign:** the block is evaluated as a lambda's body, so it captures the variables around it by value (D93) and can't assign them (`a collecting block can't change 'count': it reads the variables around it`); its own `let`s and `var`s are its own.
- A container whose children come last and has options with defaults before them gives the children a default too (`children: [View] = []`), as D136 asks of a parameter after one with a default; `vstack(spacing: 8) { … }` then fills `spacing` by name and the children by the block.
- **Implementation:** the checker makes the block the call `((%list0) => { var %list = %list0; …; return %list })([])`, each expression statement `%collect(x)`, which it turns into `%list.push(x)`, `%list.extend(x)` or `x` once `x`'s type is known (`collecting_block`, `infer_collect`); `fill_in` puts that in place, so the runners see an ordinary call of a lambda.

**Function values**

- **Captures are by value** (D48): a lambda copies every outer variable it uses when it is created. Captured values are immutable inside the lambda: assigning to one, to a field or element of one, or changing it with `push`, `pop`, `remove`, `append` or a `var self` method is an error (`a lambda can't change 'x', a variable it captures: it holds a copy of its own`, D93). Changing the original afterwards doesn't affect the copy. To share state between functions or tasks, use an actor. By-reference capture (`ref`) is a planned extension (D15).
- A function value is called like a function. Calling through a struct field works too: `handler.on_event(x)` (or `(handler.on_event)(x)`), when `on_event` is a field of function type; no method may then have its name (D178, [[MYLA-406]]), while a field that holds no function may share a method's ([[Language/Methods-and-traits#methods]]). A field of a type parameter's type that holds a function where a method has its name is reached by binding it first, `let g = c.get`, then `g(5)`: the call `c.get(5)` is then an error (D178).
- Closures and plain functions have the same type; the representation is a pair of a code pointer and a reference-counted environment (D49, [[Architecture/Native-backend]]).

## Collections and strings

From [[Language/Collections-and-strings]].

**Lists**

- `[a, b, c]`: Elements unify to one type; an expected element type flows into the literals (`let b: [uint8] = [1, 2]`). Without one, unsuffixed literals take the type a later element fixes: `[1, 2, x]` with `x: int64` is an `[int64]`, and so is `[4000000000, x]`, whose first literal doesn't fit the `int32` a lone literal would be ([[MYLA-417]], [[MYLA-449]]); a map's keys and values alike
- `xs == ys`, `xs != ys`: The same length and equal elements in turn, each compared as `==` compares it; for lists whose elements are `Eq` (D163). Tuples compare the same way. A list is compared element by element even with itself, or with a copy that shares its storage: `[nan] == [nan]` and `xs == xs` with a NaN in it are `false`, and a type's own `eq` runs ([[MYLA-415]])

**`if` and `for` as elements**

- In a list literal an element may be an `if` without a final `else` or a `for` (D316, [[MYLA-988]]): the `if` gives its branch's value when a branch holds and no element when none does (`else if` arms included), the `for` gives its block's value once a turn. A block ends with its value, as a match arm's block does, after any statements; that value may itself be an `if` without a final `else`, which filters. A value is one element, never spread: a block can't end with a `for`. An `if` with a final `else` is the ordinary value it always was.
- The element type is inferred from the elements as a literal's is (MYLA-401): each `if`'s values and each `for`'s values stand as elements, checked where they stand (so `?` and `await` in a `for`'s values work in a list of nothing else), and a type expected of the list reaches them as it reaches a literal's (`let b: [uint8] = [1, if c { 2 }]`, [[MYLA-996]]).

**Slices and indexes from the end**

- `^n` counts from the end, in an index and in a slice's bounds: `xs[^1]` is the last element (D142, [[MYLA-280]]). A slice `xs[a:b]` is a new list of the elements from `a` up to, not including, `b`; `xs[a:]`, `xs[:b]` and `xs[:]` leave a bound out, and `xs[a:b:step]` takes every `step`-th, backwards for a negative step.
- A slice's bounds are clamped to the list: `xs[2:99]` is the rest, `xs[5:2]` is empty. A plain negative bound is the runtime error `index out of bounds`, as a negative index is (`xs[1:-1]`: write `xs[1:^1]`, D154); only `^` counts from the end. A single index out of range is still an error, `xs[^0]` and `xs[^6]` of five elements too (D143).
- A `str` is sliced by bytes, as `s[i]` and `s.len()` count them: a slice whose bound falls strictly inside a well-formed character (a lead byte with its continuation bytes, as `s.chars()` decodes it) is a runtime error (`a slice bound inside a character`); a bound beside a byte that belongs to no well-formed sequence is allowed, so a `str` holding binary data or broken text can be sliced anywhere such bytes are (D174, [[MYLA-390]]). With a step other than 1 every byte taken must be a whole character (ASCII).

**Maps**

- `m[k]`: A missing key is a runtime error; use `m.get(k) -> Option<V>` ([[Language/Standard-library/Map]], [[MYLA-393]]) to ask safely
- `m.remove(k)`: Needs a `var` place; removing a missing key does nothing. Like `m[k]`, `m[k] = v` and `contains`, it takes constant time on average ([[MYLA-310]]), and a map emptied by removals shrinks, so walking it costs the keys it has left ([[MYLA-429]])
- `for k in m`: Visits the keys in the order they were first inserted: replacing a value keeps its key's place, removing a key and inserting it again moves it to the end (D105, [[MYLA-179]])

**Keys**

- A map's key type is any type that is `Eq` and `Hash` (D163, [[MYLA-313]]): the integers, the floats (D198), `char`, `bool` and `str`; a tuple or a list whose elements are; a struct or enum with `#derive(Eq, Hash)` or with impls written for it ([[Language/Methods-and-traits]]). A float key is found by `==`, so `-0.0` and `0.0` are one key; a NaN, unequal to itself, would be a key no lookup finds, so hashing one is the runtime error `cannot hash NaN` ([[MYLA-586]]). A key is a value, so a key in a map never changes.
- A generic `[K: V]` needs `K: Eq + Hash`, written where the type parameter is declared (D167): `fun counts<K: Eq + Hash>(xs: [K]) -> [K: int]`, `impl<K: Eq + Hash, V> [K: V]`, `fun distinct<T: Eq + Hash>(xs: [T]) -> int`. Without it, a map keyed by the type parameter, in the signature or the body, is the error `map key type must be Eq and Hash, found 'K': it needs the bound 'K: Eq + Hash'`; with it, a caller must give such a type (`type 'P' does not satisfy the bound 'K: Eq' required by 'counts'`).
- The integers', `char`'s, `bool`'s and `str`'s maps keep their hash; any other key is hashed by its parts natively (a type's written `hash` called), and by its parts or that `hash` in the interpreter. Neither is the value `hash` gives, which a map doesn't show: the order is the order of insertion. Keys whose hashes are equal are compared with `==` (a written `eq`) oldest first, on both runners, so a written `eq` runs as often and in the same order ([[MYLA-546]]).

**Methods of the builtin types**

- The builtin collection and string operations are methods (D103, [[MYLA-221]]).
- These names are the builtins' on their kinds of value: an `impl` can't define one there (`impl str { fun len(self) … }` is the error "'len' is a builtin method of 'str': an impl can't define it", D151), while a struct's own `len` is its own; and a local named `chars` doesn't hide `s.chars()`. They have no function form: `push(xs, v)` is the error "'push' is a method: call it as 'x.push(…)'" (the function forms went once the repository had moved, D103; `scripts/to_methods.py` rewrites a file). The names stay reserved, so a program can't declare a function `push` of its own, but a local closure of that name is called as one.

**Value semantics and copy-on-write**

- Lists, maps and builders behave like every other value: `let b = a` makes an independent copy, and changing `b` never changes `a` (D38). Natively a copy shares the heap cell and bumps its reference count; the first write through a copy whose cell is shared clones the cell first. A `let` list can't be changed at all, not even its elements (D14).

**Strings**

- `str` is an immutable sequence of bytes, normally UTF-8 (D21, D42). A string read from a file or built with `append_byte` can hold any bytes; every operation below works on the bytes, and `print` writes them unchanged ([[MYLA-12]]).
- `a < b`, `<=`, `>`, `>=`: Byte-wise order: the first byte that differs decides, unsigned, and a string that begins another comes first (`"ab" < "abc"`, `"Z" < "a"`, `"z" < "é"`), the order `list_dir` sorts in; `str` is `Ord`, so `xs.sort()` and a `Heap<str>` work ([[MYLA-318]])
- `for c in s`: Visits the characters, each a `char`, as `s.chars()` gives them, without making the list ([[MYLA-318]]); the bytes are `s[i]` for `i` in `0..s.len()`, or the list `bytes.from_str(s)` ([[Language/Standard-library/Bytes]])

**format and f-strings**

- floats in the fewest significant digits that read back as the same value, a `float32`'s as that `float32` (D155): `6.0` prints `6`, `0.5` prints `0.5`, `0.1` prints `0.1`, `0.1 + 0.2` prints `0.30000000000000004`, and `0.1f32 + 0.2f32` prints `0.3`; of the decimals with the fewest digits, the nearest, a `float32`'s too (D334, [[MYLA-1080]]). In plain positional decimal from 1e-4 up to 1e16, outside it the digits with a point after the first and the exponent: `1.5e-7`, `1e16`, `1e300`, `3.4028235e38`. Special values print `nan`, `inf`, `-inf` and `-0`.

**Format specs**

- A hole may carry a spec after a `:`, `{x:spec}` in an f-string or `{:spec}` in `format`'s string (D139, [[MYLA-277]]). It is Rust's: `[[fill]align][sign][#][0][width][.precision][kind]`, checked against the value's type when the program is compiled.
- Anything else is a compile-time error at the value: `the format spec '.2' needs a float, found 'int32'`, `invalid format spec 'q'`. A hole's spec may not contain `{` or `}`. A spec known only when the program runs, `x.format(spec)` on a primitive `x: T` with `T: Format`, is checked there: one that isn't a spec is the runtime error `invalid format spec 'q'` at the call, on every runner (D183, [[MYLA-565]]), and so is one that doesn't fit the value's type, with the hole's message: `show(2.5, "x")` is `the format spec 'x' needs an integer, found 'float64'` ([[MYLA-792]]; it was ignored).
- A generic function prints a `T: Format` the same way, `f"<{x}>"` ([[Language/Methods-and-traits#bounds]]). `print(x)` of a value with its own form prints `x.format("")` and a newline, as `print(f"{x}")` does (D159): a struct or enum implementing `Format`, or a `T: Format`. A struct without one is still an error: `print() cannot print a value of type 'P'`.
- The interpreter and the native backend share the float algorithm and constant tables, so their output is byte-identical (D56, [[Architecture/Native-backend]]).

**StringBuilder**

- `StringBuilder()` creates an empty builder; `StringBuilder(n)` (an `int32`) one with room for `n` bytes, so appends up to that many copy only their own bytes, never what is there already ([[MYLA-369]]; a negative `n` is 0; 48 MB of 48-byte appends took 46 to 49 ms natively with the capacity given, 77 to 87 ms without); `sb.append(s)`, `sb.append_byte(b: uint8)` and `sb.append_char(c: char)` (the character's UTF-8 bytes, [[MYLA-390]]) add to it (a `var` place is needed); `sb.len()` is its byte length; `sb.build()` returns a new `str`. Use it instead of `+` in loops, which copies the whole string each time.
- `sb.append(s, start, end)` adds the bytes of `s` from `start` up to `end` (both `int32`), which is how to take part of a string ([[MYLA-85]]). The range must lie within `s` (`0 <= start <= end <= s.len()`), else it is a runtime error, like an index out of bounds. A range may split a multi-byte character; the bytes are kept, and joined again they make the same string.

## Generics

From [[Language/Generics]].

**Generics**

- Functions, structs, enums, actors, impls and traits may take type parameters. Generic code is checked once against opaque type parameters, then run in the interpreter with each call's type parameters bound to the types they stand for ([[MYLA-414]], [[Architecture/Interpreter]]) and **monomorphized** (one concrete copy per instantiation) for native code (D13, [[Architecture/Monomorphization]]).

**Declaring**

- An actor takes them as a struct does, `actor Cell<T> { value: T }` with `impl<T> Cell<T> { … }`: an instance per type argument, each serving its own calls one at a time ([[Language/Concurrency#generic-actors]], [[MYLA-386]]).
- A bound's trait gives `T` its functions without `self` too: `T.zero()` under `T: Zero` makes a `T` with no value in hand, the function of the type `T` stands for in each call ([[Language/Methods-and-traits#functions-without-self]], D172).

**Type arguments**

- Type arguments are written in **type positions**: `Box<int>`, `Result<str, IoError>`, `[Option<T>]` (D34). A call of a generic function or method may name them too, `mk<int>()` ([explicit type arguments](#explicit-type-arguments), D169); otherwise, at a call or construction they are inferred:
- Arguments are typed left to right. Once a parameter's type is fully known from earlier arguments, it is used as the expected type of the next argument, so `prepend(x, List.Nil)` works.
   A lambda argument needs less: when its parameter's type is a function type whose parameter types are known (`(int) -> U` once `T` is `int`), the lambda takes them and its result is inferred from its body, which binds `U`. So `apply(3, (x) => x * 2)` and `opt.map((x) => x + 1)` need no annotation ([[MYLA-356]]).
   A bound naming a generic trait with its arguments, `I: Iterator<T>`, fixes them once its parameter is known: the type an argument gives `I` has one impl of `Iterator` (D55), whose argument is `T` ([[Language/Methods-and-traits#bounds]], D171). So `fun count<I: Iterator<T>, T>(it: I) -> int` needs nothing else, and in `map(it, (x) => x * 3)` the lambda's `x` is the iterator's `T`. An operator trait's bound does the same once its right operand's (or index's) type is known, which picks the impl (D200, [[MYLA-802]]): `C: Index<int, T>` takes `T` from the result of `C`'s impl of `Index<int, …>` (a list's, map's or string's own indexing among them: an `[int64]` makes `T` an `int64`), `A: Mul<float, O>` `O` from `A`'s `Mul<float, …>`, and `N: Neg<O>` `O` from `N`'s `-`; a bound whose right operand is still open fixes nothing. Two bounds that would fix one parameter differently are the error of the second: `type 'B<str>' does not satisfy the bound 'D: Index<int32, int32>' required by 'first': it implements 'Index<int32, str>'`. Native code solves the instance's `T` the same way.
- The expected type of the whole expression (an annotation, a parameter, a return type, a field, a list's element) seeds struct literals and enum variants, and fixes the type parameters of a generic function's or method's call that its arguments leave open ([[MYLA-315]]): `let d: Deque<int> = deque.new()`, `return mk()` in a function that returns `B<str>`, `f(mk())` where `f` takes a `B<int>`, `Graph { todo: deque.new() }`. What the arguments fix comes first; the expected type only fills the rest, and hints the arguments whose parameter's type the earlier ones leave open, so `let b: B<int64> = of([5000000000])` makes the list an `[int64]`. An expected type that doesn't fit the result is not an error here: the call's type is compared where it is used.
   Inside generic code a type parameter of the enclosing function is a known type, so the return type `B<T>` gives the field `items: [T]` of `B { items: [] }` its type, as it does an empty map `[:]` or `None`.
- The branches of an `if` and the arms of a `match` used as a value are typed against each other when nothing is expected: one whose value can't say its whole type alone (`None`, `[]`, `[:]`, `Err(e)`, `Ok(x)`, a generic enum's variant that leaves a parameter out) is checked after the others, with the first one's type expected, so `let v = if n > 0 { Some(n) } else { None }` is an `Option<int>` ([[MYLA-290]]). When no branch says it (`if c { Ok(1) } else { Err("e") }`), annotate the binding.
- The elements of a list or map literal share one type, which all of them fix together when nothing is expected: an element that leaves a type parameter open (`None`, `[]`, `Err(e)`, `Either.Left(1)`) leaves it to a later element, so `[Either.Left(1), Either.Right("a")]` is an `[Either<int, str>]`, `[None, Some(2u8)]` an `[Option<uint8>]`, `[[], [1]]` an `[[int]]` and `["a": None, "b": Some(2)]` a `[str: Option<int>]`, as in Rust ([[MYLA-401]]); this holds inside nested lists, maps and tuples too (`[(None, 'a'), (Some("b"), 'c')]`). What an earlier element fixed hints the later ones, so `[Either.Left(1u8), Either.Left(2), Either.Right("x")]` makes the `2` a `uint8`. When no element fixes a parameter (`[Either.Left(1), Either.Left(2)]`), the first element that left it open reports it, as it would alone; an element of another type is a mismatch that shows the open parameter as `_` ("type mismatch: 'Option<_>' vs 'int32'").
- Only a function may have one: an impl's type parameters are its type's own, in order (D55), so `impl<I: Iterator<T>, T> Eq for W<I>` is the error `the impl's type parameter 'T' is not one of 'W<I>'`, with a hint to make it a generic function's or a type parameter of `W` ([[MYLA-564]]).

**Explicit type arguments**

- Where nothing fixes a type parameter, a call can name it: `mk<int>()`, `deque.new<str>()`, `m.f<A, B>(x)`, `xs.map<str>(f)` (D169, [[MYLA-373]]). They are written after the function's or method's name, before its `(`:
- In the parser, a `<` after a name or a member is tried as type arguments and kept when they close with `>` and a `(` follows; otherwise it's a comparison, as before. So `a < b` and `f(a < b, c > d)` compare, but `f(a < b, c > (d))` is one call of `a` with the type arguments `b, c` ([[Language/Grammar#ambiguities-and-how-they-are-resolved]]). Only in a call's argument list (D186): in a list, map or tuple literal `[a < b, c > (d)]` is two comparisons, and so is `f"{a < b} {c > (a)}"`, whose holes are parsed one by one; there a generic call with two or more type arguments needs a `let` of its own (`let p = pair<int, str>(1, "a")`), and one with a single type argument, `[mk<int>()]`, is read as before.

**Restrictions**

- `#main` and `#test` can't be applied to generic declarations. `#derive` can ([[MYLA-379]]): the impl it writes is bounded by the trait on every type parameter, `impl<T: Eq> Eq for Box<T>` ([[Language/Methods-and-traits]]).
- A generic `impl` on a built-in type is for lists and maps: `impl<T> [T] { fun second(self) -> T { … } }`, `impl<K: Eq + Hash, V> [K: V]` (a key needs its bound written, D167), their type parameters bound by the receiver's type ([[MYLA-221]]).

### How generics run

| Backend | Strategy |
| --- | --- |
| Interpreter | Erasure: one body serves every instantiation. Each generic call binds the callee's type parameters to the types the checker solved there (D172, [[MYLA-414]]), so arithmetic, comparisons and formatting typed by a type parameter behave as for the concrete type: an `int8` sum overflows (D175), a `uint64` compares and prints unsigned, a `float32` rounds; a trait's function on a type parameter (`T.zero()`) and a method on a value of type-parameter type find their type there |
| Native backend | Monomorphizes during code generation with a substitution map (the retired Python backend stamped out copies in a separate pass and checked the concrete program again) |

Each instantiation gets its own name, whatever the type arguments are called ([[MYLA-9]], [[Architecture/Monomorphization]]).

Polymorphic recursion, a generic function calling itself with a larger type (`grow<T>` calling `grow<[T]>`), directly or through other functions, would need an instance for every size in native code, so it is a type error at the call that makes the type larger, for every command (`myla check`, `run`, `interp` and `build`), whether the program calls the function or not ([[MYLA-543]]):

```
type error: the instances of 'grow' nest without end: this call, in 'grow<T>', asks for 'grow<[T]>'
note: 'grow' calls itself with a larger type at each step (polymorphic recursion), which native code can't be built for
```

The checker sees the calls whose type arguments are written with the caller's type parameters. A recursion through a trait's method (`run<T: Tr>` calling `x.go()`, whose impl for `Box<U>` calls `run<Box<[U]>>`) it can't see, since which impl a call reaches depends on the type: the interpreter runs it and `myla build` refuses the call once the type arguments grow 65 types deep or past 4,096 parts ([[MYLA-415]]). A deep type the program writes, `id(x)` of a list 65 or 100 deep, is no recursion and builds, and so does a recursion that passes it on unchanged ([[MYLA-544]], [[MYLA-543]]). The operators of a generic impl (`impl<T: Add> Add for Box<T>`) call its instance for the operands' types, as its methods do.

## Modules

From [[Language/Modules]].

**Modules**

- Modules are resolved by the loader before type checking ([[Architecture/Module-loader]]). These are its rules (D17, D22, D54, D57, D73, D76); it differs from the retired Python loader only in edge cases ([[Architecture/Module-loader]]).

**Files and packages**

- The **project root** is the directory of the entry file. In a project with a `myla.toml` ([[Architecture/Project-tool]], D73), the project commands load files under `src/` with `src/` as their project root, nested ones included; the loaders take the root as a parameter for that ([[Architecture/Module-loader]]).

**Import forms**

- `std` is reserved: a folder `std/` or a file `std.my` at the program's root is an error at the import that reaches it, however it is written (`from .std.x import f` too), so that a program's own module is never named as the library's and gets none of its privileges (D255, [[MYLA-584]]); `std.*` is looked up in the library root only, and no package may be named `std`. A folder named `std` below the root (`sub/std/`) is a folder like any other.
- `ui` is the UI library beside the standard library ([[MYLA-1181]], D350): `import ui.app as app` and `from ui.view import View` reach the library root's `ui/`, so nothing is fetched. Its modules have none of the standard library's privileges: they are read and checked whole as the program's own modules are, they get the implicit modules below, and a raw-memory primitive is an error in them. `ui` is not reserved (the owner's decision of 2026-12-03): it is looked up as any name, so a program's own `ui/` folder or `ui.my`, and a package named `ui`, are allowed, and a module of theirs with the full name of a library module (a program's `ui.my` against the facade `ui`, its `ui/theme.my` against `ui.theme`) is the one the program's imports reach. The library's modules import each other relatively (`from .view import View`), so inside the library a program's module never replaces one of the library's: both can be in one program, as two modules. A module is the library's by where it was found, not by its name: the program's own `ui/x.my` is a module of the program like any other. When an error follows from such an import, a name the program's module doesn't have, the error says so, and where the library has the name:
- In a type, `m.T` names the type `T` that the module bound as `m` exports, the same type `from … import T` binds (D170, [[MYLA-371]]): `fun cli() -> args.Spec`, `let e: num.ParseIntError = …`, `[args.Spec]`, `deque.Deque<int>`. A module bound by its whole path (`import std.collections.deque`) is written so too, `std.collections.deque.Deque<int>`, and so is a module a module re-exports (`shapes.dq.Deque<int>` after `pub import .deque as dq` in `shapes`). A name that isn't a module bound in the file is an error (`unknown module 'geo' in the type 'geo.Point'`), and so is a type the module doesn't export (`module 'std.args' does not export a type 'Option'`) or a member that isn't a type (`'args.parse' is a function of module 'std.args', not a type`). A bound and an impl's trait name a module's trait the same way, `T: json.ToJson`, `impl json.ToJson for P` ([[MYLA-398]], [[Language/Methods-and-traits#bounds]]).
- A segment of a module path is a name or a primitive type's keyword (`bool`, `str`, `int8` … `uint64`), so `import std.str as s` and `from std.str import f` work ([[MYLA-320]]); an alias is a name, so `import std.str as str` is a parse error. (`int`, `char` and `float` are names anyway.)

**Implicit imports**

- The modules of the standard library that give the built-in types their methods, `std.str`, `std.char`, `std.int`, `std.float` (D199), `std.list`, `std.option` and `std.map`, are part of every program without an `import` (D164, [[MYLA-320]]), and so is `std.hash`, for the `Hasher`'s methods and the `Hash` impls of the built-in types (D163, [[MYLA-313]]): `s.trim()`, `xs.sorted()` and `m.get_or(k, 0)` work in a file that imports nothing. std.float, with the std.math it imports, is loaded only where a module of the program calls a method of one of its names or has an impl on a float type, so it costs a program that doesn't nothing (D258, [[Architecture/Module-loader]]).
- What a program doesn't call costs nothing in its binary: code generation starts at `main` and compiles only the functions and methods it reaches. Their `#test` cases are left out unparsed (`myla test` of the module's own file runs them). Checking their methods costs every program about 25 ms (2026-11-07, `8705818`), most of it std.int's ([[MYLA-320]] has the measurements).

**Packages (dependencies)**

- A build can have packages: libraries, each with a name and a directory, given as `--package name=dir` (or `--package dir`, [named by its folder](#a-packages-name)) to the commands that compile (`run`, `test`, `build`, `check` and `repl` of `build/myla`; D73 (6), D76, [[MYLA-92]]); the project commands of `build/myla` compute them from `myla.toml` ([[Architecture/Project-tool]], [[MYLA-94]]). A package `geo` with directory `G` behaves as if `G` were a directory `geo/` in the project root:

**A package's name**

- A package's name is its folder's name by default, and a `myla.toml` may set it (`[package] name`); where both are there, the file's name is the package's (D400 as the owner revised it, [[MYLA-1503]]). The folder of a package whose modules are in a `src/` is the folder above it, which holds its `myla.toml` as a project's does ([[Architecture/Project-tool]]).

**Private fields and methods**

- A field or method marked `priv` is reached only from the modules of its **package** (D395, [[MYLA-1480]]):
- a `priv` field can't be read, written or named in a struct pattern: `field 'r' of 'shapes.Circle' is private to package 'shapes'`, with a note naming where it is declared and, where the type has a public method of the field's name (a getter, D178), a help naming it. A struct pattern that leaves the field out is allowed (`Circle { name } => …`);
- The standard library is named `the standard library` there, the UI library `the UI library`, and the program by its name, `the program 'genbeya_lite'` (D400; `the program` where it has none; a package may have the same name, D988), as a package that imports a module of the program (an absolute import in a package is the program's) can reach its types but not their `priv` members.
- Inside a program `priv` protects nothing, as its modules are one package; it is a library's boundary against its users. What reads every field on the program's behalf keeps doing so: the derives (`#derive(Eq, Hash, Json, Toml)` write their impls in the type's package), the interpreter's report of a value and the native test harness's (`myla test --native`), so a type with `priv` fields still compares, hashes, encodes and prints as before. The harness's helpers are known by their names, `__myla_eq_…`, `__myla_repr_…` and `__myla_shown_…`, which no program can declare: names starting with `__myla_` are the toolchain's (D399, [[MYLA-1485]], [[Language/Lexical-structure]]).

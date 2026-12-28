# Methods on built-in types

Which methods of a list, a string or a number a program sees, and when two of one name are an error. Found with [[MYLA-2380]] (a documentation block that failed on Windows only) and [[MYLA-2391]]; written on 27 December 2026 at `7157997e`. The owner accepted option B on 28 December 2026 (D893 to D896); it is built ([[MYLA-2391]], [[MYLA-2435]], [[MYLA-2436]]), and [[Architecture/Type-checker#methods-and-traits]] says how. The sections below describe the state before. Part of [[Project/Proposals]].

[TOC]

## The rule today

A method belongs to its type, not to its module ([[Language/Methods-and-traits]]). For a type a module declares that is harmless: only programs that import the module have the type. A built-in type is everyone's, so:

- **Seen everywhere.** A public method on `[T]`, `str` or `int` can be called from every module of a program that loads the declaring module, for whatever reason and on whatever path. The checker has one table for the whole program, by type and name.
- **One per name.** Two public methods of one name on one type are an error, whichever modules declare them. Lists are one type here: `impl [int]` and `impl [str]` can't both have a `total`; so are maps.
- **The implicit modules** (`std.str`, `std.list`, `std.int` and the others, D164) are loaded into every program, so their names are always taken. That is meant, and tested: a program that gives `str` its own `trim` is told that std.str has one "which every program sees".

`priv` methods had the same rule until [[MYLA-2391]]: a program couldn't call std's `add_ints`, and couldn't have one either.

## Private methods (built)

A `priv` method is compared with the methods of its own package only. A package is what `priv` already means by it: std, lib/ui, lib/nn, a `--package`, or the program (D395). Where two packages have a method of one name on one type and at least one of the two is `priv`:

- each package's calls find its own;
- a call through a trait's bound finds the trait's, which is never `priv`;
- a third package's calls find the public one, or get the usual error that the method is private.

So a program's own `priv` method also goes before a public one of std. Within a package nothing changes: std's modules can call each other's `priv` methods, so two of one name in std are still a duplicate.

How: the `priv` method of the two gets a name of its own (`__list.add_ints$$std`), and the checker writes that name into the calls that mean it, as it does for other renamed callees. The interpreter, the lowering and the back ends still find a method by its type and name and didn't change. A program without such a pair has the names it had, and the same machine code.

## What goes wrong with public ones

**1. A name is taken by a module the program didn't ask for.** This program names nothing of std.simd:

```myla
import std.image as image

impl [int] {
    fun store(self) -> int { return self.len() }
}

fun main() {
    print([1, 2].store())
}
// output:
// 2
```

It prints 2 now. Before, it was an error:

```
type error: duplicate method 'store' for type '[T]'
note: 'store' for '[T]' is also defined in std.simd at <myla>/std/simd.my:34:5
```

It is the same with std.draw, std.font, std.window, std.image.imgproc, std.image.png, `ui` and `nn`: they load std.simd. So no program with a window can have a `store` on a list. When a module of std begins to use vectors, programs that import it can stop checking, on one target only if a target's module does it, as in [[MYLA-2380]].

**2. A method works by accident.** `xs.copy_runs(…)` is a method of std.pixels, an internal module no program can import. It works in every program that imports std.image, and is gone when the import goes.

**3. Two libraries can't be used together.** Two packages that each give `[int]` a `total` are an error in the program that imports both, and its author can change neither. (A library can avoid that now by marking its helpers `priv`.)

What is at stake in the repository, measured with a copy of the checker that logged each method call on a built-in type with the caller's and the method's module, over every module of `lib/` and every main file of `selfhost/`, `tools/` and `examples/` (326 entries, all check):

| Callers | Calls of another module's methods, no trait's | … whose module the caller neither imports nor gets implicitly |
| --- | ---: | ---: |
| Programs | 907 | 0 |
| lib/ui, lib/nn | 980 | 0 |
| lib/std (which gets no implicit modules) | 1,664 | 6, in 3 modules: `std.window`, `std.image.gif`, `std.test` |

The public names on built-in types outside the implicit modules are few: `store` of std.simd, and the eleven of std.pixels.

## Options

### A. Visible only where the module is imported

A method on a built-in type is seen in the modules that import the declaring one, or one that passes it on with `pub import`, and in its own package. Trait impls stay global, as in Rust and Swift: a bound or a derive needs them where no one names the module.

- **Fixes** all three problems. It is what Rust's extension traits do. Swift had Myla's rule of today and offers this one as `MemberImportVisibility` (SE-0444), off by default since it breaks programs.
- **Rejects** programs that call a method without the import. In the repository only the six calls above; how many outside is unknown.
- **Checker:** the loader hands over which module imports which (it has them, `Module.targets`); a lookup filters by it; a call that sees two is an error that names both. "No method `store`" needs a help that says which module to import.
- **Lowering and interpreter:** nothing. Every method that isn't the only one of its name gets a name of its own, as `priv` ones do now.
- **Language server:** completion and definition go by the file's imports. They nearly do: it reads only the modules a file imports itself.

### B. A duplicate only where both are visible

All methods stay callable from everywhere, as today. Two public ones of one name are an error only if the module declaring one imports the other's module (or that one is implicit, so always seen). Otherwise each package calls its own. A third package's call takes the one whose module it imports, and is an error naming both if it imports both or neither.

- **Fixes** 1 and 3. Problem 2 stays: a method can still be called without its import.
- **Rejects nothing** that checks today: only programs that are an error now have two methods of a name.
- **Checker:** the imports, as in A, used in the one place that decides on a duplicate (`place_method`) and in the lookup, only for a name that is there twice.
- Two *trait* impls whose methods share a name on one type stay an error: a bound's call finds its method by the plain name. The program's method, not std's, is the one renamed, as the back ends know some of std's by name (`__list.store`).
- **Lowering and interpreter:** nothing. **Language server:** `methods_of` already puts the methods of a name in an order; the imported one goes before the others.

### C. The program's own method wins, with a warning

As B without looking at imports: a package's own method goes before every other package's, and a method that hides one of an implicit or imported module is warned of.

- **Fixes** 1 and 3 and needs no imports from the loader: the smallest change, a condition less in `place_method`, and the warning.
- **Rejects nothing**, but a program may then replace `str.trim` for itself. Readers of `s.trim()` have to know which one they see, and a method std adds later is hidden without a word unless the warning is read. That is the error the implicit modules have on purpose.
- **Lowering and interpreter:** nothing. **Language server:** the order again.

### D. Leave it

Nothing to build. std and the libraries keep their helpers `priv`, and a test keeps std.simd out of programs that don't ask for it ([[tests/burn/test_lazy_std.py]]). Problem 1 stays for `store` in every program with a picture or a window, and for each public name std adds.

| | A | B | C | D |
| --- | --- | --- | --- | --- |
| A module behind the program's back takes a name | fixed | fixed | fixed | stays |
| Two libraries with one name | fixed | fixed | fixed | stays |
| A method works without its import | fixed | stays | stays | stays |
| Rejects programs that check today | yes | no | no | no |
| Hides a method the reader expects | no | no | yes, warned | no |
| The loader hands over the imports | yes | yes | no | no |

## Recommendation

**B, and std's internal methods `priv`.** B removes the errors nobody can explain from the program's text and keeps the one that helps, a name the program does see. It rejects nothing, and the renaming it needs is built. A is the cleaner rule, and B is a step towards it: the imports reach the checker, and only the visibility of an unimported method would be left to decide. C is cheaper but gives up the error on `trim`.

The eleven methods of std.pixels are internal and should be `priv` whatever is decided (D528). They can be, since std is one package.

B isn't built: it lets programs check that don't today, which is a rule of the language.

## The decisions, as they would be worded

| # | Decision | Rationale |
| --- | --- | --- |
| D893 | **A `priv` method is compared with its own package's methods only** ([[MYLA-2391]]). Beside another package's method of the same name on the same type, each package calls its own; a trait's method is never `priv`, so a bound's call finds the trait's | A name a program can't use can't be in its way; std can add private helpers on lists and numbers without breaking a program |
| D894 | **Two public methods of one name on a type are a duplicate only where both are visible** ([[MYLA-2435]]): the module declaring one imports the other's, or the other's is implicit. Otherwise each package calls its own, and a third package's call the one it imports; an error names both where that doesn't decide | What a module imports for itself is no part of what its users asked for. Rejects no program. Alternatives: visible only where imported (rejects programs), the program's own wins with a warning (hides `trim`) |
| D895 | **The methods of std's internal modules on built-in types are `priv`** ([[MYLA-2436]]) | They can be called today by programs that can't import their module; D528 meant them |
| D896 | **A method can be called without importing its module, for now** | To be decided again once D894 is built: the repository would need six imports, programs outside an unknown number |

## Open questions

1. B's third package that imports neither: an error naming both, as recommended, or the first loaded?
2. Should A follow, with a warning for a release first?

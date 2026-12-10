# Tutorial

A walk through Myla in eleven short chapters, in the order of the examples, a twelfth on writing a program with a window and a thirteenth on translating one ([[Getting started#the-examples-in-reading-order]]). Each chapter shows a few whole programs: every one of them runs as shown, in the interpreter (`build/myla interp`) and natively (`build/myla build`, or `build/myla run`, which builds and runs), and prints what its `// output:` lines say (the wiki's code is tested, D114). Copy one into a file and run it; then change it.

Why the language is the way it is: [[Why Myla]]. Everything in full: [[Language]]. The website has an interactive course with exercises of its own (`learn/`).

| Chapter | What it shows | Examples to read beside it |
| --- | --- | --- |
| [[Tutorial/First-steps]] | A program, `let` and `var`, types, functions | `hello.my`, `variables.my`, `functions.my` |
| [[Tutorial/Control-flow]] | `if` as a statement and as a value, loops, ranges | `control_flow.my`, `loops.my` |
| [[Tutorial/Structs-and-methods]] | Structs, methods, `var self`, value semantics | `structs.my`, `methods.my` |
| [[Tutorial/Enums-and-match]] | Enums with data, `match`, `Option`, `Result` and `?` | `enums.my`, `option-result.my` |
| [[Tutorial/Collections-and-text]] | Lists, maps, strings, characters, f-strings | `lists.my`, `maps.my`, `strings.my`, `interpolation.my` |
| [[Tutorial/Functions-as-values]] | Lambdas, closures, `\|>`, partial application | `closures.my`, `pipelines.my` |
| [[Tutorial/Generics-and-traits]] | Generic functions and types, traits, operators | `generics.my`, `traits.my`, `operators.my` |
| [[Tutorial/Iterators]] | `Iterator<T>`, `for` over one, `std.iter` | `iterators.my` |
| [[Tutorial/Modules-tests-and-projects]] | Imports, `#test`, `myla test`, `myla new` | `attributes.my`, `modules/` |
| [[Tutorial/Files-and-errors]] | Files, processes, errors as values | `readfile/`, `subprocess/` |
| [[Tutorial/Concurrency]] | `async`, `await`, actors, channels | `concurrency.my` |
| [[Tutorial/Building-a-user-interface]] | A window with `lib/ui`: a model and its messages, views and modifiers, bindings, a view's own state (`view`), jobs, themes, testing with `ui.test` | `ui_counter.my`, `ui_todo.my`, `ui_converter.my`, `ui_settings.my`, `ui_timer.my`, `ui_notes.my`; a bigger one, the project `genbeya_lite/` |
| [[Tutorial/Translating-a-program]] | Messages in catalogs, `myla i18n gen` and `check`, a locale added, numbers and dates by the locale | the project `i18n_cli/` |

[SUBPAGES]

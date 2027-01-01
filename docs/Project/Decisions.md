# Decisions

The locked design decisions, newest first: the first ones while the language was designed (June 2026), the later ones as it grew (to D387 in December 2026). They are the "why" behind the rules on the [[Language]] pages. A decision is settled: changing one means adding a new numbered decision that supersedes it, not editing the old entry, which gets an italic note naming the new one. An entry may gain a dated clause when a later task applies its decision to a case it left out, as D170 did for bounds.

Links in the early entries point at the design documents in [[Archive]], where those decisions are discussed in detail; the later entries link their tasks.

## Adding a decision

Add a row at the top with the next number (D1059, …; of round 2 D1023 to D1034, D1037 and D1039 to D1050 are proposed, D1051 to D1058 are held for the lanes, and D1035, D1036 and D1038 were not used; of round 1 D995, D996, D999 to D1007 and D1009 to D1022 are proposed and D997, D998 and D1008 were not used; D975 to D993 were decided by the owner on 2026-12-31, and D994 was not used; D951 to D957, D960 to D969 and D972 were accepted by the owner on 2026-12-29, D966 with the warning of [[MYLA-2553]], and D974 is the owner's; D970, D971 and D973 were not used; D941 to D943 and D945 to D950, async methods in traits, were accepted by the owner on 2026-12-28, and D945 replaces D934; D944 and D958 were not used; D957 replaces D959; D926, D927, D930 to D933, D935 and D936 were accepted by the owner on 2026-12-28; D937 to D939 were not used; D880, D887, D898, D906, D907 and D909 were answered by the owner on 2026-12-28; D879, D883, D884, D888 to D890, D893 to D896 (methods on built-in types), D897, D899 to D905 and D908 (trait objects) were accepted by the owner on 2026-12-28; D879 to D896 and D910 to D925 are set aside for the round's lanes; D864, D867 to D869 and D873 to D875 were accepted by the owner on 2026-12-27, and D863 declined; D865 to D878 are set aside for the round's lanes; D830 and D831 were accepted by the owner on 2026-12-27; D837, D838, D844, D845, D851 to D853, D856 and D857 were accepted by the owner on 2026-12-27; D823 to D862 are set aside for the round's lanes; D811 to D813 and D815 to D818 were accepted by the owner on 2026-12-27, D814 and D819 to D822 are unused; D758 was confirmed by the run of pull request 107 and is accepted; D734, D735, D740 to D742, D752 to D754 and D759 were accepted by the owner on 2026-12-25; D746 to D749 (checks out of loops, lane H1), D755, D760, D769, D770, D775 to D791 and D796 to D810 on 2026-12-26 (D781 in place of the proposals D767 and D768; D771 is dropped); D707 was accepted with them, after the run of pull request 107; D686, D690, D691, D700 to D702, D708, D709, D714 to D717, D723 to D725, D728 and D729 were accepted by the owner on 2026-12-25 (D701 until D790's primitive takes its place); set aside for the lanes started on 2026-12-25: D734 to D739 (G1), D740 to D745 (G2), D746 to D751 (H1), D752 to D757 (H3), D758 to D762 (H4); set aside for the lanes of 2026-12-24's follow-up round: D728 to D733 (F2), D686 to D688 (B1), D690 to D699 (F1), D700 to D706 (F3), D707 to D713 (F4), D714 to D722 (F5), D723 to D727 (F6), D689 isn't used; D660 (a fast path on raw memory beside a plain loop: lane W1; 2026-12-24) was accepted by the owner on 2026-12-24, D661 to D665 aren't used, D666 (x86-64 may swap a float sum's or product's operands: lane X1; 2026-12-24) was accepted by the owner on 2026-12-24, D667 to D675 aren't used, D676 to D678 (aarch64's registers: lane X2; 2026-12-24) were accepted by the owner on 2026-12-24, D679 to D685 aren't used; D640 to D644, D646 and D647 (hardware acceleration: the design round's P1 to P8; 2026-12-24) were accepted by the owner on 2026-12-24, D646 as a postponement in the owner's wording, D645 on the same day after a question; D625 to D627, D630 and D631 (internal modules, std's folders: lane S1; 2026-12-24) were accepted by the owner on 2026-12-24, D625 with a list of public modules as the other form, D628 and D629 on the same day after questions (nn stays a library beside std), D632 to D635 (the list of public modules; 2026-12-24) were accepted by the owner on 2026-12-24, D636 to D639 (`except`, [[MYLA-2041]]; 2026-12-24) were accepted by the owner on 2026-12-24, D648 to D653 (CI's time; 2026-12-24) were accepted by the owner on 2026-12-24, D654 to D659 aren't used; D613 to D624 (lib/ui's follow-ups; 2026-12-23) were accepted by the owner on 2026-12-23, D606 to D612 aren't used; D599 to D605 (std.window on Wayland; 2026-12-23) were accepted by the owner on 2026-12-23, D599 as Wayland first; D539 to D543 and D565 to D567 (the docs for readers, the tools' messages, two checks of the checker; 2026-12-22) were accepted by the owner on 2026-12-22; D544 to D548 (the font switch), D554 to D557 (Windows accessibility) and D560 to D564 (French, Italian, Vietnamese), of 2026-12-22, were accepted by the owner on 2026-12-22, D558 and D559 aren't used; D549 to D551 (features, a default that fixes a type parameter, `async let` arguments; 2026-12-22) were accepted by the owner on 2026-12-22, D552 and D553 aren't used; D568 to D575 (animation in lib/ui) and D591 to D598 (lib/nn: neural networks), of 2026-12-23, were accepted by the owner on 2026-12-23, D591 with the tools carrying `lib/nn`; D576 to D583 (input methods; 2026-12-23) were accepted by the owner on 2026-12-23; D584 to D590 (a window without the system's frame, lib/ui's title bar; 2026-12-23) were accepted by the owner on 2026-12-23, D588 as one look on every system; D518 to D522, D525 to D530 and D532 to D538 (binary size, compiler and std follow-ups, Monaspace Neon as the carried font "Myla Mono"; 2026-12-22) were accepted by the owner on 2026-12-22, D518 with names kept under `-g` or `--symbols`, D520 with accessibility in by default, D521 as D536 covers it; D511 to D515 (lane C1: the themes' tokens, drag payloads, the language in the bridges, lib/ui's numbers, the audit's `wrapped` rule; 2026-12-22) were accepted by the owner on 2026-12-22, D516 and D517 aren't used, D523 and D524 aren't used, D531 isn't used; D459 to D479 and D490 to D510 (accessibility's tree, audit, snapshot and its two bridges; std.dbus; std.i18n, `myla i18n` and internationalization in lib/ui; 2026-12-10) were accepted by the owner on 2026-12-22, who chose for D490 and D497 what was built, each bridge on by default with a way to turn it off, and for D462 that lib/ui's themes are fixed to meet AA; D489 isn't used; D480 to D488 (internationalization, [[Project/Proposals/Internationalization]]) were accepted by the owner on 2026-12-10 with their own answers: Fluent, usable in any program, the module committed, `en-GB`, `en-US` and `de-CH` first, right-to-left and catalogs loaded at run time later; D450 to D458 (accessibility, [[Project/Proposals/Accessibility]]) and D434 to D442 (the automation server and its follow-ups), of 2026-12-09, were accepted by the owner on 2026-12-10, who has no screen reader to check with, so D458's manual check waits for someone who has; D443 to D449 weren't used; D427 to D433 (what the `view` declaration's build left to choose, 2026-12-09) were accepted by the owner on 2026-12-09; D419 to D426 (the `view` declaration, built as sugar over slots) are the owner's answers of 2026-12-09 and replace D397; D412 to D418 (package names on the command line, reserved names, lib/ui's slot follow-ups, focus and private internals) were accepted by the owner on 2026-12-09; D399 and D400 (private fields) and D410 and D411 (Genbeya Lite on slots), of 2026-12-07, were accepted by the owner on 2026-12-08, D400 as revised (a package's name is its folder's unless `myla.toml` sets it); D401 to D409 weren't used; D390 to D398 (a view's own state) were accepted by the owner on 2026-12-07, D397 to be reconsidered once slots are in use; D388 and D389 (the browser, 2026-12-06) were accepted by the owner on 2026-12-06; D382 to D387 (the first step of the GUI plan's order, 2026-12-06) were accepted by the owner on 2026-12-06; D381 is the owner's own choice of 2026-12-05, Fira Code carried by the tools; D378 to D380 are the performance round's of 2026-12-04, accepted by the owner on 2026-12-05; D364 to D367 are the editor plan's and D368 to D377 Genbeya Lite's, accepted by the owner on 2026-12-04 (with D371 the owner isn't sure about one font face whose bold and italic are synthesized: real faces are [[MYLA-1331]] and [[MYLA-1283]]); D349 to D363 are round 9's, accepted by the owner on 2026-12-03, D350 with its part (3) revised: `ui` is an ordinary name; round 8 gave out D315 to D347, of which D324, D325, D327, D329 to D332, D335, D336, D339, D340 and D347 weren't used), today's date, the decision and the reason, and update the affected [[Language]] or [[Architecture]] pages. Decisions that tasks need are referenced from the task (for example [[MYLA-6]] asks for one on float-to-integer casts).

## Index

| # | Date | Decision | Changed by |
| --- | --- | --- | --- |
| [D1050](#d1050) | 2026-12-31 | A list's current section header stays at the top unless `.sticky_headers(false)` |  |
| [D1049](#d1049) | 2026-12-31 | `sections` takes the groups, an id, the items, a key, a header and a row, as `tree` does |  |
| [D1048](#d1048) | 2026-12-31 | A constant shifted by its width or more is an error when it is checked |  |
| [D1047](#d1047) | 2026-12-31 | Two parameters of one name are an error |  |
| [D1046](#d1046) | 2026-12-31 | An HTTP request chunked twice is refused; a response that says it twice is read once |  |
| [D1045](#d1045) | 2026-12-31 | A test that something isn't held sets every other limit out of reach; the answer that doesn't come is the failure |  |
| [D1044](#d1044) | 2026-12-31 | The preview's clipboard is asked for: the editor's text is read only when a paste needs it |  |
| [D1043](#d1043) | 2026-12-31 | The extension's test in a real VS Code is a CI job of its own, with VS Code pinned and not cached |  |
| [D1042](#d1042) | 2026-12-31 | `ui.test` keeps the small test font; the pinned pictures name the carried one |  |
| [D1041](#d1041) | 2026-12-31 | A system font's outlines are read from its file one glyph at a time |  |
| [D1040](#d1040) | 2026-12-31 | A hidden pointer and one of the program's own are variants of `Cursor` |  |
| [D1039](#d1039) | 2026-12-31 | The clipboard's formats are MIME names with bytes, all offered in one call; text is always `text/plain` in UTF-8 |  |
| [D1037](#d1037) | 2026-12-31 | A method that keeps its `self` has a second entry that takes the receiver over, chosen at each call |  |
| [D1034](#d1034) | 2026-12-31 | A run of `test_faults.py` that the system killed counts neither as noticed nor as missed, and is named |  |
| [D1033](#d1033) | 2026-12-31 | A pass's cases are the IR or the source as text in and what changed as text out |  |
| [D1032](#d1032) | 2026-12-31 | A popover that leaves the focus where it is doesn't use up a press outside, and nothing in it is picked at first |  |
| [D1031](#d1031) | 2026-12-31 | A shortcut of the focused view is a method of its own, `.focused_shortcut` |  |
| [D1030](#d1030) | 2026-12-31 | Only Markdown's parse is kept between rebuilds, per element; there is no public memo |  |
| [D1029](#d1029) | 2026-12-31 | A link to a heading of its own page scrolls there, and `on_link` isn't called |  |
| [D1028](#d1028) | 2026-12-31 | The language server reads an imported module without its functions' bodies |  |
| [D1027](#d1027) | 2026-12-31 | The language server keeps types as text, looked up in the file that declares them |  |
| [D1026](#d1026) | 2026-12-31 | The names of time zones on Windows come from a table of CLDR's, only in programs that look one up |  |
| [D1025](#d1025) | 2026-12-31 | A moment is a `DateTime` in UTC, a place a `Zone`, a moment there a `Zoned`, whose wall time is a `DateTime` too |  |
| [D1024](#d1024) | 2026-12-31 | A program built by `myla run` carries its source lines and prints them with a runtime error itself |  |
| [D1023](#d1023) | 2026-12-31 | A file on the command line is loaded with its project; `--root` turns it off |  |
| [D1022](#d1022) | 2026-12-31 | The interpreter refuses C, `myla test` builds such a file natively, and `myla bind` reads headers later, never in a build |  |
| [D1021](#d1021) | 2026-12-31 | `#export` and `myla build --lib` make a shared library and its header; it starts itself, and a runtime error aborts |  |
| [D1020](#d1020) | 2026-12-31 | Callbacks from C are named functions on the calling thread; a foreign thread is a runtime error at first |  |
| [D1019](#d1019) | 2026-12-31 | A plain C call holds its worker; an `async fun` in `extern` runs on a helper thread; `#pinned` actors come later |  |
| [D1018](#d1018) | 2026-12-31 | A program with C is linked dynamically; static archives may go in; no C is compiled |  |
| [D1017](#d1017) | 2026-12-31 | A program with C starts and ends through libc, its workers are pthreads and their state is thread-local; other programs stay as they are |  |
| [D1016](#d1016) | 2026-12-31 | C handles go through D181's table of generations; they enter no task, except in an actor or with `#shared("why")` |  |
| [D1015](#d1015) | 2026-12-31 | `str` and lists cross to C for the call only; `out`, `inout` and `errno` become results |  |
| [D1014](#d1014) | 2026-12-31 | `extern` and `std.raw` need the consent of D782 in both manifests, a single file `--link` |  |
| [D1013](#d1013) | 2026-12-31 | C is declared in `extern "library"` blocks, with opaque types and C structs |  |
| [D1012](#d1012) | 2026-12-31 | Once [[MYLA-2593]] and [[MYLA-2594]] are done, the functions whose cases see one answer only may not grow in number, per module |  |
| [D1011](#d1011) | 2026-12-31 | A module's coverage has fallen when its share is lower and more of its functions are untested than recorded; a call from a test function counts; a new module starts at 80 % |  |
| [D1010](#d1010) | 2026-12-31 | Sorting for people compares letters, then accents, then case, and numbers by their value |  |
| [D1009](#d1009) | 2026-12-31 | lib/ui's words are UAX #29's, with two exceptions |  |
| [D1007](#d1007) | 2026-12-31 | An input of the REPL is a scope for its child tasks and its `defer`s |  |
| [D1006](#d1006) | 2026-12-31 | A rename is refused when a file that doesn't parse, and whose imports reach the declaration, has the name |  |
| [D1005](#d1005) | 2026-12-31 | The language server's workspace leaves out folders that begin with a dot or that a `.gitignore` names |  |
| [D1004](#d1004) | 2026-12-31 | The bounds of `myla check` and `myla interp` stay about 5 % over the count |  |
| [D1003](#d1003) | 2026-12-31 | A test that no CI machine runs fails CI, unless `tests/burn/_local_only.py` lists it with a reason |  |
| [D1002](#d1002) | 2026-12-31 | The size a program asks for is its body's when lib/ui adds a title bar unasked; with `.Drawn` the bar is part of the size |  |
| [D1001](#d1001) | 2026-12-31 | A picture whose list doesn't match its size is an `Err(Mismatch)` on every system, too long included |  |
| [D1000](#d1000) | 2026-12-31 | An example's function counts as tested when a `#test` function calls it |  |
| [D999](#d999) | 2026-12-31 | A pointer action of a test that can't reach its element fails; a press outside a layer is `press_at` |  |
| [D996](#d996) | 2026-12-31 | `early_defer` warns when a `defer` uses what a `become` hands on |  |
| [D995](#d995) | 2026-12-31 | The warning for an awaited call that writes an actor's field back is `reentrancy` too |  |
| [D993](#d993) | 2026-12-31 | The next locales are Spanish, Portuguese and Dutch |  |
| [D992](#d992) | 2026-12-31 | Catalogs loaded at run time come only from a folder the program names |  |
| [D991](#d991) | 2026-12-31 | The website's UI demos share one module, with a bound on its size |  |
| [D990](#d990) | 2026-12-31 | The tests are looked through for what they test, and the share of functions with cases may not fall |  |
| [D989](#d989) | 2026-12-31 | `std.bigint` has a second form of four loops where `mul_high` is an instruction |  |
| [D988](#d988) | 2026-12-31 | A program and a package of the same name are told apart in the message |  |
| [D987](#d987) | 2026-12-31 | A module's longer second path is an error that names the short one |  |
| [D986](#d986) | 2026-12-31 | A file's bytes come into a program with `embed("path")`, the value of a constant |  |
| [D985](#d985) | 2026-12-31 | `#derive(Ord)` orders by the fields as declared, an enum by its variants and then the payload |  |
| [D984](#d984) | 2026-12-31 | A program that only imports `std.process` isn't built with the task runtime |  |
| [D983](#d983) | 2026-12-31 | Pointer events carry no modifiers, and components keep `out` |  |
| [D982](#d982) | 2026-12-31 | A context menu built when it opens is a second method that takes a function |  |
| [D981](#d981) | 2026-12-31 | Headline text is bold by default |  |
| [D980](#d980) | 2026-12-31 | On Wayland the first finger is the left button |  |
| [D979](#d979) | 2026-12-31 | `myla run` shows a runtime error's source line from the place the runtime hands it |  |
| [D978](#d978) | 2026-12-31 | Three design rounds beside the building: a C FFI, data-parallel loops, the shaping of text |  |
| [D977](#d977) | 2026-12-31 | One pull request for each round of lanes |  |
| [D976](#d976) | 2026-12-31 | Thirty-five open tasks are closed without code |  |
| [D975](#d975) | 2026-12-31 | Review tasks are checked by the coordinator and moved |  |
| [D974](#d974) | 2026-12-29 | `become` between named functions keeps its limit of argument words |  |
| [D972](#d972) | 2026-12-29 | The quick fix "Implement the missing methods" writes `async fun` wherever the trait does |  |
| [D969](#d969) | 2026-12-29 | `File` is `AsyncRead` and `Close`, not `AsyncWrite` |  |
| [D968](#d968) | 2026-12-29 | A line's limit is a method of `Buffered`, `set_max_line(n)` |  |
| [D967](#d967) | 2026-12-29 | `become await` calls a method that changes its receiver only on `self` |  |
| [D966](#d966) | 2026-12-29 | `become await` ends the function's children, `defer`s and owners before the call, in every case |  |
| [D965](#d965) | 2026-12-29 | Whether a call writes the object back follows the trait's receiver, not the impl's |  |
| [D964](#d964) | 2026-12-29 | Behind an object, the value inside decides the turn |  |
| [D963](#d963) | 2026-12-29 | Until the wrappers of [[MYLA-2491]], a type with a plain method, or an actor, is refused where it would become an object of a trait with async methods |  |
| [D962](#d962) | 2026-12-29 | An async `var self` method on an object in an actor's state writes its object back over whatever is there by then |  |
| [D961](#d961) | 2026-12-29 | `await self.m()` of an actor's own plain method is an ordinary call, with no turn for others |  |
| [D960](#d960) | 2026-12-29 | For an actor, a trait's methods that must be async are those with `self` |  |
| [D959](#d959) | 2026-12-29 | A `become` can't call or pass on a function value held in something a `become` handed over | D957 |
| [D957](#d957) | 2026-12-29 | A `become` of a function value goes to a second entry that owns the environment and the arguments |  |
| [D956](#d956) | 2026-12-28 | CI's jobs install Ubuntu packages only through a group of `scripts/ci_packages.py` |  |
| [D955](#d955) | 2026-12-29 | Lists of integers, `bool` and `char` compare as one block, by one routine in Myla |  |
| [D954](#d954) | 2026-12-29 | A narrow integer is extended where its value is read |  |
| [D953](#d953) | 2026-12-28 | A compiler bug found while a function is lowered or verified is an `internal error` at the program's place |  |
| [D952](#d952) | 2026-12-29 | An awaited `var self` call moves its receiver into the frame and back |  |
| [D951](#d951) | 2026-12-29 | A value that enters or leaves an actor is copied by the call, while the caller still holds its own actor |  |
| [D950](#d950) | 2026-12-28 | No language feature for a function that is both sync and async |  |
| [D949](#d949) | 2026-12-28 | `net.LineReader` goes, for one buffered reader over every stream |  |
| [D948](#d948) | 2026-12-28 | `AsyncRead`, `AsyncWrite` and `Close` in std.io, their methods `read_async` and `write_async` |  |
| [D947](#d947) | 2026-12-28 | `become` hands over function values made in the function and may stand in a lambda |  |
| [D946](#d946) | 2026-12-28 | `become await f(x)` in an async function |  |
| [D945](#d945) | 2026-12-28 | `become` on an object always hands the object and the arguments over, by a second table entry |  |
| [D943](#d943) | 2026-12-28 | An actor implements a trait whose methods are all async, with its ordinary methods |  |
| [D942](#d942) | 2026-12-28 | A plain `fun` meets an async requirement |  |
| [D941](#d941) | 2026-12-28 | A trait may declare `async fun`, called through bounds and through objects |  |
| [D940](#d940) | 2026-12-28 | CI runs no emulator: no Wine and no qemu on GitHub's machines |  |
| [D936](#d936) | 2026-12-28 | A number's hole always uses the language's own text, even where a program writes `impl Format for int` |  |
| [D935](#d935) | 2026-12-28 | A spec that doesn't fit the type inside an object is an error at the call `o.format(spec)`, and a hole ignores it |  |
| [D934](#d934) | 2026-12-28 | `become o.m(x)` on an object is a jump only when the object and the arguments are the caller's | D945 |
| [D933](#d933) | 2026-12-28 | A `const` can't be an object, and a `#test` case can't compare one |  |
| [D932](#d932) | 2026-12-28 | An expected object type is no hint for a result that is a bare `T` |  |
| [D931](#d931) | 2026-12-28 | A conversion to an object is an ordinary cast node |  |
| [D930](#d930) | 2026-12-28 | `Format` among an object's traits works in the interpreter for every type, the built-in ones too |  |
| [D927](#d927) | 2026-12-28 | What a file sees of another module's methods includes what that module passes on with `pub` |  |
| [D926](#d926) | 2026-12-28 | A call in a file that sees both its own package's public method and an imported one of that name is an error that names both |  |
| [D909](#d909) | 2026-12-28 | Async methods and actors behind trait objects come with [[MYLA-434]] |  |
| [D908](#d908) | 2026-12-28 | std keeps its bounds, and one function stays a function value |  |
| [D907](#d907) | 2026-12-28 | No `some Shape` in a parameter for now |  |
| [D906](#d906) | 2026-12-28 | A trait object may have several traits, written with `+` as in bounds |  |
| [D905](#d905) | 2026-12-28 | A trait object is one word, laid out like a closure's environment, with one method table for each concrete type |  |
| [D904](#d904) | 2026-12-28 | No way back from a trait object to the concrete type at first |  |
| [D903](#d903) | 2026-12-28 | A trait object has no `==`, no order and is no map key; it prints with `Format` among its traits |  |
| [D902](#d902) | 2026-12-28 | `any Shape` meets the bound `T: Shape` |  |
| [D901](#d901) | 2026-12-28 | A trait qualifies for `any` as a whole |  |
| [D900](#d900) | 2026-12-28 | A trait object is a value |  |
| [D899](#d899) | 2026-12-28 | A value becomes an object by itself where the destination's type is written so, elsewhere with `as` |  |
| [D898](#d898) | 2026-12-28 | A trait object's type is written `any Shape` |  |
| [D897](#d897) | 2026-12-28 | Myla gets trait objects |  |
| [D896](#d896) | 2026-12-28 | A method stays callable without an import of its module, for now |  |
| [D895](#d895) | 2026-12-28 | The methods that std's internal modules put on built-in types become `priv` |  |
| [D894](#d894) | 2026-12-28 | Two public methods of one name on a type are a duplicate only where both are visible |  |
| [D893](#d893) | 2026-12-28 | A `priv` method is compared with its own package's methods only |  |
| [D890](#d890) | 2026-12-28 | std.simd has no `float64x2` to or from 64-bit integers and no product of 64-bit lanes |  |
| [D889](#d889) | 2026-12-28 | Two `float64x2` give one `int32x4` or `float32x4` |  |
| [D888](#d888) | 2026-12-28 | std.int's `min` and `max`, std's searches and its sort stay an `if` |  |
| [D887](#d887) | 2026-12-28 | An explicit choice without a branch is `a.select(cond, b)` |  |
| [D884](#d884) | 2026-12-28 | A position in the IR carries its file |  |
| [D883](#d883) | 2026-12-28 | A small function is copied into its callers whatever file declares it |  |
| [D880](#d880) | 2026-12-28 | Linux in 4 shards and Windows in 5 |  |
| [D879](#d879) | 2026-12-28 | The language server's scenarios run against one build |  |
| [D875](#d875) | 2026-12-27 | An async function that suspends keeps the dispatch on wasm32 until a program needs otherwise |  |
| [D874](#d874) | 2026-12-27 | The compiler turns no other `if` value into a select |  |
| [D873](#d873) | 2026-12-27 | An `if` value of 1 and 0, -1 and 0 or `true` and `false` has no branch, and any other `if` value branches on its condition directly |  |
| [D869](#d869) | 2026-12-27 | A sorting network in std comes with a case that runs it on all 0/1 inputs its precondition allows |  |
| [D868](#d868) | 2026-12-27 | A float filter keeps the rows it reads, not whole pictures of float64 |  |
| [D867](#d867) | 2026-12-27 | A small helper that a hot loop of another part calls may have a second copy there |  |
| [D864](#d864) | 2026-12-27 | Windows' burn suites run in 4 shards once `test_std_modules` is split |  |
| [D863](#d863) | 2026-12-27 | The documentation's blocks are built natively many to one program |  |
| [D857](#d857) | 2026-12-27 | A test helper that other parts' cases need lives in the part that needs it, or in a part of its own when several do, never in `cases` |  |
| [D856](#d856) | 2026-12-27 | A split module's `impl` of another module's type stays in the root |  |
| [D853](#d853) | 2026-12-27 | `if c { 1 } else { 0 }` compiles without a branch |  |
| [D852](#d852) | 2026-12-27 | Two-result intrinsics wait until a module can ask whether `mul_high` is an instruction |  |
| [D851](#d851) | 2026-12-27 | `std.bigint` has 64-bit limbs, multiplied by halves |  |
| [D845](#d845) | 2026-12-27 | The loop shapes that real programs hardly gain from stay |  |
| [D844](#d844) | 2026-12-27 | The IR verifier's check of cells runs in every build |  |
| [D838](#d838) | 2026-12-27 | `blend_over` in std.pixels is the one place that lays a row of RGBA pixels over another |  |
| [D837](#d837) | 2026-12-27 | std.image.imgproc's integer row sums may wrap in int32 where the final sum provably fits |  |
| [D831](#d831) | 2026-12-27 | aarch64 makes the address of a row at a constant distance before the loop, and uses no `ldp`/`stp` |  |
| [D830](#d830) | 2026-12-27 | Small functions of vectors are copied into their callers, their vectors as values |  |
| [D818](#d818) | 2026-12-27 | One debugging flag, `gen_main --bodies`, for everything the compiler replaces |  |
| [D817](#d817) | 2026-12-27 | `add_carry` and `sub_borrow` have a body only |  |
| [D816](#d816) | 2026-12-27 | The interpreter may compute a std.int method itself |  |
| [D815](#d815) | 2026-12-27 | `std.simd.native()` says whether vectors are instructions |  |
| [D813](#d813) | 2026-12-26 | Async functions that suspend keep the dispatch on wasm32 |  |
| [D812](#d812) | 2026-12-26 | A wasm32 function with nothing in memory has no frame |  |
| [D811](#d811) | 2026-12-26 | On wasm32 every function has nested loops and locals |  |
| [D810](#d810) | 2026-12-26 | On wasm32 the engine may choose a NaN's bits |  |
| [D809](#d809) | 2026-12-26 | On wasm32 functions with vectors get nested loops and locals now |  |
| [D808](#d808) | 2026-12-26 | An engine without simd128 gets a clear error |  |
| [D807](#d807) | 2026-12-26 | Clang always gets `-msimd128` for wasm32 |  |
| [D806](#d806) | 2026-12-26 | A name the compiler knows is std.simd's method only where std.simd declares it |  |
| [D805](#d805) | 2026-12-26 | Float `min` and `max` of vectors take four instructions or more on aarch64 |  |
| [D804](#d804) | 2026-12-26 | A back end may join operations into names only it knows |  |
| [D803](#d803) | 2026-12-26 | On aarch64 a vector that lives across a call is in the frame |  |
| [D802](#d802) | 2026-12-26 | Masks get `bitand`, `bitor` and `bitxor` |  |
| [D801](#d801) | 2026-12-26 | A vector is 16 packed bytes wherever it is stored, on every target |  |
| [D800](#d800) | 2026-12-26 | A vector's last element is checked first, and shift counts are taken modulo the lane's bits |  |
| [D799](#d799) | 2026-12-26 | `#track_caller` may stand on a trait's function without `self` |  |
| [D798](#d798) | 2026-12-26 | `sum()` of 8 and 16 bit lanes is an `int` |  |
| [D797](#d797) | 2026-12-26 | No `lt`, `le`, `min` and `max` of 64-bit integer lanes |  |
| [D796](#d796) | 2026-12-26 | Vectors have `signed()` and `floats()` beside `bits()` |  |
| [D791](#d791) | 2026-12-26 | A primitive `__heap_trim()` gives the kept big cells back |  |
| [D790](#d790) | 2026-12-26 | A primitive `__plain_size(xs)` gives the size of a list's element |  |
| [D789](#d789) | 2026-12-26 | The documentation names the two cheap ways to clone |  |
| [D788](#d788) | 2026-12-26 | One seed instead of three is looked at again at 100 MB or with macOS |  |
| [D787](#d787) | 2026-12-26 | `Stage:` commits are collected |  |
| [D786](#d786) | 2026-12-26 | A new target gets no seed |  |
| [D785](#d785) | 2026-12-26 | The three seeds stay in the repository, as plain assembly |  |
| [D784](#d784) | 2026-12-26 | No inline assembly and no inline IR |  |
| [D783](#d783) | 2026-12-26 | Plain loops aren't vectorized yet |  |
| [D782](#d782) | 2026-12-26 | Raw memory for packages comes with the C interface, not before |  |
| [D781](#d781) | 2026-12-26 | nn in `float32` is merged, lane K1's vector loops are not |  |
| [D780](#d780) | 2026-12-26 | A body first |  |
| [D779](#d779) | 2026-12-26 | Bit operations are methods in `std.int` |  |
| [D778](#d778) | 2026-12-26 | `+ - *` of integer vectors wrap in every build |  |
| [D777](#d777) | 2026-12-26 | Vector operations are exact |  |
| [D776](#d776) | 2026-12-26 | Vector types are named after their lanes |  |
| [D775](#d775) | 2026-12-26 | Vector types in a public module `std.simd` |  |
| [D770](#d770) | 2026-12-26 | `nn.Real` is `float32` now |  |
| [D769](#d769) | 2026-12-26 | A `Stage:` commit is made only when the seeds can no longer bootstrap the sources |  |
| [D760](#d760) | 2026-12-26 | The interpreter's test of waiting tasks takes the best of three samples a side |  |
| [D759](#d759) | 2026-12-25 | The interpreter's gap between two looks at waiting tasks keeps its 50 ms cap |  |
| [D758](#d758) | 2026-12-25 | On Windows the accepts' test measures cycles, not ticks |  |
| [D755](#d755) | 2026-12-26 | A worker's first heap chunk gives no kept cell back |  |
| [D754](#d754) | 2026-12-25 | One kept cell a worker, not two |  |
| [D753](#d753) | 2026-12-25 | A kept cell goes back before anything else is mapped for the heap, or after a second unused | D755 |
| [D752](#d752) | 2026-12-25 | One freed big cell is kept per worker, of at most 64 MiB |  |
| [D749](#d749) | 2026-12-26 | `-g`, `--no-inline` and async functions keep the plain loop |  |
| [D748](#d748) | 2026-12-26 | Checked builds move the indexes' overflow checks out too |  |
| [D747](#d747) | 2026-12-26 | Only small innermost loops without calls lose their checks |  |
| [D746](#d746) | 2026-12-26 | Checks leave a loop by a second version of it |  |
| [D742](#d742) | 2026-12-25 | The reference lists passed-on items with the public module |  |
| [D741](#d741) | 2026-12-25 | A message names an internal module's item by the public module that passes it on |  |
| [D740](#d740) | 2026-12-25 | A split module's public types may live in an internal part |  |
| [D735](#d735) | 2026-12-25 | The website addresses a module by the last part of its path |  |
| [D734](#d734) | 2026-12-25 | `std.image`, `std.data`, `std.collections` and `std.linalg` are folders |  |
| [D729](#d729) | 2026-12-25 | The interpreter keeps copying at the write |  |
| [D728](#d728) | 2026-12-25 | A part's last use moves it |  |
| [D725](#d725) | 2026-12-25 | A frameless window keeps its caption styles on Windows |  |
| [D724](#d724) | 2026-12-25 | `std.test` exposes `file()` |  |
| [D723](#d723) | 2026-12-25 | A relative `expect_picture` path starts at the test file's folder |  |
| [D717](#d717) | 2026-12-25 | Tests reach lib/ui's inside through a copy without the list |  |
| [D716](#d716) | 2026-12-25 | A split module's public declarations stay in its root | D740 |
| [D715](#d715) | 2026-12-25 | `std.locale` is a folder without a root module |  |
| [D714](#d714) | 2026-12-25 | A std module that moves keeps no second path |  |
| [D709](#d709) | 2026-12-25 | The playground's module is compared between machines by a job, not a pinned digest |  |
| [D708](#d708) | 2026-12-25 | `myla test` takes several files |  |
| [D707](#d707) | 2026-12-25 | CI runs Linux x86-64 in 3 shards and aarch64 in 2 |  |
| [D702](#d702) | 2026-12-25 | lib/ui's run loop alone paints |  |
| [D701](#d701) | 2026-12-25 | A std module may read a plain element's size off a new list's capacity | D790 |
| [D700](#d700) | 2026-12-25 | X11 shares memory by descriptor only |  |
| [D691](#d691) | 2026-12-25 | A 64-bit integer `as float32` is rounded once |  |
| [D690](#d690) | 2026-12-25 | A `float32` temporary is its 32 bits in the low half of the word |  |
| [D686](#d686) | 2026-12-25 | A slot is used only while its scope is open |  |
| [D678](#d678) | 2026-12-24 | An aarch64 leaf function with nothing in its frame has no frame |  |
| [D677](#d677) | 2026-12-24 | On aarch64, x19 to x28 and d8 to d15 survive a call |  |
| [D676](#d676) | 2026-12-24 | One register allocator for both native back ends |  |
| [D666](#d666) | 2026-12-24 | x86-64 may swap the operands of a float `+` or `*` |  |
| [D660](#d660) | 2026-12-24 | A std module may have a fast path on raw memory beside a plain loop |  |
| [D653](#d653) | 2026-12-24 | The target is 20 minutes for a pull request |  |
| [D652](#d652) | 2026-12-24 | The interpreter's wasm module runs under Node on Linux only |  |
| [D651](#d651) | 2026-12-24 | A pull request that touches only docs, tasks, learn, website or the extension runs only their jobs |  |
| [D650](#d650) | 2026-12-24 | The qemu and Wine suites leave CI |  |
| [D649](#d649) | 2026-12-24 | The burn jobs run in shards balanced by measured times |  |
| [D648](#d648) | 2026-12-24 | Every test stays on every push |  |
| [D647](#d647) | 2026-12-24 | On Linux a GPU is reached by dynamic linking |  |
| [D646](#d646) | 2026-12-24 | The GPU renderer is postponed |  |
| [D645](#d645) | 2026-12-24 | No vector types yet | D775 |
| [D644](#d644) | 2026-12-24 | A page's module may use simd128 without a flag |  |
| [D643](#d643) | 2026-12-24 | `nn.Real` becomes `float32` | D770 |
| [D642](#d642) | 2026-12-24 | Scalar code first |  |
| [D641](#d641) | 2026-12-24 | 128 bits, no detection |  |
| [D640](#d640) | 2026-12-24 | The same bits stay the rule |  |
| [D639](#d639) | 2026-12-24 | `except` can't take the root module out of a `public` list |  |
| [D638](#d638) | 2026-12-24 | An `except` pattern that names no module is an error in the package's own build |  |
| [D637](#d637) | 2026-12-24 | One pattern of the list must cover an `except` pattern as a whole |  |
| [D636](#d636) | 2026-12-24 | `except` beside `internal` or `public` takes modules out of that list again |  |
| [D635](#d635) | 2026-12-24 | A `public` pattern that names no module is an error in the package's own build |  |
| [D634](#d634) | 2026-12-24 | Both lists in one manifest is an error |  |
| [D633](#d633) | 2026-12-24 | Patterns mean the same in both lists |  |
| [D632](#d632) | 2026-12-24 | The root module is always public under a `public` list |  |
| [D631](#d631) | 2026-12-24 | A library folder's root module keeps the id of the file it replaces |  |
| [D630](#d630) | 2026-12-24 | std.window.com and std.window.mirror are public; std.window passes on `symbol_char` |  |
| [D629](#d629) | 2026-12-24 | nn is a package like std and ui |  |
| [D628](#d628) | 2026-12-24 | A pattern that names no module is an error in the package's own build |  |
| [D627](#d627) | 2026-12-24 | Only the import of an internal module is refused |  |
| [D626](#d626) | 2026-12-24 | The loader reads the internal list itself |  |
| [D625](#d625) | 2026-12-24 | A package lists its internal modules in its manifest |  |
| [D624](#d624) | 2026-12-23 | A one-line field leaves Up, Down, PgUp and PgDn to shortcuts |  |
| [D623](#d623) | 2026-12-23 | Driver, context and facade names |  |
| [D622](#d622) | 2026-12-23 | Typed environment values go through JSON |  |
| [D621](#d621) | 2026-12-23 | Baselines and picture fits |  |
| [D620](#d620) | 2026-12-23 | Room asked for: a sideways scroll view and a split's pane |  |
| [D619](#d619) | 2026-12-23 | A press on a row of a multiple selection picks it alone at the release |  |
| [D618](#d618) | 2026-12-23 | A drag source that Tab stops at needs a name |  |
| [D617](#d617) | 2026-12-23 | Text on a selection takes the text's colour |  |
| [D616](#d616) | 2026-12-23 | `grid_list` beside `grid` |  |
| [D615](#d615) | 2026-12-23 | The root view's theme is the window's |  |
| [D614](#d614) | 2026-12-23 | Closing the window is asked by a view |  |
| [D613](#d613) | 2026-12-23 | Form events are modifiers: `.on_submit` and `.on_focus_change` |  |
| [D605](#d605) | 2026-12-23 | Input methods on Wayland go through `text-input-v3` only |  |
| [D604](#d604) | 2026-12-23 | An unseen window gets a frame every 200 ms |  |
| [D603](#d603) | 2026-12-23 | The compositor's keymap is read in Myla |  |
| [D602](#d602) | 2026-12-23 | std.window itself draws no title bar |  |
| [D601](#d601) | 2026-12-23 | Where the compositor draws no title bar, lib/ui draws its own, also for `.System` |  |
| [D600](#d600) | 2026-12-23 | On Wayland `open`'s size is in points |  |
| [D599](#d599) | 2026-12-23 | Wayland first, X11 as the fallback; `MYLA_WINDOW` forces either |  |
| [D598](#d598) | 2026-12-23 | The same seed gives the same weights to the bit on every target and in the interpreter |  |
| [D597](#d597) | 2026-12-23 | No dataset is committed |  |
| [D596](#d596) | 2026-12-23 | Weights are saved as safetensors files |  |
| [D595](#d595) | 2026-12-23 | lib/nn's API: `sequential(input, [layers], seed)` and `fit(data, training(epochs, batch, optimizer, loss))` |  |
| [D594](#d594) | 2026-12-23 | Layers and optimizers are immutable descriptions; what changes lives in the graph |  |
| [D593](#d593) | 2026-12-23 | Gradients come from a tape (reverse-mode differentiation) |  |
| [D592](#d592) | 2026-12-23 | lib/nn computes in float64, behind one `typealias Real` |  |
| [D591](#d591) | 2026-12-23 | Neural networks are the package `lib/nn`, carried by the tools |  |
| [D590](#d590) | 2026-12-23 | Where the system keeps its frame, the bar leaves out the title and the buttons |  |
| [D589](#d589) | 2026-12-23 | Genbeya Lite keeps the system's bar by default |  |
| [D588](#d588) | 2026-12-23 | One neutral look of the window's buttons on every system |  |
| [D587](#d587) | 2026-12-23 | `options().title_bar(.System \| .Drawn \| .Own)` |  |
| [D586](#d586) | 2026-12-23 | The window manager moves and resizes; the program does it itself only where nobody else does |  |
| [D585](#d585) | 2026-12-23 | One `Event.State(WindowState)` for the window's state |  |
| [D584](#d584) | 2026-12-23 | A window without the system's frame: `window.open(…, framed: false)` and one `request(WindowRequest)` |  |
| [D583](#d583) | 2026-12-23 | In the browser the page's own hidden inputs compose, moved to the caret |  |
| [D582](#d582) | 2026-12-23 | On Windows IMM32, not the Text Services Framework |  |
| [D581](#d581) | 2026-12-23 | Dead keys follow Unicode's rules without a file |  |
| [D580](#d580) | 2026-12-23 | Input methods are on by default |  |
| [D579](#d579) | 2026-12-23 | On Linux lib/ui speaks to IBus over D-Bus first, no XIM |  |
| [D578](#d578) | 2026-12-23 | A click, a key or lost focus types the composition, unless the engine says to drop it |  |
| [D577](#d577) | 2026-12-23 | A composition is underlined 1 point in the text's colour, 2 points under the part being converted |  |
| [D576](#d576) | 2026-12-23 | A composition is not the program's text |  |
| [D575](#d575) | 2026-12-23 | lib/ui's switch, checkbox, segmented picker, progress bar, tree rows, dialog, sheet, alert and popover animate |  |
| [D574](#d574) | 2026-12-23 | Headless windows and `ui.test` show the end at once unless asked |  |
| [D573](#d573) | 2026-12-23 | With less motion every change shows its end at once |  |
| [D572](#d572) | 2026-12-23 | Views added or removed in an animated change fade unless told otherwise |  |
| [D571](#d571) | 2026-12-23 | `.Default` is an ease-out of 0.2 s |  |
| [D570](#d570) | 2026-12-23 | `Animation` is an enum with durations in seconds |  |
| [D569](#d569) | 2026-12-23 | Five ways to start an animation |  |
| [D568](#d568) | 2026-12-23 | An animation moves what is painted, not the layout |  |
| [D567](#d567) | 2026-12-22 | Examples in reader pages don't depend on the font |  |
| [D566](#d566) | 2026-12-22 | A `pub` item of lib/ui that only tools or tests use is documented on the internals page |  |
| [D565](#d565) | 2026-12-22 | A reference page gives functions by task, errors by cause, and pitfalls |  |
| [D564](#d564) | 2026-12-22 | Generated message modules leave out catalog comments |  |
| [D563](#d563) | 2026-12-22 | A stack gives a child its natural size when its siblings of the same priority fit too |  |
| [D562](#d562) | 2026-12-22 | An alert whose buttons don't fit in a row stacks them |  |
| [D561](#d561) | 2026-12-22 | Key names are those printed on the keyboards of the locale |  |
| [D560](#d560) | 2026-12-22 | Catalogs are named by language; a region's catalog holds only what differs |  |
| [D557](#d557) | 2026-12-22 | Unnamed groups and scroll views that take nothing are in UIA's raw view only |  |
| [D556](#d556) | 2026-12-22 | The selected item is reported as focused when its list, tab list or picker has the focus |  |
| [D555](#d555) | 2026-12-22 | A list or tree row without a label is named by the labels inside it |  |
| [D554](#d554) | 2026-12-22 | UI Automation providers on Windows, answered by a task |  |
| [D551](#d551) | 2026-12-22 | An `async let`'s arguments can't change outer variables |  |
| [D550](#d550) | 2026-12-22 | A default may fix a type parameter only if no other parameter's type names it |  |
| [D549](#d549) | 2026-12-22 | A package's features are bool constants of its `features` module |  |
| [D548](#d548) | 2026-12-22 | A frame is laid out up to six times while rows are missing |  |
| [D547](#d547) | 2026-12-22 | A letter and its marks are drawn as the composed character where the font has it |  |
| [D546](#d546) | 2026-12-22 | A font module's bold and italic faces are decoded at first use |  |
| [D545](#d545) | 2026-12-22 | The library holds one font |  |
| [D544](#d544) | 2026-12-22 | The interpreter may run a pure std function as compiled code |  |
| [D543](#d543) | 2026-12-22 | A constant negative index is a compile-time error |  |
| [D542](#d542) | 2026-12-22 | A warning for a pattern name close to a variant's name |  |
| [D541](#d541) | 2026-12-22 | The tutorial is the one learning path |  |
| [D540](#d540) | 2026-12-22 | The tools' messages name no decisions, tasks or repository scripts |  |
| [D539](#d539) | 2026-12-22 | Reader-facing pages follow one style |  |
| [D538](#d538) | 2026-12-22 | The generator folds a font's line gap into its line |  |
| [D537](#d537) | 2026-12-22 | Substitutions keep a glyph a character |  |
| [D536](#d536) | 2026-12-22 | Font modules are stored deflated |  |
| [D535](#d535) | 2026-12-22 | Texture healing in all text, ligatures in code only |  |
| [D534](#d534) | 2026-12-22 | Myla Mono's coverage: Latin, Vietnamese, Greek and Cyrillic |  |
| [D533](#d533) | 2026-12-22 | The subset's name uses no reserved word |  |
| [D532](#d532) | 2026-12-22 | Monaspace Neon becomes the carried font, as "Myla Mono" |  |
| [D530](#d530) | 2026-12-22 | A default for a parameter typed by a bare type parameter |  |
| [D529](#d529) | 2026-12-22 | Tests reach std's handles through a module in their own copy of std |  |
| [D528](#d528) | 2026-12-22 | std's internals are `priv` |  |
| [D527](#d527) | 2026-12-22 | `platform.window_origin` returns `(status, x, y)` |  |
| [D526](#d526) | 2026-12-22 | The entry's `main` is qualified like any member |  |
| [D525](#d525) | 2026-12-22 | A bound's error names who satisfies it |  |
| [D522](#d522) | 2026-12-22 | Binary sizes are bounded by a test |  |
| [D521](#d521) | 2026-12-22 | The carried font compressed |  |
| [D520](#d520) | 2026-12-22 | Project constants to leave features out |  |
| [D519](#d519) | 2026-12-22 | A condition on constants is decided at build time |  |
| [D518](#d518) | 2026-12-22 | Symbol and name tables only on request |  |
| [D515](#d515) | 2026-12-22 | The language audit's `wrapped` rule |  |
| [D514](#d514) | 2026-12-22 | lib/ui's own numbers take the locale's signs, no grouping |  |
| [D513](#d513) | 2026-12-22 | The language reaches the bridges |  |
| [D512](#d512) | 2026-12-22 | A drag's payload is never a name |  |
| [D511](#d511) | 2026-12-22 | lib/ui's theme tokens that meet AA |  |
| [D510](#d510) | 2026-12-10 | `progress` and `text_editor` keep `str` labels for now |  |
| [D509](#d509) | 2026-12-10 | A generated module's `sources()` is public |  |
| [D508](#d508) | 2026-12-10 | A picture of a locale is named `name.<tag>.png` |  |
| [D507](#d507) | 2026-12-10 | The language audit |  |
| [D506](#d506) | 2026-12-10 | Which locale a run, a test and a launched program have |  |
| [D505](#d505) | 2026-12-10 | A program's catalogs reach lib/ui through `.messages` |  |
| [D504](#d504) | 2026-12-10 | A label is anything `Labelled` |  |
| [D503](#d503) | 2026-12-10 | An announcement is a line in a live region, removed after five seconds |  |
| [D502](#d502) | 2026-12-10 | The mirror's roles |  |
| [D501](#d501) | 2026-12-10 | A click on a mirror element is an action, never a pointer event |  |
| [D500](#d500) | 2026-12-10 | With a mirror, keys and the window's focus come from the mirror |  |
| [D499](#d499) | 2026-12-10 | The program owns a mirrored field's text and caret |  |
| [D498](#d498) | 2026-12-10 | One import, `access`, carries both ways |  |
| [D497](#d497) | 2026-12-10 | lib/ui starts the browser's mirror itself |  |
| [D496](#d496) | 2026-12-10 | Unnamed layout groups are panels for now |  |
| [D495](#d495) | 2026-12-10 | The AT-SPI bridge is tested with libatspi, and with a Myla client |  |
| [D494](#d494) | 2026-12-10 | The window's place and focus travel in `Update` |  |
| [D493](#d493) | 2026-12-10 | `EditableText` edits are whole-text replacements |  |
| [D492](#d492) | 2026-12-10 | The bridge answers from the snapshot alone |  |
| [D491](#d491) | 2026-12-10 | What counts as a client |  |
| [D490](#d490) | 2026-12-10 | The AT-SPI bridge is on by default on Linux where an accessibility bus is found |  |
| [D488](#d488) | 2026-12-10 | Pseudo-locales are built in |  |
| [D487](#d487) | 2026-12-10 | The first version's text scope |  |
| [D486](#d486) | 2026-12-10 | Right-to-left waits: neither mirroring nor bidirectional text in the first version |  |
| [D485](#d485) | 2026-12-10 | lib/ui's own strings are the `ui` domain's catalogs |  |
| [D484](#d484) | 2026-12-10 | Locale data is a CLDR subset generated into std, one module per locale |  |
| [D483](#d483) | 2026-12-10 | No global locale |  |
| [D482](#d482) | 2026-12-10 | `myla i18n` checks and generates |  |
| [D481](#d481) | 2026-12-10 | Catalogs are files in a strict subset of Fluent's syntax |  |
| [D480](#d480) | 2026-12-10 | Messages are values |  |
| [D479](#d479) | 2026-12-10 | `myla test` runs the catalog check |  |
| [D478](#d478) | 2026-12-10 | Limits on a catalog, and what a message may be called |  |
| [D477](#d477) | 2026-12-10 | The system's locales, in order |  |
| [D476](#d476) | 2026-12-10 | Locale data is generated from ICU through Node for now |  |
| [D475](#d475) | 2026-12-10 | A region of the reference's language isn't told its messages are untranslated |  |
| [D474](#d474) | 2026-12-10 | A fallback in the requested language is formatted as the requested locale |  |
| [D473](#d473) | 2026-12-10 | A message argument's type where the reference's comments don't say |  |
| [D472](#d472) | 2026-12-10 | Catalogs are compiled into the generated module as text |  |
| [D471](#d471) | 2026-12-10 | On X11 a window manager's ConfigureNotify gives the place, anything else is asked |  |
| [D470](#d470) | 2026-12-10 | `Window.origin()` is an `Option` |  |
| [D469](#d469) | 2026-12-10 | The interpreter may answer a std.platform function itself |  |
| [D468](#d468) | 2026-12-10 | A D-Bus subscription holds at most 1024 signals |  |
| [D467](#d467) | 2026-12-10 | A D-Bus connection runs in a task the program starts |  |
| [D466](#d466) | 2026-12-10 | `std.dbus` is a module of std |  |
| [D465](#d465) | 2026-12-10 | `cx.announce` is a job that runs nothing |  |
| [D464](#d464) | 2026-12-10 | The snapshot's API as built |  |
| [D463](#d463) | 2026-12-10 | The audit's rules as built |  |
| [D462](#d462) | 2026-12-10 | lib/ui's themes should meet AA for the token pairs its own styles use |  |
| [D461](#d461) | 2026-12-10 | The accessibility modifiers and a field's name |  |
| [D460](#d460) | 2026-12-10 | Actions by name never use a pointer |  |
| [D459](#d459) | 2026-12-10 | The semantic tree's elements have numbers and parents |  |
| [D458](#d458) | 2026-12-10 | Each bridge is tested in CI against the platform's tree |  |
| [D457](#d457) | 2026-12-10 | `app.audit()` reports names, contrast, target sizes and focus order |  |
| [D456](#d456) | 2026-12-10 | The snapshot is built only while a bridge has a client |  |
| [D455](#d455) | 2026-12-10 | The browser's bridge is an ARIA mirror over the canvas |  |
| [D454](#d454) | 2026-12-10 | Windows' bridge implements COM in the runtime, MSAA first |  |
| [D453](#d453) | 2026-12-10 | Linux's bridge is AT-SPI2 spoken in Myla, over a `std.dbus` module |  |
| [D452](#d452) | 2026-12-10 | The order of the accessibility work |  |
| [D451](#d451) | 2026-12-10 | The semantic tree is completed before any bridge |  |
| [D450](#d450) | 2026-12-10 | Assistive technology is served from an accessibility snapshot |  |
| [D442](#d442) | 2026-12-09 | A session is recorded as requests by query |  |
| [D441](#d441) | 2026-12-09 | A driver's drag refuses an element the window doesn't show |  |
| [D440](#d440) | 2026-12-09 | Genbeya Lite's end-to-end tests drive it through the automation server | D377 |
| [D439](#d439) | 2026-12-09 | A run's window events can be recorded and replayed |  |
| [D438](#d438) | 2026-12-09 | The client is `ui.launch`, in lib/ui |  |
| [D437](#d437) | 2026-12-09 | Remote actions are the in-process driver's own |  |
| [D436](#d436) | 2026-12-09 | The automation server's limits |  |
| [D435](#d435) | 2026-12-09 | The automation protocol is the preview's, extended |  |
| [D434](#d434) | 2026-12-09 | The automation server is turned on by `MYLA_UI_AUTOMATION`, on loopback or a Unix socket only |  |
| [D433](#d433) | 2026-12-09 | A view's slot is named `view:<name>[#key]` |  |
| [D432](#d432) | 2026-12-09 | An action block writes its view's state once, and only when it changed |  |
| [D431](#d431) | 2026-12-09 | The view declaration's words are soft keywords, and `$` is a token |  |
| [D430](#d430) | 2026-12-09 | A method with only a trailing block drops its `()`, and a trailing block may follow named arguments |  |
| [D429](#d429) | 2026-12-09 | A state may write its type, and must where the first value doesn't say it |  |
| [D428](#d428) | 2026-12-09 | A view's `key` is a member line and composes with the caller's `.key` |  |
| [D427](#d427) | 2026-12-09 | Action blocks work outside a view too |  |
| [D426](#d426) | 2026-12-09 | A state field's type derives `Json`, and a parameter and a state field can't share a name |  |
| [D425](#d425) | 2026-12-09 | The guide teaches `view` first |  |
| [D424](#d424) | 2026-12-09 | `$` binds a field of a struct state |  |
| [D423](#d423) | 2026-12-09 | Tests and previews reach a view's state by field name |  |
| [D422](#d422) | 2026-12-09 | A view may key its own state |  |
| [D421](#d421) | 2026-12-09 | `action { … }` is an expression |  |
| [D420](#d420) | 2026-12-09 | A `view` may declare helper functions |  |
| [D419](#d419) | 2026-12-09 | A `view` declaration, as sugar over slots | D397 |
| [D418](#d418) | 2026-12-08 | lib/ui's shared internals are `priv` |  |
| [D417](#d417) | 2026-12-08 | `.focused(b)` reacts to changes, both ways |  |
| [D416](#d416) | 2026-12-08 | Two writes to one slot in one event compose |  |
| [D415](#d415) | 2026-12-08 | A preview can start a slot in a state |  |
| [D414](#d414) | 2026-12-08 | `__myla_` is reserved in declarations |  |
| [D413](#d413) | 2026-12-08 | A package's name is required only where it is used |  |
| [D412](#d412) | 2026-12-08 | `--package dir` names the package itself |  |
| [D411](#d411) | 2026-12-07 | An action that computes from the model is built when it fires |  |
| [D410](#d410) | 2026-12-07 | A function component's request is a variant of its parent's message |  |
| [D400](#d400) | 2026-12-07 | A file is of the package its path is under |  |
| [D399](#d399) | 2026-12-07 | The test harness's helpers reach `priv` fields by their reserved names |  |
| [D398](#d398) | 2026-12-07 | `ui.test` reads slots; previews start them at their initial values |  |
| [D397](#d397) | 2026-12-07 | No `view` declaration for now | D419 |
| [D396](#d396) | 2026-12-07 | No `Any`, cell primitive or trait objects for the GUI's state |  |
| [D395](#d395) | 2026-12-07 | Private fields first, library roots as packages |  |
| [D394](#d394) | 2026-12-07 | A component without jobs is a function |  |
| [D393](#d393) | 2026-12-07 | State the program sets goes through a binding, a key resets a view's own |  |
| [D392](#d392) | 2026-12-07 | The framework forgets the state of elements that are gone |  |
| [D391](#d391) | 2026-12-07 | A slot's write is a request the runtime carries out |  |
| [D390](#d390) | 2026-12-07 | A view's own state is a `local` slot kept by its element |  |
| [D389](#d389) | 2026-12-06 | The window's wasm imports only where a window is opened, its wait through the poller |  |
| [D388](#d388) | 2026-12-06 | A page's window is sized in CSS pixels |  |
| [D387](#d387) | 2026-12-06 | Editing commands are requests the runtime carries out |  |
| [D386](#d386) | 2026-12-06 | A selection in rich text is two positions in its document, not in elements |  |
| [D385](#d385) | 2026-12-06 | A list's rows may have their own heights |  |
| [D384](#d384) | 2026-12-06 | The pointer's shape and the frame's colours are hints that return nothing |  |
| [D383](#d383) | 2026-12-06 | The clipboard is read by awaiting it |  |
| [D382](#d382) | 2026-12-06 | A size that holds text is made of the text's metrics |  |
| [D381](#d381) | 2026-12-05 | The tools carry Fira Code as lib/ui's default face |  |
| [D380](#d380) | 2026-12-04 | A shadow stays the exact Gaussian, made cheap by reuse and a cache |  |
| [D379](#d379) | 2026-12-04 | A move inside a list is `xs.copy_within(dst, src, n)` |  |
| [D378](#d378) | 2026-12-04 | The layout keeps sizes across frames by fingerprints |  |
| [D377](#d377) | 2026-12-03 | A program is driven end to end by serving its own model over the preview protocol from its `main` |  |
| [D376](#d376) | 2026-12-03 | Where a component decides what its parent must do (the fields judging a move, the editor following a link or h |  |
| [D375](#d375) | 2026-12-03 | Split panes, tabs and trees keep their state by element or through a binding; a tab left drops its content's state |  |
| [D374](#d374) | 2026-12-03 | A drag carries an erased payload and a drop is a message |  |
| [D373](#d373) | 2026-12-03 | Shortcuts are views; commands are values |  |
| [D372](#d372) | 2026-12-03 | An overlay is a modifier on its anchor, open while a binding is true |  |
| [D371](#d371) | 2026-12-03 | Rich text breaks a paragraph of spans in `lib/ui` |  |
| [D370](#d370) | 2026-12-03 | The text editor keeps its text as lines and lays out only what shows |  |
| [D369](#d369) | 2026-12-03 | Until components can raise events ([[MYLA-1324]]), a component's requests to its parent are variants of its ow |  |
| [D368](#d368) | 2026-12-03 | A component is a model; its parent wraps its messages and maps its context |  |
| [D367](#d367) | 2026-12-03 | Rename refuses rather than guesses |  |
| [D366](#d366) | 2026-12-03 | The language server answers by resolution across files |  |
| [D365](#d365) | 2026-12-03 | The preview protocol, version 1 |  |
| [D364](#d364) | 2026-12-03 | `#preview` marks a preview |  |
| [D363](#d363) | 2026-12-03 | A variant as a function value has its own function type in a generic call |  |
| [D362](#d362) | 2026-12-03 | Only the entry file's entry point is the program's |  |
| [D361](#d361) | 2026-12-03 | A window's waker |  |
| [D360](#d360) | 2026-12-03 | A list keeps its items and two closures and builds only the rows shown |  |
| [D359](#d359) | 2026-12-03 | A scroll view's offset is interaction state kept by element, and scrolling moves pixels |  |
| [D358](#d358) | 2026-12-03 | The text field's model |  |
| [D357](#d357) | 2026-12-03 | A control's style is a function of its state |  |
| [D356](#d356) | 2026-12-03 | `let _ = e` binds nothing |  |
| [D355](#d355) | 2026-12-02 | The test driver runs a model without a window and without real time |  |
| [D354](#d354) | 2026-12-02 | The app loop is a model with messages, owned by one UI task |  |
| [D353](#d353) | 2026-12-02 | An element's identity is its key, else its position among the unkeyed siblings of its kind |  |
| [D352](#d352) | 2026-12-02 | Layout is SwiftUI's propose, answer and place, in whole points at the API |  |
| [D351](#d351) | 2026-12-02 | A view is one non-generic `View` struct |  |
| [D350](#d350) | 2026-12-02 | The UI framework is a second library under the library root, `ui/` beside `std/`, without std's privileges |  |
| [D349](#d349) | 2026-12-02 | `myla run` builds the program and runs it; `myla interp` interprets it |  |
| [D348](#d348) | 2026-12-02 | std.term keeps its own character widths until strings are Unicode throughout |  |
| [D346](#d346) | 2026-12-02 | The builtins are one table |  |
| [D345](#d345) | 2026-12-02 | The page's loop: the browsers' promise integration first, a host-driven export once wasm modules have exports, a worker on a shared buffer only with cross-origin isolation |  |
| [D344](#d344) | 2026-12-02 | std.window in a page talks to its host through imports of a module of its own, `myla_window` |  |
| [D343](#d343) | 2026-12-02 | A window on Windows belongs to a thread of the runtime's |  |
| [D342](#d342) | 2026-12-02 | A float32 prints the nearest of the decimals with the fewest digits that read back as it |  |
| [D341](#d341) | 2026-12-02 | std.font lays text out by std.unicode |  |
| [D338](#d338) | 2026-12-02 | The first failure is a test case's verdict on every runner |  |
| [D337](#d337) | 2026-12-02 | Myla owns its keyword list |  |
| [D334](#d334) | 2026-12-02 | A float's shortest digits are the nearest of them |  |
| [D333](#d333) | 2026-12-02 | Generated tables of `lib/std/` are `str` constants of digits in base 95 |  |
| [D328](#d328) | 2026-12-02 | `std.window`'s `Window` is a struct the program owns, with `var self` methods; `next_event` is the only async one |  |
| [D326](#d326) | 2026-12-02 | `std.task`'s task group |  |
| [D323](#d323) | 2026-12-02 | A list or a map can't implement `Format` |  |
| [D322](#d322) | 2026-12-02 | A dropped `Result` is a warning |  |
| [D321](#d321) | 2026-12-02 | A call's trailing block, step 2: a collecting block |  |
| [D320](#d320) | 2026-12-02 | A call's trailing block, step 1: a lambda |  |
| [D319](#d319) | 2026-12-02 | A variant with a payload is a function value where a function type is expected |  |
| [D318](#d318) | 2026-12-02 | A variant by its name alone where its enum is expected |  |
| [D317](#d317) | 2026-12-02 | Named arguments |  |
| [D316](#d316) | 2026-12-02 | `if` and `for` as elements of a list literal |  |
| [D315](#d315) | 2026-12-02 | Long statements over several lines without parentheses |  |
| [D314](#d314) | 2026-12-01 | The window layer is a std module |  |
| [D313](#d313) | 2026-11-24 | Images, vision and fonts go into std | D314 |
| [D312](#d312) | 2026-11-24 | A read-only file is removed on Windows as on Linux |  |
| [D311](#d311) | 2026-11-24 | A source file's path is written with `/` on Windows |  |
| [D310](#d310) | 2026-11-19 | `myla test` puts itself in a job object of its own on Windows |  |
| [D309](#d309) | 2026-11-19 | `OpenOptions.no_follow`: a link at the end of the path is an error on every target |  |
| [D308](#d308) | 2026-11-19 | A response its socket doesn't take at once waits parked until the socket can send more, holding no worker |  |
| [D307](#d307) | 2026-11-19 | `static_files` follows a symbolic link below its root when where it leads is under where the root leads |  |
| [D306](#d306) | 2026-11-19 | A target's own copy of a module ends as the target's record says |  |
| [D305](#d305) | 2026-11-19 | Linux's platform layer is one module on both architectures, over the generic system calls |  |
| [D304](#d304) | 2026-11-19 | On Linux the native test runner's watcher kills the running case's group when the runner dies |  |
| [D303](#d303) | 2026-11-19 | Interpreted, the children a case started and didn't reap are killed with their descendants when the case ends |  |
| [D302](#d302) | 2026-11-19 | A float reads JSON's `null` as NaN |  |
| [D301](#d301) | 2026-11-19 | The tools built for wasm32 allow at most 256 operators, calls, fields and `else if` arms in one expression |  |
| [D300](#d300) | 2026-11-19 | On Windows a test case's child is in a job object of its own |  |
| [D299](#d299) | 2026-11-19 | A stress test asserts only the orders its program establishes |  |
| [D298](#d298) | 2026-11-19 | Where committed memory counts against a limit, std.rt commits a heap chunk in steps of `std.platform.HEAP_COMMIT` |  |
| [D297](#d297) | 2026-11-19 | `ServerOptions.max_requests` counts answers sent |  |
| [D296](#d296) | 2026-11-19 | Tests run on native runners; Wine is for local experiments only |  |
| [D295](#d295) | 2026-11-18 | The generated tests' full-size run is a job of its own on every push to master |  |
| [D294](#d294) | 2026-11-18 | A master commit's CI run is never cancelled |  |
| [D293](#d293) | 2026-11-18 | `XmlStreamReader.read_event` may be called again after an `Io` error |  |
| [D292](#d292) | 2026-11-18 | D258's laziness is decided by the loader from the program's text |  |
| [D291](#d291) | 2026-11-18 | The linear algebra types read a `null` component as NaN |  |
| [D290](#d290) | 2026-11-18 | `MatN.inverse` is `None` when its determinant is 0 or not finite, or the inverse isn't |  |
| [D289](#d289) | 2026-11-18 | std.json keeps 800 significant digits of a number and a sticky one |  |
| [D288](#d288) | 2026-11-18 | A response body sent from a file is `Response.file` |  |
| [D287](#d287) | 2026-11-18 | `static_files` refuses a path segment with `~` followed by a digit |  |
| [D286](#d286) | 2026-11-18 | `static_files` refuses dot files by default, `.well-known` too; `static_files(prefix, dir, dot_files = true)` serves them |  |
| [D285](#d285) | 2026-11-18 | `..` in a path `static_files` serves is resolved |  |
| [D284](#d284) | 2026-11-18 | `static_files` refuses every symbolic link below its root | D307 |
| [D283](#d283) | 2026-11-18 | D258's guard allows 10 percent over the instruction counts measured |  |
| [D282](#d282) | 2026-11-18 | The driver takes the library root as the entry spells it when the two are one directory by device and file number |  |
| [D281](#d281) | 2026-11-18 | D186's note goes only with an error that starts at the callee or its type arguments |  |
| [D280](#d280) | 2026-11-18 | A lazily read module that doesn't parse reports the errors of the module parsed whole |  |
| [D279](#d279) | 2026-11-18 | An expression holds at most 2,048 operators, calls, fields and `else if` arms | D301 |
| [D278](#d278) | 2026-11-18 | `SpawnError.Other`'s message is `could not start the program: error N` |  |
| [D277](#d277) | 2026-11-18 | Every Windows program with a console adds its control handler at start |  |
| [D276](#d276) | 2026-11-18 | `env` on Windows matches names folding ASCII case only |  |
| [D275](#d275) | 2026-11-18 | A Windows program's workers' rings of ready frames are reserved at start and committed as they are touched |  |
| [D274](#d274) | 2026-11-18 | On Windows, a close whose send or write goes on waits for it at most 30 seconds, then cancels it |  |
| [D273](#d273) | 2026-11-18 | A run-time format spec that doesn't fit its value's type is an error on both runners |  |
| [D272](#d272) | 2026-11-18 | D259's details |  |
| [D271](#d271) | 2026-11-18 | D245 amended: a busy worker also glances every 64 turns while its glances wake frames |  |
| [D270](#d270) | 2026-11-18 | The request bodies std.http keeps parked share `workers` × `max_body_bytes` |  |
| [D269](#d269) | 2026-11-18 | Past `max_connections`, std.http closes the parked connection that has waited longest since it last got on |  |
| [D268](#d268) | 2026-11-18 | A method call on a place evaluates its indices and keys, then the elements before its last index, then its arguments, then finds the last element |  |
| [D267](#d267) | 2026-11-18 | D95's walk follows a deferred block at its block's end |  |
| [D266](#d266) | 2026-11-18 | A struct literal left of an operator is typed by itself where the right operand's type picks an impl alone, otherwise by the right operand |  |
| [D265](#d265) | 2026-11-18 | A literal operand takes the type of the only impl of its kind (integer or float) on its side of the operator |  |
| [D264](#d264) | 2026-11-18 | A repeated impl is reported at the later impl, unless that one is the library's and the other the program's |  |
| [D263](#d263) | 2026-11-18 | A file `std.my` at a program's root is refused too, as a `std` folder is |  |
| [D262](#d262) | 2026-11-17 | The generated tests run at full size on master |  |
| [D261](#d261) | 2026-11-17 | Windows paths past `MAX_PATH` get the `\\?\` prefix |  |
| [D260](#d260) | 2026-11-17 | std.http's `static_files` serves regular files under the resolved root only |  |
| [D259](#d259) | 2026-11-17 | A test case has a time limit |  |
| [D258](#d258) | 2026-11-17 | An implicit module costs nothing until it is used |  |
| [D257](#d257) | 2026-11-17 | Any module may implement any trait for any type |  |
| [D256](#d256) | 2026-11-17 | `async` on a trait impl's method is refused where the trait's method isn't async |  |
| [D255](#d255) | 2026-11-17 | A folder named `std` at a program's root is refused | D263 |
| [D254](#d254) | 2026-11-17 | wasm32 gives WASI's block and character devices and sockets their `FileKind`, as Linux does |  |
| [D253](#d253) | 2026-11-17 | std.ioerror's `from_errno` reads a Linux errno on every target |  |
| [D252](#d252) | 2026-11-17 | Running out of descriptors or handles is a cause code std acts on, `TOO_MANY_OPEN` and `TOO_MANY_OPEN_SYSTEM` |  |
| [D251](#d251) | 2026-11-17 | `SpawnError.WorkingDir` holds the `IoError` of why the working directory can't be entered |  |
| [D250](#d250) | 2026-11-17 | A Windows error code with no cause is `Other` of Windows' own code |  |
| [D249](#d249) | 2026-11-17 | std's cases that start processes start the test tool |  |
| [D248](#d248) | 2026-11-17 | On COFF, a code range's `DW_AT_high_pc` is an address (`DW_FORM_addr`); ELF keeps a length (`DW_FORM_data8`) |  |
| [D247](#d247) | 2026-11-17 | `myla build -g --target x86_64-windows` writes Linux's DWARF into the `.exe` |  |
| [D246](#d246) | 2026-11-17 | A line typed at Windows' console ends with `\n`, as at a terminal on Linux |  |
| [D245](#d245) | 2026-11-17 | A busy worker glances at the poller once a millisecond has passed since its last glance | D271 |
| [D244](#d244) | 2026-11-17 | Windows' console control handler tells the poller of a signal with a packet |  |
| [D243](#d243) | 2026-11-16 | std.rt's spin lock gives its CPU up after 64 spins, on every target |  |
| [D242](#d242) | 2026-11-16 | A wait of Windows' poller takes every packet queued on its port, 64 a call, at most 4,096 |  |
| [D241](#d241) | 2026-11-16 | Every text file of the repository is checked out with LF line endings |  |
| [D240](#d240) | 2026-11-16 | `scripts/update-seed.sh` writes the seeds of the targets it is given |  |
| [D239](#d239) | 2026-11-16 | The `bootstrap-windows` job publishes nothing; D233 stands |  |
| [D238](#d238) | 2026-11-16 | The Windows seed is checked on Windows, by the `bootstrap-windows` job |  |
| [D237](#d237) | 2026-11-16 | On Windows std.net looks names up itself, as on every target |  |
| [D236](#d236) | 2026-11-16 | Windows' poller waits on one I/O completion port of the process's and gives std.rt readiness, not completions |  |
| [D235](#d235) | 2026-11-16 | The Windows job runs the concurrency stress programs 3 times on each worker count |  |
| [D234](#d234) | 2026-11-16 | A missing LLVM tool on the Windows runner skips `myla.exe`'s build case with an annotation |  |
| [D233](#d233) | 2026-11-16 | CI publishes each master commit's `myla.exe` and `myla-lsp.exe` as the artifact `myla-x86_64-windows-<sha>` |  |
| [D232](#d232) | 2026-11-16 | A Windows program puts back at its exit the console's output mode that `enable_ansi` changed |  |
| [D231](#d231) | 2026-11-16 | On Windows `cbreak_mode` takes keys one at a time without echo |  |
| [D230](#d230) | 2026-11-16 | Windows' console control handler is one routine of the runtime's (`__win_on_ctrl`), added the first time a program listens for signals or makes the console raw and never removed | D277 |
| [D229](#d229) | 2026-11-16 | A temporary file's path on Windows is joined with `\` |  |
| [D228](#d228) | 2026-11-16 | A Windows program imports each system function from its DLL through an import library of that DLL's |  |
| [D227](#d227) | 2026-11-15 | Windows wave 3's other proposals stand as built |  |
| [D226](#d226) | 2026-11-15 | Windows' poller waits on the program's own handles under a lock of its own, never held across the wait |  |
| [D225](#d225) | 2026-11-15 | On Windows a program named alone is looked for in each of `PATH`'s entries with each of `PATHEXT`'s extensions, not in the working directory first |  |
| [D224](#d224) | 2026-11-15 | On Windows `kill` ends a child with `TerminateProcess` and the exit code 1; a child's status is always `Exited`, with all 32 bits of its code |  |
| [D223](#d223) | 2026-11-15 | A module of the standard library may have a copy for a target, named as its platform module is | D306 |
| [D222](#d222) | 2026-11-15 | Windows runs its tasks on workers as Linux does |  |
| [D221](#d221) | 2026-11-15 | Until Windows has threads, its tasks run on one worker |  |
| [D220](#d220) | 2026-11-15 | A Windows error code with no cause is `Other` of Linux's errno of the same meaning, else of 4096 plus the code | D250 |
| [D219](#d219) | 2026-11-15 | The platform's errors are std.ioerror's cause codes |  |
| [D218](#d218) | 2026-11-15 | A file's permissions stay POSIX's bits on every target |  |
| [D217](#d217) | 2026-11-15 | A target is a record |  |
| [D216](#d216) | 2026-11-14 | What Windows defines differently | D247 |
| [D215](#d215) | 2026-11-14 | Text and paths on Windows |  |
| [D214](#d214) | 2026-11-14 | Windows is cross-built first, bootstrapped on Windows later |  |
| [D213](#d213) | 2026-11-14 | Windows is tested under Wine and on a Windows runner | D296 |
| [D212](#d212) | 2026-11-14 | A Windows program links only system libraries, no C runtime |  |
| [D211](#d211) | 2026-11-14 | Windows builds with LLVM's assembler and linker |  |
| [D210](#d210) | 2026-11-14 | The Windows port goes in steps, a feature `Unsupported` until its step |  |
| [D209](#d209) | 2026-11-14 | The platform interface in Myla's terms before the Windows port |  |
| [D208](#d208) | 2026-11-14 | The website |  |
| [D207](#d207) | 2026-11-13 | A seed is updated only when it can't bootstrap the sources; CI publishes each master commit's seeds and tools |  |
| [D206](#d206) | 2026-11-13 | Linear algebra in JSON is arrays |  |
| [D205](#d205) | 2026-11-13 | Huge pages for the commands that check or compile |  |
| [D204](#d204) | 2026-11-13 | Polymorphic recursion is a type error for every command |  |
| [D203](#d203) | 2026-11-13 | `#track_caller` | D799 |
| [D202](#d202) | 2026-11-13 | std.http's router |  |
| [D201](#d201) | 2026-11-13 | The linear algebra library's shape |  |
| [D200](#d200) | 2026-11-13 | Operator traits take type arguments; `Neg`, `Index` and `IndexSet` |  |
| [D199](#d199) | 2026-11-13 | Floats have methods |  |
| [D198](#d198) | 2026-11-13 | Floats are `Hash`; hashing a NaN is a runtime error |  |
| [D197](#d197) | 2026-11-13 | A timing is a comparison or is pinned |  |
| [D196](#d196) | 2026-11-13 | A function's local labels are named by its name |  |
| [D195](#d195) | 2026-11-12 | A wait on a closed notifier returns at once |  |
| [D194](#d194) | 2026-11-12 | A recursive enum is a map key natively too |  |
| [D193](#d193) | 2026-11-12 | A method call on a place takes the place before the arguments | D268 |
| [D192](#d192) | 2026-11-12 | A signal doesn't leave the terminal raw |  |
| [D191](#d191) | 2026-11-12 | A test child's report is a framed record the runtime writes |  |
| [D190](#d190) | 2026-11-12 | A kept HTTP connection waits parked on the reactor, holding no worker |  |
| [D189](#d189) | 2026-11-11 | Round 5's built proposals are accepted |  |
| [D188](#d188) | 2026-11-11 | `myla build` of a file without an entry point is an error of its own |  |
| [D187](#d187) | 2026-11-10 | Raw mode ends with the program |  |
| [D186](#d186) | 2026-11-10 | Where D169's type arguments are tried |  |
| [D185](#d185) | 2026-11-10 | The process and walk APIs of MYLA-378 and MYLA-363, as built |  |
| [D184](#d184) | 2026-11-10 | Overflow in library code |  |
| [D183](#d183) | 2026-11-10 | An expected runtime error matches exactly on every runner |  |
| [D182](#d182) | 2026-11-10 | `Option` and `Result` are `Hash` |  |
| [D181](#d181) | 2026-11-10 | Handles are table indices with a generation |  |
| [D180](#d180) | 2026-11-10 | Text on a socket |  |
| [D179](#d179) | 2026-11-10 | Libraries' bodies are read when first needed |  |
| [D178](#d178) | 2026-11-10 | A method may share its name with a field that holds no function |  |
| [D177](#d177) | 2026-11-09 | `Read` and `Write` deal in bytes only |  |
| [D176](#d176) | 2026-11-09 | std.toml reads and writes TOML 1.0, and `#derive(Toml)` |  |
| [D175](#d175) | 2026-11-09 | Integer overflow traps where programs are developed and tested |  |
| [D174](#d174) | 2026-11-09 | A string slice's bound is refused only inside a well-formed character |  |
| [D173](#d173) | 2026-11-09 | `IoError`'s text |  |
| [D172](#d172) | 2026-11-08 | Trait functions without `self`, and serialisation by derive |  |
| [D171](#d171) | 2026-11-08 | Iterators |  |
| [D170](#d170) | 2026-11-07 | A module's type by its module's name in a type position or a bound |  |
| [D169](#d169) | 2026-11-07 | Explicit type arguments on a call, parsed speculatively |  |
| [D168](#d168) | 2026-11-07 | The two shapes of a module's error |  |
| [D167](#d167) | 2026-11-07 | A map key's bound is written |  |
| [D166](#d166) | 2026-11-07 | `std.hash` is implicit |  |
| [D165](#d165) | 2026-11-07 | A string's characters, order and the arithmetic of `char` |  |
| [D164](#d164) | 2026-11-07 | The standard library's conventions |  |
| [D163](#d163) | 2026-11-07 | Map keys are the types that are `Eq + Hash` |  |
| [D162](#d162) | 2026-11-07 | Tests beyond `#test` |  |
| [D161](#d161) | 2026-11-07 | Named warnings and `#allow` |  |
| [D160](#d160) | 2026-11-07 | `SpawnError.InvalidInput` |  |
| [D159](#d159) | 2026-11-07 | `print(x)` takes a value with its own form |  |
| [D158](#d158) | 2026-11-07 | Node is the tested wasm32 host |  |
| [D157](#d157) | 2026-11-07 | Whole free big cells go back to the system |  |
| [D156](#d156) | 2026-11-07 | One seed per pull request |  |
| [D155](#d155) | 2026-11-07 | A float prints in its shortest round-trip form |  |
| [D154](#d154) | 2026-11-07 | A negative slice bound is a runtime error |  |
| [D153](#d153) | 2026-11-07 | A write that fails ends the program |  |
| [D152](#d152) | 2026-11-07 | The raw-memory primitives are the standard library's |  |
| [D151](#d151) | 2026-11-07 | A builtin method's name is reserved on its kind |  |
| [D150](#d150) | 2026-11-06 | Board and process rules |  |
| [D149](#d149) | 2026-11-06 | The roadmap's scope stays as it is |  |
| [D148](#d148) | 2026-11-06 | How decisions are recorded, for now |  |
| [D147](#d147) | 2026-11-06 | A child process's program found on `PATH`, and its directory, environment and input given |  |
| [D146](#d146) | 2026-11-06 | Writes report their errors; a broken pipe ends the program |  |
| [D145](#d145) | 2026-11-06 | `RtPair` removed from the IR |  |
| [D144](#d144) | 2026-11-06 | `var self` methods on builtin types take the receiver by address |  |
| [D143](#d143) | 2026-11-05 | The rest of slicing |  |
| [D142](#d142) | 2026-11-05 | Slices, and `^` for counting from the end |  |
| [D141](#d141) | 2026-11-05 | When a deferred block runs, narrowed |  |
| [D140](#d140) | 2026-11-05 | A function without a result type returns `()` |  |
| [D139](#d139) | 2026-11-05 | Format specs and the `Format` trait |  |
| [D138](#d138) | 2026-11-05 | A unit type `()` | D140 |
| [D137](#d137) | 2026-11-05 | let-else, not `guard` |  |
| [D136](#d136) | 2026-11-05 | Default parameter values |  |
| [D135](#d135) | 2026-11-05 | `defer`, as Swift has it | D141 |
| [D134](#d134) | 2026-11-05 | Superseded parts of decisions are marked |  |
| [D133](#d133) | 2026-11-05 | One worker may skip what only parallel workers need |  |
| [D132](#d132) | 2026-11-05 | What a target can do: errors at run time, code per target at compile time |  |
| [D131](#d131) | 2026-11-05 | `become` passes six words freely on every target |  |
| [D130](#d130) | 2026-11-05 | Myla's own calling convention per target; each platform's C convention only at C boundaries |  |
| [D129](#d129) | 2026-11-05 | Errors as portable causes |  |
| [D128](#d128) | 2026-11-05 | NaNs are canonical where their bits can be seen |  |
| [D127](#d127) | 2026-11-04 | The toolchain bootstraps on the machine it runs on: a seed per machine, the machine its default target |  |
| [D126](#d126) | 2026-11-04 | wasm32 keeps 8-byte layouts for now; D122's 4-byte pointers deferred |  |
| [D125](#d125) | 2026-11-04 | wasm32 on WASI preview 1, through clang and wasm-ld, a dispatch loop, one worker | D809 |
| [D124](#d124) | 2026-11-04 | The reactor: idle workers poll; sleep, now and timeout first; cancelling wakes reactor waits |  |
| [D123](#d123) | 2026-11-03 | SSA with block parameters in the IR, after a prototype |  |
| [D122](#d122) | 2026-11-03 | Sizes per target, from a target description | D126 |
| [D121](#d121) | 2026-11-03 | A pointer kind for addresses in the IR |  |
| [D120](#d120) | 2026-11-03 | Memory accesses with a width |  |
| [D119](#d119) | 2026-11-03 | Each target's C calling convention for Myla's own functions | D130 |
| [D118](#d118) | 2026-11-02 | The toolchain carries its standard library |  |
| [D117](#d117) | 2026-11-02 | No LLVM: Myla's own backends from its IR, the runtime in Myla | D125 |
| [D116](#d116) | 2026-11-01 | `#test` on methods |  |
| [D115](#d115) | 2026-11-01 | CI runs the burn suite against the bootstrapped toolchain |  |
| [D114](#d114) | 2026-11-01 | Documentation plan |  |
| [D113](#d113) | 2026-11-01 | The standard-library round | D139 |
| [D112](#d112) | 2026-11-01 | Frame cells shared by scope |  |
| [D111](#d111) | 2026-11-01 | Tree-sitter output in the repository |  |
| [D110](#d110) | 2026-11-01 | Depth-first scheduling |  |
| [D109](#d109) | 2026-11-01 | `#test` coverage of the self-hosted compiler: at least 80 %, softly enforced |  |
| [D108](#d108) | 2026-11-01 | Splitting the native backend | D117 |
| [D107](#d107) | 2026-11-01 | The next concurrency slice | D124 |
| [D106](#d106) | 2026-11-01 | Runtime memory |  |
| [D105](#d105) | 2026-11-01 | Maps iterate in insertion order |  |
| [D104](#d104) | 2026-11-01 | The ergonomics round |  |
| [D103](#d103) | 2026-11-01 | Builtin types have methods |  |
| [D102](#d102) | 2026-11-01 | `float` is `float64` |  |
| [D101](#d101) | 2026-11-01 | The bootstrap starts from a committed assembly seed; the Python toolchain is frozen, then removed |  |
| [D100](#d100) | 2026-11-01 | Calling a primitive from a program is a warning |  |
| [D99](#d99) | 2026-11-01 | An awaited `var self` method on a place in an actor writes back |  |
| [D98](#d98) | 2026-11-01 | An invalid `as char` traps at run time |  |
| [D97](#d97) | 2026-10-31 | A failure ends the program at once |  |
| [D96](#d96) | 2026-10-31 | Cancelling a child task by asking it |  |
| [D95](#d95) | 2026-10-31 | Warnings, and one for actor state changed across an await |  |
| [D94](#d94) | 2026-10-31 | Failing scopes cancel their children | D97, D96 |
| [D93](#d93) | 2026-10-31 | A lambda can't change what it captures |  |
| [D92](#d92) | 2026-10-31 | The native runtime's threads: actor executors, deep copies by the sender, `MYLA_THREADS` |  |
| [D91](#d91) | 2026-10-31 | Native concurrency: one thread first, the self-hosted backend first |  |
| [D90](#d90) | 2026-10-31 | Async functions in the IR: heap frames and continuations |  |
| [D89](#d89) | 2026-10-31 | Concurrency: Swift-style actors, stackless and multi-threaded | D97, D110, D91 |
| [D88](#d88) | 2026-10-29 | Aggregate parameters by value where `become` hands one over |  |
| [D87](#d87) | 2026-10-29 | Guaranteed tail calls: `become` | D101 |
| [D86](#d86) | 2026-10-29 | Owned parameters, chosen by the compiler | D119 |
| [D85](#d85) | 2026-10-28 | The IR is stable | D117, D90, D92, D120, D123 |
| [D84](#d84) | 2026-10-28 | The checker goes on after a declaration's error |  |
| [D83](#d83) | 2026-10-28 | Notes and help lines on errors |  |
| [D82](#d82) | 2026-10-27 | gdb pretty-printers embedded in `-g` binaries; result types for `finish` | D119 |
| [D81](#d81) | 2026-10-27 | The language server loads a document as its project does |  |
| [D80](#d80) | 2026-10-27 | More than one error per run |  |
| [D79](#d79) | 2026-10-27 | A mid-level IR for the self-hosted backend |  |
| [D78](#d78) | 2026-10-27 | The VS Code extension debugs with its own adapter over gdb's MI |  |
| [D77](#d77) | 2026-10-27 | The project model |  |
| [D76](#d76) | 2026-10-27 | Packages in the loaders, the details D73 (6) left open |  |
| [D75](#d75) | 2026-10-27 | Debugging native binaries |  |
| [D74](#d74) | 2026-10-27 | Diagnostics underline a range |  |
| [D73](#d73) | 2026-10-27 | A project tool like cargo |  |
| [D72](#d72) | 2026-10-27 | Unicode identifiers and one escape set |  |
| [D71](#d71) | 2026-10-27 | The Python toolchain stays as the bootstrap and the semantics reference | D101 |
| [D70](#d70) | 2026-10-27 | The language server tells a value's type from the source, without the checker |  |
| [D69](#d69) | 2026-10-27 | The language server written in Myla resolves names by scope from its own walk … |  |
| [D68](#d68) | 2026-10-27 | The language server's semantic tokens come from the compiler's lexer, not a … |  |
| [D67](#d67) | 2026-10-27 | The language server written in Myla syncs documents in full and debounces without threads | D89 |
| [D66](#d66) | 2026-10-27 | `std.json` follows Python's `json` |  |
| [D65](#d65) | 2026-10-27 | Part of a string is taken with `append(sb, s, start, end)`, which appends the … |  |
| [D64](#d64) | 2026-10-27 | Reading is one primitive, `__read(fd, n)` (one `read(2)`, `""` at the end, … |  |
| [D63](#d63) | 2026-10-27 | The syntax has one machine-readable description, `grammar/myla.ebnf` |  |
| [D62](#d62) | 2026-10-27 | `str` is reference-counted |  |
| [D61](#d61) | 2026-10-26 | Optional semicolons |  |
| [D60](#d60) | 2026-10-26 | A partial application evaluates its parts once, when it is made |  |
| [D59](#d59) | 2026-10-26 | Float → integer casts saturate |  |
| [D58](#d58) | 2026-06-28 | String interpolation `f"…{expr}…"` (sugar over `format`) | D113 |
| [D57](#d57) | 2026-06-28 | Package/module resolution corner cases |  |
| [D56](#d56) | 2026-06-28 | Floats pulled into v0.5 scope |  |
| [D55](#d55) | 2026-06-28 | Generic traits (restricted) scheduled for v0.5 |  |
| [D54](#d54) | 2026-06-28 | Re-exports via a `pub`-prefixed import |  |
| [D53](#d53) | 2026-06-28 | Generic trait bounds (limited) |  |
| [D52](#d52) | 2026-06-28 | Operator overloading via a fixed built-in trait set |  |
| [D51](#d51) | 2026-06-28 | Partial application |  |
| [D50](#d50) | 2026-06-28 | `\|>` pipeline + `>>` composition |  |
| [D49](#d49) | 2026-06-28 | Function-value representation |  |
| [D48](#d48) | 2026-06-28 | Closures capture by value |  |
| [D47](#d47) | 2026-06-28 | Method receivers |  |
| [D46](#d46) | 2026-06-28 | No UFCS |  |
| [D45](#d45) | 2026-06-28 | No orphan rule / no origin restriction on `impl` |  |
| [D44](#d44) | 2026-06-27 | Out-of-range shift amounts |  |
| [D43](#d43) | 2026-06-27 | Add `0x`/`0b`/`0o` integer literals (with `_` separators + type suffixes) in v0.3 |  |
| [D42](#d42) | 2026-06-27 | v0.3 strings are byte-oriented |  |
| [D41](#d41) | 2026-06-27 | `str` `+` concatenation is allowed (produces a new immutable `str`) |  |
| [D40](#d40) | 2026-06-27 | Mutating collection ops are in-place on a mutable (`var`) lvalue |  |
| [D39](#d39) | 2026-06-27 | v0.3 ships list `[T]` + map `[K |  |
| [D38](#d38) | 2026-06-27 | Lists & maps have value semantics with copy-on-write under RC |  |
| [D37](#d37) | 2026-06-27 | Structural equality is deferred |  |
| [D36](#d36) | 2026-06-27 | `?` requires the enclosing function to return the same carrier as the operand … |  |
| [D35](#d35) | 2026-06-27 | Tuples have arity ≥ 1 | D138 |
| [D34](#d34) | 2026-06-27 | Generic type arguments are explicit only in type positions (`Option<int>`) |  |
| [D33](#d33) | 2026-06-27 | v0.2 `match` pattern set |  |
| [D32](#d32) | 2026-06-27 | Enum variant payloads are positional only in v0.2 (`Add(Expr, Expr)`) |  |
| [D31](#d31) | 2026-06-27 | Variant qualification |  |
| [D30](#d30) | 2026-06-27 | `match` is an expression |  |
| [D29](#d29) | 2026-06-27 | Freestanding (no-libc) runtime | D117 |
| [D28](#d28) | 2026-06-27 | Module-level `const NAME |  |
| [D27](#d27) | 2026-06-27 | Mutating methods take a `var self` receiver (mirrors `let`/`var`) |  |
| [D26](#d26) | 2026-06-27 | Explicit numeric conversions via `x as T` | D44 |
| [D25](#d25) | 2026-06-27 | Add a dedicated `char` type (Unicode scalar value) with char literals (`'a'`, `'\n'`) |  |
| [D24](#d24) | 2026-06-27 | `>>` serves both |  |
| [D23](#d23) | 2026-06-27 | Self-hosting is the destination (v1.0), reached through feature milestones … |  |
| [D22](#d22) | 2026-06-27 | Import resolution |  |
| [D21](#d21) | 2026-06-27 | `str` in v0.0 is length-prefixed, immutable, UTF-8 (pointer+length), supporting … |  |
| [D20](#d20) | 2026-06-27 | Type names use full `intN`/`uintN`/`floatN` |  |
| [D19](#d19) | 2026-06-27 | Floats are `float32`/`float64` | D102 |
| [D18](#d18) | 2026-06-27 | Operator overloading via traits to start |  |
| [D17](#d17) | 2026-06-27 | Python-like imports, explicit only (no wildcards), from builtins or project files |  |
| [D16](#d16) | 2026-06-27 | Error handling via `Result`/`Option` enums + `?` propagation operator (no exceptions) |  |
| [D15](#d15) | 2026-06-27 | Closures capture by value first |  |
| [D14](#d14) | 2026-06-27 | Collections use deep immutability |  |
| [D13](#d13) | 2026-06-27 | Generics implemented via monomorphization |  |
| [D12](#d12) | 2026-06-27 | Memory model |  |
| [D11](#d11) | 2026-06-27 | Integer literals default to `int` (= `int32`) |  |
| [D10](#d10) | 2026-06-27 | Pull `#main` / `#test(...)[...]` attributes into v0.0 (v0.0.0/0.0.1) so the … |  |
| [D9](#d9) | 2026-06-27 | Drop `++`/`--` operators from the core |  |
| [D8](#d8) | 2026-06-27 | Functional style uses `\|>` (pipeline), `>>` (composition), `_` partial application |  |
| [D7](#d7) | 2026-06-27 | Primitives are explicitly sized integers (`int8`..`int64`, `uint8`..`uint64`) |  |
| [D6](#d6) | 2026-06-27 | `int` is a built-in transparent type alias for `int32` |  |
| [D5](#d5) | 2026-06-27 | Support user `typealias Name = Type` (transparent, not new-type) in v0.0 |  |
| [D4](#d4) | 2026-06-27 | Integer overflow wraps per operand width |  |
| [D3](#d3) | 2026-06-26 | Function keyword is `fun` (not `fn`) |  |
| [D2](#d2) | 2026-06-26 | Native backend targets x86-64, emits GAS assembly, links via `as`/`ld`, no libc | D117, D125, D127 |
| [D1](#d1) | 2026-06-26 | v0.0 is statically typed, statement-oriented, value-semantics structs, … |  |

## December 2026

<a id="d1050"></a>
### D1050: A list's current section header stays at the top unless `.sticky_headers(false)`

*2026-12-31*

**Decision.** *(proposed; built by [[MYLA-1445]])*

**Rationale.** The reader sees which section it is. Alternative: only when asked for.

<a id="d1049"></a>
### D1049: `sections` takes the groups, an id, the items, a key, a header and a row, as `tree` does

*2026-12-31*

**Decision.** *(proposed; built by [[MYLA-1444]])*

**Rationale.** It works with a program's own types, and an empty group has an id. Alternative: pairs of a group and its items.

<a id="d1048"></a>
### D1048: A constant shifted by its width or more is an error when it is checked

*2026-12-31*

**Decision.** *(proposed; built by [[MYLA-2593]])*

**Rationale.** As other overflows of constants (D175). Alternative: an error at run time.

<a id="d1047"></a>
### D1047: Two parameters of one name are an error

*2026-12-31*

**Decision.** *(proposed; built by [[MYLA-2593]])*

**Rationale.** The program printed an address. Lambdas refuse it already. Alternative: the last one counts.

<a id="d1046"></a>
### D1046: An HTTP request chunked twice is refused; a response that says it twice is read once

*2026-12-31*

**Decision.** *(proposed; built by [[MYLA-2675]])*

**Rationale.** RFC 9112 forbids it, and it can hide a second request. Alternative: both refused.

<a id="d1045"></a>
### D1045: A test that something isn't held sets every other limit out of reach; the answer that doesn't come is the failure

*2026-12-31*

**Decision.** *(proposed; built by [[MYLA-2600]])*

**Rationale.** A busy machine can't change the result. Alternative: wider bounds in seconds.

<a id="d1044"></a>
### D1044: The preview's clipboard is asked for: the editor's text is read only when a paste needs it

*2026-12-31*

**Decision.** *(proposed; built by [[MYLA-1455]])* Within protocol 1, for clients that say `bridge`.

**Rationale.** A program gets the clipboard on a paste only. Alternative: the text at each focus. A previewed program can write the editor's clipboard, in trusted workspaces.

<a id="d1043"></a>
### D1043: The extension's test in a real VS Code is a CI job of its own, with VS Code pinned and not cached

*2026-12-31*

**Decision.** *(proposed; built by [[MYLA-1298]])*

**Rationale.** Nothing waits for it, and a new VS Code can't break CI by itself. Alternative: inside the extension's job, which delays the website.

<a id="d1042"></a>
### D1042: `ui.test` keeps the small test font; the pinned pictures name the carried one

*2026-12-31*

**Decision.** *(proposed; built by [[MYLA-1417]])*

**Rationale.** Layout tests state its sizes, and the carried font costs an interpreted test about 0.4 s. Alternative: the carried font everywhere.

<a id="d1041"></a>
### D1041: A system font's outlines are read from its file one glyph at a time

*2026-12-31*

**Decision.** *(proposed; built by [[MYLA-1649]])*

**Rationale.** No new primitive for a target, and a damaged file loses a glyph, not the program. Alternative: the file mapped.

<a id="d1040"></a>
### D1040: A hidden pointer and one of the program's own are variants of `Cursor`

*2026-12-31*

**Decision.** *(proposed; built by [[MYLA-1436]])*

**Rationale.** lib/ui's `.cursor(…)` takes them as it is. Alternative: `set_cursor_picture`. A `match` over every cursor needs two arms more.

<a id="d1039"></a>
### D1039: The clipboard's formats are MIME names with bytes, all offered in one call; text is always `text/plain` in UTF-8

*2026-12-31*

**Decision.** *(proposed; built by [[MYLA-1435]])*

**Rationale.** Each call takes the clipboard anew, and programs have formats of their own. Alternatives: an enum; one call for each.

<a id="d1037"></a>
### D1037: A method that keeps its `self` has a second entry that takes the receiver over, chosen at each call

*2026-12-31*

**Decision.** *(proposed; built by [[MYLA-1390]])*

**Rationale.** No other caller learns a new rule, and a borrowed receiver costs nothing more. Alternative: one rule for a method, by a vote (D86).

<a id="d1034"></a>
### D1034: A run of `test_faults.py` that the system killed counts neither as noticed nor as missed, and is named

*2026-12-31*

**Decision.** *(proposed; built by [[MYLA-2592]])*

**Rationale.** It says nothing about the fault. Alternative: run again by itself, which hides the lack of memory.

<a id="d1033"></a>
### D1033: A pass's cases are the IR or the source as text in and what changed as text out

*2026-12-31*

**Decision.** *(proposed; built by [[MYLA-2592]])* Each condition under which it must not act has one.

**Rationale.** One line, readable, and it fails when the condition is dropped. Alternative: the IR built as values, about ten times as long.

<a id="d1032"></a>
### D1032: A popover that leaves the focus where it is doesn't use up a press outside, and nothing in it is picked at first

*2026-12-31*

**Decision.** *(proposed; built by [[MYLA-1361]])*

**Rationale.** Otherwise leaving a completed field takes two clicks, and Enter would replace what was typed. Alternatives: as other popovers do; the first row picked.

<a id="d1031"></a>
### D1031: A shortcut of the focused view is a method of its own, `.focused_shortcut`

*2026-12-31*

**Decision.** *(proposed; built by [[MYLA-1364]])* It goes before every other, and its Escape before a dialog's.

**Rationale.** A trailing block fills the last parameter, so a flag after the action breaks `.shortcut("down") { … }`. Alternative: `.shortcut(…, when_focused: true)`.

<a id="d1030"></a>
### D1030: Only Markdown's parse is kept between rebuilds, per element; there is no public memo

*2026-12-31*

**Decision.** *(proposed; built by [[MYLA-1366]])*

**Rationale.** A general one needs values without a type, and nothing else needs it yet. Alternative: a public one later.

<a id="d1029"></a>
### D1029: A link to a heading of its own page scrolls there, and `on_link` isn't called

*2026-12-31*

**Decision.** *(proposed; built by [[MYLA-1363]])* `on_link` gets only the `#` targets the page lacks.

**Rationale.** It works without code, as in a browser. Alternative: `on_link` is called as well.

<a id="d1028"></a>
### D1028: The language server reads an imported module without its functions' bodies

*2026-12-31*

**Decision.** *(proposed; built by [[MYLA-1291]])*

**Rationale.** The same outline for all 838 files, about 40 % cheaper. Alternative: read whole.

<a id="d1027"></a>
### D1027: The language server keeps types as text, looked up in the file that declares them

*2026-12-31*

**Decision.** *(proposed; built by [[MYLA-2580]])*

**Rationale.** Little code, and a resolution costs no more. Alternative: the checker is asked, which needs a design of its own.

<a id="d1026"></a>
### D1026: The names of time zones on Windows come from a table of CLDR's, only in programs that look one up

*2026-12-31*

**Decision.** *(proposed; [[MYLA-2634]])* 589 names in 12 KB.

**Rationale.** It works on every Windows, and under Wine. Alternative: `icu.dll`, without a table, from Windows 10 1903 on.

<a id="d1025"></a>
### D1025: A moment is a `DateTime` in UTC, a place a `Zone`, a moment there a `Zoned`, whose wall time is a `DateTime` too

*2026-12-31*

**Decision.** *(proposed; built by [[MYLA-1639]])*

**Rationale.** One set of functions serves both. Alternative: a type for wall time: safer, and twice the functions.

<a id="d1024"></a>
### D1024: A program built by `myla run` carries its source lines and prints them with a runtime error itself

*2026-12-31*

**Decision.** *(proposed; built by [[MYLA-1201]])* Departs from D979, by which `myla run` prints them; other builds carry none.

**Rationale.** No channel or temporary file, the order is right, and child programs confuse nothing. Alternative: as D979 says.

<a id="d1023"></a>
### D1023: A file on the command line is loaded with its project; `--root` turns it off

*2026-12-31*

**Decision.** *(proposed; built by [[MYLA-1325]])* Replaces "file mode reads no manifest" in D73.

**Rationale.** Editors open files, and the language server did so already. Alternative: `check` and `preview` alone.

<a id="d1022"></a>
### D1022: The interpreter refuses C, `myla test` builds such a file natively, and `myla bind` reads headers later, never in a build

*2026-12-31*

**Decision.** *(proposed; [[Project/Proposals/C-FFI]])*

**Rationale.** A build shouldn't need headers. Alternatives: C under the interpreter; headers at each build; no tool.

<a id="d1021"></a>
### D1021: `#export` and `myla build --lib` make a shared library and its header; it starts itself, and a runtime error aborts

*2026-12-31*

**Decision.** *(proposed; [[Project/Proposals/C-FFI]])*

**Rationale.** The C interface is chosen, not found. Alternatives: every `pub` function; start and stop by hand; a static archive first.

<a id="d1020"></a>
### D1020: Callbacks from C are named functions on the calling thread; a foreign thread is a runtime error at first

*2026-12-31*

**Decision.** *(proposed; [[Project/Proposals/C-FFI]])*

**Rationale.** No code is made at run time, and the check is cheap. Alternatives: closures; a queue.

<a id="d1019"></a>
### D1019: A plain C call holds its worker; an `async fun` in `extern` runs on a helper thread; `#pinned` actors come later

*2026-12-31*

**Decision.** *(proposed; [[Project/Proposals/C-FFI]])*

**Rationale.** Fast calls stay fast, slow ones are declared. Alternatives: every call on a helper; workers added when one hangs.

<a id="d1018"></a>
### D1018: A program with C is linked dynamically; static archives may go in; no C is compiled

*2026-12-31*

**Decision.** *(proposed; [[Project/Proposals/C-FFI]])*

**Rationale.** Drivers need it, and `ld` is enough. Alternatives: a static glibc or musl; `cc` as the linker.

<a id="d1017"></a>
### D1017: A program with C starts and ends through libc, its workers are pthreads and their state is thread-local; other programs stay as they are

*2026-12-31*

**Decision.** *(proposed; [[Project/Proposals/C-FFI]])*

**Rationale.** The variant in which everything worked. Alternatives: `%gs`; `%fs` switched for each call; C on the main thread only.

<a id="d1016"></a>
### D1016: C handles go through D181's table of generations; they enter no task, except in an actor or with `#shared("why")`

*2026-12-31*

**Decision.** *(proposed; [[Project/Proposals/C-FFI]])*

**Rationale.** The use of a closed handle is an error, not a crash, and many libraries don't lock. Alternatives: a warning; nothing.

<a id="d1015"></a>
### D1015: `str` and lists cross to C for the call only; `out`, `inout` and `errno` become results

*2026-12-31*

**Decision.** *(proposed; [[Project/Proposals/C-FFI]])*

**Rationale.** Myla has no references, and it stays right across an `await`. Alternatives: pointers to variables; a type for C strings; `raw.errno()`.

<a id="d1014"></a>
### D1014: `extern` and `std.raw` need the consent of D782 in both manifests, a single file `--link`

*2026-12-31*

**Decision.** *(proposed; [[Project/Proposals/C-FFI]])*

**Rationale.** One gate, seen by whoever adds the dependency. Alternatives: `unsafe` blocks; a flag of the build.

<a id="d1013"></a>
### D1013: C is declared in `extern "library"` blocks, with opaque types and C structs

*2026-12-31*

**Decision.** *(proposed; [[Project/Proposals/C-FFI]])*

**Rationale.** One place for each library, and no header or C compiler. Alternatives: an attribute for each function; the compiler reads headers.

<a id="d1012"></a>
### D1012: Once [[MYLA-2593]] and [[MYLA-2594]] are done, the functions whose cases see one answer only may not grow in number, per module

*2026-12-31*

**Decision.** *(proposed)*

**Rationale.** No new tests that can't fail. Alternative: a list to read, as now.

<a id="d1011"></a>
### D1011: A module's coverage has fallen when its share is lower and more of its functions are untested than recorded; a call from a test function counts; a new module starts at 80 %

*2026-12-31*

**Decision.** *(proposed; built by [[MYLA-2556]])*

**Rationale.** Taking out a tested function is no fall, and a generic function or one that gives a view can't carry cases. Alternative: cases alone count.

<a id="d1010"></a>
### D1010: Sorting for people compares letters, then accents, then case, and numbers by their value

*2026-12-31*

**Decision.** *(proposed; built by [[MYLA-1654]])* A language's tag matters only where its order differs.

**Rationale.** It agrees with ICU for the languages asked for, without a table. Alternative: CLDR's table.

<a id="d1009"></a>
### D1009: lib/ui's words are UAX #29's, with two exceptions

*2026-12-31*

**Decision.** *(proposed; built by [[MYLA-1453]])* `.` and `:` between letters part words, and neighbours of one script without spaces are one word.

**Rationale.** `self.held` stays two words, and a double click takes more than one Chinese character. Alternatives: the plain standard; a dictionary.

<a id="d1007"></a>
### D1007: An input of the REPL is a scope for its child tasks and its `defer`s

*2026-12-31*

**Decision.** *(proposed; built by [[MYLA-2554]])* Both end before the next prompt, and results can still be awaited.

**Rationale.** Nothing runs or prints behind the prompt. Alternative: tasks go on between prompts, which needs an executor beside the line editor.

<a id="d1006"></a>
### D1006: A rename is refused when a file that doesn't parse, and whose imports reach the declaration, has the name

*2026-12-31*

**Decision.** *(proposed; built by [[MYLA-1297]])*

**Rationale.** Half a rename is silent. Alternative: rename, and list the files left out.

<a id="d1005"></a>
### D1005: The language server's workspace leaves out folders that begin with a dot or that a `.gitignore` names

*2026-12-31*

**Decision.** *(proposed; built by [[MYLA-1290]])* Never single ignored files.

**Rationale.** Other checkouts were indexed. Alternative: a fixed list of folders.

<a id="d1004"></a>
### D1004: The bounds of `myla check` and `myla interp` stay about 5 % over the count

*2026-12-31*

**Decision.** *(proposed; built by [[MYLA-2516]])* The commit that raises one says what for.

**Rationale.** The counts don't differ by machine any more. Alternative: 10 % (D283), which lets growth through unseen.

<a id="d1003"></a>
### D1003: A test that no CI machine runs fails CI, unless `tests/burn/_local_only.py` lists it with a reason

*2026-12-31*

**Decision.** *(proposed; built by [[MYLA-2558]])*

**Rationale.** A skip is green: the JPEG decoder's tests went unseen. Alternative: only a suite skipped whole fails.

<a id="d1002"></a>
### D1002: The size a program asks for is its body's when lib/ui adds a title bar unasked; with `.Drawn` the bar is part of the size

*2026-12-31*

**Decision.** *(proposed; built by [[MYLA-1948]])*

**Rationale.** `.Drawn` keeps one size on every system. Alternative: the bar's height added there too.

<a id="d1001"></a>
### D1001: A picture whose list doesn't match its size is an `Err(Mismatch)` on every system, too long included

*2026-12-31*

**Decision.** *(proposed; built by [[MYLA-2120]])*

**Rationale.** The same kind of error as a wrong width or height, and the program can go on. Alternative: a panic, as X11 did.

<a id="d1000"></a>
### D1000: An example's function counts as tested when a `#test` function calls it

*2026-12-31*

**Decision.** *(proposed; built by [[MYLA-1243]])*

**Rationale.** No cases that repeat the body (D990). Alternative: a case for every function.

<a id="d999"></a>
### D999: A pointer action of a test that can't reach its element fails; a press outside a layer is `press_at`

*2026-12-31*

**Decision.** *(proposed; built by [[MYLA-1642]])*

**Rationale.** A silent miss hid three tests that passed for the wrong reason. Alternative: scroll into view by itself, which hides faults of the layout.

<a id="d996"></a>
### D996: `early_defer` warns when a `defer` uses what a `become` hands on

*2026-12-31*

**Decision.** *(proposed; built by [[MYLA-2553]])* Not only when it closes it.

**Rationale.** The checker can't know which method releases. Alternative: only for methods named `close` and the like.

<a id="d995"></a>
### D995: The warning for an awaited call that writes an actor's field back is `reentrancy` too

*2026-12-31*

**Decision.** *(proposed; built by [[MYLA-2552]])* It stays quiet behind a flag the checker recognises and for a receiver that never changes.

**Rationale.** The same hazard and the same `#allow`; sockets would be noise. Alternatives: always warn; a name of its own.

<a id="d993"></a>
### D993: The next locales are Spanish, Portuguese and Dutch

*2026-12-31*

**Decision.** *(accepted; [[MYLA-1657]])* Sorting for people takes no order from CLDR's root ([[MYLA-1654]]).

**Rationale.** Widely used. Alternative: others.

<a id="d992"></a>
### D992: Catalogs loaded at run time come only from a folder the program names

*2026-12-31*

**Decision.** *(accepted; [[MYLA-1646]])*

**Rationale.** No file is read that nobody asked for. Alternative: beside the program.

<a id="d991"></a>
### D991: The website's UI demos share one module, with a bound on its size

*2026-12-31*

**Decision.** *(accepted; [[MYLA-1465]])*

**Rationale.** Each is 1.09 MB compressed, about 0.44 MB of it the font. Alternative: a smaller font for the demos.

<a id="d990"></a>
### D990: The tests are looked through for what they test, and the share of functions with cases may not fall

*2026-12-31*

**Decision.** *(the owner's; [[MYLA-2556]], [[MYLA-184]])* Better tests and more of them; the share is held per module.

**Rationale.** The share is 64 % and says nothing of a case's worth. Alternatives: the share alone; generated cases.

<a id="d989"></a>
### D989: `std.bigint` has a second form of four loops where `mul_high` is an instruction

*2026-12-31*

**Decision.** *(accepted; [[MYLA-2352]])* Chosen by a constant; no intrinsic with two results.

**Rationale.** 1.2 to 1.6 times faster. Alternative: as it is.

<a id="d988"></a>
### D988: A program and a package of the same name are told apart in the message

*2026-12-31*

**Decision.** *(accepted; [[MYLA-1505]])*

**Rationale.** Nothing that works stops working. Alternative: the package is refused.

<a id="d987"></a>
### D987: A module's longer second path is an error that names the short one

*2026-12-31*

**Decision.** *(accepted; [[MYLA-2171]])* `std.image.image` is `std.image`; for every package.

**Rationale.** One path for a module (D714). Alternatives: std only; completion leaves it out.

<a id="d986"></a>
### D986: A file's bytes come into a program with `embed("path")`, the value of a constant

*2026-12-31*

**Decision.** *(accepted; [[MYLA-1410]])* The path is relative to the module's file.

**Rationale.** The carried font is a source of 535 KB today. Alternative: an attribute.

<a id="d985"></a>
### D985: `#derive(Ord)` orders by the fields as declared, an enum by its variants and then the payload

*2026-12-31*

**Decision.** *(accepted; [[MYLA-1082]])* It asks for `Eq` beside it.

**Rationale.** The same as in Rust. Alternative: written by hand.

<a id="d984"></a>
### D984: A program that only imports `std.process` isn't built with the task runtime

*2026-12-31*

**Decision.** *(accepted; [[MYLA-504]])* Replaces the owner's choice of 2026-11-11.

**Rationale.** 34,944 bytes against 18,176. Alternative: as it is.

<a id="d983"></a>
### D983: Pointer events carry no modifiers, and components keep `out`

*2026-12-31*

**Decision.** *(accepted; [[MYLA-1286]], [[MYLA-1324]])* `myla preview` passes its modifiers on; the way of components with jobs is documented.

**Rationale.** lib/ui follows the held keys from the key events, and two components are left. Alternatives: both built in full.

<a id="d982"></a>
### D982: A context menu built when it opens is a second method that takes a function

*2026-12-31*

**Decision.** *(accepted; [[MYLA-1392]])* Its items' shortcuts are shown, not registered.

**Rationale.** A menu that isn't built can't register a shortcut, and existing programs stay as they are. Alternative: `.context_menu` changes.

<a id="d981"></a>
### D981: Headline text is bold by default

*2026-12-31*

**Decision.** *(accepted; [[MYLA-1412]])* A weight in the theme, and `.bold()` for any text view.

**Rationale.** Titles look flat. Alternative: `.bold()` alone.

<a id="d980"></a>
### D980: On Wayland the first finger is the left button

*2026-12-31*

**Decision.** *(accepted; [[MYLA-1951]])*

**Rationale.** The page does so already. Alternative: touch events of their own, with scrolling by a finger.

<a id="d979"></a>
### D979: `myla run` shows a runtime error's source line from the place the runtime hands it

*2026-12-31*

**Decision.** *(accepted; [[MYLA-1201]])* Standard error stays the terminal's.

**Rationale.** Through a pipe the program would think that it has no terminal. Alternatives: a pipe; the line only under `myla interp`.

<a id="d978"></a>
### D978: Three design rounds beside the building: a C FFI, data-parallel loops, the shaping of text

*2026-12-31*

**Decision.** *(accepted)* [[MYLA-166]] with [[MYLA-241]], [[MYLA-505]] and [[MYLA-2037]]; [[MYLA-2036]]; [[MYLA-1279]] with [[MYLA-1330]] and [[MYLA-1414]].

**Rationale.** The FFI alone unblocks three tasks. Alternatives: macOS too; none now.

<a id="d977"></a>
### D977: One pull request for each round of lanes

*2026-12-31*

**Decision.** *(accepted)*

**Rationale.** Smaller reviews and an earlier run on native Windows and ARM. Alternative: one at the end.

<a id="d976"></a>
### D976: Thirty-five open tasks are closed without code

*2026-12-31*

**Decision.** *(the owner's; [[MYLA-1417]] is taken out and built)* Built already, covered by another task, or settled by an earlier decision; each task says which. The GUI's pinned pictures are redone in the carried font.

**Rationale.** The board says what is really open. Alternative: the ones not built stay in the backlog.

<a id="d975"></a>
### D975: Review tasks are checked by the coordinator and moved

*2026-12-31*

**Decision.** *(the owner's)* Every task in review is held against the code and its evidence: to `done` when everything is there, otherwise to the column it belongs in.

**Rationale.** 365 tasks were waiting. Alternatives: the owner reviews each; all with ticked boxes moved unread.

<a id="d974"></a>
### D974: `become` between named functions keeps its limit of argument words

*2026-12-29*

**Decision.** *(the owner's)* A `become` may pass no more words on the stack than its own function received there (D119); function values have no such limit (D957). No follow-up lifts it, nor the build's refusal of a generic instance.

**Rationale.** Six register words are enough for now, and a function that needs more reads better with a struct. Note that a struct a `become` hands over counts a word for each field (D88), so a struct doesn't shorten the count. Alternative: a second entry for named functions too, as D957 gives function values.

<a id="d972"></a>
### D972: The quick fix "Implement the missing methods" writes `async fun` wherever the trait does

*2026-12-29*

**Decision.** *(built by [[MYLA-2499]])* A plain `fun` would meet the trait too (D941).

**Rationale.** It is right for every type, and dropping the word is easier than knowing to add it. Alternative: write plain `fun` and let the author add `async`.

<a id="d969"></a>
### D969: `File` is `AsyncRead` and `Close`, not `AsyncWrite`

*2026-12-29*

**Decision.** *(built by [[MYLA-2496]])* Files keep `Buffered`'s async reads; they get no `write_async`. This departs from the task's box, which named `File` for all three.

**Rationale.** A disk write waits for nothing, and a blocking `write_async` on a FIFO would hold its worker. Alternative: the piecewise write `FdStream` uses, which is slow for disks.

<a id="d968"></a>
### D968: A line's limit is a method of `Buffered`, `set_max_line(n)`

*2026-12-29*

**Decision.** *(built by [[MYLA-2497]])* One method serves `io.buffered`, `io.buffered_async` and `stdin()`, for blocking and async reads; a line past the limit is `InvalidData` and stays unread (`cut_off()`, `rest()`); a negative limit stops the program.

**Rationale.** Constructors would double: `buffered_with(r, max_line)` and an async twin, and `stdin()` would have none. Alternative: those constructors.

<a id="d967"></a>
### D967: `become await` calls a method that changes its receiver only on `self`

*2026-12-29*

**Decision.** *(built by [[MYLA-2493]])* A struct's, a bound's or an object's `var self` method on another value is refused, with a help line; in a `var self` method `become await` can only call another `var self` method of `self`.

**Rationale.** The changed value would go back to a function that has ended; dropping it silently would hide a bug. Alternative: allow it and drop the change.

<a id="d966"></a>
### D966: `become await` ends the function's children, `defer`s and owners before the call, in every case

*2026-12-29*

**Decision.** *(built by [[MYLA-2493]])* Also in a task's first frame, which stays, and for a callee that turns out to be a plain function.

**Rationale.** One order on every runner, whatever the callee turns out to be. Alternative: end them after the call where the frame stays anyway, which would make the order depend on where the function was started.

<a id="d965"></a>
### D965: Whether a call writes the object back follows the trait's receiver, not the impl's

*2026-12-29*

**Decision.** *(built by [[MYLA-2491]])* With `self` in the trait, an object holding an actor is never written back, even if the actor's method has `var self`; with `var self`, D962 applies.

**Rationale.** The caller only knows the trait, and an actor's handle doesn't change. Alternative: ask the table at run time, a word and a branch per call.

<a id="d964"></a>
### D964: Behind an object, the value inside decides the turn

*2026-12-29*

**Decision.** *(built by [[MYLA-2491]])* A plain method awaited through an object gives other tasks no turn, an actor's gives one, as through a bound. The wrappers `m$awaited` make this so; with them the refusals of D963 end.

**Rationale.** Putting a value behind `any` doesn't change the order of tasks. Alternative: every awaited object call gives a turn, which costs a plain method a turn it never needed (348 instructions against 161).

<a id="d963"></a>
### D963: Until the wrappers of [[MYLA-2491]], a type with a plain method, or an actor, is refused where it would become an object of a trait with async methods

*2026-12-29*

**Decision.** *(built by [[MYLA-2490]])* And a type parameter's value, if any type with the trait is one of these.

**Rationale.** `check`, `interp` and `build` say the same, with a message that names what is missing. Alternative: the interpreter runs what the build refuses.

<a id="d962"></a>
### D962: An async `var self` method on an object in an actor's state writes its object back over whatever is there by then

*2026-12-29*

**Decision.** *(built by [[MYLA-2490]])* Even an object of another type; the object stays in the state for the actor's other calls meanwhile, and the method works on a deep copy.

**Rationale.** D99's rule for structs, and both runners do it; moving it out of the state would be a use after free for the other calls. Alternative: an error at run time when the place changed.

<a id="d961"></a>
### D961: `await self.m()` of an actor's own plain method is an ordinary call, with no turn for others

*2026-12-29*

**Decision.** *(built by [[MYLA-2489]])* D95's warning counts only the awaits that can suspend, and a `var self` call on an actor held in a field is no change of that field.

**Rationale.** The warning and the running program agree on where other calls can come in: before, both runners left the actor there. Alternative: every `await` is a place where the actor is left.

<a id="d960"></a>
### D960: For an actor, a trait's methods that must be async are those with `self`

*2026-12-29*

**Decision.** *(built by [[MYLA-2489]])* A trait's function without `self` may be a plain `fun`.

**Rationale.** It is called on the type and never enters an actor. Alternative: refuse it, with a reason that isn't true.

<a id="d959"></a>
### D959: A `become` can't call or pass on a function value held in something a `become` handed over

*2026-12-29*

**Decision.** *(replaced by D957 before the owner decided it: built by [[MYLA-2492]], lifted by [[MYLA-2495]] a day later)* The checker refuses it for functions, bounds and objects alike; `return` works there.

**Rationale.** Nobody is left to release the value's environment: for functions named in the source native code used it after its release (a test program printed 40 for 42), and a silent call would break D945's promise. For a trait's method some `become` calls on an object or through a bound this refuses programs that built before. Lifted by D947's step ([[MYLA-2495]]). Alternative: a call and a return there, silently.

<a id="d957"></a>
### D957: A `become` of a function value goes to a second entry that owns the environment and the arguments

*2026-12-29*

**Decision.** *(built by [[MYLA-2495]])* Lambdas, functions as values, partial applications and compositions have one, the fourth word of the environment's record; words that don't fit the registers travel in one heap cell; a `become` may stand in a lambda whose result type is known. Replaces D959.

**Rationale.** A `become` is a jump for every kind of function value, 1,000,000 continuations deep on every target, and an ordinary call costs nothing more (70,000,854 and 70,000,921 instructions for 3,000,000 calls). D119's limit of six words between named functions and the refusal of a generic instance by the build alone are kept. Alternatives: D959's refusal; a call and a return.

<a id="d956"></a>
### D956: CI's jobs install Ubuntu packages only through a group of `scripts/ci_packages.py`

*2026-12-28*

**Decision.** *(built by [[MYLA-2515]])* From a cache of their `.deb` files, a slow download going on from the next mirror, and with the group's tools required after the install.

**Rationale.** In the logs of 25 runs all the variance of a job's set-up was the download from a slow mirror (15 to 37 s, or 106, 410 and 830 s); and a tool whose tests only skip without it could go missing unnoticed. Alternative: a container image built ahead, which needs a registry, a workflow that publishes it and upkeep.

<a id="d955"></a>
### D955: Lists of integers, `bool` and `char` compare as one block, by one routine in Myla

*2026-12-29*

**Decision.** *(built by [[MYLA-1400]])* std.rt's `equal_bytes`, 32 bytes a turn, which strings use too; no instruction of a target's own, and floats keep their `==`.

**Rationale.** 64 `int`s compare in 198 instructions for 662. An SSE2 loop tried was no faster for 64 `int`s and up to 1.5 times for 65,536, which isn't worth a routine per target to keep in step (D780). Alternative: a vector routine on each target.

<a id="d954"></a>
### D954: A narrow integer is extended where its value is read

*2026-12-29*

**Decision.** *(built by [[MYLA-1401]])* In a function with a loop, an operation of which only the low bits are read is done as `int64` (`selfhost/lowbits.my`).

**Rationale.** Every back end gains with no change of its own: a sum over `int`s takes half the time, fannkuch, sieve and quicksort 11 to 13 % fewer instructions. The compiler's own compile costs 0.9 % more instructions. Alternative: the extension after each operation, as before.

<a id="d953"></a>
### D953: A compiler bug found while a function is lowered or verified is an `internal error` at the program's place

*2026-12-28*

**Decision.** *(built by [[MYLA-1240]])* With a note that the bug is the compiler's, and nothing is built; a broken invariant inside a back end still panics, naming the function being compiled and its place.

**Rationale.** The user can find the construct and write around it, and one build reports several. Alternative: a panic at the compiler's own line, as before.

<a id="d952"></a>
### D952: An awaited `var self` call moves its receiver into the frame and back

*2026-12-29*

**Decision.** *(built by [[MYLA-2487]])* Except a place in an actor's state, which other calls read meanwhile.

**Rationale.** The variable and the frame shared the receiver's lists, so the first write of each call copied them: 80,000 pushes took 4,791 M instructions, 13.2 M moved. Nobody can see the place while the method waits. Alternative: the copy, whose cost grows with the receiver.

<a id="d951"></a>
### D951: A value that enters or leaves an actor is copied by the call, while the caller still holds its own actor

*2026-12-29*

**Decision.** *(built by [[MYLA-2485]] and [[MYLA-2486]])* Only an async method copies its own result.

**Rationale.** Counts are plain, not atomic: an awaited callee's frame held cells of the actor's state and ran off the actor while another worker changed the same counts (six stress programs failed 40 to 88 of 210 runs, none after). One place to get right, and a sync method stays an ordinary function, so its `become` jumps. Alternatives: the copy inside each method, as before, which missed the awaited call; atomic counts everywhere.

<a id="d950"></a>
### D950: No language feature for a function that is both sync and async

*2026-12-28*

**Decision.** *(from [[Project/Proposals/Async-trait-methods]])* The 43 twins in std (624 lines) stay.

**Rationale.** Every known answer costs in signatures or blocks a worker. Alternative: the sync twins generated, as a proposal of its own.

<a id="d949"></a>
### D949: `net.LineReader` goes, for one buffered reader over every stream

*2026-12-28*

**Decision.** *(from [[Project/Proposals/Async-trait-methods]])* 174 lines become about 45 in `Buffered` (estimated).

**Rationale.** One reader for every stream. Alternative: it stays as a thin wrapper.

<a id="d948"></a>
### D948: `AsyncRead`, `AsyncWrite` and `Close` in std.io, their methods `read_async` and `write_async`

*2026-12-28*

**Decision.** *(from [[Project/Proposals/Async-trait-methods]])* Needs one `Stage:` commit, as the seed refuses an async trait method there.

**Rationale.** A type has one method of a name, so the async ones can't be `read` and `write` beside the sync ones. Alternative: a module `std.aio` with the plain names and no `Stage:` commit.

<a id="d947"></a>
### D947: `become` hands over function values made in the function and may stand in a lambda

*2026-12-28*

**Decision.** *(from [[Project/Proposals/Async-trait-methods]])* As the last language step; refused with a message until then.

**Rationale.** Continuation-passing code. Alternative: keep the refusals of D87.

<a id="d946"></a>
### D946: `become await f(x)` in an async function

*2026-12-28*

**Decision.** *(from [[Project/Proposals/Async-trait-methods]])* It hands the caller over to the new frame and frees the old one, with no limit of words.

**Rationale.** Async code has no tail call today: 2 million levels took 126 ms and 250 MB by `return await`, 17 ms and 13 MB so. Alternative: loops only.

<a id="d945"></a>
### D945: `become` on an object always hands the object and the arguments over, by a second table entry

*2026-12-28*

**Decision.** *(from [[Project/Proposals/Async-trait-methods]])* Flat in every case; replaces the open D934. An instance reached through a bound with more than six words is refused by `myla build`, never silently a call.

**Rationale.** Actors and continuations need tail calls that hold (the owner on D934); 17 million levels stayed at 13 MB on the prototype, no cost to other calls. Alternatives: one owning entry for all calls, a refusal, the call and return of D934, a trampoline.

<a id="d943"></a>
### D943: An actor implements a trait whose methods are all async, with its ordinary methods

*2026-12-28*

**Decision.** *(from [[Project/Proposals/Async-trait-methods]])* It may write `var self` where the trait has `self`; `any Store` holding an actor is the shared service.

**Rationale.** An actor's methods are awaited from outside already. Alternative: without the `var self` part.

<a id="d942"></a>
### D942: A plain `fun` meets an async requirement

*2026-12-28*

**Decision.** *(from [[Project/Proposals/Async-trait-methods]])* It takes no turn of the scheduler and may be awaited on the type itself; an `async fun` doesn't meet a plain requirement (D256).

**Rationale.** Memory streams, fakes and actors are synchronous. Alternative: the kinds must match exactly, as the page of 2026-12-02 had it.

<a id="d941"></a>
### D941: A trait may declare `async fun`, called through bounds and through objects

*2026-12-28*

**Decision.** *(from [[Project/Proposals/Async-trait-methods]])* Through a bound each instance calls its own type's method, with nothing new below the checker; behind an object the table's entry makes the method's frame.

**Rationale.** Measured on a prototype: 160 instructions a call through a bound as by name, 184 on an object, against 278 for a struct of async functions and 349 for an enum. Alternative: structs of async functions, as today (D180).

<a id="d940"></a>
### D940: CI runs no emulator: no Wine and no qemu on GitHub's machines

*2026-12-28*

**Decision.** Its Linux jobs build for aarch64 and Windows and run nothing of theirs; what runs, runs on an aarch64 and a Windows machine (`burn-arm64`, `burn-windows`, `windows`). `scripts/test-target.py aarch64-linux` and `x86_64-windows` and the `UnderWine` classes stay for a machine of one's own.

**Rationale.** The owner's rule of 2026-12-27, applied on 2026-12-28: a window without a frame was read back white twice under Wine on CI ([[MYLA-2381]]), never on Windows, and not once in 182 runs elsewhere; a red run for an emulator's behaviour costs more than the emulator shows, as both targets have machines of their own (D296). Lost on CI: the checks of Wine's own behaviour. Alternatives: a window class without a background brush, unproven as nothing failed without it; leaving it.

<a id="d936"></a>
### D936: A number's hole always uses the language's own text, even where a program writes `impl Format for int`

*2026-12-28*

**Decision.** *(built by [[MYLA-2447]])* Only `x.format(spec)` calls that impl; an object of the number prints as the number does.

**Rationale.** `print(5)` and `print(o)` must agree. Alternative: the hole calls the program's impl, for the value and the object alike, which changes what existing programs print.

<a id="d935"></a>
### D935: A spec that doesn't fit the type inside an object is an error at the call `o.format(spec)`, and a hole ignores it

*2026-12-28*

**Decision.** *(built by [[MYLA-2447]])*

**Rationale.** A bound `T: Format` already behaves this way (D183), so an object and a bound agree. Alternative: an error in the hole too, which the checker can't give as it doesn't know the type inside.

<a id="d934"></a>
### D934: `become o.m(x)` on an object is a jump only when the object and the arguments are the caller's

*2026-12-28*

**Decision.** *(replaced by D945, 2026-12-28: the owner did not accept it, as actors and continuations need tail calls that hold; built by [[MYLA-2443]] and in force until [[MYLA-2492]])* In native code it is otherwise a call and a return.

**Rationale.** A method table's function only borrows what it gets, so after a jump from a function that owns the object or an argument it would find them released. The cost: a recursion through objects made at each step uses stack natively (1,000,000 levels ran), which weakens D87's promise; the interpreter's stack doesn't grow. Alternatives ([[MYLA-2477]]): a table entry that takes its words over, or a refusal in the checker as for a function value.

<a id="d933"></a>
### D933: A `const` can't be an object, and a `#test` case can't compare one

*2026-12-28*

**Decision.** *(built by [[MYLA-2441]])*

**Rationale.** An object has no `==` (D903), and a constant's value is made before a program runs. Alternative: neither rule, with their costs.

<a id="d932"></a>
### D932: An expected object type is no hint for a result that is a bare `T`

*2026-12-28*

**Decision.** *(built by [[MYLA-2441]])* `let s: any Shape = larger(a, b)` stays `larger<Circle>`, and its result converts.

**Rationale.** Otherwise other bounds on `T` would fail. Alternative: infer `T` as the object.

<a id="d931"></a>
### D931: A conversion to an object is an ordinary cast node

*2026-12-28*

**Decision.** *(built by [[MYLA-2441]])* Put in by the checker where the program didn't write it; no side table.

**Rationale.** Every walker of the tree and every back end handles a cast already. Alternative: a table by the expression's id.

<a id="d930"></a>
### D930: `Format` among an object's traits works in the interpreter for every type, the built-in ones too

*2026-12-28*

**Decision.** *(built by [[MYLA-2442]])* Native code refused it until [[MYLA-2447]], which built it for every target.

**Rationale.** The interpreter needs no tables for it. Alternative: refuse it there as well until the tables exist.

<a id="d927"></a>
### D927: What a file sees of another module's methods includes what that module passes on with `pub`

*2026-12-28*

**Decision.** *(built by [[MYLA-2435]])*

**Rationale.** A module that passes a name on means its users to have it. Alternative: only what the file imports directly.

<a id="d926"></a>
### D926: A call in a file that sees both its own package's public method and an imported one of that name is an error that names both

*2026-12-28*

**Decision.** *(built by [[MYLA-2435]])*

**Rationale.** D894's "each package calls its own" would silently hide the imported method there. It rejects nothing that checks today. Alternative: the package's own wins.

<a id="d909"></a>
### D909: Async methods and actors behind trait objects come with [[MYLA-434]]

*2026-12-28*

**Decision.** After the first six steps of the build.

**Rationale.** Shared services need them; it doesn't hold up the rest. Alternative: [[MYLA-434]] first.

<a id="d908"></a>
### D908: std keeps its bounds, and one function stays a function value

*2026-12-28*

**Decision.** Objects are for state with several methods.

**Rationale.** Speed where it counts, and no churn. Alternative: move the stream adapters to `any Read`.

<a id="d907"></a>
### D907: No `some Shape` in a parameter for now

*2026-12-28*

**Decision.** *(the owner, 2026-12-28: nice sugar, but it can come later)* No `some Shape` in a parameter for now. It would be sugar for `<T: Shape>`.

**Rationale.** A third spelling, easily confused with `any`. Alternative: take it instead of D897 to D906, if only the brackets matter.

<a id="d906"></a>
### D906: A trait object may have several traits, written with `+` as in bounds

*2026-12-28*

**Decision.** *(the owner, 2026-12-28, against the proposal's one trait only)* `any A + B` is a type, with `+` as in a bound. What it costs in method tables, and how an object of `A + B` becomes one of `A`, the proposal works out ([[Project/Proposals/Trait-objects]]); no impl for an object.

**Rationale.** A bound can ask for several traits, and a parameter that takes an object should be able to ask for the same (a stream that is `Read + Seek`). The proposal had one trait only, as each combination needs a table of its own.

<a id="d905"></a>
### D905: A trait object is one word, laid out like a closure's environment, with one method table for each concrete type

*2026-12-28*

**Decision.** The table is in the cell, and each trait has the same fixed place in every type's table, so an object of `A + B` is one of `A` as it stands (D906); one new IR instruction.

**Rationale.** Counting, release and deep copies exist on every target. Alternatives: two words; small values inline.

<a id="d904"></a>
### D904: No way back from a trait object to the concrete type at first

*2026-12-28*

**Decision.** No downcast and no conversion to a trait the object wasn't made with. The method table's address tells the type, so one can be added later without a change of layout.

**Rationale.** A method belongs in the trait; a downcast can come later without a change of layout. Alternative: `s.downcast<Circle>()` now.

<a id="d903"></a>
### D903: A trait object has no `==`, no order and is no map key; it prints with `Format` among its traits

*2026-12-28*

**Decision.** No `==`, no order, no map key; an object prints when `Format` is among its traits (`any Shape + Format`).

**Rationale.** The other `Self` may be of a different type. Alternative: compare the type, then the value.

<a id="d902"></a>
### D902: `any Shape` meets the bound `T: Shape`

*2026-12-28*

**Decision.** `any Shape` meets the bound `T: Shape`.

**Rationale.** std's generic functions work with objects unchanged, with one instance for all. Alternative: keep the two apart.

<a id="d901"></a>
### D901: A trait qualifies for `any` as a whole

*2026-12-28*

**Decision.** No `Self` but the receiver, no function without `self`.

**Rationale.** One clear error at the type, and D902 holds. Alternative: the trait without the offending methods.

<a id="d900"></a>
### D900: A trait object is a value

*2026-12-28*

**Decision.** Copies share one cell, a `var self` method on a shared one copies first, and tasks get deep copies.

**Rationale.** Like everything else in Myla. Alternative: shared objects, which need references.

<a id="d899"></a>
### D899: A value becomes an object by itself where the destination's type is written so, elsewhere with `as`

*2026-12-28*

**Decision.** Never a list or an option as a whole.

**Rationale.** The type stands in the source and the value doesn't change. Alternative: `as` everywhere.

<a id="d898"></a>
### D898: A trait object's type is written `any Shape`

*2026-12-28*

**Decision.** *(accepted by the owner, 2026-12-28)* `any Shape`; `any` is a soft keyword in types. It may become optional later, which breaks no program; the bare trait name first and a marker later would break every use.

**Rationale.** Visible where it costs, and no name is taken away. Alternatives: the bare trait name, `dyn`.

<a id="d897"></a>
### D897: Myla gets trait objects

*2026-12-28*

**Decision.** A type for a value of any type that has one trait ([[Project/Proposals/Trait-objects]]).

**Rationale.** A value with state and several methods can't be erased today: a struct of closures can't hold a stream, an enum must know every type. Alternative: stay with enums and structs of functions.

<a id="d896"></a>
### D896: A method stays callable without an import of its module, for now

*2026-12-28*

**Decision.** To be looked at again after D894.

**Rationale.** Over 326 entry files no call in the programs, lib/ui or lib/nn would need a new import, but six in three modules of std would. Alternative: require the import.

<a id="d895"></a>
### D895: The methods that std's internal modules put on built-in types become `priv`

*2026-12-28*

**Decision.** *(not built, [[MYLA-2436]])*

**Rationale.** A program that imports std.image can call std.pixels' eleven today. Alternative: leave them.

<a id="d894"></a>
### D894: Two public methods of one name on a type are a duplicate only where both are visible

*2026-12-28*

**Decision.** *(not built, [[MYLA-2435]])*

**Rationale.** What a module imports for itself isn't what its users asked for: a program that imports std.image, std.draw, std.font, std.window, `ui` or `nn` can't have a `store` on a list today, because those load std.simd. It rejects no program that checks today. Alternatives: methods of built-in types visible only where their module is imported; the program's own method wins with a warning; leave it ([[Project/Proposals/Methods-on-built-in-types]]).

<a id="d893"></a>
### D893: A `priv` method is compared with its own package's methods only

*2026-12-28*

**Decision.** *(built by [[MYLA-2391]])* Another package's method of that name on the same type is no duplicate, and each package's calls find its own.

**Rationale.** A name a program can't use shouldn't block it: `impl [int32] { fun add_ints … }` beside an import of std.image.imgproc didn't check. Alternative: the duplicate stays an error.

<a id="d890"></a>
### D890: std.simd has no `float64x2` to or from 64-bit integers and no product of 64-bit lanes

*2026-12-28*

**Decision.** std.simd has no `float64x2` to or from 64-bit integers and no product of 64-bit lanes.

**Rationale.** No instruction on every target (SSE2 and wasm32 lack the first, x86-64 and aarch64 the second). Alternative: bodies without instructions, slower than the plain loop.

<a id="d889"></a>
### D889: Two `float64x2` give one `int32x4` or `float32x4`

*2026-12-28*

**Decision.** *(built by [[MYLA-2390]])* `a.to_int32x4(b)`, `a.to_float32x4(b)`, with the results of `as` for NaN and numbers out of range; `low_to_float64x2()` and `high_to_float64x2()` the other way.

**Rationale.** The three targets give the same bits. Alternative: half-filled results.

<a id="d888"></a>
### D888: std.int's `min` and `max`, std's searches and its sort stay an `if`

*2026-12-28*

**Decision.** std.int's `min` and `max`, std's searches and its sort stay an `if`.

**Rationale.** With `select` they gain on random data and lose on orderly data: a sort of 50,000 random ints 5.8 to 4.0 ms, of sorted ones 1.3 to 2.2 ms. Alternative: favour random data.

<a id="d887"></a>
### D887: An explicit choice without a branch is `a.select(cond, b)`

*2026-12-28*

**Decision.** *(accepted by the owner, 2026-12-28, for now: the name, and the vectors' with it, may change, as `select` reads as mapping a collection to someone from C#; built by [[MYLA-2400]])* On the integers, the floats and `char`, not on `bool`; both values are always computed.

**Rationale.** The order of std.simd's `a.select(mask, b)`, and each of these types has an instruction (`cmov`, `csel`, wasm's `select`). Alternative: `cond.select(a, b)`, which would turn the vectors' order around and take every type.

<a id="d884"></a>
### D884: A position in the IR carries its file

*2026-12-28*

**Decision.** *(built by [[MYLA-2392]])* 0 is the function's own.

**Rationale.** It keeps an error's position right in a copy without limiting what may be copied. Alternative: only functions that report no position are copied across files.

<a id="d883"></a>
### D883: A small function is copied into its callers whatever file declares it

*2026-12-28*

**Decision.** *(built by [[MYLA-2392]])* This replaces D867: the second copies are gone.

**Rationale.** They are no longer needed for speed (`clahe` and `canny` as fast as with them, float `resize` 16 % fewer instructions), for 0.4 to 1.5 % more work of the compiler. Alternative: D867's copies.

<a id="d880"></a>
### D880: Linux in 4 shards and Windows in 5

*2026-12-28*

**Decision.** *(accepted by the owner, 2026-12-28: a public repository's jobs cost nothing, waiting does)* Linux in 4 shards and Windows in 5; aarch64 stays in 2.

**Rationale.** By the replay of two runs, about 120 s and 80 s less of their tests; a run only gets shorter with both, as they take about as long as each other. A shard's work, not its longest suite, sets its length at today's counts ([[MYLA-2410]]). Alternative: stay at 3 and 4.

<a id="d879"></a>
### D879: The language server's scenarios run against one build

*2026-12-28*

**Decision.** *(built by [[MYLA-2411]])* A test holds the other build to the same assembly on each machine.

**Rationale.** Both compilers write byte-identical assembly for it, so the second run only repeated the first: `test_lsp` 233 to 126 s of CPU. As D652. Alternative: both, as before.

<a id="d875"></a>
### D875: An async function that suspends keeps the dispatch on wasm32 until a program needs otherwise

*2026-12-27*

**Decision.** Confirms D813 by measurement.

**Rationale.** Such a loop takes 1.7 to 3.7 times as long, but in Genbeya Lite suspending functions are at most 0.25 % of the wasm time, and a loop moved into a plain function gets all of it ([[MYLA-2300]]).

<a id="d874"></a>
### D874: The compiler turns no other `if` value into a select

*2026-12-27*

**Decision.** A program that wants one says so, by a method such as `a.select(b, c)` ([[MYLA-2400]], not built).

**Rationale.** It can't tell a random condition from a predictable one: by hand a clamp of random numbers went from 9.4 to 2.6 µs, a running minimum from 1.4 to 2.6.

<a id="d873"></a>
### D873: An `if` value of 1 and 0, -1 and 0 or `true` and `false` has no branch, and any other `if` value branches on its condition directly

*2026-12-27*

**Decision.** The first is the condition's own 0 or 1, turned over or negated where needed; `&&` and `||` in a condition still branch. No new instruction of the IR.

**Rationale.** Carries by `if` take 90 µs instead of 301 for 200 by 200 limbs, and code is smaller on every target (`ui_todo` 1.1 to 1.5 %); where the processor had learned the branch the new form is slower (200 binary searches of the same keys 6.1 to 7.9 µs) ([[MYLA-2351]]).

<a id="d869"></a>
### D869: A sorting network in std comes with a case that runs it on all 0/1 inputs its precondition allows

*2026-12-27*

**Decision.** A sorting network in std comes with a case that runs it on all 0/1 inputs its precondition allows.

**Rationale.** By the 0-1 principle that proves it for all values (`median` of radius 1 and 2, [[MYLA-2330]]).

<a id="d868"></a>
### D868: A float filter keeps the rows it reads, not whole pictures of float64

*2026-12-27*

**Decision.** A float filter keeps the rows it reads, not whole pictures of float64.

**Rationale.** That is where most of the time went: `box_blur` 67.5 to 9.5 ms a megapixel, `convolve` 57.7 to 8.5 ([[MYLA-2330]]).

<a id="d867"></a>
### D867: A small helper that a hot loop of another part calls may have a second copy there

*2026-12-27*

**Decision.** With a comment that says why.

**Rationale.** Only functions of the same file are copied into their callers: a plain cut of std.image.imgproc cost `clahe` 31 % and `canny` 19 % more instructions ([[MYLA-2004]]).

<a id="d864"></a>
### D864: Windows' burn suites run in 4 shards once `test_std_modules` is split

*2026-12-27*

**Decision.** With D707's 3 for Linux and 2 for aarch64: nine burn jobs, as today.

**Rationale.** That one suite took 810 s on Windows, the whole of the longest shard, so a fourth shard gains nothing before the split ([[MYLA-2386]]).

<a id="d863"></a>
### D863: The documentation's blocks are built natively many to one program

*2026-12-27*

**Decision.** *(declined by the owner, 2026-12-27: it checks slightly less and shortens the shards by 0 to 30 s)* As [[MYLA-2057]] does for test files. Not built ([[MYLA-2387]]).

**Rationale.** The builds fall from 143 s of CPU to about 14 and Windows starts about 1,900 fewer processes; against it, a compiler error that shows only in a small program of its own could be hidden, and the shards get only 0 to 30 s shorter.

<a id="d857"></a>
### D857: A test helper that other parts' cases need lives in the part that needs it, or in a part of its own when several do, never in `cases`

*2026-12-27*

**Decision.** A test helper that other parts' cases need lives in the part that needs it, or in a part of its own when several do, never in `cases`.

**Rationale.** Otherwise a program would load the tests ([[MYLA-2004]]).

<a id="d856"></a>
### D856: A split module's `impl` of another module's type stays in the root

*2026-12-27*

**Decision.** A split module's `impl` of another module's type stays in the root.

**Rationale.** The reference lists such an impl only where it stands; in a part it dropped out (`impl Canvas` of std.font) ([[MYLA-2004]]).

<a id="d853"></a>
### D853: `if c { 1 } else { 0 }` compiles without a branch

*2026-12-27*

**Decision.** Not built ([[MYLA-2351]]).

**Rationale.** It helps every carry and count: 294 µs against 91 with `setb` on a 200-limb product.

<a id="d852"></a>
### D852: Two-result intrinsics wait until a module can ask whether `mul_high` is an instruction

*2026-12-27*

**Decision.** As `std.simd.native()` does for vectors.

**Rationale.** With `adc` a 200-limb product takes 45 µs against 146, but wasm32 has no such instruction and needs its own loop ([[MYLA-2352]]).

<a id="d851"></a>
### D851: `std.bigint` has 64-bit limbs, multiplied by halves

*2026-12-27*

**Decision.** Four 32-bit products a limb, no carry handling; `mul_high` only estimates a quotient's limb.

**Rationale.** The only measured form that loses on no target: loops on `mul_high` are faster natively (1.3 to 1.5 times on products) but run at 0.57 to 0.75 of the old module's speed on wasm32 ([[MYLA-2306]]).

<a id="d845"></a>
### D845: The loop shapes that real programs hardly gain from stay

*2026-12-27*

**Decision.** Counters that go down and a test inside the body (`if i >= a { xs[i - a] }`).

**Rationale.** They add little code to the mechanism the first shape needs; hand-written loops go from 8 to 6 and 15 to 10 instructions a turn, real programs gain under 1 % ([[MYLA-2190]]).

<a id="d844"></a>
### D844: The IR verifier's check of cells runs in every build

*2026-12-27*

**Decision.** `verify_cells` rejects a read of a slot after a slot of a scope never open with it was stored into its cell.

**Rationale.** Such a fault silently gives wrong numbers ([[MYLA-2230]]), and the check costs 1.3 % of the self-compile ([[MYLA-2192]]).

<a id="d838"></a>
### D838: `blend_over` in std.pixels is the one place that lays a row of RGBA pixels over another

*2026-12-27*

**Decision.** Its exact quotients are `float32` divisions cut off.

**Rationale.** A numerator below 2^24 and a divisor up to 65025 always give the integer division's result, and vectors have no integer division ([[MYLA-1402]]).

<a id="d837"></a>
### D837: std.image.imgproc's integer row sums may wrap in int32 where the final sum provably fits

*2026-12-27*

**Decision.** Otherwise they are int64.

**Rationale.** Vectors wrap anyway, so the plain loop then gives the same bits, also under `--checked` ([[MYLA-2249]]).

<a id="d831"></a>
### D831: aarch64 makes the address of a row at a constant distance before the loop, and uses no `ldp`/`stp`

*2026-12-27*

**Decision.** One register for each such row.

**Rationale.** The operand of a pair can't hold both the counter and the constant, so each turn would compute the address again; no loop of nn, std's codecs or the UI has two vectors side by side ([[MYLA-2290]]).

<a id="d830"></a>
### D830: Small functions of vectors are copied into their callers, their vectors as values

*2026-12-27*

**Decision.** There is still no calling convention for vectors: a longer function, or one with type parameters, takes and gives them through memory.

**Rationale.** The copy already gives the loop of one piece (a lerp with helpers 769 µs before, 282 after, 275 in one piece), and a convention would touch every back end ([[MYLA-2281]]).

<a id="d818"></a>
### D818: One debugging flag, `gen_main --bodies`, for everything the compiler replaces

*2026-12-27*

**Decision.** It replaces `--no-vectors` and covers std.int's methods too.

**Rationale.** One switch holds every replaced body to its instruction in the tests ([[MYLA-2240]]).

<a id="d817"></a>
### D817: `add_carry` and `sub_borrow` have a body only

*2026-12-27*

**Decision.** It is copied into the caller; no back end has an instruction for them.

**Rationale.** An intrinsic has one result, and these give two ([[MYLA-2240]]).

<a id="d816"></a>
### D816: The interpreter may compute a std.int method itself

*2026-12-27*

**Decision.** Where hashing needs it: the rotations now, as `wrapping_*` already. The body stays the specification, held by its cases and by `--bodies`.

**Rationale.** With the bodies four digests took 0.94 s interpreted instead of 0.64 ([[MYLA-2240]]).

<a id="d815"></a>
### D815: `std.simd.native()` says whether vectors are instructions

*2026-12-27*

**Decision.** Public; false in its body and in the interpreter, a constant true where the target has the instructions. A kernel that also runs interpreted keeps its plain loop beside the vector loop, and both give the same bits.

**Rationale.** The interpreter computes a vector lane by lane, slower than the plain loop; nn can't ask std's raw-memory test ([[MYLA-2246]]).

<a id="d813"></a>
### D813: Async functions that suspend keep the dispatch on wasm32

*2026-12-26*

**Decision.** Until something measured needs otherwise.

**Rationale.** They are entered again in the middle, which nested loops can't express without a second entry; 766 of 40,777 functions in the examples, none in the compiler ([[MYLA-2300]]).

<a id="d812"></a>
### D812: A wasm32 function with nothing in memory has no frame

*2026-12-26*

**Decision.** Its recursion ends at the engine's stack instead of the shadow stack, with the same message.

**Rationale.** Without it a recursion went less deep than before once variables were locals (6,543 against 7,324 calls); with it 8,300 ([[MYLA-2296]]).

<a id="d811"></a>
### D811: On wasm32 every function has nested loops and locals

*2026-12-26*

**Decision.** A function's blocks are wasm's `loop`s and `block`s and its variables of 8 bytes whose address nothing takes are locals; the dispatch over a block number stays only for a function that resumes in the middle and for loops `wasm_flow` can't nest. Completes D809 and replaces D125 (3).

**Rationale.** Programs take about half the time (0.47 to 0.74 of before on 13 benchmarks) and modules are 7 to 32 % smaller ([[MYLA-2296]]).

<a id="d810"></a>
### D810: On wasm32 the engine may choose a NaN's bits

*2026-12-26*

**Decision.** Only `bits` and `to_bits` show them, and they give the one quiet NaN.

**Rationale.** wasm leaves a NaN's payload and sign to the engine, and the other operations only pass bits on (D128) ([[MYLA-2244]], [[Architecture/IR#vectors]]).

<a id="d809"></a>
### D809: On wasm32 functions with vectors get nested loops and locals now

*2026-12-26*

**Decision.** Every other function follows as [[MYLA-2296]]; until then it keeps D125's dispatch loop.

**Rationale.** Four rows added take 0.141 ns a step, 0.346 with the locals alone. A module without vectors had to stay the same; with both everywhere the compiler built for wasm compiles `examples/regressions.my` in 0.33 s instead of 0.52 ([[MYLA-2295]]).

<a id="d808"></a>
### D808: An engine without simd128 gets a clear error

*2026-12-26*

**Decision.** `run.mjs` and a page's host say that the engine has no WebAssembly SIMD; no second version of the module is built. A program without vectors still runs.

**Rationale.** Of the engines with the tail calls that every module needs only V8 on x86-64 without SSE4.1 lacks it ([[MYLA-2244]], [[Architecture/Native-backend#wasm32-on-wasi]]).

<a id="d807"></a>
### D807: Clang always gets `-msimd128` for wasm32

*2026-12-26*

**Decision.** No flag is asked of the user (D644).

**Rationale.** It only lets the assembler take vectors: a module without them is the same with and without it ([[MYLA-2244]], [[Architecture/Native-backend#wasm32-on-wasi]]).

<a id="d806"></a>
### D806: A name the compiler knows is std.simd's method only where std.simd declares it

*2026-12-26*

**Decision.** A program may have its own `abs` of `int32x4` or `mul` of bytes, and it is called.

**Rationale.** Such a method got the instruction, or an internal error, on x86-64 too ([[MYLA-2243]], [[Architecture/IR#vectors]]).

<a id="d805"></a>
### D805: Float `min` and `max` of vectors take four instructions or more on aarch64

*2026-12-26*

**Decision.** Not the single `fminnm` or `fmaxnm`.

**Rationale.** `fminnm` orders -0.0 before 0.0, and the bodies don't (D777) ([[MYLA-2243]], [[Architecture/IR#vectors]]).

<a id="d804"></a>
### D804: A back end may join operations into names only it knows

*2026-12-26*

**Decision.** After the shared passes, as aarch64's `mul_lane` and `narrow_halves`; no lowering makes them and no method has such a name.

**Rationale.** One instruction there does what another target has no name for ([[MYLA-2243]], [[MYLA-2290]], [[Architecture/IR#vectors]]).

<a id="d803"></a>
### D803: On aarch64 a vector that lives across a call is in the frame

*2026-12-26*

**Decision.** The other vectors have a whole `v` register.

**Rationale.** A call keeps only the low halves of `d8` to `d15` (D677) ([[MYLA-2243]], [[Architecture/IR#vectors]]).

<a id="d802"></a>
### D802: Masks get `bitand`, `bitor` and `bitxor`

*2026-12-26*

**Decision.** Built by [[MYLA-2310]] for the four mask types.

**Rationale.** Two comparisons combine into one mask for `select`; a mask had only `all()`, `any()` and its use in `select` before ([[Language/Standard-library/Simd]]).

<a id="d801"></a>
### D801: A vector is 16 packed bytes wherever it is stored, on every target

*2026-12-26*

**Decision.** Its lanes lie side by side as a list's elements do, also where the back end has no vectors.

**Rationale.** So the bodies and the instructions meet at memory, and any method may take either way ([[MYLA-2242]], [[Architecture/IR#vectors]]).

<a id="d800"></a>
### D800: A vector's last element is checked first, and shift counts are taken modulo the lane's bits

*2026-12-26*

**Decision.** A load or store tests its last index, then its first; `shl` and `shr` never trap.

**Rationale.** The bodies say so, and every back end must report and compute the same; the loop pass takes both tests out as one range ([[MYLA-2245]], [[Architecture/IR#vectors]]).

<a id="d799"></a>
### D799: `#track_caller` may stand on a trait's function without `self`

*2026-12-26*

**Decision.** Not built: a seed has to know it there before a module of std that it compiles calls `load`.

**Rationale.** `float32x4.load` past the end reports a line of std.simd, a store its call's. D203's reason, a method called through a bound, doesn't hold without `self`: each call knows the function it takes ([[MYLA-2280]]).

<a id="d798"></a>
### D798: `sum()` of 8 and 16 bit lanes is an `int`

*2026-12-26*

**Decision.** Of 32 and 64 bits it has the lane's type, and it wraps.

**Rationale.** An `int` holds every sum of the narrow lanes ([[MYLA-2241]], [[Language/Standard-library/Simd]]).

<a id="d797"></a>
### D797: No `lt`, `le`, `min` and `max` of 64-bit integer lanes

*2026-12-26*

**Decision.** Integers up to 32 bits and floats have them; `eq` is there for all.

**Rationale.** SSE2 has no such comparison; D776 keeps to what every target does in a few instructions ([[MYLA-2241]], [[Language/Standard-library/Simd]]).

<a id="d796"></a>
### D796: Vectors have `signed()` and `floats()` beside `bits()`

*2026-12-26*

**Decision.** They read the same 128 bits as other lanes; `bits()` of floats gives every NaN as the one quiet NaN.

**Rationale.** The accepted table had only the way to unsigned lanes. A NaN's bits are canonical where a program can see them, as for one number (D128) ([[MYLA-2241]], [[Language/Standard-library/Simd]]).

<a id="d791"></a>
### D791: A primitive `__heap_trim()` gives the kept big cells back

*2026-12-26*

**Decision.** Every worker's; it does nothing in the interpreter and on wasm32. Linux's `map_shared` is to call it first.

**Rationale.** std.platform, which maps the memory a window shares, can't call std.rt, which imports it. `probes.py show` peaks at 95.5 MB on X11 with it, 127.1 without ([[MYLA-2271]]).

<a id="d790"></a>
### D790: A primitive `__plain_size(xs)` gives the size of a list's element

*2026-12-26*

**Decision.** The bytes an element takes in a list if it can be copied as bytes, else 0; always 0 in the interpreter. Replaces D701.

**Rationale.** It is a constant of the list's type, so an empty list will do, and std.pixels can copy samples of 8 bytes in blocks too ([[MYLA-2270]]).

<a id="d789"></a>
### D789: The documentation names the two cheap ways to clone

*2026-12-26*

**Decision.** The README and [[Development/Bootstrap]]; the history isn't rewritten.

**Rationale.** 4 to 6 s and 30 MB instead of 46 s and 332; nothing breaks. Alternative: a rewritten history ([[Project/Proposals/Seeds]], [[MYLA-2260]]).

<a id="d788"></a>
### D788: One seed instead of three is looked at again at 100 MB or with macOS

*2026-12-26*

**Decision.** When the seeds have grown by 100 MB since 16 November 2026, or when macOS has shown that D786 works.

**Rationale.** Then the machinery exists and only two files have to go. Alternative: now, if a small repository matters more than a Raspberry Pi that builds Myla offline ([[Project/Proposals/Seeds]], [[MYLA-2262]]).

<a id="d787"></a>
### D787: `Stage:` commits are collected

*2026-12-26*

**Decision.** One at the beginning of a round, only the seeds that need it.

**Rationale.** A commit costs the same for one reason as for five. Alternative: as each branch needs them ([[Project/Proposals/Seeds]], [[MYLA-2260]]).

<a id="d786"></a>
### D786: A new target gets no seed

*2026-12-26*

**Decision.** Its stage 1 is built on x86-64 Linux with `--target`, and its CI job takes it from there.

**Rationale.** Proven for two targets; a fourth seed would add a third to every `Stage:` commit; there is no such machine's user yet to lose anything. Alternative: a seed for each target, as today ([[Project/Proposals/Seeds]], [[MYLA-2261]]).

<a id="d785"></a>
### D785: The three seeds stay in the repository, as plain assembly

*2026-12-26*

**Decision.** D207 stays as it is.

**Rationale.** It is the only form in which each machine builds itself from a clone; the text is what Git stores best; growth is down by 97 %. Alternatives: one seed; a digest and a download; `xz` ([[Project/Proposals/Seeds]]).

<a id="d784"></a>
### D784: No inline assembly and no inline IR

*2026-12-26*

**Decision.** In any form.

**Rationale.** Assembly isn't the same on every target; the IR's meaning last changed on 25 December; a safe subset is D775 and D779 in another notation. Alternative: the restricted form ([[Project/Proposals/Low-level-Myla]]).

<a id="d783"></a>
### D783: Plain loops aren't vectorized yet

*2026-12-26*

**Decision.** It comes back with three slow loops on record outside `imgproc` and nn.

**Rationale.** It would reach 5 % of the library's loops, and no sum of floats. Alternative: directly after D775 ([[Project/Proposals/Low-level-Myla]], [[MYLA-2250]]).

<a id="d782"></a>
### D782: Raw memory for packages comes with the C interface, not before

*2026-12-26*

**Decision.** The page's shape: a module `std.raw`, a reason in the package's manifest, the consent in the program's.

**Rationale.** No package needs it yet, and C needs the same gate. Alternatives: an attribute; a flag; never ([[Project/Proposals/Low-level-Myla]], [[MYLA-166]], [[MYLA-2251]]).

<a id="d781"></a>
### D781: nn in `float32` is merged, lane K1's vector loops are not

*2026-12-26*

**Decision.** The hand-written loops and `std.linalg.rows` serve as the yardstick until the kernels are rewritten.

**Rationale.** No public module and no assembly to take back. Alternatives: merge now and replace; merge for good ([[Project/Proposals/Low-level-Myla]], [[MYLA-2246]]).

<a id="d780"></a>
### D780: A body first

*2026-12-26*

**Decision.** What a back end computes by an instruction of its own is a function with a body in Myla, and a test holds the two to the same bits.

**Rationale.** An old seed compiles the body, so an optimization needs no `Stage:` commit; the interpreter needs no twin. Alternative: primitives without a body, as today ([[Project/Proposals/Low-level-Myla]]).

<a id="d779"></a>
### D779: Bit operations are methods in `std.int`

*2026-12-26*

**Decision.** `rotate_left`, `rotate_right`, `swap_bytes`, `mul_high`, `add_carry`, `sub_borrow` new; the instruction behind the ones that exist.

**Rationale.** std writes them by hand in five modules. Alternatives: a module `std.bits`; recognising the pattern ([[Project/Proposals/Low-level-Myla]], [[MYLA-2240]]).

<a id="d778"></a>
### D778: `+ - *` of integer vectors wrap in every build

*2026-12-26*

**Decision.** Under `myla run` too, where an `int` traps.

**Rationale.** A check in each lane costs more than the operation. Alternative: only `wrapping_add` and its siblings, no operators ([[Project/Proposals/Low-level-Myla]]).

<a id="d777"></a>
### D777: Vector operations are exact

*2026-12-26*

**Decision.** Every operation gives the same bits everywhere; `sum()` adds neighbours first; no fused multiply-add, no estimates; `min`, `max` and conversions as for one number.

**Rationale.** D640; the source chooses the order, the compiler never does. Alternative: a "fast" mode, declined in D640 ([[Project/Proposals/Low-level-Myla]]).

<a id="d776"></a>
### D776: Vector types are named after their lanes

*2026-12-26*

**Decision.** `float32x4`, `uint8x16`, …, masks `bool32x4`, a trait `Vector<T>`; loads and stores by a list's index, checked; only the moves of lanes that every target does in an instruction or two.

**Rationale.** Myla's own number names; no raw memory in a program's kernel. Alternatives: `F32x4`; a general `shuffle` that is slow on x86-64 ([[Project/Proposals/Low-level-Myla]]).

<a id="d775"></a>
### D775: Vector types in a public module `std.simd`

*2026-12-26*

**Decision.** 128-bit vectors as ordinary structs, each method with a body in Myla that defines it, and an instruction in its place in every back end. Ends D645's waiting.

**Rationale.** Its condition is met; no change to checker, interpreter, grammar or seeds; within 0 to 23 % of hand-written loops. Alternatives: builtin types; more fixed loops; `Simd<T, N>` after number parameters ([[Project/Proposals/Low-level-Myla]]).

<a id="d770"></a>
### D770: `nn.Real` is `float32` now

*2026-12-26*

**Decision.** Before the vector kernels are in use; D643 waited for them.

**Rationale.** A dense epoch takes 120 ms instead of 146 without them, with half the memory, and the change doesn't depend on them ([[MYLA-2034]], [[Project/Proposals/Low-level-Myla]]).

<a id="d769"></a>
### D769: A `Stage:` commit is made only when the seeds can no longer bootstrap the sources

*2026-12-26*

**Decision.** D207's rule, restated by the owner. A primitive used only in modules that no seed compiles needs none.

**Rationale.** The owner: "a seed update every time the current change would lead to the old seed no longer bootstrapping the compiler". `bootstrap/seed.s` builds the compiler from a library that uses `__plain_size` and `__heap_trim`, as the compiler calls neither user ([[MYLA-2270]], [[MYLA-2271]]).

<a id="d760"></a>
### D760: The interpreter's test of waiting tasks takes the best of three samples a side

*2026-12-26*

**Decision.** `test_a_turn_costs_nothing_per_waiting_task` times both sides in turn; its bound is unchanged.

**Rationale.** With one sample by the wall clock an interruption of 250 ms fails it: 486 ms beside 400 waiting tasks in one run on Windows, 195 in the next with the same interpreter. The other timings of the burn suites take the best of three too; the alternative was to run the suite alone ([[MYLA-2210]], [[MYLA-2212]]).

<a id="d759"></a>
### D759: The interpreter's gap between two looks at waiting tasks keeps its 50 ms cap

*2026-12-25*

**Decision.** The gap is 32 times the look's duration, from the look's end, at most 50 ms.

**Rationale.** Without the cap input could wait over a second; with it a look of length t takes t of every t + 50 ms at worst ([[MYLA-2210]]).

<a id="d758"></a>
### D758: On Windows the accepts' test measures cycles, not ticks

*2026-12-25*

**Decision.** `QueryProcessCycleTime` instead of `GetProcessTimes` in `test_reactor_scaling`'s `Accepts` on Windows, the 1.5 times comparison unchanged, with 50 M cycles (about one tick) of allowance. The counter answers for an ended process on windows-latest: pull request 107's run counted 357.5 M cycles for the connections beside 2,000 accepting tasks and 368.8 M beside 200, where the ticks said 0.094 s and 0.141 s.

**Rationale.** CPU time there is counted in 15.6 ms ticks, and a run of 5 to 15 ticks fails by chance about 3 % of the time; the alternative is to rely on `AcceptWakes` there ([[MYLA-2131]]).

<a id="d755"></a>
### D755: A worker's first heap chunk gives no kept cell back

*2026-12-26*

**Decision.** Later chunks still do, and so does a big cell that no kept one fits (D753).

**Rationale.** One task that made a big cell again and again had it mapped up to once more for each worker that ran it for the first time; now it is mapped once: 2,623 to 2,628 page faults instead of up to 7,871 (30 cells of 40 MB on 4 workers). The price is a higher peak, as a kept cell stays beside the first chunks: a cell of 60 MB freed, then small cells on 4 workers, peaks at 109 MB instead of 60, on 8 workers at 158 instead of 98 ([[MYLA-2272]], [[MYLA-2161]]).

<a id="d754"></a>
### D754: One kept cell a worker, not two

*2026-12-25*

**Decision.** Two would speed up a program that holds two pictures at once (13,513 page faults instead of 44,602 in the probe), for up to 128 MiB a worker for a second.

**Rationale.** No real program needs it yet ([[MYLA-2161]]).

<a id="d753"></a>
### D753: A kept cell goes back before anything else is mapped for the heap, or after a second unused

*2026-12-25*

**Decision.** *Changed by D755: a worker's first chunk gives nothing back.* The worker sees the second when it waits, and that wait is cut short once.

**Rationale.** 100 ms loses the gain at 5 pictures a second, giving it back at the first wait loses it at every frame ([[MYLA-2161]]).

<a id="d752"></a>
### D752: One freed big cell is kept per worker, of at most 64 MiB

*2026-12-25*

**Decision.** The larger if a worker has two; any worker may take it for a big cell that needs at least half of it. wasm32 is unchanged.

**Rationale.** A new picture each frame costs its pages, not a copy: X11's `present` at 4K takes 10.1 ms instead of 21.3. A 5K RGBA picture fits under the cap; own cells only held 132 MB for one task on 4 workers, one cell for the program cost 4 times the page faults ([[MYLA-2161]]).

<a id="d749"></a>
### D749: `-g`, `--no-inline` and async functions keep the plain loop

*2026-12-26*

**Decision.** 

**Rationale.** Code built for a debugger stays one to one with its source; async functions' frames are left for later ([[MYLA-1919]]).

<a id="d748"></a>
### D748: Checked builds move the indexes' overflow checks out too

*2026-12-26*

**Decision.** 

**Rationale.** `myla run` and `myla test` gain as much as `myla build`: a checked matrix product takes 0.49 ns a step instead of 0.93 ([[MYLA-1919]]).

<a id="d747"></a>
### D747: Only small innermost loops without calls lose their checks

*2026-12-26*

**Decision.** Up to 160 IR instructions and 8 index tests (16 in checked builds).

**Rationale.** The loop's code exists twice, and a call hides what it writes ([[MYLA-1919]]).

<a id="d746"></a>
### D746: Checks leave a loop by a second version of it

*2026-12-26*

**Decision.** Never by an earlier trap: an innermost loop whose accesses' first and last index can be tested before it gets an unchecked version beside the original, and when a test fails the original runs untouched. The entry tests run only when the loop has a turn.

**Rationale.** The trap keeps its message, its element and the effects before it exactly ([[MYLA-1919]]).

<a id="d742"></a>
### D742: The reference lists passed-on items with the public module

*2026-12-25*

**Decision.** With their doc comments, cases and impls; an internal module passed on whole (`pub import .wire as wire`) is not listed.

**Rationale.** The reader looks a name up where a program imports it; no library passes a module on whole today ([[MYLA-2140]]).

<a id="d741"></a>
### D741: A message names an internal module's item by the public module that passes it on

*2026-12-25*

**Decision.** The nearest one above it, else the first loaded (`gears.Load`, not `wire.Load`); an item that no loaded public module passes on keeps its part's name.

**Rationale.** A program can only write a name that is exported ([[MYLA-2140]]).

<a id="d740"></a>
### D740: A split module's public types may live in an internal part

*2026-12-25*

**Decision.** D716's restriction ends.

**Rationale.** Messages and the reference now name the public module ([[MYLA-2140]]).

<a id="d735"></a>
### D735: The website addresses a module by the last part of its path

*2026-12-25*

**Decision.** `/reference/json` is `std.data.json`'s page; two modules with the same last part stop the build.

**Rationale.** Old links keep working, and it is the wiki page's name and the import's alias ([[MYLA-2170]]).

<a id="d734"></a>
### D734: `std.image`, `std.data`, `std.collections` and `std.linalg` are folders

*2026-12-25*

**Decision.** Their modules are `std.image.png`, `std.data.json`, `std.collections.heap`, `std.linalg.matrix` and so on; an old name's import is an error that gives the new one (D714). Only `std.image` has a root module; the other three have none.

**Rationale.** The owner called these four groups clear ([[MYLA-2005]]); a root for the others would load everything in the folder (D715) ([[MYLA-2170]]).

<a id="d729"></a>
### D729: The interpreter keeps copying at the write

*2026-12-25*

**Decision.** `part_moves` is the back ends' alone.

**Rationale.** The results are the same, and a last-use analysis in the interpreter would be a second implementation to maintain ([[MYLA-2070]]).

<a id="d728"></a>
### D728: A part's last use moves it

*2026-12-25*

**Decision.** The pass `part_moves` drops the retain of a field, tuple element, enum payload or whole value where every path lets go of that part before anything reads it. An optimisation, not a guarantee of the language: what the pass can't follow still copies.

**Rationale.** Results never depend on it; a 20 MiB picture passed on through a field costs under 100 page faults a turn instead of 2,107 ([[MYLA-2070]]).

<a id="d725"></a>
### D725: A frameless window keeps its caption styles on Windows

*2026-12-25*

**Decision.** Although Wine's X11 driver, by default, cuts a caption's height off such a window's top (its `Decorated` setting off shows the whole picture).

**Rationale.** Dropping the styles would cost the shadow, snapping and the resize borders on Windows itself, to suit a Wine setting ([[MYLA-2074]]).

<a id="d724"></a>
### D724: `std.test` exposes `file()`

*2026-12-25*

**Decision.** The absolute path of the file whose cases run (the primitive `__test_file`), "" outside `myla test`.

**Rationale.** Any test can find files beside it, not only pictures ([[MYLA-1277]]).

<a id="d723"></a>
### D723: A relative `expect_picture` path starts at the test file's folder

*2026-12-25*

**Decision.** An absolute path is taken as it is; outside `myla test` the call is a runtime error.

**Rationale.** One rule instead of a special `./`, and it no longer depends on the working directory; Genbeya Lite had to look in two places ([[MYLA-1277]]).

<a id="d717"></a>
### D717: Tests reach lib/ui's inside through a copy without the list

*2026-12-25*

**Decision.** A copy of lib/ui whose manifest has no `internal` list is what the tests of `atspi`, `uia`, `mirror` and `element` build against. Not built.

**Rationale.** No test's imports change, and the internal list can grow ([[MYLA-2006]]).

<a id="d716"></a>
### D716: A split module's public declarations stay in its root

*2026-12-25*

**Decision.** *Ended by D740: public types may live in an internal part.* Until [[MYLA-2140]] is done, a std module split into internal parts keeps every public type and function in the root module.

**Rationale.** Otherwise type errors name the part (`message.Headers`) and `tools/doc` lists nothing for the module ([[MYLA-2004]]).

<a id="d715"></a>
### D715: `std.locale` is a folder without a root module

*2026-12-25*

**Decision.** The locales are `std.locale.de_ch` and so on; the shared types stay in `std.i18n`.

**Rationale.** A root that passed on all nine would load all nine ([[MYLA-2003]]).

<a id="d714"></a>
### D714: A std module that moves keeps no second path

*2026-12-25*

**Decision.** The old name's import is an error that gives the new one (`cannot import 'std.locale_de_ch': the module is now 'std.locale.de_ch'`).

**Rationale.** One path per module, and nobody has to guess where it went ([[MYLA-2003]]).

<a id="d709"></a>
### D709: The playground's module is compared between machines by a job, not a pinned digest

*2026-12-25*

**Decision.** Each machine's `test_wasm_page` writes a record of the assembly and the module it built; the job `play-module` after the burn jobs holds the three to each other. Only Linux x86-64 runs every example in the module (D652).

**Rationale.** A digest in the repository would change with every compiler or library change; the records need no upkeep and still fail a run whose machines disagree ([[MYLA-2058]]).

<a id="d708"></a>
### D708: `myla test` takes several files

*2026-12-25*

**Decision.** `myla test a.my b.my … [--native]` checks each file alone, builds one harness for those that combine, and reports each under `== file` as one run per file would. A project's `myla test --native` goes the same way.

**Rationale.** One harness instead of one build per file: the UI's files take 152 s natively instead of 433, and a file that doesn't build still fails alone ([[MYLA-2057]]).

<a id="d707"></a>
### D707: CI runs Linux x86-64 in 3 shards and aarch64 in 2

*2026-12-25*

**Decision.** The burn suites run in 3 shards on Linux x86-64 (2 before) and in 2 on aarch64 (4 before); Windows keeps 3. This replaces the counts of D649.

**Rationale.** Since the aarch64 back end uses registers its shards take 4 to 8 minutes, and a run waits for Linux and Windows: predicted Linux 578/534/488 s, aarch64 434/436 s, one job fewer and a run of about 12 minutes ([[MYLA-2054]]).

<a id="d702"></a>
### D702: lib/ui's run loop alone paints

*2026-12-25*

**Decision.** Async helpers (`ui.automation`'s `serve`) hand back to the loop, which paints the frame between two calls.

**Rationale.** An async call always holds a second copy of the state: 4,152 page faults a request at 4K, and 24 ms for a typed letter where it now takes 1.2 ([[MYLA-2073]]).

<a id="d701"></a>
### D701: A std module may read a plain element's size off a new list's capacity

*2026-12-25*

**Decision.** *Replaced by D790: the primitive `__plain_size`.* `std.pixels.sample_size` reads 1, 2 or 4 bytes off the capacity of a list `filled` just made; other sizes take the plain loop. To be replaced by a primitive at the next seed update.

**Rationale.** Generic code doesn't know its sample's size, and a compiler primitive would need a `Stage:` commit; nothing that small holds a pointer ([[MYLA-2071]]).

<a id="d700"></a>
### D700: X11 shares memory by descriptor only

*2026-12-25*

**Decision.** A window's pictures of 64 KiB or more go through MIT-SHM 1.2's `AttachFd` with a memfd; there is no System V segment. A display over TCP, a server before 1.2 and one that refuses the attach keep `PutImage`.

**Rationale.** Nothing is left behind when a program dies and no new system call is needed; `present` at 4K takes 9.3 ms instead of 23 ([[MYLA-1041]]).

<a id="d691"></a>
### D691: A 64-bit integer `as float32` is rounded once

*2026-12-25*

**Decision.** The nearest `float32`, in the interpreter and all back ends together; today it goes through `float64` and is rounded twice (2^60 + 2^36 + 1 gives 2^60). Not built.

**Rationale.** It is what the language page says ("the nearest float") and one instruction on each target; the alternative is to document the double rounding ([[MYLA-2110]]).

<a id="d690"></a>
### D690: A `float32` temporary is its 32 bits in the low half of the word

*2026-12-25*

**Decision.** The high half is unspecified and nothing reads it; a constant is the single's own bits. The back ends compute `float32` in single precision (`addss`, s registers, `f32.*`).

**Rationale.** No instruction is spent clearing the half, and every reader compares as floats; results are bit for bit the interpreter's, which rounds after every operation ([[MYLA-1020]], [[MYLA-1918]]).

<a id="d686"></a>
### D686: A slot is used only while its scope is open

*2026-12-25*

**Decision.** A frame slot, or an address in it, is used only while the scope it was made in is open, or just before that scope opens with nothing opening in between; `verify_scopes` checks every lowered function and panics otherwise. A range loop opens a scope of its own around its end and its body.

**Rationale.** Scopes never open at once share frame cells, which is only sound under this rule; a violation is silent wrong code, as the start of `for k in a..(if c { x } else { y })` was ([[MYLA-2090]]).

<a id="d678"></a>
### D678: An aarch64 leaf function with nothing in its frame has no frame

*2026-12-24*

**Decision.** A function on aarch64 that calls nothing and keeps nothing in memory sets up no frame record (no saved x29 and x30). ([[MYLA-1021]])

**Rationale.** Nothing in Myla walks frames: a panic reports a position and ends, and a failed task returns to a recorded stack pointer. The frame's two stores and loads are a large share of a small function. Debug information for aarch64 ([[MYLA-259]]), when it comes, must describe such functions or ask for frames under `-g`.

<a id="d677"></a>
### D677: On aarch64, x19 to x28 and d8 to d15 survive a call

*2026-12-24*

**Decision.** In the code Myla emits for aarch64 and in its hand-written runtime, a function called keeps x19 to x28 and the low 64 bits of d8 to d15, as AAPCS64 says; the other registers may be lost. Values live across a call are kept in those. ([[MYLA-1021]])

**Rationale.** It is the platform's convention, so code Myla calls or is called by agrees without glue, and the hand-written runtime already kept to it. A convention of Myla's own would gain nothing measured and would need a bridge at every foreign boundary.

<a id="d676"></a>
### D676: One register allocator for both native back ends

*2026-12-24*

**Decision.** The aarch64 back end uses the x86-64 back end's live-interval allocator (`alloc_regs`, `alloc_xmm`); which registers there are, and which survive a call, is a value passed to it (`Registers`). ([[MYLA-1021]])

**Rationale.** A fix or a gain in the allocator reaches both targets, and there is one design to understand. The other way, an allocator of aarch64's own, would be a second copy of the same intervals to keep right; D123's allocator ([[MYLA-257]]) can still replace the one for both.

<a id="d666"></a>
### D666: x86-64 may swap the operands of a float `+` or `*`

*2026-12-24*

**Decision.** The x86-64 backend may compute `a + b` as `b + a`, and `a * b` as `b * a`, for floats when that saves a copy between registers. The result is the same number in every case but one: with two NaNs as operands, which of the two comes out may differ from the interpreter's and from other targets'. ([[MYLA-2033]])

**Rationale.** D128 already leaves a NaN's payload and sign open, so no program may depend on it; the swap makes `s += x` one `addsd` in the loops this work is for. The other way, never swapping, keeps a copy in every such loop for a difference no program may observe.

<a id="d660"></a>
### D660: A std module may have a fast path on raw memory beside a plain loop

*2026-12-24*

**Decision.** A module of the standard library may do a piece of work on raw memory (`__load64` and its kin) where there is some and in a plain loop where there is none, choosing by `std.platform.memory.raw()`, which the interpreter answers with false. The module's own cases hold the two ways to the same result. First use: `std.pixels`, the conversion and block copy of a window's picture ([[MYLA-2032]]).

**Rationale.** The interpreter has no raw memory. The other way is a function the compiler knows with a twin in the interpreter, which costs a builtin and a `Stage:` commit of the seeds for each fast path; this way costs one function for all of them, and a test that compares the two ways keeps the interpreter and the built program the same.

<a id="d653"></a>
### D653: The target is 20 minutes for a pull request

*2026-12-24*

**Decision.** When a shard passes 25, a shard is added or its longest suite split. ([[Project/Proposals/CI-time]])

**Rationale.** The aarch64 job went from 46 to 72 minutes in two weeks. Alternative: no target.

<a id="d652"></a>
### D652: The interpreter's wasm module runs under Node on Linux only

*2026-12-24*

**Decision.** The other machines compare its bytes. ([[Project/Proposals/CI-time]])

**Rationale.** About 13 and 11 minutes of suite time on aarch64 and Windows. This gives something up, and equal bytes there are unproven. Alternative: leave it.

<a id="d651"></a>
### D651: A pull request that touches only docs, tasks, learn, website or the extension runs only their jobs

*2026-12-24*

**Decision.** Master always runs everything ([[MYLA-2056]]). ([[Project/Proposals/CI-time]])

**Rationale.** Three of the last ten finished runs were dependency updates of this kind. Gives up: the docs' examples reach Windows and aarch64 only after the merge. Alternative: website and extension only, so docs changes keep the full run.

<a id="d650"></a>
### D650: The qemu and Wine suites leave CI

*2026-12-24*

**Decision.** This completes D296: the native aarch64 and Windows jobs run the same suites ([[MYLA-2055]]). ([[Project/Proposals/CI-time]])

**Rationale.** Since the native Windows job began, the Wine job failed twice: once from Wine's own message, once together with the native job; qemu didn't fail. Alternative: keep them on master only.

<a id="d649"></a>
### D649: The burn jobs run in shards balanced by measured times

*2026-12-24*

**Decision.** aarch64 in 4, Windows in 3, Linux in 2 (`scripts/test-target.py --shard K/N`, [[MYLA-2054]]). ([[Project/Proposals/CI-time]])

**Rationale.** One aarch64 job decides the wall clock at 72 minutes. Alternatives: 3 aarch64 shards (about 20 minutes), or larger runners, which cost money.

<a id="d648"></a>
### D648: Every test stays on every push

*2026-12-24*

**Decision.** There is no slow tier that runs only before a merge or on master. ([[Project/Proposals/CI-time]])

**Rationale.** In 6 of the last 11 runs with failing tests, Linux was green and Windows or aarch64 found the problem. Alternative: Windows and aarch64 only before the merge.

<a id="d647"></a>
### D647: On Linux a GPU is reached by dynamic linking

*2026-12-24*

**Decision.** , as an option of a program that asks for it; static programs stay the default (D2). No loader of our own and no drivers over the kernel's interface. This is a requirement for the C FFI's design round ([[MYLA-166]]), not a reason to start it now. ([[Project/Proposals/Hardware-acceleration]], P8).

**Rationale.** See the proposal page for the measurements.

<a id="d646"></a>
### D646: The GPU renderer is postponed

*2026-12-24*

**Decision.** A GPU renderer is postponed until there is a need for it (a program whose frames stay too slow after E1, E2 and [[MYLA-1402]], or a 3D canvas) and until what it stands on is in place (D647's dynamic linking on Linux, the workers' state out of `%fs`). The first try is then WebGL2 in the page, and the software renderer stays the reference for tests. The owner's wording of 2026-12-24, in place of the proposal's fixed threshold of 8 ms a frame. ([[Project/Proposals/Hardware-acceleration]], P7).

**Rationale.** See the proposal page for the measurements.

<a id="d645"></a>
### D645: No vector types yet

*2026-12-24*

**Decision.** *Ended by D775: `std.simd` is built.* `std.simd` is designed when three loops are on record that somebody needed and B1's set doesn't cover. ([[Project/Proposals/Hardware-acceleration]], P6).

**Rationale.** Alternative: design it now, together with the other large changes. The IR's temporaries are a change that is cheaper before macOS adds a fourth back end's worth of code; that is the argument for not waiting too long.

<a id="d644"></a>
### D644: A page's module may use simd128 without a flag

*2026-12-24*

**Decision.** once B1 is in. ([[Project/Proposals/Hardware-acceleration]], P5).

**Rationale.** Alternative: a flag, for the 3 % of browsers without it.

<a id="d643"></a>
### D643: `nn.Real` becomes `float32`

*2026-12-24*

**Decision.** *Changed by D770: before the vector kernels (B1) are in use.* when A2 and B1 are in. Half the memory, twice the lanes; saved weights change their type and a seed gives other weights than before. ([[Project/Proposals/Hardware-acceleration]], P4).

**Rationale.** Alternative: stay with `float64`.

<a id="d642"></a>
### D642: Scalar code first

*2026-12-24*

**Decision.** The order above: E1, E2, A1 with A2, A4, A3, then B1. ([[Project/Proposals/Hardware-acceleration]], P3).

**Rationale.** Alternative: B1 directly after A2, if nn matters most.

<a id="d641"></a>
### D641: 128 bits, no detection

*2026-12-24*

**Decision.** SSE2, NEON and simd128 are the only vector instructions used. ([[Project/Proposals/Hardware-acceleration]], P2).

**Rationale.** Alternative: AVX2 as well, chosen at the start; 2 to 7 % on nn, more in `float32` (0.17 to 0.11 ns in the matrix product).

<a id="d640"></a>
### D640: The same bits stay the rule

*2026-12-24*

**Decision.** Whatever runs on the processor gives the same result on every target and in the interpreter, as D598 says: vector loops keep the order of additions, or use one fixed order that is written down and that the scalar body follows too, and nothing is fused. ([[Project/Proposals/Hardware-acceleration]], P1).

**Rationale.** Alternative: a "fast" mode per call. It would make a sum of `float64` up to 3.5 times as fast and end the bit-for-bit tests.

<a id="d639"></a>
### D639: `except` can't take the root module out of a `public` list

*2026-12-24*

**Decision.** The package's own build refuses it; a program that only uses the package can still import the root.

**Rationale.** D632 promises the root, and hiding it is almost certainly a mistake. Alternative: allow it, for packages meant to be imported only by their submodules; `internal = ["geo"]` still does that.

<a id="d638"></a>
### D638: An `except` pattern that names no module is an error in the package's own build

*2026-12-24*

**Decision.** As D628 and D635 have it.

**Rationale.** A stale or misspelt exception would leave a module on the wrong side unnoticed. Alternative: a warning.

<a id="d637"></a>
### D637: One pattern of the list must cover an `except` pattern as a whole

*2026-12-24*

**Decision.** Checked in the package's own build: `except = ["parts.*"]` beside `internal = ["parts.gear"]` is refused.

**Rationale.** The answer depends on the manifest alone, so adding a file never changes it. Alternative: check each module the pattern names, which needs a folder walk and would accept an exception wider than the list.

<a id="d636"></a>
### D636: `except` beside `internal` or `public` takes modules out of that list again

*2026-12-24*

**Decision.** `except = [...]` uses the same patterns and always wins over the list; without a list it is an error at its key ([[MYLA-2041]]). The owner's idea of 2026-12-24.

**Rationale.** A key of its own explains itself, and D634 stays as it is. Alternatives: `!`-patterns inside the list, or letting `internal` be the exceptions to `public`.

<a id="d635"></a>
### D635: A `public` pattern that names no module is an error in the package's own build

*2026-12-24*

**Decision.** D628's counterpart.

**Rationale.** A misspelt entry would hide the module it meant to show, noticed only by the package's users. Alternative: a warning.

<a id="d634"></a>
### D634: Both lists in one manifest is an error

*2026-12-24*

**Decision.** At the second key, even when a list is empty.

**Rationale.** With both, a module named in neither has no clear answer. Alternatives: let one list win, or allow `internal` as exceptions to `public`.

<a id="d633"></a>
### D633: Patterns mean the same in both lists

*2026-12-24*

**Decision.** `public = ["parts"]` does not show `parts.gear`; `"parts.*"` does, and does not show `parts` itself.

**Rationale.** One rule to learn, and nothing becomes public unnoticed. Alternative: `x` opens everything below it.

<a id="d632"></a>
### D632: The root module is always public under a `public` list

*2026-12-24*

**Decision.** Naming it is allowed and changes nothing; `public = []` leaves only the root. An `internal` list that names the root still hides it ([[MYLA-2040]]).

**Rationale.** The root is what `import geo` means, and most packages want exactly that one module. Alternatives: require it to be listed (easy to forget, and then nobody can `import geo`), or refuse naming it as redundant.

<a id="d631"></a>
### D631: A library folder's root module keeps the id of the file it replaces

*2026-12-24*

**Decision.** `std/window/window.my` is `std$window`, as `std/window.my` was.

**Rationale.** The compiler knows names such as `std$platform$…`, and messages stay the same. Alternative: rename them in the compiler.

<a id="d630"></a>
### D630: std.window.com and std.window.mirror are public; std.window passes on `symbol_char`

*2026-12-24*

**Decision.** lib/ui's accessibility bridges import the two; the other modules of `std/window/` are internal.

**Rationale.** The smallest surface lib/ui can use honestly. Alternative: a special right for lib/ui.

<a id="d629"></a>
### D629: nn is a package like std and ui

*2026-12-24*

**Decision.** Its `priv` members and its manifest count for lib/nn alone; before, they counted as the program's own.

**Rationale.** Otherwise its `priv` and its manifest mean nothing. Alternative: leave it part of the program.

<a id="d628"></a>
### D628: A pattern that names no module is an error in the package's own build

*2026-12-24*

**Decision.** For the project being built; a dependency's list isn't checked this way.

**Rationale.** A typo would silently hide nothing. Alternatives: a warning, or nothing.

<a id="d627"></a>
### D627: Only the import of an internal module is refused

*2026-12-24*

**Decision.** What a public module passes on from an internal one (`pub import`, `pub from`) can be used by everyone.

**Rationale.** That is what a facade is for. Alternative: also check each use of a name.

<a id="d626"></a>
### D626: The loader reads the internal list itself

*2026-12-24*

**Decision.** An exception to D73 (6): the loader reads a package's manifest when an import enters the package from outside, instead of a driver passing the list in.

**Rationale.** Single-file mode, `--package`, projects and the carried libraries must all obey the list. Alternative: every driver passes it in.

<a id="d625"></a>
### D625: A package lists its internal modules in its manifest

*2026-12-24*

**Decision.** `myla.toml` at the package root takes `[modules] internal = [...]`: an exact dotted path below the package, or `x.*` for everything below `x` but not `x` itself. One manifest per package; no module outside the package can import a listed one (MYLA-2000). Accepted by the owner on 2026-12-24 with an addition: a manifest may instead carry `[modules] public = [...]`, the list of the modules others can import, everything else being internal; one list or the other, never both ([[MYLA-2040]]).

**Rationale.** `pub` alone opens a module to everyone, and one list is easy to survey. Alternatives: a list of the public modules, a keyword in the file, a naming rule.

<a id="d624"></a>
### D624: A one-line field leaves Up, Down, PgUp and PgDn to shortcuts

*2026-12-23*

**Decision.** A focused one-line text field doesn't take these keys, so a search's results can be moved from its field ([[MYLA-1378]]).

**Rationale.** Alternative: a field option.

<a id="d623"></a>
### D623: Driver, context and facade names

*2026-12-23*

**Decision.** `settle_for`, `post`, `is_closed`, `perform(key:)`, `DropState.payload`, and std.window's `Key`, `Event` and `modifiers` exported by the `ui` facade ([[MYLA-1241]], [[MYLA-1242]], [[MYLA-1374]]).

**Rationale.** What a first program and its tests reached for.

<a id="d622"></a>
### D622: Typed environment values go through JSON

*2026-12-23*

**Decision.** `.environment_value` and `e.value<T>`, as a view's state does.

**Rationale.** One mechanism for values of the program's types.

<a id="d621"></a>
### D621: Baselines and picture fits

*2026-12-23*

**Decision.** `VAlign.FirstBaseline`, `.baseline(at:)` and `.resizable(.Fit | .Fill | .Stretch)` ([[MYLA-1274]]).

**Rationale.** Alternative: general alignment guides, which nothing has asked for.

<a id="d620"></a>
### D620: Room asked for: a sideways scroll view and a split's pane

*2026-12-23*

**Decision.** A sideways scroll view is as high as its content, and a pane's own `.frame(min_width:)` is its least size; a downward scroll view still fills its width ([[MYLA-1372]], [[MYLA-1373]]).

**Rationale.** Otherwise a row of chips takes the window's height, and a row of buttons makes a pane wide.

<a id="d619"></a>
### D619: A press on a row of a multiple selection picks it alone at the release

*2026-12-23*

**Decision.** So a drag can carry the selection; the payload stays one row's and the program moves its model's selection ([[MYLA-1371]]).

**Rationale.** Alternative: a payload with a list of keys.

<a id="d618"></a>
### D618: A drag source that Tab stops at needs a name

*2026-12-23*

**Decision.** The audit's `name` rule covers a focusable drag source ([[MYLA-1717]]).

**Rationale.** A screen reader's user must hear what would be moved. Alternatives: no rule, or a name taken from its content, which gives duplicates.

<a id="d617"></a>
### D617: Text on a selection takes the text's colour

*2026-12-23*

**Decision.** Links and secondary text on a selection's tint are drawn in the text's colour ([[MYLA-1716]]).

**Rationale.** No opacity fixes the contrast and stays visible. Alternative: a `selection` theme token.

<a id="d616"></a>
### D616: `grid_list` beside `grid`

*2026-12-23*

**Decision.** `grid_list(items, key, columns) { cell }` builds only the cells it shows; cells are one size ([[MYLA-1230]]).

**Rationale.** Built on the list. Alternative: turning `grid` into it, which breaks its callers.

<a id="d615"></a>
### D615: The root view's theme is the window's

*2026-12-23*

**Decision.** The window's ground follows the theme the root view sets ([[MYLA-1244]]).

**Rationale.** A model that chooses the theme needs nothing else. Alternative: a context call that changes the run's theme.

<a id="d614"></a>
### D614: Closing the window is asked by a view

*2026-12-23*

**Decision.** `.on_window_close(action, enabled:)` and `cx.close_window()`; the title bar's close button arrives as the same event ([[MYLA-1276]]).

**Rationale.** `Options` knows no message type, and `enabled:` keeps the view's identity. Alternative: a message in `Options`.

<a id="d613"></a>
### D613: Form events are modifiers: `.on_submit` and `.on_focus_change`

*2026-12-23*

**Decision.** `.on_submit(action)` and `.on_focus_change(f)` work on any view and the nearest one wins; another window coming to the front is no focus change ([[MYLA-1220]]).

**Rationale.** They serve one field or a whole form. Alternative: an `on_submit:` parameter on each field.

<a id="d605"></a>
### D605: Input methods on Wayland go through `text-input-v3` only

*2026-12-23*

**Decision.** lib/ui's IBus client stays X11's; on Wayland the compositor's `text-input-v3` carries composition ([[MYLA-1949]] for compositors without it).

**Rationale.** It is the protocol compositors route input methods through. Alternative: IBus over D-Bus everywhere.

<a id="d604"></a>
### D604: An unseen window gets a frame every 200 ms

*2026-12-23*

**Decision.** When the compositor sends no frame callbacks (the window is hidden), the loop still gets a frame every 200 ms.

**Rationale.** Programs that wait for a frame go on. Alternative: none until it is seen again.

<a id="d603"></a>
### D603: The compositor's keymap is read in Myla

*2026-12-23*

**Decision.** `std.window_xkb` reads the xkb text keymap the compositor sends, with a table of symbol names (8 KB); dead keys and compose are shared with X11.

**Rationale.** Every layout works without layout data of ours or libxkbcommon. Alternative: US plus a few layouts.

<a id="d602"></a>
### D602: std.window itself draws no title bar

*2026-12-23*

**Decision.** `Window.lacks_frame()` tells a program without lib/ui that nobody draws a frame; std.window draws none.

**Rationale.** Drawing controls belongs to lib/ui. Alternative: a minimal bar in std.window.

<a id="d601"></a>
### D601: Where the compositor draws no title bar, lib/ui draws its own, also for `.System`

*2026-12-23*

**Decision.** When the compositor offers no server-side frame (GNOME), `options().title_bar(.System)` gives lib/ui's drawn bar.

**Rationale.** Otherwise the window can't be moved or closed with the mouse. About 12 KB per Linux program. Alternative: only when the program asks.

<a id="d600"></a>
### D600: On Wayland `open`'s size is in points

*2026-12-23*

**Decision.** The width and height a program passes to `window.open` are points on Wayland, as in a web page; the picture has the scale's pixels.

**Rationale.** Otherwise a window is half as large on a scale-2 screen. Alternative: pixels, as on X11.

<a id="d599"></a>
### D599: Wayland first, X11 as the fallback; `MYLA_WINDOW` forces either

*2026-12-23*

**Decision.** std.window opens a Wayland window when `WAYLAND_DISPLAY` is set and the connection works, and an X11 window otherwise; `MYLA_WINDOW=x11` or `wayland` forces one. Under `myla interp` it is X11 ([[MYLA-1940]], [[Architecture/UI/Wayland]]).

**Rationale.** A Wayland window is sharp on screens of different scales and needs no XWayland. Alternative: X11 first until somebody has looked at a real desktop.

<a id="d598"></a>
### D598: The same seed gives the same weights to the bit on every target and in the interpreter

*2026-12-23*

**Decision.** Tests hold it

**Rationale.** Tests and bug reports reproduce everywhere; a GPU backend would have to loosen it

<a id="d597"></a>
### D597: No dataset is committed

*2026-12-23*

**Decision.** The examples draw their data; MNIST is read from a path the user gives

**Rationale.** No large or licensed files in the repository

<a id="d596"></a>
### D596: Weights are saved as safetensors files

*2026-12-23*

**Decision.** Weights are saved as safetensors files

**Rationale.** A documented format that Python's libraries read

<a id="d595"></a>
### D595: lib/nn's API: `sequential(input, [layers], seed)` and `fit(data, training(epochs, batch, optimizer, loss))`

*2026-12-23*

**Decision.** Losses take raw scores; a wrong shape is a runtime error that names the shapes

**Rationale.** Reads as the description of a network; a builder or `Result`s were the alternatives

<a id="d594"></a>
### D594: Layers and optimizers are immutable descriptions; what changes lives in the graph

*2026-12-23*

**Decision.** Layers and optimizers are immutable descriptions; what changes lives in the graph

**Rationale.** Suits value semantics and avoids copies of the weights

<a id="d593"></a>
### D593: Gradients come from a tape (reverse-mode differentiation)

*2026-12-23*

**Decision.** Gradients come from a tape (reverse-mode differentiation)

**Rationale.** Layers hold no backward code, so LSTM and GRU are their forward passes only; a hand-written backward a layer was the alternative

<a id="d592"></a>
### D592: lib/nn computes in float64, behind one `typealias Real`

*2026-12-23*

**Decision.** lib/nn computes in float64, behind one `typealias Real`

**Rationale.** Faster than float32 today ([[MYLA-1918]]) and sharper gradient checks; the suite passes with float32 too

<a id="d591"></a>
### D591: Neural networks are the package `lib/nn`, carried by the tools

*2026-12-23*

**Decision.** *As the owner accepted it: the tools carry it, as they carry `lib/ui`.* A program writes `import nn` ([[MYLA-1910]], [[Architecture/Neural-networks]])

**Rationale.** A library that needs a flag is rarely found; it costs about 115 KB (1 %) a tool. Proposed as a package the tools don't carry

<a id="d590"></a>
### D590: Where the system keeps its frame, the bar leaves out the title and the buttons

*2026-12-23*

**Decision.** Only the program's own views stay; the window's buttons come last in Tab order and work while a dialog is open

**Rationale.** Two title bars would be worse than one; a window must stay closable under a dialog

<a id="d589"></a>
### D589: Genbeya Lite keeps the system's bar by default

*2026-12-23*

**Decision.** `--title-bar` draws its own, until it was looked at on real desktops ([[MYLA-1890]])

**Rationale.** Nobody has seen it on Windows, WSLg or GNOME yet

<a id="d588"></a>
### D588: One neutral look of the window's buttons on every system

*2026-12-23*

**Decision.** Minimise, maximise, close at the right; the desktop's order is [[MYLA-1892]]

**Rationale.** lib/ui looks the same everywhere, as its other controls do

<a id="d587"></a>
### D587: `options().title_bar(.System | .Drawn | .Own)`

*2026-12-23*

**Decision.** `.Drawn` is lib/ui's bar with the title and the window's buttons, `.Own` the program's `title_bar { … }` with `window_title`, `window_buttons` and `.moves_window()` ([[MYLA-1431]])

**Rationale.** A ready bar for most programs and full control for the others

<a id="d586"></a>
### D586: The window manager moves and resizes; the program does it itself only where nobody else does

*2026-12-23*

**Decision.** The window manager moves and resizes; the program does it itself only where nobody else does

**Rationale.** Snapping and the desktop's rules keep working; without a window manager the window still moves

<a id="d585"></a>
### D585: One `Event.State(WindowState)` for the window's state

*2026-12-23*

**Decision.** Active, maximised, minimised, framed

**Rationale.** Later fields break no `match`; an event for each change was the alternative

<a id="d584"></a>
### D584: A window without the system's frame: `window.open(…, framed: false)` and one `request(WindowRequest)`

*2026-12-23*

**Decision.** Move, resize by an edge, minimise, maximise, restore, close and the system's menu are requests the system carries out; headless windows record them ([[MYLA-1430]], [[Architecture/UI/Title-bar]])

**Rationale.** Small and easy to record and test; an options builder and a method for each operation were the alternative

<a id="d583"></a>
### D583: In the browser the page's own hidden inputs compose, moved to the caret

*2026-12-23*

**Decision.** ([[MYLA-1875]])

**Rationale.** Works with the existing mirror and brings up touch keyboards; EditContext is Chromium only

<a id="d582"></a>
### D582: On Windows IMM32, not the Text Services Framework

*2026-12-23*

**Decision.** ([[MYLA-1874]])

**Rationale.** A few calls instead of a dozen COM interfaces; TSF would add reconversion

<a id="d581"></a>
### D581: Dead keys follow Unicode's rules without a file

*2026-12-23*

**Decision.** An accent that doesn't fit types both characters ([[MYLA-1872]])

**Rationale.** Works everywhere, as Windows does; libX11's table, which drops both, was the alternative

<a id="d580"></a>
### D580: Input methods are on by default

*2026-12-23*

**Decision.** `MYLA_UI_INPUT_METHOD=off` turns off the Linux client

**Rationale.** It should just work

<a id="d579"></a>
### D579: On Linux lib/ui speaks to IBus over D-Bus first, no XIM

*2026-12-23*

**Decision.** ([[MYLA-1873]])

**Rationale.** Reuses std.dbus and reaches Fcitx 5 through the same protocol

<a id="d578"></a>
### D578: A click, a key or lost focus types the composition, unless the engine says to drop it

*2026-12-23*

**Decision.** A click, a key or lost focus types the composition, unless the engine says to drop it

**Rationale.** A Vietnamese word stays, half-typed pinyin goes

<a id="d577"></a>
### D577: A composition is underlined 1 point in the text's colour, 2 points under the part being converted

*2026-12-23*

**Decision.** A composition is underlined 1 point in the text's colour, 2 points under the part being converted

**Rationale.** Readable in every theme; a tinted background was the alternative

<a id="d576"></a>
### D576: A composition is not the program's text

*2026-12-23*

**Decision.** It covers the selection, which returns if the composition is given up; the program sees only the finished text ([[MYLA-1870]], [[Architecture/UI/Input-methods]])

**Rationale.** One edit and one undo step, nothing lost; deleting the selection at once, as most toolkits do, was the alternative

<a id="d575"></a>
### D575: lib/ui's switch, checkbox, segmented picker, progress bar, tree rows, dialog, sheet, alert and popover animate

*2026-12-23*

**Decision.** 0.12 to 0.2 s; menus, tooltips, the palette and hover looks stay immediate ([[MYLA-1851]])

**Rationale.** Motion where it explains a change; menus must feel instant

<a id="d574"></a>
### D574: Headless windows and `ui.test` show the end at once unless asked

*2026-12-23*

**Decision.** `.motion(.Full)` or `MYLA_UI_MOTION=full` animates

**Rationale.** Existing tests of programs stay valid

<a id="d573"></a>
### D573: With less motion every change shows its end at once

*2026-12-23*

**Decision.** `MYLA_UI_MOTION` decides first, then `options().motion(…)`, then the system (Windows' setting, the browser's `prefers-reduced-motion`) ([[MYLA-1852]])

**Rationale.** The simplest promise to someone who asked for less motion; keeping fades was the alternative

<a id="d572"></a>
### D572: Views added or removed in an animated change fade unless told otherwise

*2026-12-23*

**Decision.** `.transition` also gives a view without a key an identity

**Rationale.** As in SwiftUI; appearing at once was the alternative

<a id="d571"></a>
### D571: `.Default` is an ease-out of 0.2 s

*2026-12-23*

**Decision.** `.Default` is an ease-out of 0.2 s

**Rationale.** Feels quick on a desktop; SwiftUI's slower spring was the alternative

<a id="d570"></a>
### D570: `Animation` is an enum with durations in seconds

*2026-12-23*

**Decision.** `.Linear`, `.EaseIn`, `.EaseOut`, `.EaseInOut`, `.Spring(seconds, bounce)`, `.After(delay, curve)`, `.Default`

**Rationale.** Reads as SwiftUI's; whole milliseconds, as `advance(ms)` takes, were the alternative

<a id="d569"></a>
### D569: Five ways to start an animation

*2026-12-23*

**Decision.** `with_animation(curve, action)`, `cx.animate()`, `binding.animation()`, `.animation(curve, value: v)` and `.transition(…)`

**Rationale.** They cover actions, jobs, bindings and single views; `with_animation` alone was the alternative

<a id="d568"></a>
### D568: An animation moves what is painted, not the layout

*2026-12-23*

**Decision.** A change is laid out once; the display list then moves from the old to the new one, element by element, so clicks, tests and screen readers see the end state from the first frame ([[MYLA-1850]], [[Architecture/UI/Animation]])

**Rationale.** Works for every view and a frame is cheap (0.22 ms for a switch); laying out every frame would rewrap text on the way but never arrive in time interpreted

<a id="d567"></a>
### D567: Examples in reader pages don't depend on the font

*2026-12-22*

**Decision.** One that needs a font uses the carried one and prints no font-dependent sizes

**Rationale.** They run anywhere and survive a change of the carried font

<a id="d566"></a>
### D566: A `pub` item of lib/ui that only tools or tests use is documented on the internals page

*2026-12-22*

**Decision.** [[Architecture/UI-library-internals]]

**Rationale.** Keeps the reader's page to what a program needs

<a id="d565"></a>
### D565: A reference page gives functions by task, errors by cause, and pitfalls

*2026-12-22*

**Decision.** Algorithms, format details and corner cases go to [[Architecture/Reference-notes]]

**Rationale.** A reader looks for what to write, not how it works ([[MYLA-1784]])

<a id="d564"></a>
### D564: Generated message modules leave out catalog comments

*2026-12-22*

**Decision.** Generated message modules leave out the catalogs' comments

**Rationale.** They are for translators, not for the binary (3.3 KB)

<a id="d563"></a>
### D563: A stack gives a child its natural size when its siblings of the same priority fit too

*2026-12-22*

**Decision.** A stack gives a child its natural size when its siblings of the same priority fit too

**Rationale.** An equal share made labels wrap in rows that had room

<a id="d562"></a>
### D562: An alert whose buttons don't fit in a row stacks them

*2026-12-22*

**Decision.** The last button on top

**Rationale.** Translations are longer, and a cut-off button is unusable

<a id="d561"></a>
### D561: Key names are those printed on the keyboards of the locale

*2026-12-22*

**Decision.** `fr` Maj, Suppr, Échap; `it` Maiusc, Canc, Invio; `fr-CH`, `it-CH` and `de-CH` the English names of a Swiss keyboard; `vi` English

**Rationale.** Extends the owner's correction for German

<a id="d560"></a>
### D560: Catalogs are named by language; a region's catalog holds only what differs

*2026-12-22*

**Decision.** `fr`, `it`, `vi`; `fr-CH` and `it-CH` on top, with Swiss numbers and dates ([[MYLA-1830]])

**Rationale.** One text serves every region

<a id="d557"></a>
### D557: Unnamed groups and scroll views that take nothing are in UIA's raw view only

*2026-12-22*

**Decision.** Unnamed groups and scroll views that take nothing appear in UI Automation's raw view only

**Rationale.** UIA's usual way to hide layout from a reader

<a id="d556"></a>
### D556: The selected item is reported as focused when its list, tab list or picker has the focus

*2026-12-22*

**Decision.** The selected item is reported as focused when its list, tab list or picker has the focus

**Rationale.** Clients follow focus

<a id="d555"></a>
### D555: A list or tree row without a label is named by the labels inside it

*2026-12-22*

**Decision.** A list or tree row without a label is named by the labels inside it

**Rationale.** Screen readers read an item by its Name alone

<a id="d554"></a>
### D554: UI Automation providers on Windows, answered by a task

*2026-12-22*

**Decision.** A lib/ui window is served to UI Automation rather than MSAA first (replaces D454's order); a COM method called on a system thread is handed to a Myla task and waits at most 2 s. On by default, `MYLA_UI_ACCESSIBILITY=off` turns it off ([[MYLA-1591]], [[Architecture/UI/Windows-accessibility]])

**Rationale.** Narrator and NVDA both read UIA; handing calls to a task removes the assembly cost that favoured MSAA

<a id="d551"></a>
### D551: An `async let`'s arguments can't change outer variables

*2026-12-22*

**Decision.** `async let a = f(x.next())` is a compile-time error ([[MYLA-1845]])

**Rationale.** The child changed a copy silently; the same rule as for lambdas (D93). Evaluating arguments in the parent would change where the work runs

<a id="d550"></a>
### D550: A default may fix a type parameter only if no other parameter's type names it

*2026-12-22*

**Decision.** What the call expects doesn't change it ([[MYLA-1701]])

**Rationale.** Otherwise the default and an argument could disagree about the type

<a id="d549"></a>
### D549: A package's features are bool constants of its `features` module

*2026-12-22*

**Decision.** The root's `myla.toml` sets them under `[features]` (`ui.automation = false`), `--feature ui.automation=false` for one build, and the flag wins; lib/ui offers `ui.automation`, `ui.atspi`, `ui.uia` and one per locale, all in by default ([[MYLA-1739]])

**Rationale.** One mechanism for every package; a constant condition decided at build time leaves the code out (D519). Genbeya Lite without all of them is 465 KB smaller on x86-64

<a id="d548"></a>
### D548: A frame is laid out up to six times while rows are missing

*2026-12-22*

**Decision.** A frame is laid out up to six times while rows are missing

**Rationale.** A Markdown page with rows much lower than estimated left its last blocks undrawn ([[MYLA-1763]])

<a id="d547"></a>
### D547: A letter and its marks are drawn as the composed character where the font has it

*2026-12-22*

**Decision.** `unicode.compose(a, b)`; carets stop at letters ([[MYLA-1764]])

**Rationale.** Decomposed Vietnamese showed missing glyphs; full normalization is [[MYLA-1071]]

<a id="d546"></a>
### D546: A font module's bold and italic faces are decoded at first use

*2026-12-22*

**Decision.** Their fields on `carried()` are `None` until then; `tf.face(i)` and `tf.unpacked()` give them

**Rationale.** Saves about 5 ms natively and 1.3 s interpreted in programs that never draw them

<a id="d545"></a>
### D545: The library holds one font

*2026-12-22*

**Decision.** Fira Code leaves `lib/ui`; `scripts/gen_ui_font.py` still makes a module of it or of another family

**Rationale.** Every module in `lib/` makes the tools larger for everybody (213 KB for Fira Code)

<a id="d544"></a>
### D544: The interpreter may run a pure std function as compiled code

*2026-12-22*

**Decision.** For now `std.compress.inflate`: the interpreter calls the function compiled into it; a call that fails is interpreted, so errors keep their text and place ([[MYLA-1786]])

**Rationale.** Inflating the carried font took 2.9 s a face interpreted; `gunzip` and `zlib_decompress` keep the interpreted decoder tested. Extends D469

<a id="d543"></a>
### D543: A constant negative index is a compile-time error

*2026-12-22*

**Decision.** ([[MYLA-1785]])

**Rationale.** `xs[-1]` always fails at run time; people coming from Python write it

<a id="d542"></a>
### D542: A warning for a pattern name close to a variant's name

*2026-12-22*

**Decision.** ([[MYLA-1785]])

**Rationale.** A misspelt variant in a pattern is a binding that catches every value, silently

<a id="d541"></a>
### D541: The tutorial is the one learning path

*2026-12-22*

**Decision.** Its 23 lessons set the order; the course's chapters and the website follow it

**Rationale.** A concept is never used before it is taught, in either place

<a id="d540"></a>
### D540: The tools' messages name no decisions, tasks or repository scripts

*2026-12-22*

**Decision.** ([[MYLA-1785]])

**Rationale.** A user of the checker sees `(D315)` in a warning and `scripts/to_methods.py` in an error today, which mean nothing outside this repository

<a id="d539"></a>
### D539: Reader-facing pages follow one style

*2026-12-22*

**Decision.** The language pages, the library's pages and doc comments, the tutorial and the course follow [[Development/Writing-docs]]: what it is, syntax with runnable examples, rules, pitfalls, see also; no decision or task numbers and no history. Internal remarks go to [[Architecture/Reference-notes]]

**Rationale.** The owner found the pages unusable for a learner: they told how the language came to be, not how to use it ([[MYLA-1775]])

<a id="d538"></a>
### D538: The generator folds a font's line gap into its line

*2026-12-22*

**Decision.** Half above and half below

**Rationale.** lib/ui's rich text ignores a line gap, so single-line and multi-line text agree

<a id="d537"></a>
### D537: Substitutions keep a glyph a character

*2026-12-22*

**Decision.** Where GSUB would end with a different number of glyphs, each character keeps one of its own

**Rationale.** Carets, clicks and selections stay on characters

<a id="d536"></a>
### D536: Font modules are stored deflated

*2026-12-22*

**Decision.** A font module holds its faces deflated; they are inflated at first use

**Rationale.** Halves their size in a binary for about 5 ms at a run's start

<a id="d535"></a>
### D535: Texture healing in all text, ligatures in code only

*2026-12-22*

**Decision.** A typeface names its own healing and ligature features

**Rationale.** Healing only evens out spacing; ligatures change what characters look like, which belongs in code

<a id="d534"></a>
### D534: Myla Mono's coverage: Latin, Vietnamese, Greek and Cyrillic

*2026-12-22*

**Decision.** Myla Mono covers Latin, Vietnamese, Greek and Cyrillic

**Rationale.** Greek and Cyrillic add about 91 KB over Vietnamese alone ([[MYLA-1761]])

<a id="d533"></a>
### D533: The subset's name uses no reserved word

*2026-12-22*

**Decision.** The carried subset of Monaspace is named "Myla Mono"

**Rationale.** Monaspace's OFL reserves "Monaspace" and its five family names, which a Modified Version may not use

<a id="d532"></a>
### D532: Monaspace Neon becomes the carried font, as "Myla Mono"

*2026-12-22*

**Decision.** Four faces (regular, bold, italic, bold italic) replace Fira Code's two as what a program draws with when it names no font; until the owner decides it is the opt-in module `ui.mylamono` ([[MYLA-1762]])

**Rationale.** It covers Vietnamese, Greek and Cyrillic and has real italics ([[MYLA-1760]]); it costs a UI program about 345 KB more than Fira Code

<a id="d530"></a>
### D530: A default for a parameter typed by a bare type parameter

*2026-12-22*

**Decision.** The default's own type fixes the parameter when the argument is left out ([[MYLA-1701]])

**Rationale.** Today such a parameter can have no default; the task holds three options

<a id="d529"></a>
### D529: Tests reach std's handles through a module in their own copy of std

*2026-12-22*

**Decision.** A test that needs a handle of std built by hand gets it from a module in its own copy of std

**Rationale.** A test that forges a handle must not be a reason to keep a field public

<a id="d528"></a>
### D528: std's internals are `priv`

*2026-12-22*

**Decision.** 408 fields and 139 methods; what the repository's users or the documentation read stays public, listed under "What is private" on [[Language/Standard-library]] ([[MYLA-1484]])

**Rationale.** D399's reason, applied to std: a program can't come to depend on a representation

<a id="d527"></a>
### D527: `platform.window_origin` returns `(status, x, y)`

*2026-12-22*

**Decision.** On Windows it calls `ClientToScreen` ([[MYLA-1615]])

**Rationale.** A packed number would read a negative x, a window past the left edge, as an error

<a id="d526"></a>
### D526: The entry's `main` is qualified like any member

*2026-12-22*

**Decision.** It is marked `#main` instead of keeping a bare name ([[MYLA-1554]])

**Rationale.** `a.main()` past a local named `main` called the local

<a id="d525"></a>
### D525: A bound's error names who satisfies it

*2026-12-22*

**Decision.** "type 'T' does not satisfy the bound" lists up to four implementors of the trait (never for the prelude's traits, nor where a better hint exists) and suggests an f-string where a `str` would do ([[MYLA-1700]])

**Rationale.** `text(clicks)` with an `int` said only that `int32` isn't `Labelled`; the reader needs to know what is

<a id="d522"></a>
### D522: Binary sizes are bounded by a test

*2026-12-22*

**Decision.** `tests/burn/test_binary_size.py` holds eight sizes at the measured size plus 5 %; a feature that needs more raises its bound in its own commit and says what the bytes are for ([[MYLA-1737]])

**Rationale.** Growth was noticed only by chance before ([[MYLA-1705]])

<a id="d521"></a>
### D521: The carried font compressed

*2026-12-22*

**Decision.** ([[MYLA-1740]]; D536 proposes the same for font modules)

**Rationale.** About 60 KB less for a decompression at each start

<a id="d520"></a>
### D520: Project constants to leave features out

*2026-12-22*

**Decision.** A project may leave out the automation server (190 KB), the AT-SPI bridge (290 KB) or locales it doesn't ship; all stay in by default ([[MYLA-1739]])

**Rationale.** Touches D434, D490 and D485: their defaults stay, a program that must be small can choose

<a id="d519"></a>
### D519: A condition on constants is decided at build time

*2026-12-22*

**Decision.** An `if`, `&&`, `||` or `match` guard whose condition is made of constants is decided when the program is built; the side not taken is type-checked but not lowered, so a refusal only the backend would report there is not reported ([[MYLA-1731]])

**Rationale.** Lets a library keep each target's code behind `if TARGET == …` without every program carrying all of it ([[Architecture/Binary-size]])

<a id="d518"></a>
### D518: Symbol and name tables only on request

*2026-12-22*

**Decision.** A built program carries its symbol table (and wasm's name section) only with `-g` or a new `--symbols` ([[MYLA-1738]])

**Rationale.** 397 KB of `ui_todo` on x86-64, 452 KB on aarch64, 118 KB on wasm; it costs function names in gdb, perf and browser traces, and `benchmarks/run.py` reads them

<a id="d515"></a>
### D515: The language audit's `wrapped` rule

*2026-12-22*

**Decision.** `language_audit()` reports a single-line control whose label wraps in a locale when it doesn't in the reference locale

**Rationale.** A translation that is longer than its English breaks a layout silently ([[MYLA-1707]]); comparing with the reference locale keeps wraps the design intends out of the report

<a id="d514"></a>
### D514: lib/ui's own numbers take the locale's signs, no grouping

*2026-12-22*

**Decision.** Stepper, slider and progress values and their announcements use the locale's decimal sign, minus and percent pattern, without thousands separators

**Rationale.** A stepper may hold a year, which grouping would spoil ([[MYLA-1719]]); a program that wants grouping formats its own text with std.i18n

<a id="d513"></a>
### D513: The language reaches the bridges

*2026-12-22*

**Decision.** `Semantic.lang` is set only where the language changes and names the locale actually shown; AT-SPI answers it in POSIX form (`de_CH`), the browser mirror as `lang`

**Rationale.** A screen reader picks its voice by it ([[MYLA-1718]]); saying it only at changes keeps the tree small

<a id="d512"></a>
### D512: A drag's payload is never a name

*2026-12-22*

**Decision.** A drag source has no accessible name unless `.accessibility_label` gives one; no name is made from its content. The payload is `Semantic.payload`, found with `by.payload(…)`, in the protocol, the tree text and the recorder's queries

**Rationale.** A payload is the program's data (an id), not words for a person ([[MYLA-1670]], [[MYLA-1687]]); ARIA's `group` takes no name from content either

<a id="d511"></a>
### D511: lib/ui's theme tokens that meet AA

*2026-12-22*

**Decision.** Carrying out D462: light accent `#004fb3`, danger `#ac000e`, secondary text `#66666b`, success `#188236`; dark accent `#71b3ff`, danger `#ff9087`, secondary text `#a3a3a8`, border `#434345`. Only lightness moved, hues are kept. `tests/ui/contrast_test.my` walks every built-in style at rest, focused, hovered and pressed in both themes and holds 4.5:1 for text. Text on a selection's tint is decided separately ([[MYLA-1716]])

**Rationale.** The audit ([[MYLA-1715]]) measured 3.2 to 4.4 for these pairs; a shift of lightness is the smallest change that passes, and a test that walks the styles keeps a later token change from undoing it

<a id="d510"></a>
### D510: `progress` and `text_editor` keep `str` labels for now

*2026-12-10*

**Decision.** A generic parameter can't have a default value ([[MYLA-1701]])

**Rationale.** The two views whose label is optional; the language's limit, not a choice

<a id="d509"></a>
### D509: A generated module's `sources()` is public

*2026-12-10*

**Decision.** So a program can add a locale to a library's domain, checked against the library's reference ([[MYLA-1637]])

**Rationale.** D485: lib/ui ships three locales, a program may need a fourth

<a id="d508"></a>
### D508: A picture of a locale is named `name.<tag>.png`

*2026-12-10*

**Decision.** ([[MYLA-1643]])

**Rationale.** The reference's pictures keep their names, so none had to change

<a id="d507"></a>
### D507: The language audit

*2026-12-10*

**Decision.** `app.language_audit()` under the `qps` pseudo-locale reports text that came from no message, truncated and clipped text and elements outside the window; `.verbatim()` marks text that is content, not interface; what a scroll view clips is exempt ([[MYLA-1641]])

**Rationale.** D488: untranslated and squeezed text shows without a translator; a file's name must not be reported

<a id="d506"></a>
### D506: Which locale a run, a test and a launched program have

*2026-12-10*

**Decision.** A run the system's; `.locale("")` leaves it as it is and no tags mean the reference; a test the reference unless it says otherwise; `ui.launch` starts its program in the reference (`MYLA_LOCALE=C`) unless given one ([[MYLA-1636]])

**Rationale.** D483: a test must not depend on the machine it runs on

<a id="d505"></a>
### D505: A program's catalogs reach lib/ui through `.messages`

*2026-12-10*

**Decision.** `.messages(domain, catalog_for)` on a view or `Options.messages`; a message of a domain nobody registered shows `{domain:key}` ([[MYLA-1635]])

**Rationale.** D483: no global registry; the generated module's function is all a program passes

<a id="d504"></a>
### D504: A label is anything `Labelled`

*2026-12-10*

**Decision.** `str`, `i18n.Message` and `Label` are; every place a view takes a label accepts one. A message becomes text when the views are matched, from the environment's language, and the semantic tree keeps its key; a plain string builds the view it built before ([[MYLA-1635]])

**Rationale.** D480 in lib/ui: a view needs no locale and a kept message follows a switch. The cost: a wrong label's error names a bound instead of `str` ([[MYLA-1700]])

<a id="d503"></a>
### D503: An announcement is a line in a live region, removed after five seconds

*2026-12-10*

**Decision.** ([[MYLA-1588]])

**Rationale.** A live region speaks additions; old lines must not be read again by someone browsing the page

<a id="d502"></a>
### D502: The mirror's roles

*2026-12-10*

**Decision.** Anything pressable that isn't a button is a button, a picker's segments are radios, a list is a list, a listbox or a tree by its rows, the root a region named by the window's title ([[MYLA-1588]])

**Rationale.** ARIA has fewer roles than lib/ui; these are what Chromium's tree showed as expected

<a id="d501"></a>
### D501: A click on a mirror element is an action, never a pointer event

*2026-12-10*

**Decision.** The mirror's root has `opacity: 0`, `pointer-events: none` and `overflow: clip`; a click or a focus an element didn't ask for goes to `port.act` as the first fitting action ([[MYLA-1588]])

**Rationale.** D460's rule in the page; the canvas keeps every real pointer event

<a id="d500"></a>
### D500: With a mirror, keys and the window's focus come from the mirror

*2026-12-10*

**Decision.** DOM focus follows lib/ui's focus, the hidden textarea isn't made, and the window counts as focused while focus is anywhere in the mirror ([[MYLA-1588]])

**Rationale.** A screen reader announces what has DOM focus; a second, hidden focus target would be what it reads

<a id="d499"></a>
### D499: The program owns a mirrored field's text and caret

*2026-12-10*

**Decision.** A text field is a real `<input>`, an editor a `<textarea>`, each a view of lib/ui's text and selection, set again at every change (not while an input method composes); typed or inserted text goes back as text records, any other change as the whole new text ([[MYLA-1589]])

**Rationale.** Two owners of one caret can't agree; the browser's input methods and dictation still work because the element is real

<a id="d498"></a>
### D498: One import, `access`, carries both ways

*2026-12-10*

**Decision.** The tree's changes go to the page as JSON by element number; a screen reader's actions come back as text through a queue with a descriptor of its own, which the bridge waits on through the poller. It is the twelfth entry of the compiler's `window_calls` and needs no Stage commit, the seed never compiling for wasm32 ([[MYLA-1588]])

**Rationale.** D389's rule holds (imported only when reached); one call keeps the host's interface small

<a id="d497"></a>
### D497: lib/ui starts the browser's mirror itself

*2026-12-10*

**Decision.** On any page window whose host answers `myla_window.access`, listening from the first frame (D456); `runWindowProgram(…, {mirror: false})` or `&mirror=0` gives the page as it was ([[MYLA-1588]])

**Rationale.** Accessibility must not depend on the program asking; a host without the import, or a page that opts out, loses nothing

<a id="d496"></a>
### D496: Unnamed layout groups are panels for now

*2026-12-10*

**Decision.** Whether to fold them out of the tree is decided after a check with Orca ([[MYLA-1671]], [[MYLA-1592]])

**Rationale.** Only a screen reader's user can say whether they are noise

<a id="d495"></a>
### D495: The AT-SPI bridge is tested with libatspi, and with a Myla client

*2026-12-10*

**Decision.** libatspi through the system Python's bindings against at-spi2-core's registry on a private bus, required in CI's x86-64 job; a std.dbus client and a registry written in Myla, needing only `dbus-daemon`, everywhere else, aarch64 under qemu included ([[MYLA-1587]])

**Rationale.** D458: libatspi is what Orca and Accerciser are built on; a second client that needs nothing installed keeps the other targets covered

<a id="d494"></a>
### D494: The window's place and focus travel in `Update`

*2026-12-10*

**Decision.** `origin` and `active` beside the snapshot, not in it, and an update is published when either changes ([[MYLA-1585]])

**Rationale.** They change without the tree changing; the snapshot and its diff stay as D464 has them

<a id="d493"></a>
### D493: `EditableText` edits are whole-text replacements

*2026-12-10*

**Decision.** Set, insert, delete and cut go to the loop as `SetText`; setting the caret or the selection is refused until there is an action for it ([[MYLA-1586]], [[MYLA-1673]])

**Rationale.** The one text action the tree offers today; shared with the browser's mirror ([[MYLA-1685]])

<a id="d492"></a>
### D492: The bridge answers from the snapshot alone

*2026-12-10*

**Decision.** Pure functions of the latest snapshot inside an actor, one handler for the whole tree, the cache exported empty; an action is answered at once and goes to the loop as a request ([[MYLA-1585]])

**Rationale.** D450: no query waits for the UI task; one handler instead of an object per element keeps registering cheap

<a id="d491"></a>
### D491: What counts as a client

*2026-12-10*

**Decision.** Any call but the registry's own on `Application`, or a listener registered with the registry; from then on the snapshot is kept for the rest of the run ([[MYLA-1585]])

**Rationale.** D456 made concrete: with a bus and no client nothing is built or sent beyond registering; stopping again when clients leave gains little

<a id="d490"></a>
### D490: The AT-SPI bridge is on by default on Linux where an accessibility bus is found

*2026-12-10*

**Decision.** Through `AT_SPI_BUS_ADDRESS`, else the session bus's `org.a11y.Bus`; silent without one. A headless window gets it only when `AT_SPI_BUS_ADDRESS` is set, so a test never reaches a desktop's bus; `MYLA_UI_ACCESSIBILITY=off` turns it off ([[MYLA-1585]])

**Rationale.** A person who needs a screen reader must not have to ask each program for it; a test must never talk to the machine's desktop

<a id="d488"></a>
### D488: Pseudo-locales are built in

*2026-12-10*

**Decision.** `qps` (letters made accented look-alikes within the carried font, about 40 % longer, each message bracketed); the audit runs under them and reports plain text, truncation, clipping and elements outside the window Without `qps-rtl` for now (D486). ([[Project/Proposals/Internationalization]])

**Rationale.** Untranslated, clipped and concatenated text shows without a translator; the probe's own press outside the window went unreported

<a id="d487"></a>
### D487: The first version's text scope

*2026-12-10*

**Decision.** scripts written left to right without shaping, in the carried font widened by Greek, Cyrillic and the rest of Latin, plus the system's TrueType faces by fallback (CJK); default-ignorables skipped. Bidi, shaping, vertical text, colour emoji, collation and input methods are decided again after it is used ([[Project/Proposals/Internationalization]])

**Rationale.** The probe drew Latin, Greek, Cyrillic and CJK right with fonts alone, Hebrew and Arabic wrong without bidi and shaping

<a id="d486"></a>
### D486: Right-to-left waits: neither mirroring nor bidirectional text in the first version

*2026-12-10*

**Decision.** *(the owner, 2026-12-10, against the proposal's mirroring first: "both later")* A direction in the environment, mirrored layout and bidirectional text are decided together after the first version is used; nothing in the first version may assume left to right where leading and trailing are already said ([[MYLA-1644]], [[MYLA-1650]], [[MYLA-1651]]) ([[Project/Proposals/Internationalization]])

**Rationale.** The first languages are all written left to right; mirroring without bidirectional text would serve no real language

<a id="d485"></a>
### D485: lib/ui's own strings are the `ui` domain's catalogs

*2026-12-10*

**Decision.** the first locales below, the chord names included; a program may add a locale lib/ui lacks, checked against lib/ui's reference The owner's first locales, 2026-12-10: English as the reference (`en-GB`, the spelling the repository's texts use, with `en-US` beside it) and `de-CH`; French, Italian and Vietnamese next. ([[Project/Proposals/Internationalization]])

**Rationale.** A library's strings must be translatable without the program passing anything down

<a id="d484"></a>
### D484: Locale data is a CLDR subset generated into std, one module per locale

*2026-12-10*

**Decision.** (plural rules as data, number symbols and patterns, month and weekday names, date, time, relative-time and list patterns), by a script from CLDR's release, and carried only for the locales a program ships; formatting is Myla's own and the same on every target (no libc locale, ICU or `Intl`) ([[Project/Proposals/Internationalization]])

**Rationale.** About 1 to 2 KB a locale; unreferenced constants aren't in a binary (verified); pictures must match across targets

<a id="d483"></a>
### D483: No global locale

*2026-12-10*

**Decision.** lib/ui keeps the locale and the catalogs by domain in its environment (`.locale(tag)`, `Options.locale`, the system's by default, part of `Env.fp`); jobs return messages or capture a catalog; programs without a window hold a `Catalog`; tests choose their locale and default to the reference, never the machine's ([[Project/Proposals/Internationalization]])

**Rationale.** Myla has no globals or trait objects; the environment is how a theme already reaches every view

<a id="d482"></a>
### D482: `myla i18n` checks and generates

*2026-12-10*

**Decision.** every locale against the reference (unknown messages and variables, selects without a default and syntax are errors; untranslated messages and plural keys a locale never chooses are warnings) and the typed module, generated and committed; `myla test` and CI run the check; a `[i18n]` table in `myla.toml`; no build hook, no loader or checker change, no seed stage The owner, 2026-12-10: the module is committed. ([[Project/Proposals/Internationalization]])

**Rationale.** The compiler then checks every use; a committed module is ordinary source the language server understands; nothing in the compiler uses the feature (D207)

<a id="d481"></a>
### D481: Catalogs are files in a strict subset of Fluent's syntax

*2026-12-10*

**Decision.** `locales/<tag>.ftl`, the reference locale's (English unless `myla.toml` says otherwise) defining the messages; its comments give the arguments' types by Mozilla's `Variables:` convention, else `int` for a variable that selects by number and `str` otherwise; no term parameters, custom functions or isolation marks The owner, 2026-12-10: a format that is widely used. ([[Project/Proposals/Internationalization]])

**Rationale.** Translators edit text in a format their tools read; the subset is closed enough to check; files stay valid Fluent

<a id="d480"></a>
### D480: Messages are values

*2026-12-10*

**Decision.** A program's translatable texts are `i18n.Message`s (a domain, a key, typed arguments) made by generated functions (`msg.files_deleted(n)`), resolved against a `Catalog` where they are shown: by lib/ui from its environment, by `cx.text(m)` in `update`, by `cat.text(m)` elsewhere The owner, 2026-12-10: it must work in any program, a command-line tool as much as a window; it does, the catalog and its messages are std's, and lib/ui only resolves them for a view. ([[Project/Proposals/Internationalization]])

**Rationale.** A view needs no locale, a switch is one environment change, a kept message follows the language, the semantic tree and tests know a text's message; the probe ran the shape on today's lib/ui

<a id="d479"></a>
### D479: `myla test` runs the catalog check

*2026-12-10*

**Decision.** As one test case of a project with an `[i18n]` table, a stale generated module included ([[MYLA-1634]])

**Rationale.** D482 asked for it; a forgotten `gen` fails where people look

<a id="d478"></a>
### D478: Limits on a catalog, and what a message may be called

*2026-12-10*

**Decision.** Placeables nest at most 12 deep and a message resolves at most 200; a cycle prints its name; a message's id is a Myla function's name ([[MYLA-1631]])

**Rationale.** A translation file is input from outside; an id that is a keyword couldn't be called

<a id="d477"></a>
### D477: The system's locales, in order

*2026-12-10*

**Decision.** `MYLA_LOCALE` alone if set; else `LANGUAGE` (not under `C`), `LC_ALL`, `LC_MESSAGES`, `LANG`, then the system's own (Windows' preferred UI languages); one list for messages and formats ([[MYLA-1638]])

**Rationale.** What gettext's programs do, with one variable to override for a test or a person

<a id="d476"></a>
### D476: Locale data is generated from ICU through Node for now

*2026-12-10*

**Decision.** `scripts/gen_std_cldr.py` reads Node's `Intl` (ICU 78.3, CLDR 48) and tests compare every format with it; the plural rules are written by hand and checked against `Intl.PluralRules` before anything is written; CLDR's own JSON is [[MYLA-1657]] ([[MYLA-1632]])

**Rationale.** The data's source is on every development machine and in CI; D484's "from CLDR's release" follows when more locales are wanted

<a id="d475"></a>
### D475: A region of the reference's language isn't told its messages are untranslated

*2026-12-10*

**Decision.** `myla i18n check` warns about untranslated messages only for other languages ([[MYLA-1634]])

**Rationale.** en-US with two messages of its own would otherwise warn about every other one

<a id="d474"></a>
### D474: A fallback in the requested language is formatted as the requested locale

*2026-12-10*

**Decision.** en-US text taken from en-GB's catalog shows en-US dates and numbers; text from another language keeps its own locale's formats ([[MYLA-1631]])

**Rationale.** A regional catalog then holds only the words that differ; an English sentence with German number formats would read wrong

<a id="d473"></a>
### D473: A message argument's type where the reference's comments don't say

*2026-12-10*

**Decision.** `int` for a variable that selects, `float` for one only in `NUMBER`, `DateTime` for one only in `DATETIME`, `str` otherwise; Fluent's `Number`, `String` and `Date` are read as these; a time is kept as Unix seconds ([[MYLA-1631]])

**Rationale.** D481's rule completed; `Message` stays `Eq` and `Hash`

<a id="d472"></a>
### D472: Catalogs are compiled into the generated module as text

*2026-12-10*

**Decision.** The module `myla i18n gen` writes holds each locale's catalog as a constant, parsed when a catalog is made; loading them at run time is [[MYLA-1646]] ([[MYLA-1634]])

**Rationale.** No file embedding or build hook exists; a binary carries its translations and needs no files beside it

<a id="d471"></a>
### D471: On X11 a window manager's ConfigureNotify gives the place, anything else is asked

*2026-12-10*

**Decision.** `XEvent.Configure` carries the position and whether it was synthetic; after the server's own or a ReparentNotify the next `origin()` asks with TranslateCoordinates ([[MYLA-1590]])

**Rationale.** The server's own event gives coordinates in the parent, which a reparenting window manager makes meaningless

<a id="d470"></a>
### D470: `Window.origin()` is an `Option`

*2026-12-10*

**Decision.** The client area's place on the screen where the platform says it; a headless window has one, set with `set_origin`; a page has none; Windows' is [[MYLA-1615]] ([[MYLA-1590]])

**Rationale.** Accessibility's bounds are in screen coordinates; a page's canvas has no place a program may know

<a id="d469"></a>
### D469: The interpreter may answer a std.platform function itself

*2026-12-10*

**Decision.** Where only a system call can answer (`uid`), the interpreter takes the function over by its name, as it does `std.task`'s, instead of a new primitive ([[MYLA-1584]])

**Rationale.** No seed change for one system call; the interpreter can't make system calls

<a id="d468"></a>
### D468: A D-Bus subscription holds at most 1024 signals

*2026-12-10*

**Decision.** Past that, signals are dropped and counted (`dropped_signals`) ([[MYLA-1584]])

**Rationale.** A reader that falls behind must not stall the connection or grow without bound

<a id="d467"></a>
### D467: A D-Bus connection runs in a task the program starts

*2026-12-10*

**Decision.** `bus.run()` reads, writes and answers; `bus.close()` ends it; each incoming call is answered in a task of its own, in no promised order ([[MYLA-1584]])

**Rationale.** Structured concurrency as everywhere in std: no hidden task; a slow handler must not hold up the others

<a id="d466"></a>
### D466: `std.dbus` is a module of std

*2026-12-10*

**Decision.** Connections on Linux only; the wire format, the values and the validators on every target, where `connect` answers `Unsupported` ([[MYLA-1584]])

**Rationale.** D-Bus serves more than accessibility (notifications, portals); code that builds messages should compile everywhere

<a id="d465"></a>
### D465: `cx.announce` is a job that runs nothing

*2026-12-10*

**Decision.** What it says is taken when `update` returns; a live region speaks when its text changes, not when it appears; announcements are kept only while something hears them ([[MYLA-1581]])

**Rationale.** `update` already answers with jobs; an announcement nobody hears must not pile up

<a id="d464"></a>
### D464: The snapshot's API as built

*2026-12-10*

**Decision.** A bridge is an async function with an `AccessPort`, given by `Options.bridge`; the loop publishes only while one listens and only when a rebuilt tree differs; the diff is by element number and leaves out bounds, hover and press ([[MYLA-1583]])

**Rationale.** D450 and D456 made concrete; about 0.12 ms a keystroke with a listener at 12 elements, nothing measurable without

<a id="d463"></a>
### D463: The audit's rules as built

*2026-12-10*

**Decision.** Contrast from the display list's fills at the text's centre, disabled text exempt; targets under 24 × 24 points with WCAG 2.5.8's exceptions; focus order judged within a column and along a line; a finding names its element by the recorder's query ([[MYLA-1582]])

**Rationale.** WCAG 2.2 AA's bar, without reading pixels; a finding a test can assert on and a person can find

<a id="d462"></a>
### D462: lib/ui's themes should meet AA for the token pairs its own styles use

*2026-12-10*

**Decision.** Accent on control (light 4.37, dark 4.01), accent on border (3.61, 3.22), secondary text on control (4.04, 4.41) and the light green on white (4.40) are below 4.5:1 today; fixing them repaints most pinned pictures ([[MYLA-1582]])

**Rationale.** The audit found them; a library whose defaults fail its own audit teaches the wrong thing

<a id="d461"></a>
### D461: The accessibility modifiers and a field's name

*2026-12-10*

**Decision.** `.accessibility_label` replaces the element's label (so `by.label` finds it), `.accessibility_hint`, `.accessibility_hidden`, `.live`; a text field's name is its label, else its placeholder, and beside a label the placeholder is the hint; the modifiers aren't inherited and the outermost wins ([[MYLA-1581]])

**Rationale.** One name for tests, automation and assistive technology; a placeholder disappears when a person types, a label doesn't

<a id="d460"></a>
### D460: Actions by name never use a pointer

*2026-12-10*

**Decision.** `Runtime.perform(eid, action, text)` goes through the element's handler or the keyboard's path; what an element offers is derived from its handler, role and states ([[MYLA-1580]])

**Rationale.** A screen reader's "press" has no point; an element out of view must still be operable

<a id="d459"></a>
### D459: The semantic tree's elements have numbers and parents

*2026-12-10*

**Decision.** `Semantic` carries `eid`, the same across frames, and `parent` (0: the window, an implicit root that isn't printed); states are states (`has(.Checked)`), and `tree()` prints in its brackets the ones that used to be words in `value` ([[MYLA-1580]])

**Rationale.** A bridge must name an element across frames; a state inside the value can't be mapped to a platform's

<a id="d458"></a>
### D458: Each bridge is tested in CI against the platform's tree

*2026-12-10*

**Decision.** Each bridge is tested in CI against the platform's tree, not a screen reader: AT-SPI2 by a Myla D-Bus client on a private bus (libatspi through `pyatspi` where installable), MSAA and UIA by the Windows runner's UIA client and Wine, the mirror by Playwright's accessibility tree; the owner checks each bridge once with a real screen reader and the findings go on its task ([[Project/Proposals/Accessibility]])

**Rationale.** No screen reader can be heard in CI; the client libraries screen readers use are the next best witness

<a id="d457"></a>
### D457: `app.audit()` reports names, contrast, target sizes and focus order

*2026-12-10*

**Decision.** `app.audit()` in the test driver reports unnamed controls and images, text contrast below 4.5:1 (3:1 for large text), targets below 24 × 24 points and focus order against reading order, as findings a test asserts on ([[Project/Proposals/Accessibility]])

**Rationale.** The plan's audit (level 4 of testing); WCAG 2.x AA's thresholds and 2.2's target size are the usual bar; the display list knows the colours, so no pixels are needed

<a id="d456"></a>
### D456: The snapshot is built only while a bridge has a client

*2026-12-10*

**Decision.** The snapshot is built only while a bridge has a client (an AT-SPI client's first call, a `WM_GETOBJECT`), except the browser's mirror, which is kept from the first frame; `MYLA_UI_ACCESSIBILITY=off` turns every bridge off ([[Project/Proposals/Accessibility]])

**Rationale.** Nothing should cost a program that nobody reads with assistive technology; a screen reader in a browser looks before it calls anything

<a id="d455"></a>
### D455: The browser's bridge is an ARIA mirror over the canvas

*2026-12-10*

**Decision.** The browser's bridge is a mirror: invisible ARIA elements over the canvas, kept by the page's host from the snapshot through one more `myla_window` import, focus kept on the mirror, a screen reader's actions sent back as records, text fields as real `<input>`s and `<textarea>`s, the canvas `aria-hidden` ([[Project/Proposals/Accessibility]])

**Rationale.** A canvas has no accessibility tree; the browser bridges the DOM to every system's interface; Chromium builds the expected tree from such a mirror (probe); native inputs give text navigation and input methods

<a id="d454"></a>
### D454: Windows' bridge implements COM in the runtime, MSAA first

*2026-12-10*

**Decision.** Windows' bridge implements COM in the runtime: objects whose methods are routines of `selfhost/runtime_x86.my` that answer from the snapshot kept in the window's record under its lock (as `WM_PAINT` is answered from the picture), actions put in the window's ring as records; MSAA's `IAccessible` first, UI Automation's providers later; no callback FFI for this ([[Project/Proposals/Accessibility]])

**Rationale.** COM calls arrive on the window's thread or the system's, and wait; Myla code can't run there, and a callback FFI would still have to wait for the UI task. Calling COM (for tests) is possible today through `win_call`

<a id="d453"></a>
### D453: Linux's bridge is AT-SPI2 spoken in Myla, over a `std.dbus` module

*2026-12-10*

**Decision.** Linux's bridge is AT-SPI2 spoken in Myla: a `std.dbus` module (the wire format, `AUTH EXTERNAL`, a connection task) over std.net's Unix sockets, and the bridge a task in the run's group, as the automation server is; no libdbus or libatspi ([[Project/Proposals/Accessibility]])

**Rationale.** No libc (the toolchain's rule); the probe served AT-SPI-shaped calls in 271 lines of plain Myla natively, on aarch64 and interpreted; D-Bus is useful to std beyond accessibility

<a id="d452"></a>
### D452: The order of the accessibility work

*2026-12-10*

**Decision.** The order: the tree and the audit, then the browser's mirror and AT-SPI2 side by side, then MSAA on Windows; UI Automation providers decided again after the owner's check with screen readers; macOS with its target ([[Project/Proposals/Accessibility]])

**Rationale.** Cheapest reach first (the mirror serves every system through the browser), no language work before runtime work (AT-SPI verified by probe), the smallest Windows step before the largest

<a id="d451"></a>
### D451: The semantic tree is completed before any bridge

*2026-12-10*

**Decision.** The semantic tree is completed before any bridge: a public element number and parent, states as states (checked, selected, expanded, focusable, editable, multi-line, secure, modal, busy), a value range, heading levels, a row's index and count, the window as the root, actions by name; `.accessibility_label`, `.accessibility_hint`, `.accessibility_hidden`, `.live` and `cx.announce` ([[Project/Proposals/Accessibility]])

**Rationale.** Every platform needs the same additions (the mapping tables); today states are words in `value`, images have no names, and the bridges couldn't name an element across frames

<a id="d450"></a>
### D450: Assistive technology is served from an accessibility snapshot

*2026-12-10*

**Decision.** lib/ui serves assistive technology from an **accessibility snapshot**: the semantic tree with element numbers, parents and the fields below, published by the UI loop after each frame whose tree changed, with a diff by element number; each platform's bridge answers queries from the latest snapshot and never waits for the UI task; actions come back to the loop as requests, as the automation server's do ([[Project/Proposals/Accessibility]])

**Rationale.** A screen reader's queries are many and synchronous; served by the UI loop each would wait for a frame (the automation server's `tree` 0.3 ms, a `press` 3.8 ms), and on Windows and macOS the system calls on threads where no Myla code can run

<a id="d442"></a>
### D442: A session is recorded as requests by query

*2026-12-09*

**Decision.** `MYLA_UI_RECORD_REQUESTS=PATH` writes protocol 2 requests: a query by id, else label, else within the nearest element with an id or a label, each checked to match one element; a `wait` before each action; points where no query is unique. `RemoteApp.replay` sends a recording and `ui.record.test_source` prints it as a test ([[MYLA-1556]])

**Rationale.** A recording by query survives a layout change, which one of window events (D439) doesn't; a printed test is the start of one a person finishes

<a id="d441"></a>
### D441: A driver's drag refuses an element the window doesn't show

*2026-12-09*

**Decision.** In-process and in the server, a drag whose source's or target's centre is out of view fails and says so, with what the window shows of it ([[MYLA-1555]])

**Rationale.** Such a drag sent events that changed nothing and said nothing; a person couldn't do it either

<a id="d440"></a>
### D440: Genbeya Lite's end-to-end tests drive it through the automation server

*2026-12-09*

**Decision.** *(replaces D377)* They are Myla tests on `ui.launch`; the program's own `--automation` mode and its Python client are retired ([[MYLA-1555]])

**Rationale.** Every lib/ui program serves protocol 2 now, so there is one way to drive a program, and the tests read as `ui.test` ones do

<a id="d439"></a>
### D439: A run's window events can be recorded and replayed

*2026-12-09*

**Decision.** `MYLA_UI_RECORD=PATH` writes each event the loop takes in std.window's text form, which `MYLA_WINDOW_EVENTS` replays in a headless window; recording by query is [[MYLA-1556]] ([[MYLA-1553]])

**Rationale.** The cheapest record and replay there is, on a form that already existed; it breaks when the layout changes, which recording by query answers

<a id="d438"></a>
### D438: The client is `ui.launch`, in lib/ui

*2026-12-09*

**Decision.** `ui.launch(program, args, env, window, answer_ms) -> Result<RemoteApp, str>`; `RemoteApp`'s methods mirror `TestApp`'s as async calls, `settle` gives a `bool` because jobs run in real time, `wait_for` and `wait_gone` are added, and a failing call kills the program before failing the test ([[MYLA-1551]])

**Rationale.** std can't import lib/ui, so the client can't live in std.test; an end-to-end test reads like an in-process one

<a id="d437"></a>
### D437: Remote actions are the in-process driver's own

*2026-12-09*

**Decision.** The loop wraps its runtime and window in a `TestApp` for each request, so input goes to the runtime, not through the window system ([[MYLA-1550]])

**Rationale.** One implementation of press, type and drag, so a remote test and an in-process one can't drift apart

<a id="d436"></a>
### D436: The automation server's limits

*2026-12-09*

**Decision.** An optional token (`MYLA_UI_AUTOMATION_TOKEN`) the client's `hello` must carry, which `ui.launch` always sets fresh; ten seconds for a hello; one client at a time, whose disconnect ends the run; the model and its messages aren't exposed ([[MYLA-1550]])

**Rationale.** Another local process could otherwise drive the program; a test that dies must not leave its program behind

<a id="d435"></a>
### D435: The automation protocol is the preview's, extended

*2026-12-09*

**Decision.** Protocol 2 accepts protocol 1's lines unchanged and adds requests on elements by query (`by`'s queries as JSON), `settle`, `wait`, `advance`, `screenshot`, `windows` and `close`; one answer per request, in order, written after the frame that followed; no frames unasked ([[MYLA-1550]], [[Architecture/UI/Automation-protocol]])

**Rationale.** One protocol to learn and to keep; an answer after the frame is what makes a test's next step see the result

<a id="d434"></a>
### D434: The automation server is turned on by `MYLA_UI_AUTOMATION`, on loopback or a Unix socket only

*2026-12-09*

**Decision.** Its value is a loopback `HOST:PORT` (port 0: the system picks) or `unix:PATH`; anything else is refused and the run goes on unserved. Unset, it costs one lookup per run. The program says where it listens in one line on stderr, `myla-ui-automation: listening on …` or `not served: …` ([[MYLA-1550]])

**Rationale.** A server in every program must be off unless asked for and unreachable from another machine; a line on stderr tells a launcher a port the system picked

<a id="d433"></a>
### D433: A view's slot is named `view:<name>[#key]`

*2026-12-09*

**Decision.** `app.state(q, "f")` finds the nearest view slot around, else inside, the element; `"v.f"` names the view ([[MYLA-1525]])

**Rationale.** The slot's name is what tests and previews address (D423), so it has to be one a reader can predict

<a id="d432"></a>
### D432: An action block writes its view's state once, and only when it changed

*2026-12-09*

**Decision.** The block works on a copy of the fields it assigns or calls methods on, and makes one write when the encoded state differs from the built one ([[MYLA-1523]])

**Rationale.** A block that changes nothing costs no frame; one write per block is what D416 composes

<a id="d431"></a>
### D431: The view declaration's words are soft keywords, and `$` is a token

*2026-12-09*

**Decision.** `view`, `state`, `body`, `key` and `action` stay usable as names (the repository uses them 163, 349, 868, 1543 and 52 times); views are top-level only and their helpers take no attributes ([[MYLA-1522]])

**Rationale.** Reserving them would break existing programs, lib/ui's own `key` and `body` among them

<a id="d430"></a>
### D430: A method with only a trailing block drops its `()`, and a trailing block may follow named arguments

*2026-12-09*

**Decision.** `x.on_tap { … }` is `x.on_tap({ … })`; in `alert_button("Yes", role: .Default) { … }` the block fills the last parameter no other argument gives ([[MYLA-1523]])

**Rationale.** The forms the comparison page's sketches used; without them a view's actions need a pair of parentheses around every block

<a id="d429"></a>
### D429: A state may write its type, and must where the first value doesn't say it

*2026-12-09*

**Decision.** `state f: T = v` is allowed and required for `[]`, `None` and the like; first values and keys see the parameters only, not helpers or `$` ([[MYLA-1522]])

**Rationale.** Inference from the first value covers most states; an empty list has no element type to infer

<a id="d428"></a>
### D428: A view's `key` is a member line and composes with the caller's `.key`

*2026-12-09*

**Decision.** `key <expr>` stands among the view's members, not in its head; its text is part of the slot's name, and a caller's `.key(…)` still applies: the state starts again when either changes ([[MYLA-1524]])

**Rationale.** The head stays a function's head; two ways to key that override each other would surprise

<a id="d427"></a>
### D427: Action blocks work outside a view too

*2026-12-09*

**Decision.** `action { … }` and a trailing action block may stand in any code; outside a view they have no state to assign and fire their `Action` statements in order ([[MYLA-1523]])

**Rationale.** One form for "do these when fired" everywhere; a slot-style function can use it for its messages

<a id="d426"></a>
### D426: A state field's type derives `Json`, and a parameter and a state field can't share a name

*2026-12-09*

**Decision.** 

**Rationale.** A view's state is stored as a slot's is (D390); one name for two things in `body` would have no good answer

<a id="d425"></a>
### D425: The guide teaches `view` first

*2026-12-09*

**Decision.** for anything with state of its own, a plain function for a view without state, and `local` as what a `view` lowers to and for one-off flags

**Rationale.** Readers meet the readable form first; `local` stays for what a declaration is too heavy for

<a id="d424"></a>
### D424: `$` binds a field of a struct state

*2026-12-09*

**Decision.** `$form.title`, for plain field paths; `$f` binds the field `f`

**Rationale.** A form is one struct handed on whole; a path lowers to `Binding.map`

<a id="d423"></a>
### D423: Tests and previews reach a view's state by field name

*2026-12-09*

**Decision.** `app.state<T>(q, "picked")` and `set_state`, found as `app.local` finds a slot, `"hits_view.picked"` where the view must be named; `Preview.set_state` likewise

**Rationale.** One lookup rule for slots and views (D398, D415); the route through parameters loses the window around the view

<a id="d422"></a>
### D422: A view may key its own state

*2026-12-09*

**Decision.** with a `key <expression>` clause over its parameters; the caller's `.key(…)` still works

**Rationale.** The view knows what its state belongs to; a key forgotten at a call site leaks one task's draft into the next

<a id="d421"></a>
### D421: `action { … }` is an expression

*2026-12-09*

**Decision.** of type `Action`; a trailing block where an action is expected is shorthand for it. Its code runs when it fires: its assignments to state as one write, then its `Action` statements in order

**Rationale.** A helper that returns an action and a hand-written binding's `set` have no trailing position; running at fire time gives D411 without a rule to remember

<a id="d420"></a>
### D420: A `view` may declare helper functions

*2026-12-09*

**Decision.** `fun`s beside `body` see the view's parameters and state as `body` does; a helper can't have a state field's name

**Rationale.** Real views split their body (`fields.my` has seven helpers that read its state); passing the state into each is what the declaration is to remove

<a id="d419"></a>
### D419: A `view` declaration, as sugar over slots

*2026-12-09*

**Decision.** *(replaces D397)* Tier 3 is built: `view name(parameters) { state f = initial … body { … } }` lowers to a function around `local` (D390) with a generated struct of its state fields, so both forms stay: `view` for a component with state of its own, `local` for a one-off flag inside a function, a plain function for a view without state. `view` and `state` are soft keywords ([[Project/Proposals/View-declaration-compared]], [[MYLA-1482]])

**Rationale.** The owner finds the declaration easier to read and to remember; on Genbeya Lite's larger views it is also shorter (205 lines against 243, 50 against 75), and since D416 two writes in one event compose, so an action block's assignments behave as they read. It is a front-end feature: the interpreter and the back ends see ordinary code

<a id="d418"></a>
### D418: lib/ui's shared internals are `priv`

*2026-12-08*

**Decision.** The fields and helper methods of lib/ui's internal types are `priv` (527 fields, 225 methods); what the repository's own tests read stays public and is listed as internal, and new tests prefer reading methods ([[MYLA-1481]])

**Rationale.** It stops accidental use without removing anything a program could do; un-marking what tests reach keeps the change free of test rewrites

<a id="d417"></a>
### D417: `.focused(b)` reacts to changes, both ways

*2026-12-08*

**Decision.** `View.focused(b: Binding<bool>)` gives the focus when the binding turns true and takes it when it turns false, and writes the binding when the focus moves; a layer's own focus move comes first, and a binding left true while a layer took the focus doesn't take it back ([[MYLA-1478]], [[MYLA-1365]])

**Rationale.** D393's one rule applied to focus: the program sets it through a binding, the view keeps it otherwise; a level-driven binding would fight layers and the user's own moves

<a id="d416"></a>
### D416: Two writes to one slot in one event compose

*2026-12-08*

**Decision.** The runtime lays a later write's changes from the value the views were built with over the slot's current value, field by field for a struct, whole otherwise; a field both changed takes the later ([[MYLA-1510]])

**Rationale.** An alert's button and then its dismissal each wrote from the built value and the last won; composing in the runtime needs no new API and works through `Binding.map`. Known limit: a later write that sets a field back to the built value leaves an earlier change of it standing

<a id="d415"></a>
### D415: A preview can start a slot in a state

*2026-12-08*

**Decision.** `Preview.set_local(q, name, value)` starts a slot of a model's preview, found as `TestApp.set_local` finds it, after the preview's first messages and before its first frame; a start that finds no slot is reported and skipped ([[MYLA-1501]])

**Rationale.** D398's route (the view takes the value as a parameter) can't reach a slot inside a model's `body`, so a preview lost the window around the view

<a id="d414"></a>
### D414: `__myla_` is reserved in declarations

*2026-12-08*

**Decision.** Declaring a function, method, struct, enum, actor, trait, constant or type alias whose name starts with `__myla_` is a type error; import aliases, locals, parameters and fields aren't covered. The rule is lifted only for programs the toolchain generates (the test harness, the preview host), after the source file itself passed it ([[MYLA-1485]], [[MYLA-1506]])

**Rationale.** It closes D399's hole: only generated helpers reach `priv` fields by name. Whether the other kinds of names should be covered is [[MYLA-1506]]

<a id="d413"></a>
### D413: A package's name is required only where it is used

*2026-12-08*

**Decision.** A folder name that isn't a valid package name is an error (it says to set one in `myla.toml`) only for `--package dir`, the project tool's packages and `tools/doc`. A program needs no name to be checked, built or run, and messages say "the program" where it has none; `[package] name` is optional, and a Git dependency without one takes its key ([[MYLA-1503]])

**Rationale.** `myla run my-app/main.my` must keep working; a name matters where imports, a lock file or module names are built from it

<a id="d412"></a>
### D412: `--package dir` names the package itself

*2026-12-08*

**Decision.** `--package dir` without a name: a directory with both a `myla.toml` and a `src/` is a package's folder whose modules are in its `src/`; a directory named `src` is named by the folder above it; a flag that contains `=` is always `name=dir`. In `build/myla` only: the stage tools keep `name=dir` ([[MYLA-1503]])

**Rationale.** D400's default written on the command line: the folder says the name, and the form with a name keeps working for everything that uses it

<a id="d411"></a>
### D411: An action that computes from the model is built when it fires

*2026-12-07*

**Decision.** An action whose value is worked out from the model (an edit over a whole file) is made lazily, when the action fires, not when the view is built ([[MYLA-1476]])

**Rationale.** With the question in a slot the edit is worked out in the view, and a view is rebuilt on every keystroke: Genbeya Lite's fields worked out every remove-label edit in each rebuild until they were made lazy

<a id="d410"></a>
### D410: A function component's request is a variant of its parent's message

*2026-12-07*

**Decision.** A request from a function component reaches `update` as a variant of the parent's `Msg`, passed to the view as a `(T) -> Action` parameter (several as a struct of them); a component with jobs keeps its `out` ([[MYLA-1479]])

**Rationale.** What D394 means in use: Genbeya Lite's ten function components lost 20 requests matched in a child's messages and 10 of 13 wrappers, for 10 new variants of the app's own

<a id="d400"></a>
### D400: A file is of the package its path is under

*2026-12-07*

**Decision.** *(as the owner revised it, 2026-12-08)* A file is of the package its path is under, the entry file included: std and ui are the library root's folders, each `--package` its directory (the innermost wins), and the program is every other module. A package's name is its folder's name by default; a `myla.toml` may set it (`[package] name`), and where both are there the file's name is the package's ([[MYLA-1480]], built by [[MYLA-1503]])

**Rationale.** `myla check` or `myla test` of a library's own file must reach that library's `priv` members; files beside `std/` and `ui/` under the library root are a program's. The folder's name needs nothing written, and a configuration file is where a name that differs from the folder's belongs (the owner's combination of the two)

<a id="d399"></a>
### D399: The test harness's helpers reach `priv` fields by their reserved names

*2026-12-07*

**Decision.** The native test harness's generated helpers (`__myla_eq_*`, `__myla_repr_*`, `__myla_shown_*`) read `priv` fields, and names starting with `__myla_` become the toolchain's ([[MYLA-1480]], [[MYLA-1485]])

**Rationale.** A failing case must report a value whole under `myla test` and `--native` alike; until the names are reserved a program's own function of such a name passes too

<a id="d398"></a>
### D398: `ui.test` reads slots; previews start them at their initial values

*2026-12-07*

**Decision.** `ui.test` reads a slot as `app.local<T>(q, name)`; a preview starts slots at their initial values, so a view whose state a preview shows takes that value as a parameter ([[Project/Proposals/View-local-state]])

**Rationale.** Tests and previews reach view state through the model today (three asserts, one preview in Genbeya Lite); slots take it out of the model

<a id="d397"></a>
### D397: No `view` declaration for now

*2026-12-07*

**Decision.** *(replaced by D419, 2026-12-09: the declaration is built, as sugar over slots)* Tier 3 (a `view` declaration) isn't built now; it is decided again from Genbeya Lite's code once it uses slots, and would lower to `local` with `view` and `state` as soft keywords ([[Project/Proposals/View-local-state]]) The owner reconsiders this once slots are in use.

**Rationale.** Over slots it saves the state struct and `.value`, not lines (the title view is 20 lines with slots, 22 as a `view`), at the largest cost of the options; decision 5 already put it after use

<a id="d396"></a>
### D396: No `Any`, cell primitive or trait objects for the GUI's state

*2026-12-07*

**Decision.** Gap L1 is closed for the GUI without `Any`, a cell primitive or trait objects; trait objects are decided on their own merits ([[Project/Proposals/View-local-state]])

**Rationale.** The `Json` erasure covers small UI state; each of the others costs the checker, the interpreter and every back end, for a GUI that doesn't need it

<a id="d395"></a>
### D395: Private fields first, library roots as packages

*2026-12-07*

**Decision.** Private fields are built first and independently, as option D of [[Project/Proposals/Private-fields-and-methods]] with one amendment: each library root (std, ui) is a package ([[Project/Proposals/View-local-state]])

**Rationale.** No design of a view's state needs them, but lib/ui's internals do (D350 put ui outside std, which the proposal's packages didn't cover)

<a id="d394"></a>
### D394: A component without jobs is a function

*2026-12-07*

**Decision.** A component without jobs is a function of its data, its requests as `(T) -> Action` parameters and its own state as slots; a component with jobs stays a model (D368), and D369 and D376 apply to it alone ([[Project/Proposals/View-local-state]])

**Rationale.** Genbeya Lite's larger cost is the plumbing of components that are models only because their own state needed a home: 20 requests, 13 wrappers, 25 writes of data into children

<a id="d393"></a>
### D393: State the program sets goes through a binding, a key resets a view's own

*2026-12-07*

**Decision.** A view's state goes through a binding where the program must set it, and is kept by the view otherwise; a program resets a view's own state by changing the view's key ([[Project/Proposals/View-local-state]])

**Rationale.** D375's rule for splits and trees generalized, so overlays, selections and focus ([[MYLA-1365]]) follow one rule; a key already decides an element's identity (D353)

<a id="d392"></a>
### D392: The framework forgets the state of elements that are gone

*2026-12-07*

**Decision.** After each match, every map the framework keeps by element (slots included) keeps only the elements that match made ([[Project/Proposals/View-local-state]])

**Rationale.** Nothing forgets a gone element's state today (element numbers aren't reused, so it is never seen, but it stays); slots in rows would make that grow with scrolling

<a id="d391"></a>
### D391: A slot's write is a request the runtime carries out

*2026-12-07*

**Decision.** A slot's write is a request the runtime carries out, as D387's editing commands are: posted with the element's number to a channel drained after the event's actions, it re-matches the last views without asking `update` or `body` ([[Project/Proposals/View-local-state]])

**Rationale.** Closures can't change what they capture (D93) and the matcher has no model type; the runtime already drains such a channel for editing commands

<a id="d390"></a>
### D390: A view's own state is a `local` slot kept by its element

*2026-12-07*

**Decision.** A view's own state is a slot owned by its element: `local(name, initial) { (b: Binding<T>) => view }`, kept by element as D353 keeps focus, its value erased as std.json's `Json` and read back typed (`T: ToJson + FromJson`), a value that doesn't decode being the initial one ([[Project/Proposals/View-local-state]])

**Rationale.** No language feature is missing: `Json` and D172's functions without `self` erase and recover any `#derive(Json)` type on every target, at microseconds a frame (this page's spikes), so decision 4's cell primitive isn't needed

<a id="d389"></a>
### D389: The window's wasm imports only where a window is opened, its wait through the poller

*2026-12-06*

**Decision.** The `myla_window` imports are in a module only when its program reaches std.platform's `window_open`; the window waits through std.rt's poller on a descriptor the host gives it (wasi.mjs's `poll_oneoff` answers for it), not through an import of its own ([[MYLA-1145]], [[MYLA-1146]])

**Rationale.** A program without a window keeps running on any WASI host (a hello world's imports are unchanged); one wait serves the window, timers, the waker and sockets alike, as on the other platforms, and only `poll_oneoff` has to suspend (JSPI, D345)

<a id="d388"></a>
### D388: A page's window is sized in CSS pixels

*2026-12-06*

**Decision.** A page's window is `width` by `height` CSS pixels (its pixels that times the device pixel ratio, its scale the ratio), where a headless or X11 window's size is in pixels; the canvas's own pixels are the size of the program's picture, set at each present ([[MYLA-1145]])

**Rationale.** A page is laid out in CSS pixels, so a program asking for 400 by 300 takes the same room on every display and is sharp on a dense one; taking the canvas's size from the picture keeps the two from disagreeing during a resize

<a id="d387"></a>
### D387: Editing commands are requests the runtime carries out

*2026-12-06*

**Decision.** a key or a menu leaves a copy's text or a paste's target on the interaction (or posts an `EditCommand` through a queue the environment carries, `Env.edit`), and the runtime does the window's part after the event (awaiting `set_clipboard` or `clipboard()`, D383) and gives a paste to the element that asked. The framework's context menu of a text view is a fallback a program's own `.context_menu` around the view replaces; `edit_commands(e)` gives a program the same commands for its own menu or palette

**Rationale.** The interaction has no window and the window is the UI task's; awaiting where the event is handled keeps the paste's target without state across events. A program that sets its own menu on a field wants it, not two menus; listing `edit_commands` in it gives both. A menu's actions are closures that can't reach the framework, so the commands go through a queue they can post to, as messages go through the inbox

<a id="d386"></a>
### D386: A selection in rich text is two positions in its document, not in elements

*2026-12-06*

**Decision.** `TextPos { row, para, at }` (a page's row, a paragraph of it, a byte offset in its text), kept by the document's element (a `markdown` page's, or a paragraph's own); the page numbers its paragraphs as it builds a row and hands the framework its text by rows from the parsed tree (`DocText`), so a selection over rows not built knows its text. Plain `text` is a label, not selectable unless `.selectable()`; `rich_text` and `markdown` are, unless `.selectable(false)`

**Rationale.** A page builds only what shows, so elements can't hold the ends of a selection that runs past them, and building rows to read their text would cost what virtualising saved; the tree is the source of the text anyway. Labels in controls, cards and rows must not start a selection on a drag or a click, as on the platforms (SwiftUI's `Text` needs `.textSelection`, GTK's labels aren't); documents are content to copy

<a id="d385"></a>
### D385: A list's rows may have their own heights

*2026-12-06*

**Decision.** ([[MYLA-1226]]). A list's rows may have their own heights: `list(…).row_height(estimated: h)` measures each row as it is built (its ideal height at the list's width) and keeps the heights by key in the list's element state (`ScrollWorld.heights`, beside its offset, D359), indexed by two Fenwick trees (the measured heights and how many are measured, by index), so a row's top and the row at an offset are O(log n) and a measurement an O(log n) update; rows not measured are the mean of those measured (`h` before any). The first row shown is the anchor: its key and how far the viewport's top is into it are kept across a layout, so corrections above it never move what the user sees. `.row_height(h)` and the default (no call) stay one height, exactly as before.

**Rationale.** A measured list must cost what the rows shown cost at 100,000 rows, and keep the list's keyed identity, selection, keys, drag-reorder and tree; per-element state may place rows but never decide a size (D378), so the list's own size stays a function of its spec (count × the estimate) and the heights only place. Opt-in, because the default rows (a body line and 15 points, MYLA-1420) are what existing programs look like: measuring by default would shrink every list without a `row_height` to its text.

<a id="d384"></a>
### D384: The pointer's shape and the frame's colours are hints that return nothing

*2026-12-06*

**Decision.** `set_cursor(Cursor)` and `set_frame_colors(dark, caption:, text:, border:)` record what was asked (`cursor()`, `frame_colors()`), and each backend shows what it can (X11's cursor font and `_GTK_THEME_VARIANT`, Windows' system cursors and DWM attributes); a shape or a colour the platform lacks is no error

**Rationale.** A program would do nothing differently when a title bar stays light or a cursor is the nearest one; errors there would only be dropped. What was asked stays readable for tests

<a id="d383"></a>
### D383: The clipboard is read by awaiting it

*2026-12-06*

**Decision.** `await w.clipboard() -> Result<str, WindowError>` and `await w.set_clipboard(text)` (both async, text only, `""` for none), called in the window's own task; during the wait the window keeps reading its connection, queueing the events that come for `next_event` and answering requests for its own selection, for at most `CLIPBOARD_WAIT_MS` (2 s); not a request answered by an event

**Rationale.** A paste is handled where the key is, in the task that owns the window, so awaiting keeps the target without state across events and swallows nothing; an `Event.Clipboard` would make every program remember where a paste goes while focus moves, and a new `Event` variant breaks every exhaustive match. The wait is bounded, instant for the window's own clipboard

<a id="d382"></a>
### D382: A size that holds text is made of the text's metrics

*2026-12-06*

**Decision.** `Env.text_height(f, lines:)` and `Env.text_width(s, f)` (whole points, never less than the text measures) are what a program writes where a size must hold text (`e.text_height(.Callout, lines: 2) + 30`), read in `with_env`; lib/ui's own defaults that hold text are stated relative to the body font's line (a list's rows a body line and 15 points, a tree's a body line and 11), chosen so the test font's numbers stay; a row of a list still has one height ([[MYLA-1226]]), which a program makes of its content's lines and lays out so it can't overflow

**Rationale.** The carried font (D381) has taller lines and wider characters than the test font every layout was tuned with; constants ate their padding and no test failed. Metrics keep layouts right in any face, and the pinned pictures of the test font stay

<a id="d381"></a>
### D381: The tools carry Fira Code as lib/ui's default face

*2026-12-05*

**Decision.** ([[MYLA-1283]], [[MYLA-1331]]): a subset of Fira Code 6.2's Regular and Bold (`lib/ui/firacode.my`, base-95 literals made by `scripts/gen_ui_font.py` from the release, checked by SHA-256; the OFL with it, the name kept as no Reserved Font Name is declared), the face a program draws with when it names none (`ui.run`, `myla preview`); bold is its real Bold, italic sheared (it has none); code takes its `calt` ligatures through std.font's GSUB; `ui.test` keeps the test font

**Rationale.** The owner's choice (2026-12-05); pictures the same on every machine; 81 KB a face, a UI program's binary +229 KB and its check +1.7 %, a hello world nothing

<a id="d380"></a>
### D380: A shadow stays the exact Gaussian, made cheap by reuse and a cache

*2026-12-04*

**Decision.** ([[MYLA-1218]]). A shadow stays the exact separable Gaussian, its bytes unchanged; it is made cheap by summing only the windows that differ (a window whose inputs, and the one before it, are one value gives the value before it, to the bit; a mask row equal to the one above, and a column across equal to the one before it, are taken whole), by `fill_mask` reusing a row whose coverage and pixels are the row above's and a run of one coverage over pixels all alike, and by lib/ui's painter keeping the blurred mask (`Canvas.shadow_mask`) by outline, blur, offset, scale and canvas size, up to 4 MB

**Rationale.** Each value is the same sum in the same order as before, so no picture moves; a shape with straight edges is mostly such runs, so the work is near its edges and corners; a damaged repaint that touches the card fills the kept mask instead of blurring again

<a id="d379"></a>
### D379: A move inside a list is `xs.copy_within(dst, src, n)`

*2026-12-04*

**Decision.** ([[MYLA-1225]]). A move inside a list is std.list's `xs.copy_within(dst, src, n)` (memmove's order, overlap either way, checked once, failing at the call). Its body is a plain loop, which the interpreter and lists of heap-holding elements run; natively, for elements holding no heap cell, the lowering calls `copy_within_bytes` (as `list.filled` calls `filled_bytes`, [[MYLA-949]]), which moves them with the runtime's `__copy_bytes`. No new primitive, no Stage commit

**Rationale.** Everything it needs (`__copy_bytes`, `__list_addr`) is a primitive every seed knows, so the seed-built stage 1 just runs the loop and the use needs no seed round trip; a fill of a pattern is the first element copied in doubling runs, so one operation serves the scroll, the clear and the fills

<a id="d378"></a>
### D378: The layout keeps sizes across frames by fingerprints

*2026-12-04*

**Decision.** ([[MYLA-1379]]). lib/ui's layout keeps sizes across frames by fingerprints: the matcher writes each resolved view's (`View.fp`: its kind's data a size reads, its modifiers, its children's), the environment carries one of what sizes read of it (`Env.fp`: theme, scale, face, font, line limit), and an answer is kept by both, the axis, the modifiers counted and the proposal; anything a size reads must be in one of them, per-element state never decides a size, and `Engine.keep` false (the memo off) must draw the same, which tests compare scene by scene

**Rationale.** A size is a pure function of those; keyed by element and cleared each frame, the layout measured every element of genbeya_lite's board again at each keystroke (59 M instructions of a 77 M rebuild); kept by fingerprint it measures what changed (6 M). Fingerprints rather than versions: the views are rebuilt every frame and carry closures, so they can't be compared, and nothing tells the framework what the program changed

<a id="d377"></a>
### D377: A program is driven end to end by serving its own model over the preview protocol from its `main`

*2026-12-03*

**Decision.** ([[MYLA-1309]]). `--automation` calls `ui.host.serve` with one entry that makes `ui.preview_with(model, deps, first)`; a test finds elements in the `tree` by role, label and id and waits by asking for it again ([[MYLA-1310]])

**Rationale.** The host already runs the app loop on a headless window and speaks events in and pictures and trees out: the automation server of [[MYLA-1282]] needs no new code in `lib/ui` for one program; what it still lacks is a socket for a program not started by its test, `find` by query and `settle` on the server's side

<a id="d376"></a>
### D376: Where a component decides what its parent must do (the fields judging a move, the editor following a link or h

*2026-12-03*

**Decision.** ([[MYLA-1307]]). aving written its file), it puts the request in a list field of its state, `out`, which the parent drains with `take_out()` after delegating; D369's variants matched around the delegation stay for requests the child doesn't judge (Close, New). Every write of a file goes through the editor component, the fields' changes included, so saving, conflicts and the pane's saved state have one path

**Rationale.** The parent no longer needs to know which of the child's messages carry a request, nor to repeat the child's decision (the workflow's verdict); the list is plain state, tested as a value (`take_out()` in `tests/components_test.my`). Its cost: a child's state holds what is really an event, and a parent that forgets to drain it loses requests silently. The real answer is [[MYLA-1324]]

<a id="d375"></a>
### D375: Split panes, tabs and trees keep their state by element or through a binding; a tab left drops its content's state

*2026-12-03*

**Decision.** ([[MYLA-1305]]): `split(axis:, at:, keep: .Ratio | .Leading | .Trailing) { a; b }` with `.split_position(b)`, the position otherwise kept by the split's element (as D359's offsets); a pane's minimum is its size for a proposal of none; `tabs(selection: b) { tab(value, title) { content } }` builds only the selected tab's content, keyed by its tab, so what the other tabs' elements kept is gone when they are left; `tree(roots, children, key) { row }` is a list whose expansion is a binding's keys (`.expansion(b)`) or the element's, `children` asked only for nodes expanded or shown

**Rationale.** The matcher keeps no element that no view describes, anywhere; keeping hidden tabs alive would be the first such case and would cost what they hold. A program that wants a tab's scroll back keeps it in its model. A tree on a list inherits its laziness, selection and keys; `keep` covers the two ways a window's panes resize (a proportion, a fixed sidebar)

<a id="d374"></a>
### D374: A drag carries an erased payload and a drop is a message

*2026-12-03*

**Decision.** ([[MYLA-1304]]): `.draggable(kind, text)` and `.drop_target(accepts: (DragPayload) -> bool, on_drop: (DragPayload, DropInfo) -> Action)`, the payload a kind and a text as a pasteboard holds (the program encodes an id); looks are functions of `DragState`/`DropState` (D357); a press becomes a drag after 4 points, Escape or a release where nothing accepts changes nothing; lists reorder with `.reorderable(on_move: (key, index) -> Action)` and report an insertion index as targets; the keyboard picks up with Space

**Rationale.** `View` isn't generic (D351) and a source and its target are made apart, so no generic function can erase a typed payload between them; a kind and an id read well and keep the target's rule a plain function of the model. Messages, not callbacks that change state, because closures can't change what they capture (D93)

<a id="d373"></a>
### D373: Shortcuts are views; commands are values

*2026-12-03*

**Decision.** ([[MYLA-1303]]). Shortcuts are views (`.shortcut(chord, action)`, `.commands(list)`), active while placed and enabled, dispatched after the focused control declines the key, innermost first, only the top modal layer's while one is open; chords in std.window's text form with `cmd`/`primary` for the platform's primary modifier

**Rationale.** No window-level registry in the loop: the program's table is a function of its model like its views; the focused control's keys (a field's ctrl+a, arrows, typing) are never stolen

<a id="d372"></a>
### D372: An overlay is a modifier on its anchor, open while a binding is true

*2026-12-03*

**Decision.** ([[MYLA-1303]]). Overlays (popovers, menus, alerts, dialogs, sheets, the command palette, tooltips) are views with a modifier on their anchor: open by a binding to the model, or by the framework's state by element for menus and tooltips; the layout lifts their content to a layer at the end of the display list, placed at the anchor or the window's centre and kept inside it

**Rationale.** The overlay stays a function of the model, its open state the model's where the program cares; a layer at the end of the flat display list is painted last and hit first, so the painter, the damage, hit testing and the semantic tree need no new mechanism

<a id="d371"></a>
### D371: Rich text breaks a paragraph of spans in `lib/ui`

*2026-12-03*

**Decision.** ([[MYLA-1306]]). Rich text breaks a paragraph of spans into lines in `lib/ui`; bold and italic are synthesized while the environment has one face; a Markdown page is rows of measured heights

**Rationale.** std.font lays out one font at one size a call, so `lib/ui/richtext.my` joins the spans' texts, takes std.unicode's line-break opportunities across them, measures each word by the carets of the spans it crosses and puts each line's pieces on one baseline; what std.font would need is [[MYLA-1330]]. The environment carries one face (the test font's bold is in its `.ttc`, no italic is vendored), so bold is struck twice and italic sheared, named so ([[MYLA-1331]]). A page is parsed by a pure function to a small tree, and shown as rows (a block, a table's row, a top-level item) built only while they show and measured when built (`measured_rows`, which a list of measured rows, [[MYLA-1226]], can take over). Proposed

<a id="d370"></a>
### D370: The text editor keeps its text as lines and lays out only what shows

*2026-12-03*

**Decision.** ([[MYLA-1302]]). The text editor keeps its text as lines and its state by element in the scroll views' world; it builds an element for each line shown and lays out only those; its program value is the whole text, compared with what it sent first

**Rationale.** The model of [[Architecture/UI#the-text-editor]]. Lines rather than a piece table or a rope: measured, typing in the middle of 5,000 lines costs about what 50 cost, and what grows with the text is a memory copy (the join the binding needs, the list's copy). The state beside `ScrollState` in `ScrollWorld.text` (`TextWorld`), because that is what the matcher, the layout and the events are lent each frame, so the editor reaches its state as a scroll view does, and the scrolling part is a scroll view's node (the wheel, the bars, moving pixels). The editor's events run before the scroll views' (one line in `Interaction.handle`), so its arrows move the caret. Tab indents; Escape then Tab leaves, as editors do. The program's value is compared with the text sent first: the echo is the same string, one cell natively, so it costs nothing to compare. Proposed

<a id="d369"></a>
### D369: Until components can raise events ([[MYLA-1324]]), a component's requests to its parent are variants of its ow

*2026-12-03*

**Decision.** ([[MYLA-1301]]). n `Msg` that its `update` ignores and the parent matches around the delegation; what a component shows of the parent's data is in its `State`, written by the parent (`refresh()`), and what is the component's own (a selection, a section) the parent reads

**Rationale.** It works with the framework as it is, keeps every component a model that runs alone, and keeps the data in one place (the app owns the tasks); its costs are written down so the second app can decide

<a id="d368"></a>
### D368: A component is a model; its parent wraps its messages and maps its context

*2026-12-03*

**Decision.** ([[MYLA-1300]]). A component is a model: a module with `State`, `Msg` and `impl Model<Msg, D> for State`; its parent keeps the state in a field, wraps the messages in a variant of its own (D319) and gives it `cx.map(wrap)`, a `Context<ChildMsg, D>` posting `wrap(m)` through the parent's context. `ui/app.my` gained `map`, `poster` and `context_with(deps)`

**Rationale.** One message type a component keeps the parent's enum short and the child testable alone (`ui.test(state, ())`, `ui.preview(state, ())`); `map` costs a closure per post and needs no change to `View`, `Action` or the runtime. Worked out in genbeya_lite ([[MYLA-1301]])

<a id="d367"></a>
### D367: Rename refuses rather than guesses

*2026-12-03*

**Decision.** ([[MYLA-1261]]). Rename refuses rather than guesses. Refused with the reason as the message: a declaration of the standard or UI library outside the workspace, a module imported without an alias, a keyword (the soft ones too) or anything but one identifier, `_`, a builtin's name for a top-level declaration and a built-in type's for a type, a name declared twice, a member some file that can reach its type uses through a value of unknown type, and any edit after which a name would mean another declaration (each changed file resolved before and after). A trait's method renames every impl's method that implements it and the calls through them; an impl's method that implements a trait is renamed at the trait (refused at the impl). At an alias only the alias and its uses change. A field pattern written short is spelled out. A `#derive(Json)`/`#derive(Toml)` field's rename changes its key: allowed, documented as a change of behaviour.

**Rationale.** A rename that leaves one use behind or captures one breaks the program, or worse, changes what it does while it still compiles. Renaming the trait's method from an impl would surprise a reader of that impl; the trait is where the name is decided. A JSON key is data, not a name in the program: a refusal would block the common case.

<a id="d366"></a>
### D366: The language server answers by resolution across files

*2026-12-03*

**Decision.** ([[MYLA-1260]]). The language server answers by resolution across files: references (and rename) read an index of what every workspace file's identifiers resolve to, a declaration being its file and its name token's start; a use that resolves to nothing is no reference of anything, and in a document that parses, definition and hover answer nothing where nothing resolves. The lookup by name stays only for a document that doesn't parse (MYLA-51).

**Rationale.** Two modules' `update` (or `new`, `Msg`, `main`) were one; the first declaration of a name in sorted file order was a guess. LSP has no "possible reference": a guess shown as a reference is wrong, and a rename built on it breaks programs.

<a id="d365"></a>
### D365: The preview protocol, version 1

*2026-12-03*

**Decision.** ([[MYLA-1264]]): `myla preview file.my --list` prints a file's previews as a JSON array (`name`, `title`, `line` and `column` of the attribute, `width`, `height`, `scale` or `null`, `kind` `view` or `model`) from the check alone; `myla preview file.my [--only name] [--font path]` builds the file with a generated main into the run cache (its own entry) and serves one preview on its standard streams, a JSON object a line. In: `pointer` (`move`/`down`/`up`, points, std.window's button names), `scroll` (points, notches), `key` (std.window's key names and modifier text form; without `down` a press and release), `text`, `resize` (points and a scale), `theme`, `tree`, `redraw`, `quit`; lines before the first frame count for it. Out: `hello` once, a `frame` after each frame that painted (the union of its damage as a PNG in base64, numbers in pixels), `tree` on request, `error` with an absolute file, line and column, after which the process ends with 1; it ends with 0 on `quit` or the input's end, and the built program ends within a second of `myla preview`. The font is `--font`'s, else the system's default family

**Rationale.** The panel needs only stdio and PNG, which a webview draws; the damage keeps a toggle's frame under 2 KB; the same commands and answers are the automation server's core. A version number leaves room for raw pixels through a second pipe if encoding ever shows up

<a id="d364"></a>
### D364: `#preview` marks a preview

*2026-12-03*

**Decision.** ([[MYLA-1263]]): `#preview`, `#preview("Title", width: w, height: h, scale: k)` on a function without parameters, neither generic nor async, whose result is lib/ui's `View` or `Preview` (by the type, not its spelling); anything else is a type error at the attribute. Its arguments are literals read without running anything: a title first, then `width:` and `height:` (whole points) and `scale:`, above 0, each once; they come before a `Preview`'s own `.size` and `.scale`, and 320×240 at scale 1 without either. An attribute's parentheses take named arguments in the grammar; only `#preview` accepts them. Only the entry file's previews count (as its `#test` cases and `#main`, D362); the other commands check the attribute and ignore it, and the function stays an ordinary function. `ui.Preview` is a model and its dependencies erased into an async closure run with a host's session (commands in, frames and trees out); `ui.preview_view(v)` hosts a plain view in a model that does nothing

**Rationale.** The owner chose an attribute over a naming convention (2026-12-03); one attribute is checked by the compiler, listed without a build, and can't be mistaken for an ordinary function. Erasing the model in a closure keeps the host non-generic; a session instead of a window because values are copied into closures (D93)

<a id="d363"></a>
### D363: A variant as a function value has its own function type in a generic call

*2026-12-03*

**Decision.** ([[MYLA-1192]], extending D319): where a generic function's, method's, struct literal's or variant constructor's parameter is a function type of as many parameters as the variant's payload, and the arguments before it leave that type open, `E.V`, `.V` (its enum the function type's known result) and `Some`/`Ok`/`Err` are the function `(payload) -> E` and solve the type parameters as a named function does: `sender(Msg.Progress)` for `sender<T>(f: (T) -> Msg)`, `xs.map(Msg.Progress)`, `cx.sender(.Found)`. A generic enum's type arguments come from what the parameter's type knows (`apply(1, Some)` with `apply<T, U>(x: T, f: (T) -> U)` is `Option<int>`); what it leaves open is `cannot infer type argument(s) E for 'Result.Ok' as a function: the '(int32) -> U' expected here leaves them open; write a lambda with its parameter's type, or give the call its type arguments`, at the variant. Where no function type is expected (a bare `T`) it stays D319's error

**Rationale.** D319's reading of a variant as "the lambda that calls it" needed a known function type, so the one place where a variant reads best, handing a message's constructor to a generic helper (`cx.sender(Msg.Progress)`), needed `<int>` or a lambda. A named function already solves type parameters by its type; a variant's payload is that type. Arguments still solve left to right, as for lambdas (MYLA-356)

<a id="d362"></a>
### D362: Only the entry file's entry point is the program's

*2026-12-03*

**Decision.** ([[MYLA-1191]], refining D10, beside MYLA-360): in a module the program imports, a `#main` function, or one named `main`, is an ordinary function (callable where it is `pub`); `check`, `interp`, `build`/`run`, `test` (interpreted and native) and the language server read the entry point from the file they were given only. A file with no entry point of its own has none, whatever it imports. The attribute's own errors in an imported module (`'#main' takes no arguments`, a generic `#main`) are reported when that module is the entry

**Rationale.** As an imported module's `#test` cases aren't the program's (MYLA-360): a module that runs on its own (an example, a tool with a `#main`) can be imported for its functions without its entry point colliding with the importer's

<a id="d361"></a>
### D361: A window's waker

*2026-12-03*

**Decision.** ([[MYLA-1190]]). A window's waker (MYLA-1190): `w.waker()` gives a `Waker`, a handle any task or actor may keep; `wk.wake()` (synchronous) makes the window's waiting or next `next_event` return `Event.Wake`. Wakes coalesce (never more `Wake`s than `wake()`s, none without one, none lost); a `Wake` comes after events already there and a due frame. Built on `task.Notifier`'s `notify_all` and a listener's generation, the backend's wait a child task that notifies the same notifier: no primitive. lib/ui's senders, jobs and actions wake the UI loop, which sleeps until an event or a wake

**Rationale.** The UI loop has to sleep until a window event or a message; no new primitive, and a wake between looking and waiting is not lost

<a id="d360"></a>
### D360: A list keeps its items and two closures and builds only the rows shown

*2026-12-03*

**Decision.** ([[MYLA-1187]]). `list(items, key, row)` keeps its items and two closures (`key_at`, `row_at`), not views. The matcher builds only the rows shown plus a margin of 2, keyed by `f"{key(item)}"`, at one row height. Selection is by key text through `Binding<str>` or `Binding<[str]>`.

**Rationale.** A list's cost must not grow with its length: 100,000 items keep the same 81 elements alive as 1,000

<a id="d359"></a>
### D359: A scroll view's offset is interaction state kept by element, and scrolling moves pixels

*2026-12-03*

**Decision.** ([[MYLA-1187]]). A scroll view's offset is interaction state kept by element (`ScrollWorld` in the `Interaction`, lent to the matcher and the layout each rebuild), clamped and rounded to device pixels. A frame where only an offset moved by whole pixels over a plain background moves the pixels (`Canvas.scroll`) and paints the strip that comes in.

**Rationale.** The offset is not the program's state unless it asks; moving pixels costs about a third less than painting the view

<a id="d358"></a>
### D358: The text field's model

*2026-12-03*

**Decision.** ([[MYLA-1186]]). The text field's model: byte offsets snapped to grapheme-cluster stops, an anchor and a caret (a selection is their range), the caret blinking 530 ms on the frame clock through the runtime's wake/tick (reset by every edit or move), the model's value replacing the field's text only when it differs from both the last given and the edited value, and a secure field drawing a dot per cluster and moving by clusters only.

**Rationale.** Carets at grapheme clusters as std.font lays them out (D341); a blink a test can advance

<a id="d357"></a>
### D357: A control's style is a function of its state

*2026-12-03*

**Decision.** ([[MYLA-1186]]). A control's style is a function of its own state struct (`(ToggleState) -> View`, ...), all of them carried in one `Styles` value in `Env` and changed down the tree by `Mod.Style`; the defaults are written with the public API; a focusable control always keeps room for its focus ring so focus doesn't move the layout.

**Rationale.** [[Project/GUI-plan/Styling]]: a program can read a built-in style and write its own with the same API

<a id="d356"></a>
### D356: `let _ = e` binds nothing

*2026-12-03*

**Decision.** it evaluates `e` and drops its value, and may be written any number of times in one block, as D322's way to drop a `Result` on purpose; `var _` the same. `_` was already never readable (a call's placeholder, D104)

**Rationale.** MYLA-1010: D322 names `let _ = …` as the idiom, but a second one in a block was `'_' is already declared in this scope`; Rust's `let _ = …` and Swift's `_ = …` repeat freely

<a id="d355"></a>
### D355: The test driver runs a model without a window and without real time

*2026-12-02*

**Decision.** ([[MYLA-1185]]). The test driver runs a model without a window and without real time: actions apply their messages at once, jobs run only in `settle()`, pictures are compared exactly and natively against committed PNGs (`MYLA_PIN_PICTURES=1` accepts)

**Rationale.** Tests that neither sleep nor need a display, with the same bytes on every target ([[Project/GUI-plan/Testing-and-automation]])

<a id="d354"></a>
### D354: The app loop is a model with messages, owned by one UI task

*2026-12-02*

**Decision.** ([[MYLA-1184]]). The app loop: a model with messages (`Model<M, D>`: `update(var self, msg, cx) -> [Job]`, `body(self, cx) -> View`); one UI task owns the model and reads the window; one inbox takes messages from actions, senders and jobs; jobs run in a task group, keyed ones cancel their predecessor; dependencies are a value beside the model (`cx.deps`)

**Rationale.** The owner, 2026-12-02: message based first, state local to a view later; closures can not change what they capture (D93), so changes go through messages

<a id="d353"></a>
### D353: An element's identity is its key, else its position among the unkeyed siblings of its kind

*2026-12-02*

**Decision.** ([[MYLA-1183]]). Identity: a child with a key is the last frame's child with that key and kind; one without is the unkeyed child at the same position among the unkeyed siblings, if the same kind; else a new element. What an element keeps is stored by its number, not in the views

**Rationale.** What an element keeps (focus, a caret, a scroll offset) has to follow it through a rebuild without the program naming every view

<a id="d352"></a>
### D352: Layout is SwiftUI's propose, answer and place, in whole points at the API

*2026-12-02*

**Decision.** ([[MYLA-1182]]). Layout is SwiftUI's propose/answer/place with `Proposal { width, height: Option<float> }`; points are whole (`int`) at the API (`padding(8)`, `frame(width: 120)`, `INFINITY` as a maximum) and `float` inside; boxes snapped to device pixels; spacers are offered space after every other child

**Rationale.** The protocol programs written for SwiftUI expect; whole points and pixel snapping keep pictures the same bytes on every target

<a id="d351"></a>
### D351: A view is one non-generic `View` struct

*2026-12-02*

**Decision.** ([[MYLA-1182]]). One non-generic `View` struct (a `Kind` enum with children as `[View]`, a list of `Mod`s in the order applied, attributes); actions erased as `Action { fire: async () -> () }` closures that post to the UI task's inbox

**Rationale.** A generic type per modifier, as SwiftUI has, runs into [[MYLA-624]] and needs trait objects Myla lacks; one type keeps a tree comparable and printable

<a id="d350"></a>
### D350: The UI framework is a second library under the library root, `ui/` beside `std/`, without std's privileges

*2026-12-02*

**Decision.** ([[MYLA-1181]], D314, D255). (1) The library root (`--stdlib`, MYLA_STDLIB or the copy the tools carry) holds `ui/` beside `std/`; an import of `std.…` resolves there only, one of `ui.…` as part (3) says; a relative import inside `lib/ui` and an absolute `ui.…` reach one module. (2) A module of `ui` is a program's module: read and checked whole (D179 (3)), with the implicit modules, a raw-memory primitive an error in it also as the entry file, other primitives warning. (3) Only `std` is reserved (D255): an import of `ui.…` is looked up as any other, in the program's root, then its packages, then the library root, each for the whole path, so that a program's own `ui/views.my` is `ui.views` while `ui.app` stays the library's; a program's own `ui/` folder or `ui.my` and a package named `ui` (`--package`, the manifest, `myla new ui`) are allowed. A program's module with the full name of a library module is the one the program's imports reach, a module of the program like any other; the library's modules import each other relatively, so both are in one program as two modules (`ui$$view` beside the library's `ui$view`), and an error at a name the program's module lacks carries a note saying where the library has it (revised 2026-12-03, the owner: a file or folder called `ui` is common, and refusing it is friction). (4) The tools carry every `.my` file of `ui/` as text, read only when imported; no parse is carried, as the carried parse is the lazy one std's modules are read with (whether to carry one: [[MYLA-1205]]); files of `ui/` other than modules stay on disk. (5) A target's copies are listed by their path under the root (`std/path`), so a module of `ui` gets one by a line `ui/<name>`

**Rationale.** One root and one rule keep `import ui.app` as plain as `import std.task` with nothing to fetch, and the program, the editor and the project tool find it where they find std. The privileges stay std's because only std talks to the system (D314); only `std` stays a reserved name, since `ui` has no privilege a program's own module could be taken to have. A parse carried for a module read whole would need the loader to read every body from it, and nothing measures yet what lexing `ui` costs

<a id="d349"></a>
### D349: `myla run` builds the program and runs it; `myla interp` interprets it

*2026-12-02*

**Decision.** ([[MYLA-1180]]). `myla run <file> [args]` (and a project's `myla run`) builds as `myla build --checked` does, so that integer overflow traps as under the interpreter, into a cache, and runs the program with the arguments (its `args()[0]` the file as written), this process's standard streams and its exit status; a terminal's Ctrl-C reaches the program, and a program a signal ended ends `myla` with that signal. The cache is `$XDG_CACHE_HOME/myla/run` (else `~/.cache/myla/run`; `%LOCALAPPDATA%\myla\run` on Windows; the temporary directory's `myla-cache/run` without them), a project's `build/run`; an entry per program keyed by the working directory, the file, `--stdlib`, `--root`, `--package` and the target, valid while the tool (its path, size and time) and every source file (by a hash of its text) are unchanged; it keeps its 32 newest entries. A failed build leaves no program a run would take. Where the assembler or linker isn't on PATH, `myla run` says so in a line on stderr and interprets. `myla interp` is the interpreter `myla run` was (`MYLA_SCHED`, `MYLA_TIME`); `myla test` is unchanged, and the REPL and the playground interpret.

**Rationale.** The owner, 2026-12-02: `myla run` as a shorthand for `myla build -o x x.my && ./x`, with another subcommand for the interpreter; a GUI program interpreted paints thousands of times slower than built ([[MYLA-1180]])

<a id="d348"></a>
### D348: std.term keeps its own character widths until strings are Unicode throughout

*2026-12-02*

**Decision.** ([[MYLA-1070]], [[MYLA-983]]): `std.term.char_width` and `width` stay the hand list of ranges they are, and `std.unicode.char_width` and `width` are the ones that follow the Unicode data; a program that needs the right width of every character calls std.unicode's

**Rationale.** The owner's decision (2026-12-02): Myla will at some point move away from byte-based strings to Unicode characters everywhere, and std.term's widths are settled with that, not before. The two agree except on 11,054 scalars (Hangul vowels and final consonants, combining marks outside U+0300 to U+036F, emoji outside U+1F300 to U+1F64F), where std.unicode is right; making std.term right now would cost every program that imports it 41 KB and half its speed per character (importing std.unicode) or a second generated table (6 KB, slower on mixed text), measured on [[MYLA-1070]]

<a id="d346"></a>
### D346: The builtins are one table

*2026-12-02*

**Decision.** (`selfhost/builtins.my`): a builtin's name maps to a code, and what kind of builtin it is (family, method, std-only, lowered as std.rt's function) is a function of that code; the checker builds the map once and the interpreter and the code generator share it. Each builtin's typing and its two implementations stay code of their own runner, reached by the code or the name within it.

**Rationale.** The owner's acceptance of round 8's proposal (2026-12-02), built before it was accepted. A new builtin or primitive was a line in up to six lists of names (2.79 on average) that had to agree, and the checker's `is_builtin_func` walked 155 strings for every name it asked about; signatures can't be data without a second type language, and the messages are pinned

<a id="d345"></a>
### D345: The page's loop: the browsers' promise integration first, a host-driven export once wasm modules have exports, a worker on a shared buffer only with cross-origin isolation

*2026-12-02*

**Decision.** ([[MYLA-1107]])

**Rationale.** The owner's acceptance of round 8's proposal (2026-12-02), built before it was accepted. Proposed by round 8's wave 2 (lane V), and the recommendation was accepted. Measured under Node: an export 0.8 to 1.0 µs an event, promise integration 0.9 to 1.1 µs, a worker 22 to 24 µs and 0.2 to 0.3 ms to copy a 960×640 frame; promise integration needs host code only but isn't in every browser, the export needs [[MYLA-241]]'s wasm part, the worker headers GitHub Pages doesn't send

<a id="d344"></a>
### D344: std.window in a page talks to its host through imports of a module of its own, `myla_window`

*2026-12-02*

**Decision.** ([[MYLA-1107]]): `size`, `present` of a rectangle of RGBA, `take` of events as four i32 words, `title`, `frame`, the same whichever way the loop is driven; under Node a fake canvas serves them for the suites

**Rationale.** The owner's acceptance of round 8's proposal (2026-12-02), built before it was accepted. Proposed by round 8's wave 2 (lane V). The canvas's `ImageData` is std.draw's RGBA, so `present` copies nothing but the rectangle; the imports don't depend on D345's choice

<a id="d343"></a>
### D343: A window on Windows belongs to a thread of the runtime's

*2026-12-02*

**Decision.** ([[MYLA-1106]]) that creates it and runs its message loop; its window procedure is a routine of the runtime's that records the messages in a ring of the window's and sets an event, which std.window waits for through the poller's watch of a waitable handle; `present` copies BGRX into the window's picture under a lock and invalidates it, the window's thread painting it

**Rationale.** The owner's acceptance of round 8's proposal (2026-12-02), built before it was accepted. Proposed by round 8's wave 2 (lane V). Windows delivers a window's messages to the thread that made it, and tasks move between workers; a thread of the platform layer's leaves the scheduler as it is, as the console control handler does (D230, D244). Its end-to-end test passed on CI's Windows runner

<a id="d342"></a>
### D342: A float32 prints the nearest of the decimals with the fewest digits that read back as it

*2026-12-02*

**Decision.** ([[MYLA-1080]], refining D155 and D334), as a float64 does: Schubfach's digits for the float32 (std.num's `shortest_digits32`), unless a decimal of no more digits rounds, as a float64, to a float32 midpoint around it; then the search that reads candidates back

**Rationale.** The owner's acceptance of round 8's proposal (2026-12-02), built before it was accepted. Proposed by round 8's wave 2 (lane L3). Of all 2^31 positive float32s two take the second path, and three printed a unit off the nearest before

<a id="d341"></a>
### D341: std.font lays text out by std.unicode

*2026-12-02*

**Decision.** ([[MYLA-1050]]): caret stops at extended grapheme clusters (UAX #29) and line breaks at UAX #14's opportunities, always, not as an option; a layout that doesn't wrap and ASCII text skip the parts they don't need

**Rationale.** The owner's acceptance of round 8's proposal (2026-12-02), built before it was accepted. Proposed by round 8's wave 2 (lane L3). It costs about 55 KB of tables in a binary that lays text out, a few milliseconds of `myla check` and a third more time for a wrapped layout; an option would leave the default wrong for every text that isn't ASCII

<a id="d338"></a>
### D338: The first failure is a test case's verdict on every runner

*2026-12-02*

**Decision.** interpreted, a failed case still unwinds its deferred blocks (D162), and one that fails then is named beside a failing verdict (`; deferred block: runtime error: …`), never instead of it; a case that expected the first failure passes. Natively the first failure ends the case's child, so no deferred block runs

**Rationale.** The owner's acceptance of round 8's proposal (2026-12-02), built before it was accepted. R8-3: the interpreter reported the deferred block's failure as the verdict, so `[panic("first")]` passed natively and failed interpreted, against D191's one verdict. The review's recommended rule; a later failure is still shown where the case fails anyway

<a id="d337"></a>
### D337: Myla owns its keyword list

*2026-12-02*

**Decision.** ([[MYLA-583]]). The reserved words are `@keywords` in [[grammar/myla.ebnf]]; `keywords()`, `keyword_kind` and `TokenKind` in [[selfhost/tokens.my]] name the same words, and `soft_keywords()` the words of `@soft`, checked in both directions by the grammar tool (it refuses to generate otherwise) and `test_grammar`. A word becomes a hard keyword by a change there on purpose; the cost (every program that uses it as a name stops parsing) is weighed on its task, and a word that can't bear it is soft, an identifier the parser recognises in place (`defer`, D135)

**Rationale.** The owner's acceptance of round 8's proposal (2026-12-02), built before it was accepted. The list was pinned to the retired Python lexer's (D101) by a frozen recording that can no longer change, so no word could ever become a keyword. One reference in the repository, the grammar description every editor grammar is generated from, keeps the lexer, the tree-sitter and TextMate grammars and the language server's completion in step

<a id="d334"></a>
### D334: A float's shortest digits are the nearest of them

*2026-12-02*

**Decision.** ([[MYLA-910]], [[MYLA-911]]; refining D155): of the decimals with the fewest significant digits that read back as a float64, `print` writes the one nearest its exact value, the one with an even last digit when two are as near, as Python's repr, Ryū and Schubfach do; a float32's stay the fewest that read back as it (D155's reading: as a float64, then rounded)

**Rationale.** The owner's acceptance of round 8's proposal (2026-12-02), built before it was accepted. D155 said "the fewest digits", which two decimals can be for some subnormals; the old search wrote the first that read back (`3.800032974362634e-309`, 0.77 of a unit off, where repr writes `…635e-309`, 0.23). Schubfach gives the nearest by construction, without reading any back, so the digits are those of every other language's shortest printing

<a id="d333"></a>
### D333: Generated tables of `lib/std/` are `str` constants of digits in base 95

*2026-12-02*

**Decision.** ([[MYLA-983]], D258): the byte `32 + digit`, `"` and `\` escaped, looked up by index (a trie) or by binary search, not functions that return list literals. A module with such tables is imported, never implicit, so a program that doesn't use it doesn't carry them

**Rationale.** The owner's acceptance of round 8's proposal (2026-12-02), built before it was accepted. Proposed by round 8's lane U. A list literal is built at every call; measured for std.unicode: check 2.6 times slower, binary 3.4 times larger, a lookup 45 times slower interpreted and 900 times natively

<a id="d328"></a>
### D328: `std.window`'s `Window` is a struct the program owns, with `var self` methods; `next_event` is the only async one

*2026-12-02*

**Decision.** ([[MYLA-985]]). Its `Key` is its own enum with `term_key` to std.term's; a frame is asked for (`request_frame`) and comes as an event with the injected clock's time; the headless backend is chosen by `headless(…)` or by `MYLA_WINDOW=headless` at `open`

**Rationale.** The owner's acceptance of round 8's proposal (2026-12-02), built before it was accepted. An actor would make `present` and every setter async and can't implement a trait; a window's keys have releases and separate modifiers, which std.term's can't hold; frames on request let an idle program sleep and a test count them; an environment variable lets the same program run headless in a suite

<a id="d326"></a>
### D326: `std.task`'s task group

*2026-12-02*

**Decision.** ([[MYLA-992]]): `task.group(body)` runs `body` with a handle `Group<T>` that spawns (`spawn`), cancels (`cancel`, `cancel_all`) and collects (`next`, `wait`) tasks while it runs; the group ends when `body` returns and waits for its tasks then (structured, D89). A cancel is D96's request; a task cancelled still gives its result. Options: a limit on tasks running at once, and dropping the results

**Rationale.** The owner's acceptance of round 8's proposal (2026-12-02), built before it was accepted. Proposed by round 8's lane T. Written in Myla over an actor, notifiers and `async let`, with no new primitive. Children were fixed in the source (`async let`), a list known up front (`task.all`, `task.pool`) or a fixed number of slots (`task.workers`); a UI and a server start and cancel tasks one by one ([[Project/GUI-plan/Concurrency]])

<a id="d323"></a>
### D323: A list or a map can't implement `Format`

*2026-12-02*

**Decision.** ([[MYLA-1100]], option A1 of [[Project/Proposals/Generic-bodies-and-bounds]]): `impl Format for [int]`, `impl<V> Format for [str: V]` are the type error `a list can't implement 'Format': a list isn't printed through an impl; build its text from its elements`. Tuples and function types take no impls already

**Rationale.** The owner's acceptance of round 8's proposal (2026-12-02), built before it was accepted. A list or a map is never printed nor put in a hole, so the impl was accepted and ignored; through a `T: Format` bound it reached the runners, which couldn't call it: `ERR: VList()` printed with status 0 interpreted, an internal error natively. Nothing in the repository used it; honouring it (A2) would need a branch in each runner and the harness's repr for a form nothing asks for

<a id="d322"></a>
### D322: A dropped `Result` is a warning

*2026-12-02*

**Decision.** an expression statement whose value is a `Result` (`write(1, s)`, `fs.remove_file(p)`) gives `warning[unused_result]: this 'Result' is dropped: an error would go unnoticed`, with the help `match it, pass it on with '?', or write 'let _ = …' to drop it on purpose`; `#allow(unused_result)` silences it on a function or impl, as `#allow(primitive)` does (D161). An `Option` or another value stays silent

**Rationale.** The owner's acceptance of round 8's proposal (2026-12-02), built before it was accepted. MYLA-718: `write(1, asm)` compiled without a word and a full disk passed for a compile. Rust's `#[must_use]` on `Result` and Swift's unused-result warning do the same; Myla has no attribute on types to choose, and `Result` is the one type whose dropping loses an error. A warning, not an error, so existing programs still build; `let _ = …` is already the idiom (`lib/std/imgproc.my`). Follow-up: [[MYLA-1010]]

<a id="d321"></a>
### D321: A call's trailing block, step 2: a collecting block

*2026-12-02*

**Decision.** ([[MYLA-990]], with D320): where the block's parameter is a list `[T]`, each expression statement of type `T` is added to the list in order, one of type `[T]` adds its elements, one without a value stays a statement, any other value is an error (`a statement of a block collecting '[int32]' gives a 'str'`); `let`, `var`, assignments, `if`, `for`, `while` and `match` (`if let` and `let`-else, which are matches, too) are ordinary statements whose blocks collect. `return` and `become` are errors inside it (it gives the list, it is no function's body), so the rule that every path of a value-returning function returns is untouched; `?`, `await` and a `break` to a loop around it can't leave it either. A `defer` inside runs when its block ends, as anywhere. The block reads the variables around it by value (D93) and can't assign them.

**Rationale.** The owner's acceptance of round 8's proposal (2026-12-02), built before it was accepted. The GUI plan's tier 2 (`vstack(spacing: 8) { … }` with `text("a")` and `if c { text("b") }` inside): a container's children as statements, with no brackets and commas, and `if`/`for` as statements rather than the list literal's forms of [[MYLA-988]]. One rule, "collect into the list", not Swift's result builders. The checker makes the block the call of a lambda that builds the list (`%list.push(x)` or `.extend(x)` once each statement's type is known), so the interpreter and the backends see an ordinary call of a lambda; being a lambda's body is also what gives the block D93's capture rule and keeps `return` from leaving the enclosing function silently, which is why it is refused.

<a id="d320"></a>
### D320: A call's trailing block, step 1: a lambda

*2026-12-02*

**Decision.** ([[MYLA-990]]): a block on the line of a call's `)` (or of a name alone, `twice { 3 }`) is the call's last argument, given to its last parameter (defaults before it filled). Where that parameter has a function type the block is a lambda: a block that is one expression is its value (`twice() { k + 1 }` is `twice(() => k + 1)`), any other block its body (`return` for a value); an async function type makes it async (`task.timeout(500) { await f() }`); a function type with parameters takes a block that is one lambda, which names them (`each(xs) { (x) => … }`). Not in the head of an `if`, `while`, `for` or `match`, nor in a guard (parentheses there, as for a struct literal); after a name alone, `{ }` and `{ name: …` stay a struct literal, after a `)` any block is the trailing one. Errors: a block whose parameter isn't a function, a block for a function with parameters that doesn't name them, a block after a builtin.

**Rationale.** The owner's acceptance of round 8's proposal (2026-12-02), built before it was accepted. The GUI plan's tier 2, which the owner asked for on 2026-12-01 (`button("Save") { … }`, `task.timeout(500) { … }`). A one-expression block as the lambda's value keeps the common short callback (`{ await fetch(url) }`) free of a `return`, which matches how a match arm's block gives its last expression. The checker, which knows the parameter's type, makes the lambda (`fill_in` puts it in place), so the interpreter and the backends see an ordinary call; nothing reaches them that they didn't see before.

<a id="d319"></a>
### D319: A variant with a payload is a function value where a function type is expected

*2026-12-02*

**Decision.** ([[MYLA-991]]): named without arguments (`Msg.Rename`, the implicit `.Rename` of D318, the prelude's `Some`, `Ok`, `Err`) where the context expects a function type with as many parameters as the payload has values (an argument, an annotated `let` or `var`, a struct literal's field), it is the function that builds the variant, `(s) => Msg.Rename(s)`; a generic enum's type arguments come from the function type (`Some` as `(int) -> Option<int>`), the implicit form's enum from its result. Elsewhere it stays the error `variant 'Msg.Rename' takes 1 argument(s)`, now with a help that says where it is a value.

**Rationale.** The owner's acceptance of round 8's proposal (2026-12-02), built before it was accepted. The GUI plan's probes: message constructors are passed to bindings everywhere (`ui.send_text(Msg.Rename)`), Swift, Rust and Haskell allow it. The checker puts a lambda in the variant's place (`fill_in`), so the backends need no adapter of their own: the lowering's existing lambda path does it. Only where a function type is expected, so `let f = Msg.Rename` doesn't pick a type silently.

<a id="d318"></a>
### D318: A variant by its name alone where its enum is expected

*2026-12-02*

**Decision.** ([[MYLA-989]]): where an expression starts, `.Name` and `.Name(args)` are a variant of the enum the context expects: a parameter's type (a default's too), an annotated `let` or `var`, a struct literal's field, a `return`, an assignment's target, a list's element type, the other operand of `==` and `!=` (on either side), and a branch's value of an `if` or `match` whose other branch says the type. A generic enum takes its type arguments from the expected type (`.Some(3)` for an `Option<int>`). Without an expected enum it is an error (`'.Title' is a variant of the enum its context expects, but none is expected here`) whose help writes the qualified form when one enum alone has a variant of that name. A `.` that starts a line is never one: there it continues the line before (D315, [[MYLA-589]]), and on a block's first line, which D315 leaves a statement of its own, a statement that starts with it is a parse error; on one line a block's value may be one (`if c { .Body } else { .Sized(2) }`). A trait's function without `self` isn't reached this way.

**Rationale.** The owner's acceptance of round 8's proposal (2026-12-02), built before it was accepted. The GUI plan's tier 1c, accepted by the owner on 2026-12-01; patterns have had `.V` since the start, and this is its other half (Swift's implicit member expression, restricted to enums). The checker only names the enum the context gives (`fill_in` renames the marker), so the interpreter and the backends see `E.V` and nothing else changes.

<a id="d317"></a>
### D317: Named arguments

*2026-12-02*

**Decision.** ([[MYLA-987]], extending D136): a call's argument may be `name: value`, the name its parameter's (no separate labels). Positional arguments come first, named ones after them in any order; a parameter with a default may be left out wherever the arguments after it are named (D136's declaration rule, defaults on trailing parameters only, stays). The call stands for the positional call with every argument in its parameter's place, the defaults it leaves out included, and **its arguments are evaluated in that order**, not the written one. A method of a concrete type is called with its own declaration's names, one reached through a type parameter's bound with the trait's; a function value, a variant, a builtin (`xs.push(v)`) and a partial application take their arguments by position, and so do `#test` cases. Errors: a name the callee has no parameter of (with a near name suggested), an argument given twice, a positional argument after a named one, a parameter without a default that no argument gives.

**Rationale.** The owner's acceptance of round 8's proposal (2026-12-02), built before it was accepted. The GUI plan's tier 1a ([[Project/GUI-plan/Syntax-with-grammar-change]]), accepted by the owner on 2026-12-01: a framework function's shape (`slider(v, to: 100.0, step: 1.0)`) depends on it, so it comes before the API is published. Evaluation in parameter order is the simplest rule the encoding gives: the checker rewrites the call where it fills defaults (`fill_in`), so the interpreter and every backend see an ordinary positional call; the written order would need a temporary per argument, which Myla has no expression for (no block expressions). Swift requires the declared order anyway; Kotlin and Python evaluate in written order, which a later decision can adopt without changing what a program means unless its arguments have effects.

<a id="d316"></a>
### D316: `if` and `for` as elements of a list literal

*2026-12-02*

**Decision.** ([[MYLA-988]]). In a list literal an element may be an `if` without a final `else` (its branch's value when a branch holds, `else if` arms included; no element when none does) or a `for` (its block's value once a turn). Each block ends with its value after any statements, as a match arm's block does; that value may itself be an `if` without a final `else` (a filter), never a `for` (a value is one element, never spread). An `if` with a final `else` stays the value it is. `if let`, `while` and `match` aren't such elements (`match` stays an ordinary value), nor is anything in a map literal. The parser rewrites the literal into a `match () { _ => { var %list = …; pushes; %list } }`, so `?`, `await` and `return` inside an element act as in the function around it; the checker types the list itself (since [[MYLA-996]], round 8's wave 2): the element type comes from every element as a literal's does (MYLA-401), a type expected of the list reaches its elements (`let b: [uint8] = [1, if c { 2 }]`), a list of only `for`s may use `?` and `await`, and no witness is parsed

**Rationale.** The owner's acceptance of round 8's proposal (2026-12-02), built before it was accepted. Tier 1b of the GUI plan ([[Project/GUI-plan/Syntax-with-grammar-change]]): a view's children written as one literal. The rewrite into existing nodes leaves the checker, the interpreter, the lowering and the three back ends untouched (and the files of the lanes working on them); the `match` block, unlike an immediately called lambda, keeps `?`, `await` and `return`. The filter tail is the same rule as the `if` element, applied to a block's value, and makes `[for x in xs { if p(x) { x } }]` the comprehension one expects

<a id="d315"></a>
### D315: Long statements over several lines without parentheses

*2026-12-02*

**Decision.** (extends D104 (3), [[MYLA-589]]). A line break doesn't end a statement (1) before a line that starts with `.` and a name or a tuple's index (`xs⏎ .map(f)⏎ .len()`, `pair⏎ .1`), unless that line starts a match arm: the name, maybe a payload in parentheses, then `=>`, or a `|` or `if` with a `=>` later on the line (`.Red => 1`, `.Rect(w, h) => …`, `.A | .B => …`, `.Some(x) if c => …`); (2) before a line that starts with a binary operator that can't begin an expression: `+ * / % && || == != < <= << > >= >> & | ^ |>` and `as`, not `-`, `!`, `(`, `[`, `..` nor a compound assignment (`+=`); (3) after a line that ends with `=`, `=>`, `->` or a `,` outside brackets (`let x =⏎ long()`, `(x) =>⏎ body`, `fun f() ->⏎ int`, `return a,⏎ b`, `from m import a,⏎ b`). Blank lines and comments may stand between the two lines. A line after `{` or `;` starts a statement; a held line that starts with a statement's or declaration's keyword (after a trailing `,` also `async` or an attribute) gets its line break back. A line `- 2` stays a statement of its own (a warning for it after a line that could go on: [[MYLA-994]])

**Rationale.** The owner's acceptance of round 8's proposal (2026-12-02), built before it was accepted. The owner asked for long statements without the parentheses the method chains needed, the GUI plan's modifier chains most of all (tier 1d). The rules are Swift's and Kotlin's; each of them gives a line break that was a parse error before a meaning, so no program changes: the trees of every `.my` file of the repository and every `myla` block of its pages are the same as before (1,244 sources). Leading `-` stays as it was because `- 2` is a statement today; a tuple's index is allowed as a field is, so that the rule reads "a line that starts with `.`"; the match-arm rule looks only at the line's own tokens, so the lexer decides alone

<a id="d314"></a>
### D314: The window layer is a std module

*2026-12-01*

**Decision.** ([[MYLA-985]], [[MYLA-986]], [[Project/GUI-plan]]; changing D313 (1)'s "displays, windows and the GUI stay out"): `std.window` holds windows, their events and a surface to show an `Image8` on, with a backend per target (X11 first, over [[MYLA-984]]'s Unix sockets) and a headless one. The declarative framework above it, and its widgets, stay outside std for now

**Rationale.** The owner's decision (2026-12-01). A window layer talks to the system: sockets and shared memory on Linux, `user32` and a callback on Windows, a host's imports on wasm, which only std may reach (the raw-memory primitives are an error outside it), and each target's copy is chosen by the loader as the platform modules are (D306). It is to drawing what std.term is to text: the place the pixels of std.draw (D313) go. The framework needs none of that, changes fastest, and isn't the only thing a window is for (a game, a plot, an image viewer)

## November 2026

<a id="d313"></a>
### D313: Images, vision and fonts go into std

*2026-11-24*

**Decision.** *(1)'s "windows stay out" changed by D314: the window layer is `std.window`.* ([[MYLA-956]], [[Project/Standard-library-roadmap/Images-vision-and-fonts]]). (1) Image codecs, image processing, 2D drawing and TrueType fonts are std modules (`std.image`, `std.png`, `std.jpeg`, `std.gif`, `std.tiff`, `std.pnm`, `std.bmp`, `std.qoi`, `std.imageio`, `std.imgproc`, `std.draw`, `std.font`); displays, windows and the GUI stay out. (2) One generic `Image<S: Sample>` over `uint8`, `uint16` and `float32`, with the aliases `Image8`, `Image16`, `ImageF`. (3) Samples interleaved row-major in one `[S]` without row padding, the channel layout a runtime `Layout` (`Gray`, `GrayAlpha`, `Rgb`, `Rgba`). (4) One bare enum `ImageError` (D168) for every codec, std.imageio and std.imgproc. (5) Methods for what belongs to an image, free functions taking the image first (chained with `|>`) for algorithms, a `Canvas` with `var self` methods for drawing. (6) Freely licensed test files vendored under `tests/burn/data/`, their expected pixels made once with Pillow and committed; the tests need no third-party package. (7) std.jpeg decodes bit-identical to libjpeg's default (islow IDCT, fancy upsampling). (8) A small built-in bitmap font of Myla's own design; TrueType from files; an OFL font's subset vendored for the tests

**Rationale.** The owner's acceptance of the page's recommendations (2026-11-24). Codecs, processing and font parsing are portable computation like std.compress; a module costs only the programs that import it. The generic type and the interleaved buffer were prototyped and measured (interleaved `[uint8]` 2.3 times faster natively than a list of pixel structs); `?` doesn't convert errors, so one error type keeps `imageio.load` one line per format; exact JPEG decoding lets tests compare pixels exactly on every target

<a id="d312"></a>
### D312: A read-only file is removed on Windows as on Linux

*2026-11-24*

**Decision.** ([[MYLA-937]]): `remove_file` (and through it `remove_dir_all`, `myla clean --deps`, fetch's interrupted clone) clears a file's read-only attribute when its delete is denied for it and deletes it again, its attributes put back if that fails too; `Fs.md`'s note that such a file isn't removed on Windows (`PermissionDenied`) goes

**Rationale.** The owner's acceptance of the recommendation of [[MYLA-926]] step 2 (2026-11-24). On Linux the directory's permissions decide, not the file's; Git makes its objects read-only, so without it a project's dependencies couldn't be cleaned on Windows. Go's `os.Remove` does the same

<a id="d311"></a>
### D311: A source file's path is written with `/` on Windows

*2026-11-24*

**Decision.** ([[MYLA-931]], [[MYLA-930]], [[MYLA-926]]): the loader, the project tool and the diagnostics keep and print a path with `/` for each `\`, a drive (`C:/w/main.my`) or a share (`//srv/share/x`) as its root, `--> C:/Users/me/app/main.my:2:5`; a path shown relative to the working directory stays relative (`src/main.my`)

**Rationale.** The owner's acceptance of the recommendation of [[MYLA-926]] step 2 (2026-11-24). One spelling on every machine, the one the loader compares and joins with; Windows' API, editors and terminals take `/`, so a path shown can be given back. Windows' `\` (rustc's, go's) would need a conversion at every print and recorded diagnostics per machine; the path as typed would mix spellings between an entry and its imports

<a id="d310"></a>
### D310: `myla test` puts itself in a job object of its own on Windows

*2026-11-19*

**Decision.** ([[MYLA-819]], D300): `cmd_test`, `cmd_test_native` and `project_test` call `own_job()` first, so killing `myla test` takes the harness, its cases and what they started along

**Rationale.** The owner's acceptance of the recommendation of round 7's follow-ups, wave 2 (2026-11-19). Parity with Linux, where `PR_SET_PDEATHSIG` and the watcher do this (D304). Only the runner in a job would leave the harness's own descendants when `myla test` itself is killed

<a id="d309"></a>
### D309: `OpenOptions.no_follow`: a link at the end of the path is an error on every target

*2026-11-19*

**Decision.** ([[MYLA-842]]), `Other(40)` (ELOOP), Windows' open of the reparse point itself refused too

**Rationale.** The owner's acceptance of the recommendation of round 7's follow-ups, wave 2 (2026-11-19). Windows' own behaviour, the link opened as a file of kind `Symlink`, would make the same program see a file on one target and an error on another; std.http refuses either

<a id="d308"></a>
### D308: A response its socket doesn't take at once waits parked until the socket can send more, holding no worker

*2026-11-19*

**Decision.** ([[MYLA-833]], D269, D270), its time limit `write_ms` for each 64 KiB; the bytes of those that wait so stay within `workers` × `max_body_bytes`, as the request bodies kept parked do, past which a worker sends one itself

**Rationale.** The owner's acceptance of the recommendation of round 7's follow-ups, wave 2 (2026-11-19). A room of `workers` responses starved under load (the dribbled-body test passed 0 of 5 beside 4 busy processes; with the room in bytes, 5 of 5); no room lets memory grow with the slow readers; a pool of sender tasks is held by as many slow readers. Past the room, starvation is still possible ([[MYLA-927]])

<a id="d307"></a>
### D307: `static_files` follows a symbolic link below its root when where it leads is under where the root leads

*2026-11-19*

**Decision.** ([[MYLA-841]], D260, changing D284): `fs.canonical` of both, and the path from the root's to the link's must pass the root's rules (no dot file, no device's name); a link out of the root stays 404, with no option

**Rationale.** The owner's acceptance of the recommendation of round 7's follow-ups, wave 2 (2026-11-19). An option to serve links out of the root would let a link someone made under it publish anything the server can read. `canonical` is realpath's algorithm in Myla over one primitive (`__read_link`), the same on every target: Linux and WASI have no canonical-path call, and Windows' would respell the path

<a id="d306"></a>
### D306: A target's own copy of a module ends as the target's record says

*2026-11-19*

**Decision.** ([[MYLA-758]], changing D223): a field `copies` (`_windows.my`, `_wasm.my`, `_aarch64.my`), no longer the name of the target's platform module, which a target may share

**Rationale.** The owner's acceptance of the recommendation of round 7's follow-ups (2026-11-19). Once [[MYLA-758]]'s second half lands, aarch64 has no platform module of its own to name its copies after. An ending derived from the architecture would rename Windows' and wasm32's files, and a dummy `platform_file` would be a fiction

<a id="d305"></a>
### D305: Linux's platform layer is one module on both architectures, over the generic system calls

*2026-11-19*

**Decision.** ([[MYLA-758]], D223): x86-64 makes the calls aarch64 does (`openat`, `newfstatat`, `mkdirat`, `unlinkat`, `renameat2`, `dup3`, `ppoll`, `epoll_pwait`, `clone`); the call numbers and the layouts that differ are a per-architecture copy (`std/linux_calls.my`, `std/linux_calls_aarch64.my`)

**Rationale.** The owner's acceptance of the recommendation of round 7's follow-ups (2026-11-19). The recommendation of [[MYLA-716]]'s sixth proposal, whose form the owner accepted on 2026-11-17. The two modules differed in 47 places, 158 of their 229 differing lines system-call numbers; a shared module both import would declare each of its 85 `pub` functions again. `strace` of eleven suites before and after: only those substitutions

<a id="d304"></a>
### D304: On Linux the native test runner's watcher kills the running case's group when the runner dies

*2026-11-19*

**Decision.** ([[MYLA-819]], D272): one watcher per run (`--watch-groups`), told each case's process ID

**Rationale.** The owner's acceptance of the recommendation of round 7's follow-ups (2026-11-19). A case's own children outlived a killed harness. A subreaper parent per case costs a process per case; a parent-death signal caught by a handler of the runtime's would be a runtime and seed change

<a id="d303"></a>
### D303: Interpreted, the children a case started and didn't reap are killed with their descendants when the case ends

*2026-11-19*

**Decision.** ([[MYLA-818]], D272), as natively its process group is; the descendants are found through `/proc` where the platform has it

**Rationale.** The owner's acceptance of the recommendation of round 7's follow-ups (2026-11-19). Parity with the native runner. An interpreted case's `sh -c "sleep …"` left its `sleep` running, as the shell forks it; a process group would need a spawn option of the platform's

<a id="d302"></a>
### D302: A float reads JSON's `null` as NaN

*2026-11-19*

**Decision.** ([[MYLA-851]], D291): std.json writes a NaN and the infinities as `null` ([[MYLA-424]]), and `float64`'s and `float32`'s `from_json` read it back as NaN, as the linear algebra types do; an infinity comes back as NaN, an `Option<float>`'s `null` stays `None`

**Rationale.** The owner's acceptance of the recommendation of round 7's follow-ups (2026-11-19). A NaN round-trips and every float in a document reads alike; the cost is that a `null` where a number belongs reads silently as NaN. `encode` returning an error would change every caller, and writing `NaN` or `Infinity` isn't JSON

<a id="d301"></a>
### D301: The tools built for wasm32 allow at most 256 operators, calls, fields and `else if` arms in one expression

*2026-11-19*

**Decision.** ([[MYLA-826]], amending D279; the others 2,048): `MAX_CHAIN_WASM`, chosen by the target the tools were built for

**Rationale.** The owner's acceptance of the recommendation of round 7's follow-ups (2026-11-19). V8's own stack, which a web page can't raise, held 532 `&&` and the shadow stack 273 method calls; 256 keeps the native tools' margin of about twice the room. A cheaper checker per level ([[MYLA-902]]) would let the limit go

<a id="d300"></a>
### D300: On Windows a test case's child is in a job object of its own

*2026-11-19*

**Decision.** ([[MYLA-819]], `KILL_ON_JOB_CLOSE`, `std.platform.own_job()`), so a case killed past its time limit takes its children along; `myla test` is to be in one too

**Rationale.** The owner's acceptance of the recommendation of round 7's follow-ups (2026-11-19). There are no process groups on Windows: a timed-out case's children were left behind. Under Wine a child dies with its parent's job and outlives a parent without one

<a id="d299"></a>
### D299: A stress test asserts only the orders its program establishes

*2026-11-19*

**Decision.** ([[MYLA-781]]): t15's failure now happens inside the actor method it holds, and the sibling prints only if it got the actor after the failure

**Rationale.** The owner's acceptance of the recommendation of round 7's follow-ups (2026-11-19). t15 printed `never` 13 of 4,000 times natively, 16 of 800 under qemu and 5 of 800 under Wine, and in 41 of 41 such runs the failure came after the sibling's suspension point: the test assumed an order its program didn't make, and no `await` missed a cancellation

<a id="d298"></a>
### D298: Where committed memory counts against a limit, std.rt commits a heap chunk in steps of `std.platform.HEAP_COMMIT`

*2026-11-19*

**Decision.** ([[MYLA-861]], D106, D275): Windows 256 KiB, 0 elsewhere, through `reserve_memory` and `commit_memory`

**Rationale.** The owner's acceptance of the recommendation of round 7's follow-ups (2026-11-19). 16 idle workers committed 8 to 13 chunks of 16 MiB on Windows, against Windows' commit limit; now none. The allocator's fast path is unchanged

<a id="d297"></a>
### D297: `ServerOptions.max_requests` counts answers sent

*2026-11-19*

**Decision.** ([[MYLA-863]]): an answer whose connection closed under it gives its place back, and a request that would pass the limit, counting the answers being sent, waits for them

**Rationale.** The owner's acceptance of the recommendation of round 7's follow-ups (2026-11-19). `serve_ready` counted an answer whose send failed, so `serve_n` stopped one request early and a kept-alive client's last request, sent again on a new connection, waited where nobody served: 60 of 60 runs wrong natively in a test sending exactly the limit, 300 of 300 right after

<a id="d296"></a>
### D296: Tests run on native runners; Wine is for local experiments only

*2026-11-19*

**Decision.** ([[MYLA-759]], [[MYLA-926]], changing D213): CI is to run the Windows tests on a Windows runner (`windows-latest`) and the aarch64 tests on an arm64 runner (`ubuntu-24.04-arm`), not under Wine or qemu on x86-64 Linux. Wine and qemu stay for local runs, where no such machine is at hand (`scripts/test-target.py`, `tests/burn/_wine_run.py`), and gate nothing

**Rationale.** The owner's decision (2026-11-19), in place of the proposal of PR #83 (Wine's runs behind a relay). Emulation is error-prone (MYLA-759: Wine's services held a program's pipes, and its prefix was set up while the suites ran; t15 under Wine), slow (installing Wine took up to 45 minutes of a 75-minute job) and doesn't show what the machine does (qemu runs in program order, so it can't show a memory-ordering bug), and it needs more build tools. The switch is [[MYLA-926]]

<a id="d295"></a>
### D295: The generated tests' full-size run is a job of its own on every push to master

*2026-11-18*

**Decision.** ([[MYLA-800]], D262): `MYLA_GENERATED=full` with the run's number as `MYLA_GENERATED_SEED`, which a failure names with how to run it again; at full size every case runs and the seed draws nothing, so it is passed for what later draws at full size

**Rationale.** The owner's acceptance of the recommendation of round 7's wave B (2026-11-18). A failure names its commit, as a nightly run's wouldn't; 24 minutes beside the other jobs, with no apt. The alternatives: the sample on master with a per-run seed (74 s, the space turned over in about a dozen runs), or the sample on every push and full size on a schedule

<a id="d294"></a>
### D294: A master commit's CI run is never cancelled

*2026-11-18*

**Decision.** ([[MYLA-800]], D207): the workflow's concurrency group is the commit for a push and the ref otherwise, and only a pull request's newer push cancels its older run; the `pages` job deploys one at a time

**Rationale.** The owner's acceptance of the recommendation of round 7's wave B (2026-11-18). `cancel-in-progress` on the branch's group let a second merge cancel the first one's run and its seeds and tools ([[MYLA-629]]'s follow-up); `cancel-in-progress: false` with one group per ref still loses a pending run when a third arrives, as GitHub keeps one pending run per group. Left open: an older run's deploy that starts after a newer one's shows the older site until the next merge

<a id="d293"></a>
### D293: `XmlStreamReader.read_event` may be called again after an `Io` error

*2026-11-18*

**Decision.** ([[MYLA-797]], [[MYLA-857]]) and goes on where it stopped, the bytes read before the failure kept; its iterator still ends at the first error

**Rationale.** The owner's acceptance of the recommendation of round 7's wave B (2026-11-18). Over a source that would block, a read that would block is an `Io` error, and the reader must be able to go on; `fill` dropped the bytes read before a failed read in the same pass. `std.csv`'s stream reader ends at an error on purpose, and stays so

<a id="d292"></a>
### D292: D258's laziness is decided by the loader from the program's text

*2026-11-18*

**Decision.** ([[MYLA-796]]): std.float, and through it std.math, is loaded when a module calls a method by one of std.float's 40 names (`.sqrt(`, `x . abs ()`, `.max<`) or has an impl on a float type

**Rationale.** The owner's acceptance of the recommendation of round 7's wave B (2026-11-18). The alternative, the checker loading the module at the first float method it doesn't find, is exact but needs a module loaded, renamed and merged mid-check. The names over-approximate only for an integer's `abs`, `min`, `max`, `pow`, `clamp` and `signum`, which then cost what every program paid before. A hello world's `myla check` went from 25.5 M to 21.4 M instructions

<a id="d291"></a>
### D291: The linear algebra types read a `null` component as NaN

*2026-11-18*

**Decision.** ([[MYLA-796]]), as std.json writes a NaN; a plain float doesn't yet ([[MYLA-851]] decides that)

**Rationale.** The owner's acceptance of the recommendation of round 7's wave B (2026-11-18). `json.encode` of a NaN vector gave `[null,null]`, which didn't decode; whether a document's `null` may read as any float silently is a wider choice, left to [[MYLA-851]]

<a id="d290"></a>
### D290: `MatN.inverse` is `None` when its determinant is 0 or not finite, or the inverse isn't

*2026-11-18*

**Decision.** ([[MYLA-796]]): the adjugate over the determinant, the matrix scaled by powers of two where the determinant under- or overflows; `Matrix.inverse` by its pivots, `None` for a pivot of 0

**Rationale.** The owner's acceptance of the recommendation of round 7's wave B (2026-11-18). An exactly singular matrix of small integers has a determinant of exactly 0, and `1e-200 · I` has an inverse; a tolerance (n·ε) would also refuse a badly scaled matrix that has one, by a threshold no caller sees. As numpy's `inv` and glam: a matrix singular only by rounding still gets huge elements

<a id="d289"></a>
### D289: std.json keeps 800 significant digits of a number and a sticky one

*2026-11-18*

**Decision.** ([[MYLA-795]]): a number of any length is accepted, the digits past 800 replaced by a 1 where any of them isn't 0, the exponent made up for them

**Rationale.** The owner's acceptance of the recommendation of round 7's wave B (2026-11-18). A halfway point between two float64s has at most 767 significant digits, so the rounding is that of all the digits; std.num's parse was quadratic in them (64,000 digits in 11 s, four 300 kB bodies stopped a server). Refusing long numbers would refuse valid JSON

<a id="d288"></a>
### D288: A response body sent from a file is `Response.file`

*2026-11-18*

**Decision.** ([[MYLA-795]], D260): a path, which `text()`, `bytes()` and `format_response` read, and which the server opens when it sends the response and streams 64 KiB at a time

**Rationale.** The owner's acceptance of the recommendation of round 7's wave B (2026-11-18). A body enum would change every use of `r.body`, and a producer closure can't sit in a `#derive(Eq)` `Response`; a 200 MB file is sent with 4 MB of memory (122 MB when read whole)

<a id="d287"></a>
### D287: `static_files` refuses a path segment with `~` followed by a digit

*2026-11-18*

**Decision.** ([[MYLA-795]], D260)

**Rationale.** The owner's acceptance of the recommendation of round 7's wave B (2026-11-18). On Windows a short name such as `TOPSEC~1.TXT` can name `.topsecret` and get past the dot file rule; a real name with `~1` is rare

<a id="d286"></a>
### D286: `static_files` refuses dot files by default, `.well-known` too; `static_files(prefix, dir, dot_files = true)` serves them

*2026-11-18*

**Decision.** ([[MYLA-795]], D260, D136)

**Rationale.** The owner's acceptance of the recommendation of round 7's wave B (2026-11-18). One defaulted argument settles it without a new type; a `StaticOptions` struct can come with the first second option

<a id="d285"></a>
### D285: `..` in a path `static_files` serves is resolved

*2026-11-18*

**Decision.** ([[MYLA-795]], D260): `/assets/sub/../app.css` is `app.css`, and a path that goes above the root is 404

**Rationale.** The owner's acceptance of the recommendation of round 7's wave B (2026-11-18). As Go's `path.Clean` and nginx; refusing every `..` would 404 a well-formed relative link in a served page

<a id="d284"></a>
### D284: `static_files` refuses every symbolic link below its root

*2026-11-18*

**Decision.** *Changed by D307: a link that stays under the root is followed.* , one that stays inside too ([[MYLA-795]], D260)

**Rationale.** The owner's acceptance of the recommendation of round 7's wave B (2026-11-18). D260 forbids links out of the root, and std.fs can't tell where a link leads (no `readlink` or canonical path); following one that stays inside needs a primitive staged on every target ([[MYLA-841]])

<a id="d283"></a>
### D283: D258's guard allows 10 percent over the instruction counts measured

*2026-11-18*

**Decision.** ([[MYLA-793]], [[MYLA-796]]), for `myla check` and `myla run` of a hello world; the bounds are lowered when a change makes the start cheaper

**Rationale.** The owner's acceptance of the recommendation of round 7's wave B (2026-11-18). An implicit module of std.float's size is about 18 percent, so 10 catches it, and the checker's ordinary growth trips it less often than 5 would

<a id="d282"></a>
### D282: The driver takes the library root as the entry spells it when the two are one directory by device and file number

*2026-11-18*

**Decision.** ([[MYLA-793]])

**Rationale.** The owner's acceptance of the recommendation of round 7's wave B (2026-11-18). A root reached through a symbolic link gave 18 duplicate-method errors. A `realpath` primitive would need staging and would show resolved paths in diagnostics

<a id="d281"></a>
### D281: D186's note goes only with an error that starts at the callee or its type arguments

*2026-11-18*

**Decision.** ([[MYLA-793]], D186), not with one in the call's arguments alone

**Rationale.** The owner's acceptance of the recommendation of round 7's wave B (2026-11-18). A plain argument error (`expected 'str', found 'int32'`) got the note proposing `(pair < int), str > (1, 2)`; the loader can't know the callee's type parameters, which the other way would need

<a id="d280"></a>
### D280: A lazily read module that doesn't parse reports the errors of the module parsed whole

*2026-11-18*

**Decision.** ([[MYLA-793]], [[MYLA-413]])

**Rationale.** The owner's acceptance of the recommendation of round 7's wave B (2026-11-18). A body skipped short or long by a missing or extra brace left text read as declarations, and the error landed elsewhere than in an eager read (116 of 3,000 mutants); a skipper can't know a brace is missing before it reads past it

<a id="d279"></a>
### D279: An expression holds at most 2,048 operators, calls, fields and `else if` arms

*2026-11-18*

**Decision.** *Amended by D301: the tools built for wasm32 allow 256.* ([[MYLA-793]], [[MYLA-545]]), a call counting 2 and a `|>` 3; past it, a parse error that says to split it with a `let` or a `match`

**Rationale.** The owner's acceptance of the recommendation of round 7's wave B (2026-11-18). 6,000 `|>` or 20,000 `else if` arms overflowed the compiler's stack; aarch64's tools overflowed at 4,187 `&&` with 8,192 allowed, and a limit must hold on every host the tools run on (wasm32's still overflow sooner: [[MYLA-826]])

<a id="d278"></a>
### D278: `SpawnError.Other`'s message is `could not start the program: error N`

*2026-11-18*

**Decision.** ([[MYLA-798]], [[MYLA-770]]), not the system's words for N

**Rationale.** The owner's acceptance of the recommendation of round 7's wave A (2026-11-18). N can be std's own number (`Other(24)`), for which Windows' words would be wrong; the number still names the cause

<a id="d277"></a>
### D277: Every Windows program with a console adds its control handler at start

*2026-11-18*

**Decision.** ([[MYLA-798]], changing D230), so the console's code pages are put back after a default Ctrl-C

**Rationale.** The owner's acceptance of the recommendation of round 7's wave A (2026-11-18). A default Ctrl-C left the console in UTF-8; adding the handler only where a program listens or goes raw missed the default case

<a id="d276"></a>
### D276: `env` on Windows matches names folding ASCII case only

*2026-11-18*

**Decision.** ([[MYLA-798]])

**Rationale.** The owner's acceptance of the recommendation of round 7's wave A (2026-11-18). What Windows does for the names programs use: `env("PATH")` finds `Path`; full Unicode folding would differ from the system for no name a program uses

<a id="d275"></a>
### D275: A Windows program's workers' rings of ready frames are reserved at start and committed as they are touched

*2026-11-18*

**Decision.** ([[MYLA-798]], D106)

**Rationale.** The owner's acceptance of the recommendation of round 7's wave A (2026-11-18). Each 16-worker child committed 128 MiB at start (H12's commit-limit candidate). The heap can't do the same, as a system call writing into reserved memory fails ([[MYLA-861]])

<a id="d274"></a>
### D274: On Windows, a close whose send or write goes on waits for it at most 30 seconds, then cancels it

*2026-11-18*

**Decision.** ([[MYLA-798]], [[MYLA-706]])

**Rationale.** The owner's acceptance of the recommendation of round 7's wave A (2026-11-18). A peer that stopped reading held the handle and its buffer for good; a limit set by the program can come when one needs it

<a id="d273"></a>
### D273: A run-time format spec that doesn't fit its value's type is an error on both runners

*2026-11-18*

**Decision.** ([[MYLA-792]], D139): `the format spec 'x' needs an integer, found 'float64'`

**Rationale.** The owner's acceptance of the recommendation of round 7's wave A (2026-11-18). A literal spec that doesn't fit is a check error already; ignoring one at run time printed something else silently

<a id="d272"></a>
### D272: D259's details

*2026-11-18*

**Decision.** ([[MYLA-792]]): 60 s by default, whole seconds, 0 for none; a case past it is `timed out after <n> s` whatever it expected, and runs no deferred block; on Linux each case's child leads a process group, killed when the case ends or passes the limit, and dies with the harness, which dies with `myla test` (`PR_SET_PDEATHSIG`); a child a signal ended has no record (D191), and a case's `process.args()` is the program only

**Rationale.** The owner's acceptance of the recommendation of round 7's wave A (2026-11-18). A spinning case hung both runners, a killed run left its children, and a forged record of a killed child passed. A shorter default would fail slow but correct cases on emulators

<a id="d271"></a>
### D271: D245 amended: a busy worker also glances every 64 turns while its glances wake frames

*2026-11-18*

**Decision.** , twice as many turns after each glance that wakes none, up to 1,048,576 ([[MYLA-794]], `glance_gap`)

**Rationale.** The owner's acceptance of the recommendation of round 7's wave A (2026-11-18). Recovers the ping-pong beside a yielding task (93,121 round trips a second against 468) without the review's candidate's cost (every 64 turns whatever it finds: 1,441 ms against 73 to 88 ms for yielding tasks under Wine)

<a id="d270"></a>
### D270: The request bodies std.http keeps parked share `workers` × `max_body_bytes`

*2026-11-18*

**Decision.** ([[MYLA-794]], [[MYLA-549]]); a body that would pass that room is answered 503

**Rationale.** The owner's acceptance of the recommendation of round 7's wave A (2026-11-18). 100 parked 4 MB bodies held 575 MB, now 160 MB; holding a worker per body would hand the server to slow clients

<a id="d269"></a>
### D269: Past `max_connections`, std.http closes the parked connection that has waited longest since it last got on

*2026-11-18*

**Decision.** ([[MYLA-794]]): parked, a head's first byte, or a body's last 16 KiB

**Rationale.** The owner's acceptance of the recommendation of round 7's wave A (2026-11-18). A flood of begun one-byte requests closed 99 of 100 newcomers when the one whose limit ran out first went; now the flood's oldest go, and newcomers wait their turn (100 of 100 per wave)

<a id="d268"></a>
### D268: A method call on a place evaluates its indices and keys, then the elements before its last index, then its arguments, then finds the last element

*2026-11-18*

**Decision.** ([[MYLA-791]], refining D193): a missing one is reported after the arguments (`g[5].put(val(7))` runs `val(7)` first)

**Rationale.** The owner's acceptance of the recommendation of round 7's wave A (2026-11-18). The interpreter's order already, so only native code's output changed, the runner that disagreed; every element after the arguments would change the interpreter instead

<a id="d267"></a>
### D267: D95's walk follows a deferred block at its block's end

*2026-11-18*

**Decision.** ([[MYLA-790]])

**Rationale.** The owner's acceptance of the recommendation of round 7's wave A (2026-11-18). Conservative: it may warn where an exit skips the await, but never misses one; following it at each exit would be exact and much more work

<a id="d266"></a>
### D266: A struct literal left of an operator is typed by itself where the right operand's type picks an impl alone, otherwise by the right operand

*2026-11-18*

**Decision.** ([[MYLA-790]], [[MYLA-544]])

**Rationale.** The owner's acceptance of the recommendation of round 7's wave A (2026-11-18). `B { v: 1 } * b` took `b`'s type for `B`

<a id="d265"></a>
### D265: A literal operand takes the type of the only impl of its kind (integer or float) on its side of the operator

*2026-11-18*

**Decision.** ([[MYLA-790]], D257); with none or several it keeps `int32` or `float64`, which then needs an impl

**Rationale.** The owner's acceptance of the recommendation of round 7's wave A (2026-11-18). `2.0 * v` on a `vector32.Vec3` works without an annotation, and two impls never pick one silently; the review's 4,108 literal cases: 142 wrong before, none now

<a id="d264"></a>
### D264: A repeated impl is reported at the later impl, unless that one is the library's and the other the program's

*2026-11-18*

**Decision.** ([[MYLA-790]], D257); a note names the other by its place, its file or its library module

**Rationale.** The owner's acceptance of the recommendation of round 7's wave A (2026-11-18). The error lands where the program's author can act; before, it could land in the library's file

<a id="d263"></a>
### D263: A file `std.my` at a program's root is refused too, as a `std` folder is

*2026-11-18*

**Decision.** ([[MYLA-790]], D255)

**Rationale.** The owner's acceptance of the recommendation of round 7's wave A (2026-11-18). Either one names the module `std`; [[Language/Modules]] already said "file or folder"

<a id="d262"></a>
### D262: The generated tests run at full size on master

*2026-11-17*

**Decision.** ([[MYLA-800]], [[MYLA-555]]): a master-only or scheduled CI step runs them with `MYLA_GENERATED=full` and a seed from the run number; a pull request keeps the fixed sample

**Rationale.** The owner's acceptance of the review's recommendation ([[Project/Review-2026-11-17]], decision 8, 2026-11-17). A fixed sample (1,500 of 17,497 extreme calls, seed 555) never tries the rest; a seed per run turns the whole space over time, and a failure names its seed

<a id="d261"></a>
### D261: Windows paths past `MAX_PATH` get the `\\?\` prefix

*2026-11-17*

**Decision.** ([[MYLA-798]], D215): std.platform makes a long path absolute and verbatim before it reaches the system, as Rust's standard library does

**Rationale.** The owner's acceptance of the review's recommendation ([[Project/Review-2026-11-17]], decision 7, 2026-11-17). Without it a path past 260 characters fails on Windows unless the machine opted in; Rust's way works on every Windows Myla runs on

<a id="d260"></a>
### D260: std.http's `static_files` serves regular files under the resolved root only

*2026-11-17*

**Decision.** ([[MYLA-795]], D202): a request's path is decoded and split on every separator the target knows, resolved, and must stay under the root; no dot files by default, no device names, no trailing dots or spaces on Windows, no symlinks out of the root, no FIFOs; a file is streamed, not read whole

**Rationale.** The owner's acceptance of the review's recommendation ([[Project/Review-2026-11-17]], decision 6, 2026-11-17). `..%5c` escaped the root on Windows and `.env` was served; what other servers do by default (nginx, Go's `http.FileServer` with a guard, Python's `http.server` minus its dot files)

<a id="d259"></a>
### D259: A test case has a time limit

*2026-11-17*

**Decision.** ([[MYLA-792]], [[MYLA-547]]'s third proposal): `myla test --timeout <s>` with a default, for both runners; a case past it fails as timed out, and the runner kills the child's process group when it ends or dies

**Rationale.** The owner's acceptance of the review's recommendation ([[Project/Review-2026-11-17]], decision 5, 2026-11-17). A spinning case hung both runners, and killing `myla test --native` left the harness and its child behind

<a id="d258"></a>
### D258: An implicit module costs nothing until it is used

*2026-11-17*

**Decision.** ([[MYLA-796]], [[MYLA-793]], D199): `std.float`'s methods are registered lazily and `std.math` is loaded only when a float method is called; a test pins a hello world's check and start-up instruction counts, with headroom

**Rationale.** The owner's acceptance of the review's recommendation ([[Project/Review-2026-11-17]], decision 4, 2026-11-17). The implicit `std.float` added 4.6 M instructions (22 percent) to every `myla check` and about 5 M to every run, which no test caught

<a id="d257"></a>
### D257: Any module may implement any trait for any type

*2026-11-17*

**Decision.** ([[MYLA-790]], D200; unlike Rust's orphan rule): an operator impl may live anywhere, as any other impl; two impls of the same trait with the same type arguments for the same type are an error wherever they are, both named. The operators page states the rule for a literal operand

**Rationale.** The owner's decision (2026-11-17), against the review's recommendation of Rust's orphan rule: adding a trait to anything is a flexibility Myla offers over Rust. What it must not allow is two impls that say the same thing, which made `v * 2` resolve differently depending on what was imported

<a id="d256"></a>
### D256: `async` on a trait impl's method is refused where the trait's method isn't async

*2026-11-17*

**Decision.** ([[MYLA-790]]): the operator traits, `Eq`, `Ord`, `Hash` and `Format`, until [[MYLA-434]] designs async trait methods

**Rationale.** The owner's acceptance of the review's recommendation ([[Project/Review-2026-11-17]], decision 2, 2026-11-17). `v + v` called an async `add` from plain code: 6 interpreted, a segfault natively, an internal error on wasm32

<a id="d255"></a>
### D255: A folder named `std` at a program's root is refused

*2026-11-17*

**Decision.** *Extended by D263: a file `std.my` too.* ([[MYLA-790]], [[MYLA-584]], D57): the loader reports it, so a program's own module is never taken for the library's and gets none of its privileges

**Rationale.** The owner's acceptance of the review's recommendation ([[Project/Review-2026-11-17]], decision 1, 2026-11-17). `Modules.md` said it was an error and it wasn't for `from .std.x import`; a program's own `std/process.my` made a function without a `return` pass (H2), and its `std/rt.my` broke every build. Taking each privilege by the loader's root instead would leave the names to collide

<a id="d254"></a>
### D254: wasm32 gives WASI's block and character devices and sockets their `FileKind`, as Linux does

*2026-11-17*

**Decision.** ([[MYLA-716]]): `/dev/null` is `CharDevice` on every target

**Rationale.** The owner's acceptance of the recommendation (2026-11-17). They were `Other`; four lines of `kind_of_type`

<a id="d253"></a>
### D253: std.ioerror's `from_errno` reads a Linux errno on every target

*2026-11-17*

**Decision.** ([[MYLA-716]]); std itself never calls it

**Rationale.** The owner's acceptance of the recommendation (2026-11-17). It is public, and programs may call it with Linux's numbers: this documents what it already did, instead of removing or renaming it

<a id="d252"></a>
### D252: Running out of descriptors or handles is a cause code std acts on, `TOO_MANY_OPEN` and `TOO_MANY_OPEN_SYSTEM`

*2026-11-17*

**Decision.** ([[MYLA-716]], D219), which an `IoError` shows as `Other(24)` and `Other(23)` on every target: Linux's EMFILE and ENFILE, Windows' TOO_MANY_OPEN_FILES and WSAEMFILE, and a full table of Windows' watched handles

**Rationale.** The owner's acceptance of the recommendation (2026-11-17). std.http's `accept_fate` backs off on them on every target. A new `IoError` variant would break every exhaustive `match`; comparing each system's numbers in std.http would spread them; one code for both would make ENFILE 24 on Linux

<a id="d251"></a>
### D251: `SpawnError.WorkingDir` holds the `IoError` of why the working directory can't be entered

*2026-11-17*

**Decision.** ([[MYLA-716]], refining D189), the same cause on every target, and `IoError` is `Eq`

**Rationale.** The owner's acceptance of the recommendation (2026-11-17). `WorkingDir(2)` was a Linux errno on Windows too; the messages for NotFound, NotADirectory and PermissionDenied are unchanged, any other cause reads `could not enter the working directory: <IoError>`

<a id="d250"></a>
### D250: A Windows error code with no cause is `Other` of Windows' own code

*2026-11-17*

**Decision.** ([[MYLA-716]], superseding D220, D219's letter): a full disk is `Other(112)`; where the platform module finds an error Windows has a code for, it gives that code (a name too long `Other(206)`, a file that isn't a program `Other(193)`). A failed write names a system's code in the target's words: std.system_error's `error_text`, a module with a copy per target (D223), `there is not enough space on the disk` on Windows and `Windows error N` for a code without words. wasm32 keeps Linux's numbers (MYLA-426), and the numbers std gives its own causes are the same on every target

**Rationale.** The owner's acceptance of the recommendation (2026-11-17). `Other(28)` named a Linux errno that Windows never gives, where Windows' documentation and tools show 112. Offsetting Windows' codes past 4096 keeps them apart only for std; `FormatMessageW` at run time is localized and Wine's texts differ; an `__error_text` primitive would need a `Stage:` commit of the three seeds. Checking a program that imports std.io costs 48.6 M instructions, 49.2 M with the module

<a id="d249"></a>
### D249: std's cases that start processes start the test tool

*2026-11-17*

**Decision.** ([[MYLA-727]]): the program running the cases, in a mode of its own, `<program> --test-tool <step>…` (the harness natively, `myla` interpreted; std.test's `tool_mode`), found with the primitive `__test_tool()` (natively `MYLA_TEST_TOOL`, which std.test's runner sets to its own path; interpreted, the running `myla`), under `MYLA_TEST_EMULATOR`; its steps stand in for `cat`, `sh`, `head`, `tr`, `wc`, `printf`, `sleep` and `true`

**Rationale.** The owner's acceptance of the recommendation (2026-11-17). Every target with processes has that program, Windows too, at native speed and with no build of its own (std.process's cases: 35 of 51 under Wine before, all after). A helper built per run costs a link per `myla test`, a script run interpreted is too slow for the cases' 16 MiB pipes, and each target's own programs would make the cases differ by target. Each harness carries the tool's code, about 7 KB

<a id="d248"></a>
### D248: On COFF, a code range's `DW_AT_high_pc` is an address (`DW_FORM_addr`); ELF keeps a length (`DW_FORM_data8`)

*2026-11-17*

**Decision.** ([[MYLA-757]])

**Rationale.** The owner's acceptance of the recommendation (2026-11-17). clang works a length out itself, an address is a relocation the linker fills in: `selfhost/main.my -g` assembled in 31–59 s with lengths, 2.5–6.5 s with addresses and 2.1–3.6 s without `-g` (2026-11-16, clang 18.1.3, over 478d656). The address everywhere would change Linux's `-g` output and its recorded abbreviation table for nothing GNU `as` needs

<a id="d247"></a>
### D247: `myla build -g --target x86_64-windows` writes Linux's DWARF into the `.exe`

*2026-11-17*

**Decision.** ([[MYLA-757]], changing D216's "no debug information at first" for Windows): COFF's section flags (`"dr"`), section-relative offsets (`.secrel32`), D248's `DW_AT_high_pc`, and the printers' `.debug_gdb_scripts`; `lld-link /debug:dwarf /opt:ref` keeps it in the image, without a PDB and with the code as without `-g`. gdb and lldb read it, gdb under Wine too; the Microsoft debuggers don't, which CodeView would serve ([[MYLA-777]], after the unwind tables, [[MYLA-776]])

**Rationale.** The owner's acceptance of the recommendation (2026-11-17). The same DWARF as Linux's, so the same printers and tests; CodeView first would take as much code as today's DWARF writer and still need a natvis file, and DWARF in a separate file is one more file to keep beside the program

<a id="d246"></a>
### D246: A line typed at Windows' console ends with `\n`, as at a terminal on Linux

*2026-11-17*

**Decision.** ([[MYLA-734]], D215): std.platform's `read` of a console reading lines gives the CR LF that ends one as `\n` (a CR that fills a read is dropped, its LF the next read's); a file's or a pipe's bytes stay as written, and `read_line` keeps a `\r` before `\n` on every target

**Rationale.** The owner's acceptance of the recommendation (2026-11-17). Linux's terminal turns Enter into LF, so a program reads the same line on both, whatever reads it. Dropping `\r` in `read_line` everywhere would change what Linux programs read from CRLF files and leave a raw read with the CR; Python's translation of every stream goes against D215; Rust and Go keep the CR for their line readers to strip

<a id="d245"></a>
### D245: A busy worker glances at the poller once a millisecond has passed since its last glance

*2026-11-17*

**Decision.** *Amended by D271: also every 64 turns while its glances wake frames.* ([[MYLA-755]], D124): `exec_run` reads the monotonic clock every so many turns (`glance_every`: about every 250 µs of turns, at most every 64, the spacing at most doubling from one read to the next) and glances once 1 ms has passed; each worker keeps its own times, no runtime variable

**Rationale.** The owner's acceptance of the recommendation (2026-11-17). A glance every 64 turns came seconds apart while every worker ran 20 ms frames (a ready reader waited 1,060 ms, now under 200 ms). The clock at every turn costs a system call a turn on Linux (276 ms against 62 ms on a yield benchmark with a descriptor watched, BASE 61 ms, on Linux 2026-11-16); a shared time would need a seed staged for the same reads; a monitor thread would wake the process periodically, which D244 just ended

<a id="d244"></a>
### D244: Windows' console control handler tells the poller of a signal with a packet

*2026-11-17*

**Decision.** ([[MYLA-744]], D230, D236): after writing the byte to std.signal's pipe, `__win_on_ctrl` posts a packet of no operation with the key 1 to the process's completion port (its handle in `__win_net`, none before there is a port), and the poller looks at the pipe for it or for the pipe's arm; the pipe is never looked at each millisecond

**Rationale.** The owner's acceptance of the recommendation (2026-11-17). A program that only waited for a signal woke a thousand times a second (0.22 s of CPU in 5 s, now 0.00 s, 2026-11-16 at 0adad44 under Wine). An overlapped named pipe would make `signal_take`'s read overlapped for the same packet; an event that a thread-pool wait turns into a packet adds a hop through the pool

<a id="d243"></a>
### D243: std.rt's spin lock gives its CPU up after 64 spins, on every target

*2026-11-16*

**Decision.** ([[MYLA-754]]): `take_lock` calls `os.yield_cpu` (`sched_yield` on Linux, `SwitchToThread` on Windows, nothing on wasm32) and spins again; an uncontended take is as before

**Rationale.** The owner's acceptance of the recommendation (2026-11-16). Its locks are held for a few loads and stores, never across a wait, so a yielding waiter gets its CPU back soon; with more workers than CPUs, waiters spun through their time slices behind a preempted holder (16 workers on 4 CPUs under Wine: 4.7–5.3 s and 13.6–16.1 s of CPU, now 1.26–1.37 s and 0.5–0.6 s, `SOCKETS 200 50` at f0fd58f). Parking on the lock's word would cost a store on every release; yielding on Windows only would leave Linux's smaller convoy (32 workers: 0.42 s of CPU, now 0.22 s)

<a id="d242"></a>
### D242: A wait of Windows' poller takes every packet queued on its port, 64 a call, at most 4,096

*2026-11-16*

**Decision.** ([[MYLA-753]], D236): while a call of `GetQueuedCompletionStatusEx` fills its 64 entries, the wait calls it again without waiting (`poller_drain`); each handle is still looked at once a wait

**Rationale.** The owner's acceptance of the recommendation (2026-11-16). The port is a queue in arrival order that every arm and every operation's end adds to; a wait that took one batch left a ready handle seconds behind the rest (4.8 s in a Wine trace), past the HTTP server's 5 s for a request. A bigger single batch is bounded the same way; fewer packets would leave the backlog of operations' ends

<a id="d241"></a>
### D241: Every text file of the repository is checked out with LF line endings

*2026-11-16*

**Decision.** (`.gitattributes`: `* text=auto eol=lf`, [[MYLA-709]]), whatever a Windows checkout's `core.autocrlf`

**Rationale.** The owner's acceptance of the recommendation (2026-11-16). Any CRLF file that the compiler, the bootstrap or a test reads (sources, seeds, pinned outputs, docs the tests compare) would differ on Windows; covering only `*.my`, `*.s` and `*.sh` would leave the rest to each checkout's settings

<a id="d240"></a>
### D240: `scripts/update-seed.sh` writes the seeds of the targets it is given

*2026-11-16*

**Decision.** (`scripts/update-seed.sh x86_64-windows`; all of them when given none, [[MYLA-709]], D207)

**Rationale.** The owner's acceptance of the recommendation (2026-11-16). A new target's seed is added without rewriting seeds that still bootstrap the sources, as D207 asks: a seed changes only when it must

<a id="d239"></a>
### D239: The `bootstrap-windows` job publishes nothing; D233 stands

*2026-11-16*

**Decision.** ([[MYLA-709]]): the `windows` job publishes the `myla.exe` and `myla-lsp.exe` built on Linux once they ran its cases on Windows

**Rationale.** The owner's acceptance of the recommendation (2026-11-16). The bootstrap's `.exe` files are the same assembly (byte-identical `.s`), differing only in lld-link's timestamps; publishing them too would give two artifacts of one program

<a id="d238"></a>
### D238: The Windows seed is checked on Windows, by the `bootstrap-windows` job

*2026-11-16*

**Decision.** (`scripts/bootstrap.sh` from `bootstrap/seed-windows.s` under Git Bash to the fixed point, then `scripts/check-seed.sh`; [[MYLA-709]], D214, D207), as the aarch64 seed is by `bootstrap-arm64`; on Linux `check-seed.sh` only reports whether it is the current compiler, and `MYLA_OS=windows MYLA_RUN=wine64` checks it under Wine on demand

**Rationale.** The owner's acceptance of the recommendation (2026-11-16). Real Windows proves more than Wine (Git Bash, the image's LLVM, its paths); a Wine check in a Linux job (about 23 s and Wine's setup) would duplicate the job

<a id="d237"></a>
### D237: On Windows std.net looks names up itself, as on every target

*2026-11-16*

**Decision.** ([[MYLA-706]]): the hosts file `%SystemRoot%\System32\drivers\etc\hosts` and the name servers `GetNetworkParams` gives (`net_config`)

**Rationale.** The owner's acceptance of the recommendation (2026-11-16). `lookup`, `Resolver.lookup` and a resolver given by hand answer alike on every target; `GetAddrInfoW` (the system's resolver, its cache, LLMNR and DNS over HTTPS) would need a primitive on every target, the interpreter's included

<a id="d236"></a>
### D236: Windows' poller waits on one I/O completion port of the process's and gives std.rt readiness, not completions

*2026-11-16*

**Decision.** ([[MYLA-706]], [[MYLA-726]]; supersedes D226): `GetQueuedCompletionStatusEx`, a wake posted with `PostQueuedCompletionStatus`; each armed handle has one operation going that ends when it may be ready (a read of no bytes, `AcceptEx`, `ConnectEx`, the send or the pipe write that would have waited, sent from a copy of at most 256 KiB; for a child's end a wait of the thread pool's that posts a packet), and a packet only makes the poller look again and give the event, or start the operation again; a watched handle lives until no packet is due for it, and a close while a send or a write goes on is done once it has ended. A child's pipes are named pipes, our end overlapped

**Rationale.** The owner's acceptance of the recommendation (2026-11-16). `AFD_POLL`, what libuv, mio and wepoll use, goes through ntdll, which D212 leaves out; `ProcessSocketNotifications` isn't in Wine 9.0 nor before Windows 10 21H1; `WSAPoll` can't wait on pipes or processes

<a id="d235"></a>
### D235: The Windows job runs the concurrency stress programs 3 times on each worker count

*2026-11-16*

**Decision.** ([[MYLA-708]]; 1, 4 and 16 workers)

**Rationale.** The owner's acceptance of the recommendation (2026-11-16). Windows' memory order is x86-64's, which the burn job's own runs cover; what is Windows' own is the threads, the parking and the poller. bootstrap-arm64's 20 runs would cost about seven times the stress cases' share of the job

<a id="d234"></a>
### D234: A missing LLVM tool on the Windows runner skips `myla.exe`'s build case with an annotation

*2026-11-16*

**Decision.** ([[MYLA-708]]), rather than failing the job

**Rationale.** The owner's acceptance of the recommendation (2026-11-16). The image ships clang, lld-link and llvm-dlltool (LLVM 20.1.8 on 2026-11-16); a later image without one turns the job yellow, not red

<a id="d233"></a>
### D233: CI publishes each master commit's `myla.exe` and `myla-lsp.exe` as the artifact `myla-x86_64-windows-<sha>`

*2026-11-16*

**Decision.** ([[MYLA-708]], D207, D213, D214): built on Linux by `windows-build`, published by the `windows` job once they ran there, a zip (90 days)

**Rationale.** The owner's acceptance of the recommendation (2026-11-16). Only tools that ran on Windows are published; a zip, as no executable bit is to be kept

<a id="d232"></a>
### D232: A Windows program puts back at its exit the console's output mode that `enable_ansi` changed

*2026-11-16*

**Decision.** , as it puts back the code pages ([[MYLA-707]], D215)

**Rationale.** The owner's acceptance of the recommendation (2026-11-16). As D192 puts a raw terminal back on Linux; Rust's crossterm and Python leave escape sequences on

<a id="d231"></a>
### D231: On Windows `cbreak_mode` takes keys one at a time without echo

*2026-11-16*

**Decision.** ([[MYLA-707]]), as the console echoes only a line it edits

**Rationale.** The owner's acceptance of the recommendation (2026-11-16). `SetConsoleMode` refuses `ENABLE_ECHO_INPUT` without `ENABLE_LINE_INPUT`; echoing in std.term would read nothing while a program runs, which is the mode's point

<a id="d230"></a>
### D230: Windows' console control handler is one routine of the runtime's (`__win_on_ctrl`), added the first time a program listens for signals or makes the console raw and never removed

*2026-11-16*

**Decision.** *Changed by D277: every program with a console adds the handler at start.* ([[MYLA-707]], D216, D192): while someone listens it writes the signal to std.signal's pipe and handles the event (after a close, a logoff or a shutdown it waits until the program ends itself or Windows' time runs out); else, while the console is raw, it puts the mode back and passes the event on to Windows' default; else it passes it on. A read of the console's lines that a Ctrl-C or a Ctrl-Break ends goes on: the handler counts them, and a read that gave nothing waits up to 100 ms for the count

**Rationale.** The owner's acceptance of the recommendation (2026-11-16). Windows calls the last added handler first, so a second routine for raw mode would pass on a Ctrl-C the listener takes; a removal can race an event's thread already in the routine. Windows' `ReadFile` gives a Ctrl-C's read 0 bytes and no error (MYLA-708's runner), so the count, as Python's console reader waits for its SIGINT

<a id="d229"></a>
### D229: A temporary file's path on Windows is joined with `\`

*2026-11-16*

**Decision.** ([[MYLA-722]])

**Rationale.** The owner's acceptance of the recommendation (2026-11-16). As Rust's `env::temp_dir().join` and Python's `tempfile` give it; `/`, which Windows takes, shows mixed (`C:\Temp/myla-…`)

<a id="d228"></a>
### D228: A Windows program imports each system function from its DLL through an import library of that DLL's

*2026-11-16*

**Decision.** ([[MYLA-722]]): `windows_dlls` in selfhost/codegen.my names the DLL of every function that isn't kernel32's (bcrypt's `BCryptGenRandom`; `WaitOnAddress` and `WakeByAddressSingle` from `api-ms-win-core-synch-l1-2-0.dll`, ending D227's `GetProcAddress`), and the driver makes `<out>.<dll>.lib` of each DLL with a function called and links them all, so a program calling only kernel32 imports only it. Random bytes are `BCryptGenRandom` with the system's preferred generator. Windows 8 or later is needed

**Rationale.** The owner's acceptance of the recommendation (2026-11-16). One table, and no call site's text changes; Microsoft's `Synchronization.lib` and Rust's std link the API set's DLL

<a id="d227"></a>
### D227: Windows wave 3's other proposals stand as built

*2026-11-15*

**Decision.** ([[MYLA-703]], [[MYLA-704]], [[MYLA-705]]; the alternatives in the tasks): WaitOnAddress and WakeByAddressSingle are found at the start with `GetProcAddress` until wave 4 links a second import library; an access violation within 64 KiB below or 1 MiB above the stack pointer is a stack overflow too, and each thread keeps 64 KiB of stack for its report (`SetThreadStackGuarantee`); a Windows path is absolute as `ntpath.isabs` says (`\a` and `C:a` aren't); where Windows reports what Linux reports otherwise, a program gets Linux's error (a directory opened as a file `IsADirectory`, a path through a file `NotADirectory`, a too long name `Other(36)`); the temporary directory is `TMPDIR`, `TEMP`, `TMP`, else `.`; a batch file runs through `cmd.exe /e:ON /v:OFF /d /c` with its arguments quoted as Rust quotes them since CVE-2024-24576; a reaped child's whole status passes through the run's status words (`__set_run_status`), no primitive widened; a relative program path is this process's directory's, not the `cwd` given's

**Rationale.** The owner's acceptance of the recommendations (2026-11-15). Each is the choice of Rust's or Python's standard library, or Linux's behaviour where a program would see a difference; the import library and the per-platform error texts ([[MYLA-716]]) are later steps

<a id="d226"></a>
### D226: Windows' poller waits on the program's own handles under a lock of its own, never held across the wait

*2026-11-15*

**Decision.** ([[MYLA-705]], [[MYLA-703]]; *superseded by D236: an I/O completion port*): a wait copies the armed watches under the lock, waits without it (`WaitForMultipleObjects` on the processes and a wake event, a pipe looked at each millisecond) and records an event only for a watch still there, armed and the same; a watch forgotten wakes the wait and returns once it is over, so a handle is never closed while a wait holds it

**Rationale.** The owner's acceptance of the recommendation (2026-11-15). With workers, std.rt watches and forgets under its own lock while another worker waits: the lock-free poller crashed in 2 of 6 runs of 200 children on 4 workers, the locked one in none of 15. A `DuplicateHandle` per wait would keep a pipe open after the program closed it and costs two calls a handle; [[MYLA-706]]'s completion port replaces the wait

<a id="d225"></a>
### D225: On Windows a program named alone is looked for in each of `PATH`'s entries with each of `PATHEXT`'s extensions, not in the working directory first

*2026-11-15*

**Decision.** ([[MYLA-705]], D147); one named with a directory is itself, then itself with the extensions

**Rationale.** The owner's acceptance of the recommendation (2026-11-15). It is D147's search, as on Linux, and Rust's since it stopped searching the working directory; CreateProcess's own search looks in places a Linux-minded reader wouldn't expect and appends only `.exe`

<a id="d224"></a>
### D224: On Windows `kill` ends a child with `TerminateProcess` and the exit code 1; a child's status is always `Exited`, with all 32 bits of its code

*2026-11-15*

**Decision.** ([[MYLA-705]], D216)

**Rationale.** The owner's acceptance of the recommendation (2026-11-15). Rust's, Python's and Go's `kill` do the same; 137 would pretend a shell's signal, and `Signaled(9)` a status Windows never reported

<a id="d223"></a>
### D223: A module of the standard library may have a copy for a target, named as its platform module is

*2026-11-15*

**Decision.** *Changed by D306: a copy ends as its target's record says.* ([[MYLA-704]], D215): `std/path_windows.my` beside `std/platform_windows.my`, which the loader takes for `std/path.my` there (`for_target`), and `std/path_style_windows.my` for `std/path_style.my`, whose one constant std.fs and std.glob read. std.path is Windows' on Windows as Python's `os.path` is `ntpath`, and what it writes is `/` on every target

**Rationale.** The owner's acceptance of the recommendation (2026-11-15). Checking a program that imports std.path stays at 26.8 M instructions (26.7 M before); both rule sets in one `path.my` cost 29.9 M on every target, std.platform's flag 40.4 M. `/` keeps a program's output the same on every target, and Windows reads it. Declarations chosen per target ([[MYLA-245]]) would replace the copies

<a id="d222"></a>
### D222: Windows runs its tasks on workers as Linux does

*2026-11-15*

**Decision.** ([[MYLA-703]], superseding D221): threads of `CreateThread`, `MYLA_THREADS` or one per CPU of the process's affinity mask, at most 32; each thread's state block is the value of a TLS slot of its TEB (`TlsAlloc`, one of the 64 at `%gs:0x1480`), not `%fs`, which Wine holds; they park with WaitOnAddress and WakeByAddressSingle

**Rationale.** The owner's acceptance of the recommendation (2026-11-15). The TEB's `ArbitraryUserPointer` would save a load but is a word the loader and debuggers may write; the PE's static TLS costs the same two loads and a TLS directory to write. 4 CPU-bound tasks under Wine: 3.6 s on one worker, 1.3 s on four

<a id="d221"></a>
### D221: Until Windows has threads, its tasks run on one worker

*2026-11-15*

**Decision.** ([[MYLA-702]], [[MYLA-703]]; *superseded by D222: workers as on Linux*), as on wasm32 (D125): `MYLA_THREADS` is ignored there, and the worker's state block is addressed next to `%rip`, not through `%fs`, which Wine itself uses

**Rationale.** The owner's acceptance of the recommendation (2026-11-15). Refusing a program with tasks would refuse every program that loads std.process (even for `exit`) or std.test, and with them `myla test --target x86_64-windows`; [[MYLA-703]] gives Windows its workers

<a id="d220"></a>
### D220: A Windows error code with no cause is `Other` of Linux's errno of the same meaning, else of 4096 plus the code

*2026-11-15*

**Decision.** *Superseded by D250: Windows' own code.* ([[MYLA-702]], refining D219), as wasm32 maps WASI's ([[MYLA-426]]): `ERROR_DISK_FULL` is ENOSPC's `Other(28)`, "no space left on device"; a code Linux has no errno for is `Other(4096 + code)`, never taken for a Linux number

**Rationale.** The owner's acceptance of the recommendation (2026-11-15). std's texts name Linux's numbers; a Windows code as it is would read as an unrelated errno in every message (`ERROR_NOT_SAME_DEVICE` 17 as "file exists") until [[MYLA-716]]'s per-platform texts

<a id="d219"></a>
### D219: The platform's errors are std.ioerror's cause codes

*2026-11-15*

**Decision.** ([[MYLA-701]], under D209). A platform function that fails returns minus a cause code, a numbering of its own and not Linux's errnos: 1 to 21 `IoError`'s causes in its order, 32 to 35 those std acts on itself (`WOULD_BLOCK`, `IN_PROGRESS`, `BAD_HANDLE`, `NOT_A_TERMINAL`), 256 plus a system's own code for the rest. Each platform module maps its system's codes; an error type's `Other` shows Linux's errno for a cause it has no variant for, on every target, as before

**Rationale.** The owner's acceptance of the recommendation (2026-11-15). A Windows code can't be read as a cause (`ERROR_FILE_NOT_FOUND` is 2, Linux's ENOENT too); nothing above the platform compares a system's number. Linux's errnos as the numbering would let an unmapped Windows code collide with one; a `Result<int64, IoError>` from every platform function would put an enum on the hot paths and std.ioerror into every program

<a id="d218"></a>
### D218: A file's permissions stay POSIX's bits on every target

*2026-11-15*

**Decision.** ([[MYLA-701]], under D209). `Metadata.permissions` is `0o7777`'s bits everywhere: a platform without them gives what its system has as such bits (wasm32 from the kind, Windows from the read-only attribute: 0o444 or 0o666, 0o555 or 0o777 for a directory) and ignores the mode given to `make_dir` and `OpenOptions.mode`. The type bits are gone from every interface: a kind is `FileKind`

**Rationale.** The owner's acceptance of the recommendation (2026-11-15). Programs that read or set `permissions` keep working on every target with one `std.fs`. Rust's portable `readonly: bool` or an `Option<int32>` would break them; a `readonly()` method can come beside the bits later

<a id="d217"></a>
### D217: A target is a record

*2026-11-15*

**Decision.** ([[MYLA-700]]; the part of [[MYLA-262]] the Windows port needs). `selfhost/target.my`'s `Target` holds the OS, architecture, object format, the programs' suffix, the platform module (`std/platform_windows.my` for Windows), the tools from any machine and on the target's own, the emulator and whether its programs start processes; `parse_target` is the one place a name is read. A target the compiler can't build for yet is refused before the program is loaded. Windows' programs are `a.exe` and a project's `build/<name>.exe`, and start no processes (`spawns: false`, so a test harness runs its cases as runs of itself, as on wasm32) until [[MYLA-705]]

**Rationale.** The owner's acceptance of the recommendation (2026-11-15). What differs between targets is in one place instead of strings and three-way chains, and the driver runs each target's tools by the record, naming a missing one. Refusing first says a Windows build isn't supported rather than listing a program's errors; Windows runs only `.exe` files by name; the first `myla test --target x86_64-windows` needs no `CreateProcess`

<a id="d216"></a>
### D216: What Windows defines differently

*2026-11-14*

**Decision.** *Changed by D247: `-g` gives Windows DWARF debug information.* ([[MYLA-703]], [[MYLA-705]], [[MYLA-707]]). `exit(code)` passes the code with its 32 bits; tests compare `n & 255` as D191 does. Ctrl-C and the console's close event are SIGINT and SIGTERM to `std.signal`. A stack overflow is caught by a vectored exception handler on the guard page and reported as on Linux. No debug information at first, as on aarch64

**Rationale.** The owner's acceptance of the recommendation (2026-11-14, the Windows plan, [[MYLA-165]]). It keeps what the targets promise alike the same and leaves the rest to the Targets page; CodeView or DWARF in PE can come later

<a id="d215"></a>
### D215: Text and paths on Windows

*2026-11-14*

**Decision.** ([[MYLA-702]], [[MYLA-704]]). Strings stay UTF-8 in Myla and are UTF-16 only in calls of the Windows API; `std.path` takes `/` and `\` and drive letters; `"\n"` is written as is, without a CRLF translation; the console is switched to UTF-8

**Rationale.** The owner's acceptance of the recommendation (2026-11-14, the Windows plan, [[MYLA-165]]). A program prints the same bytes on every target ([[Language/Targets]], "The same on every target")

<a id="d214"></a>
### D214: Windows is cross-built first, bootstrapped on Windows later

*2026-11-14*

**Decision.** ([[MYLA-702]], [[MYLA-709]]). `myla build --target x86_64-windows` on Linux comes first, with `myla.exe` a CI artifact; the bootstrap on Windows, with a third seed and Git Bash, follows

**Rationale.** The owner's acceptance of the recommendation (2026-11-14, the Windows plan, [[MYLA-165]]). The scripts are bash; D207 makes the third seed cheap when it comes; Git Bash is on GitHub's Windows runners

<a id="d213"></a>
### D213: Windows is tested under Wine and on a Windows runner

*2026-11-14*

**Decision.** *Changed by D296: tests run on native runners, Wine only for local experiments.* ([[MYLA-702]], [[MYLA-708]]). Wine runs the target suites on CI's Linux runner, as qemu does for aarch64 (`MYLA_EMULATOR`); a `windows-latest` job runs what Wine can't prove, as `bootstrap-arm64` does

**Rationale.** The owner's acceptance of the recommendation (2026-11-14, the Windows plan, [[MYLA-165]]). Wine is cheap and fits the harness, but isn't Windows: the console, IOCP and processes differ in places

<a id="d212"></a>
### D212: A Windows program links only system libraries, no C runtime

*2026-11-14*

**Decision.** ([[MYLA-702]]). `kernel32`, `ws2_32` for sockets and `bcrypt` for random bytes; not `ntdll`'s native API

**Rationale.** The owner's acceptance of the recommendation (2026-11-14, the Windows plan, [[MYLA-165]]). As the Linux programs use no libc: small, static and always present; `ntdll` is undocumented

<a id="d211"></a>
### D211: Windows builds with LLVM's assembler and linker

*2026-11-14*

**Decision.** ([[MYLA-702]]). clang assembles the backend's GAS text into COFF objects, `llvm-dlltool` makes the import libraries from a list of the functions used, `lld-link` links the executable

**Rationale.** The owner's acceptance of the recommendation (2026-11-14, the Windows plan, [[MYLA-165]]). D117 and D125 allow LLVM's assembler and linker; one toolchain on Linux CI and on Windows (LLVM for Windows ships both), and no Windows SDK

<a id="d210"></a>
### D210: The Windows port goes in steps, a feature `Unsupported` until its step

*2026-11-14*

**Decision.** ([[MYLA-702]] to [[MYLA-707]]). A hello world as a static `.exe`; then memory, threads, thread-local state and stack overflow; files and paths; processes; the poller on IOCP and sockets; the terminal and signals. What isn't there yet is `Unsupported` (D129), as on wasm32

**Rationale.** The owner's acceptance of the recommendation (2026-11-14, the Windows plan, [[MYLA-165]]). Each step is tested, and the suites show what is left

<a id="d209"></a>
### D209: The platform interface in Myla's terms before the Windows port

*2026-11-14*

**Decision.** ([[MYLA-701]], the part of [[MYLA-265]] the port needs). Platform functions give errors as Myla's causes (D129), a directory's entries as names and kinds, a file's kind and size, and the poller and processes as operations a target may lack; a test holds every platform module to the same functions

**Rationale.** The owner's acceptance of the recommendation (2026-11-14, the Windows plan, [[MYLA-165]]). Translating Windows into Linux's shapes (errnos, `getdents64` records, `st_mode` bits, epoll) would be the port's largest and most fragile part; the same change removes wasm32's translation

<a id="d208"></a>
### D208: The website

*2026-11-14*

**Decision.** ([[MYLA-159]]). An Angular 22 app in `website/` (standalone components, signals, zoneless, lazy routes), static, deployed to GitHub Pages by CI on a push to master; no backend, a learner's progress kept in the browser. Its docs are the wiki's language and library pages, converted at build time (`website/scripts/content.mjs`): the wiki stays the single source. Its API reference is generated from `lib/std` by the self-hosted parser (`tools/doc`). Every `myla` code block is a CodeMirror 6 editor running the real checker and interpreter (`play.wasm`, MYLA-158) in a Web Worker; this supersedes MYLA-159's Monaco. The learn area's exercises are `.my` files in `learn/` with `#test` cases, which CI checks fail as given and pass solved

**Rationale.** The owner's choices (2026-11-14): CodeMirror 6, GitHub Pages, a full first version. CodeMirror is about 150 KB and cheap per instance, so a reference page can hold dozens of live editors, where Monaco is about 3 MB and heavy per instance; it also works on phones. Generating the docs and the reference from the wiki and the sources keeps them from drifting, and checking every example and exercise with the toolchain keeps them from going stale

<a id="d207"></a>
### D207: A seed is updated only when it can't bootstrap the sources; CI publishes each master commit's seeds and tools

*2026-11-13*

**Decision.** ([[MYLA-629]]; supersedes D156). `bootstrap/seed.s` and `bootstrap/seed-aarch64.s` need not be the compiler of the sources they are committed with: they must bootstrap them (stage 0 builds the current compiler, stages 2 and 3 at the fixed point), checked by `scripts/check-seed.sh` and CI's bootstrap jobs, each seed on its own machine. When the compiler or the standard library starts using something the seed doesn't know (a primitive, a runtime variable, an attribute), the branch stages a new seed: a commit of the compiler's side, a `Stage:` commit of `scripts/update-seed.sh`'s seeds, then the use. `selfhost/embedded_std.my` stays required current. On a push to master CI uploads that commit's seeds for every target and each machine's `myla` and `myla-lsp` as workflow artifacts (90 days); tagged releases can replace them

**Rationale.** The owner's decision (2026-11-13), before Windows adds a third seed. A seed in every pull request made every parallel pull request conflict on the seeds and grew the history with each one; an older seed that still bootstraps the sources is an older compiler whose output the fixed point proves. The seeds stay in the repository rather than only in artifacts or releases: artifacts expire (90 days at most on a public repository) and need a token to download, and a commit must bootstrap from what it carries; a release pinned by a lock file can come later

<a id="d206"></a>
### D206: Linear algebra in JSON is arrays

*2026-11-13*

**Decision.** ([[MYLA-587]]). `Vec2`–`Vec4` are the arrays of their components (`[1.0, 2.0, 3.0]`), `Mat2`–`Mat4` of their elements column by column (16 numbers for a `Mat4`), `Quat` `[x, y, z, w]`, `Vector` the array of its elements, `Matrix` `{"rows", "cols", "data"}` with its data column by column; written by hand in the generated modules, not derived. A wrong length, an element that isn't a number, and a `Matrix` whose data doesn't fit its shape are errors with their path

**Rationale.** The owner's choice (2026-11-13), of arrays, derived objects (`{"x": 1, …}`) or none. Arrays are what glTF, three.js and the GPU APIs use, so a later std.gltf reads a node's `translation`, `rotation` and `matrix` directly, and they are a third of the size. The cost, measured: the modules import std.json, which made checking a program that uses std.vector 34 → 47 ms and building it 148 → 174 ms (before the impls)

<a id="d205"></a>
### D205: Huge pages for the commands that check or compile

*2026-11-13*

**Decision.** ([[MYLA-608]]). `myla check` and `myla build`, `gen_main` (the bootstrap's stages) and the language server ask for transparent huge pages for their heap at their start (std.rt's `heap_huge_pages`): every chunk mapped afterwards is advised `MADV_HUGEPAGE`, and the current arena goes on from its next 2 MiB boundary. A program, built or interpreted (`myla run`, `test`, `repl`), doesn't, unless it calls `heap_huge_pages` itself

**Rationale.** The owner's acceptance of the recommendation (2026-11-13). A third of a hello world's check was page faults on a few MB of fresh heap: 5.05 to 5.72 ms of CPU and 1,130 faults before, 3.81 to 4.45 ms and 112 after (MYLA-359's 5 ms). For every program with tasks it would cost 0.2 ms at start and 2 MiB a worker; for an interpreted program, whose heap is the program's, an occasional stall of up to a second zeroing 2 MiB pages (round 6's follow-up). An environment variable would help only whoever sets it

<a id="d204"></a>
### D204: Polymorphic recursion is a type error for every command

*2026-11-13*

**Decision.** ([[MYLA-543]]; with [[MYLA-415]], [[MYLA-544]]). A generic function that asks, directly or through others (a lambda, a method, an imported module, a generic type), for an instance of itself with a larger type (`grow<T>` calling `grow<[T]>`) is refused at the call that makes the type larger, by `myla check`, `run` and `build` alike, whether or not the program calls it. The checker refuses what it can see; the build's instance limit refuses what it can't (a recursion through a trait's method, whose impl depends on the type)

**Rationale.** The owner's acceptance of the recommendation (2026-11-13). `myla check` said `ok` and the interpreter ran what `myla build` refused; an error only some commands give is a program that works until it is built. As D119 refuses a `become` the build can't make, and as Go's instantiation-cycle rule. The alternatives: only in `check` and `build`; only a recursion reachable from `main`; the build alone

<a id="d203"></a>
### D203: `#track_caller`

*2026-11-13*

**Decision.** *Changed by D799: a trait's function without `self` may have it too.* ([[MYLA-435]]). A function, or a method of a type's own `impl` (generic too), under `#track_caller` reports its caller's position: its `panic`, `assert` and `unreachable` fail at its call, and a call from one such function to another passes its own caller's position on; the other runtime errors in it (an index, a key, an overflow) keep their own position, and so does a lambda in it. Open to every program. Natively the position travels as a hidden last argument word, the address of the call's position record, so the attribute is refused on an async function, an actor's or a trait impl's method and the entry point, and such a function can only be called (no function value, partial application or `become`). std.option's `expect`s (an `Option`'s and a `Result`'s) and std.args' spec and name checks use it

**Rationale.** The owner's acceptance of the recommendation (2026-11-13). A failing `expect` pointed into `<myla>/std/option.my`, a bad spec into `args.my`: the mistake is the caller's. As Rust's `#[track_caller]`. A std-only attribute costs the same and helps less; a `Location` value with `caller()` can come on top of this; walking the stack needs unwind tables, which wasm32 hasn't; inlining `expect` still gives std's position. The cost: one `leaq` a call (the compiler's assembly 0.011 % larger)

<a id="d202"></a>
### D202: std.http's router

*2026-11-13*

**Decision.** ([[MYLA-613]]). A route is a method, a path pattern and a handler `(Request) -> Response`; a `Router` holds its routes in a map by method and pattern under a base path and is a handler itself (`r.handler()`), so sub-routers (`mount`), static files (`static_files`) and middleware (`wrap`, a function from a handler to a handler, the first added outermost) are all built from that one shape. Patterns take literal segments, `{name}`, `{name:int}` and a last `{name:path}`; the most specific matching route answers whatever the order routes were added in (literal 3, `int` 2, parameter 1, rest 0; ties: the first added); a path matched only for other methods is 405 with `Allow`, else 404. Handlers read `req.param(name)`/`param_int`; typed endpoints are plain functions of `#derive(Json)` types made handlers by `http.json` and `http.json_body` (a body that doesn't decode is 422)

**Rationale.** The owner's design (2026-11-13): routes and routers both a base path and a handler, the router a map of routes, which gives sub-routers, static mounts and middleware without more concepts; a later attribute (`#route(GET, "/api/user/{id:int}", UserDTO)`) desugars into these calls. Specificity instead of registration order, so `/users/me` beside `/users/{id}` needs no care, as in FastAPI's common pitfall. Handlers stay sync for now: closures can't be async yet, and `serve`/`serve_n` take sync handlers

<a id="d201"></a>
### D201: The linear algebra library's shape

*2026-11-13*

**Decision.** ([[MYLA-587]]). `std.vector`, `std.matrix` and `std.quaternion` are `float64`; `std.vector32`, `std.matrix32` and `std.quaternion32` are their `float32` twins with the same names (`vector32.Vec3`), each pair generated from one template (`scripts/gen_std_linalg.py`), converting into each other (`to_f32`, `to_f64`). The common sizes are their own types (`Vec2` to `Vec4`, `Mat2` to `Mat4`, `Quat`) beside `Vector` and `Matrix` of any size, whose shapes are checked when they run. Matrices are column-major, multiply column vectors (`m * v`) and build right-handed transforms; `m[(row, col)]` is an element, `m[i]` a column. Construction is free functions (`vec3(x, y, z)`, `mat4(c0, c1, c2, c3)`, `translation(v)`) and the traits of `std.algebra`: `Zero`, `One` (also on every number type) and `Identity` (`Vec3.zero()`, `Mat4.identity()`, `T.zero()`)

**Rationale.** The owner's choices (2026-11-13): both precisions, column-major, construction through traits. Myla has no overloading, so one module with both precisions would need two names for every constructor and transform; two modules keep one vocabulary. Column-major and column vectors are the GPU APIs' and glam's; types have no static functions, and D172's trait functions give `Mat4.identity()`

<a id="d200"></a>
### D200: Operator traits take type arguments; `Neg`, `Index` and `IndexSet`

*2026-11-13*

**Decision.** ([[MYLA-612]]; extends D52, D53). `Add<R, O>`, `Sub`, `Mul`, `Div`, `Rem` with `fun mul(self, other: R) -> O`; a bare `Mul` is `Mul<Self, Self>`, `Mul<R>` `Mul<R, Self>`, so every impl and bound written before keeps its meaning. A type implements a trait once per right operand's type, the operands' types picking the impl and its result; a number may implement one with a struct or enum on the right (`2.0 * v`). `Neg<O>` gives unary `-`, `Index<I, O>` `x[i]`, `IndexSet<I, V>` `x[i] = v` (the place first, as a method call takes it, D193). An integer literal never becomes a float beside an operator either: with only `Mul<float>`, `v * 2` is an error. The right operand of such an impl can't use the impl's type parameters, and an impl's method beside others of its trait is named by its right operand's type (`mul$float64`), reached through the operator

**Rationale.** The owner's choice of option A of [[MYLA-612]] (2026-11-13), with `Neg` and `Index` in the same round. Vector, matrix and quaternion code ([[MYLA-587]]) is unreadable as method calls; Rust's `Mul<Rhs>`, without associated types (D55, D171), its result a type argument instead. Overloading by parameter types (Swift) would reach every call, lambda and function value; built-in vector types would leave out quaternions, big integers and money

<a id="d199"></a>
### D199: Floats have methods

*2026-11-13*

**Decision.** ([[MYLA-585]]; with D164). `float32` and `float64` get their operations as methods, from an implicit module `std.float` loaded into every program as `std.int` is: `x.abs()`, `x.sqrt()`, `x.floor()`, `a.atan2(b)`, `x.is_nan()`, `x.to_bits()`, …, the same at both widths. `std.math` keeps its functions, which implement them

**Rationale.** The owner's decision (2026-11-13). Numeric code read inside out as nested `math.f(…)` calls, and only `float64` had them; D164's convention, operations on built-in types as methods of implicit std modules, already gave the integers theirs

<a id="d198"></a>
### D198: Floats are `Hash`; hashing a NaN is a runtime error

*2026-11-13*

**Decision.** ([[MYLA-586]]; supersedes D163's "floats aren't"). `float32` and `float64` are `Hash`, so floats, and tuples, lists, `Option`s and derived types holding them, can be map keys; `-0.0` and `0.0`, which are `==`, hash alike. Hashing a NaN is a runtime error, interpreted and natively alike

**Rationale.** The owner's decision (2026-11-13), revising D163. Vector, colour and coordinate types ([[MYLA-587]]) need float keys, and hashing `to_bits` by hand put the zero and NaN pitfalls on every user. NaN, unequal to itself, would be a key no lookup finds; failing at the hash makes that visible at once

<a id="d197"></a>
### D197: A timing is a comparison or is pinned

*2026-11-13*

**Decision.** ([[MYLA-610]]). Everywhere, in the code's comments, the wiki and the tasks, a measured time is either a comparison with another ("C took 10 s, Myla 20 s"; "before the change 12 ms, now 7 ms") or pinned with the date and the git hash it was measured at: `(2026-11-13, 748f3c2)`. A comment avoids timings where its reason stands without one: it says what the code does and why ("the import costs every importer check time"). The wiki keeps the timings it needs (a benchmark without its timings is useless), compared or pinned

**Rationale.** The owner's decisions (2026-11-13). A bare figure goes stale without a sign: `lib/std/task.my`'s "about 2.5 ms of checking" and `lib/std/time.my`'s "16 ms" were measured before the lazy modules ([[MYLA-554]]). A comparison holds while both sides are measured the same way; a date and a commit tell a reader how old a figure is and what to measure again

<a id="d196"></a>
### D196: A function's local labels are named by its name

*2026-11-13*

**Decision.** ([[MYLA-552]]): its blocks and branches are `.L<name>_<n>`, its positions' records `.L<name>_p<n>` and its epilogue `.L<name>_ret`, under the mangled name its symbol `myla_<name>` has (`.Lmain_3`, `.Llexer$Lexer.peek_ret`), numbered from 1 in each function

**Rationale.** The owner's decision (2026-11-13): "whatever a human user can comprehend best". A reader of the assembly, a seed's diff or a debugger's disassembly sees whose label it is. The alternative first built, six digits of the name's hash, kept the seeds smaller (3.8 % more on x86-64 than the labels counted over the program, against 17 %)

<a id="d195"></a>
### D195: A wait on a closed notifier returns at once

*2026-11-12*

**Decision.** ([[MYLA-548]]; changes D189's "a closed notifier a runtime error", [[MYLA-419]]). `n.wait()` and `n.wait_timeout(ms)` on a notifier that is closed, before the wait starts or while it starts, give false at once, as a closed channel's `recv` gives `None` and as a wait parked before the close does. Only a forged handle, a `Notifier` no `task.notifier()` made, stays the runtime error `use of a closed notifier`

**Rationale.** The owner's acceptance of the reviewed recommendation (2026-11-12, [[Project/Review-2026-11-12]] §4). By D189 the wait was a runtime error, but a close can't be ordered against a wait that is starting on another worker: a test with six waiters closed 1 ms after they announced themselves died in 2 of 9 runs

<a id="d194"></a>
### D194: A recursive enum is a map key natively too

*2026-11-12*

**Decision.** ([[MYLA-543]]; with D163). A recursive enum that is `Eq + Hash` (`#derive(Eq, Hash) enum Lst { Nil, Cons(int, Lst) }`) is a map key in a build as it is interpreted: `[Lst: int]` builds and runs, where it was `internal error: main can't be lowered to the IR`

**Rationale.** The owner's acceptance of the reviewed recommendation (2026-11-12, [[Project/Review-2026-11-12]] §4, C11). D163: every `Eq + Hash` type is a key, and the interpreter already takes this one. The alternative, a checker error with a real message, would make an exception to D163

<a id="d193"></a>
### D193: A method call on a place takes the place before the arguments

*2026-11-12*

**Decision.** *Refined by D268: the place's last element is found after the arguments.* ([[MYLA-543]]; with [[MYLA-238]]'s rule in [[Language/Expressions-and-operators#evaluation-order]]). `place[i()].push(v())` evaluates the receiver's place first (its indices and keys, left to right, once), then the arguments, as the interpreter does and as every other method call does: `c.g[c.k()].push(c.v())` runs `k`, then `v`. Native code, which ran the value first, changes. The container is still written only after both, so MYLA-4's rule (a write evaluates its value before it touches the container) holds

**Rationale.** The owner's acceptance of the reviewed recommendation (2026-11-12, [[Project/Review-2026-11-12]] §4, C9). The two runners disagreed on one program; one order for every method call is the one to keep, and the interpreter is the oracle

<a id="d192"></a>
### D192: A signal doesn't leave the terminal raw

*2026-11-12*

**Decision.** ([[MYLA-548]]; with D187). While std.term holds the terminal raw, the runtime catches SIGINT, SIGTERM and SIGHUP; on one it restores the terminal's mode, as D187's exit hook does, and ends the program as the signal would have. Outside raw mode those signals are left as they were. SIGKILL can't be caught and still leaves the terminal raw

**Rationale.** The owner's acceptance of the reviewed recommendation (2026-11-12, [[Project/Review-2026-11-12]] §4). D187 says raw mode ends with the program, and Ctrl-C is the commonest way a terminal program ends; a death by signal left the terminal raw, as [[Language/Standard-library/Term]] documents

<a id="d191"></a>
### D191: A test child's report is a framed record the runtime writes

*2026-11-12*

**Decision.** ([[MYLA-547]]; supersedes D189's "a child's verdict as a mark on stderr", [[MYLA-418]]). In a test child (a case `myla test --native` runs in a process of its own), and only there, the runtime writes how the case ended (its verdict when it returns, a runtime error with its whole message, an `exit` with its status) as a framed record on stderr, which nothing the case writes can pass for or cut short. What the case writes on stderr is passed on as it is. So a multi-line panic is matched whole (C5), a case can't forge the protocol's marks, and a case that writes a line `runtime error: …` and then calls `exit(1)` is reported as the exit it is

**Rationale.** The owner's acceptance of the reviewed recommendation (2026-11-12, [[Project/Review-2026-11-12]] §4, C5). Stderr alone can't tell a multi-line panic from an `eprint` followed by a panic: `[panic("a\nruntime error: b")]` passed interpreted and failed natively. It takes up the alternative D189 set aside, the runtime marking its own report, which also closes the forged marks and the confusion MYLA-418 declared; the other choice was to document a second limit

<a id="d190"></a>
### D190: A kept HTTP connection waits parked on the reactor, holding no worker

*2026-11-12*

**Decision.** ([[MYLA-468]], with [[MYLA-518]]). std.http parks its listener and every idle kept connection on a std.rt lot (sockets on the reactor with no frame waiting); a worker takes a socket from the lot when it is ready, serves the requests that have arrived and parks it again, so `workers` bounds the requests served at once, not the connections open. `idle_ms` and `keep_alive_ms` are the parking deadline, enforced by a keeper task; `read_ms` and `write_ms` apply only while a read or write waits. The lane's proposals (`max_connections`, bursts of accepts, keep-alive counted from the accept) are open in the task

**Rationale.** The owner's choice of alternative 1 for MYLA-468 (2026-11-11): idle clients can no longer hold every worker, so a server with few workers stays responsive under many kept or silent connections (measured in the task)

<a id="d189"></a>
### D189: Round 5's built proposals are accepted

*2026-11-11*

**Decision.** ([[Project/Review-2026-11-09]], [[Project/Review-2026-11-10]]). Each package task's proposals stand as built, the alternatives in the task: the interpreter's misses as `internal error: …` runtime errors, type parameters bound at every generic call, a packed `[uint8]` unpacked for good on a change ([[MYLA-414]]); instance limits of 64 types deep and 4,096 parts, a missing struct, enum or list key natively `map key not found` ([[MYLA-441]]), only operands that may touch their container computed first ([[MYLA-415]]); an unread body as an empty block with an empty range, `(f<A, B>(x))` a tuple of comparisons (D186), an f-string hole's brackets closed in it, a `#test` skipped where it may stand lexically ([[MYLA-416]]); a child's verdict as a mark on stderr, a `lib/std` file loaded with its own library, the host's platform module refused for another target ([[MYLA-418]]); `SpawnError.WorkingDir(errno)`, a closed notifier a runtime error, notifiers closed per waiter, handles from 2^23 ([[MYLA-419]]); `io.short_reads` public, a CSV record given at its line end ([[MYLA-420]]); a port's leading zero refused, the server's limits idle 5 s, read 20 s, write 30 s, only idempotent requests retried, NUL and bare CR refused in fields ([[MYLA-422]]); tar owners as `int64`, a bad pax number `BadHeader`, `max_output` as a default parameter, the tar reader as strict as Python's ([[MYLA-423]]); TOML nested at most 100 deep, NaN and the infinities written as JSON `null`, a `uint64` above 2^63 left to `encode`'s float and documented (no `Json.UInt`), the W3C suite fetched, YAML 1.1's misreadings quoted ([[MYLA-424]]); a negative width a runtime error, `Duration.abs()` of the minimum the maximum, `Heap.iter()` in pop order, `Set`'s `==` order-free ([[MYLA-425]]); `wrap` and `columns` in characters, `ints` a `Result`, a WASI errno past preview 1's as `4096 + e`, `localhost` the loopback everywhere, the terminal's own exit hook, an invalid argument spec a panic ([[MYLA-426]]); toml on std.bytes' UTF-8 check ([[MYLA-428]]); maps shrinking below an eighth of their capacity ([[MYLA-429]]); the `fits` intrinsic ([[MYLA-430]]); `std.ioerror`, std.rt read whole ([[MYLA-432]]). Kept for now: the task runtime a program importing std.process gets from that module's test function, a possible future optimisation ([[MYLA-504]]) *"A child's verdict as a mark on stderr" superseded by D191: a framed record the runtime writes in a test child. "A closed notifier a runtime error" changed by D195: a wait on a closed notifier returns at once; only a forged handle stays an error.*

**Rationale.** The owner's acceptance of the recommendations (2026-11-11). Each was built and measured in its lane; rows 3 and 9 of the owner's table were decided otherwise (D188, and the module named in `does not export`, [[MYLA-417]])

<a id="d188"></a>
### D188: `myla build` of a file without an entry point is an error of its own

*2026-11-11*

**Decision.** ([[MYLA-415]]). It says `error: no entry point: define '#main' or a function named 'main'` (the kind `error`, not `type error`: nothing is wrong with the program's types), exits 1 and writes nothing, on every target; `myla run` keeps its runtime error. Once Myla has a foreign function interface ([[MYLA-166]]), such a file builds into a library instead ([[MYLA-505]])

**Rationale.** The owner's decision (2026-11-11). Before MYLA-415 such a build exited 0 and wrote a program that did nothing; a type error named the wrong kind of mistake, and a library is what a file without an entry will mean once other code can call it

<a id="d187"></a>
### D187: Raw mode ends with the program

*2026-11-10*

**Decision.** ([[MYLA-350]]). std.term registers an exit hook with the runtime when it enters raw mode, and the hook restores the terminal's mode on every end of the program: a return from `main`, `exit`, a panic and any other runtime error. Leaving raw mode removes the hook

**Rationale.** The owner's acceptance of the reviewed recommendation (2026-11-10, [[Project/Review-2026-11-09]] §4). A panic in raw mode left the user's shell raw; `myla repl` runs the line editor

<a id="d186"></a>
### D186: Where D169's type arguments are tried

*2026-11-10*

**Decision.** ([[MYLA-373]]; narrows D169). `a < b, c > (d)` is read as one generic call only in a call's argument list, as in C#. In a list, map or tuple literal it is two comparisons, and each hole of an f-string is parsed on its own, so `f"{a < b} {c > (a)}"` is two comparisons. The look-ahead has a budget, so a long run of comparisons is parsed in linear time

**Rationale.** The owner's acceptance of the reviewed recommendation (2026-11-10, [[Project/Review-2026-11-09]] §4). MYLA-373's scan read f-string holes and list and tuple literals as one call (a regression) and was quadratic (32,000 comparisons in a list: 25 s). A generic call with two type arguments inside a literal is rare; a `let` with the type written covers it

<a id="d185"></a>
### D185: The process and walk APIs of MYLA-378 and MYLA-363, as built

*2026-11-10*

**Decision.** A child's stdin from another child's stdout is `Command.stdin_from_stdout(ChildStdout)`, not a `Stdio` variant; following symbolic links is `glob.walk_with(dir, follow_links: bool)`, not an options builder, and a directory already being walked is skipped silently; a path's status is one primitive, `__path_stat(path, follow)`, as WASI and Windows take a flag

**Rationale.** The owner's acceptance of the reviewed recommendation (2026-11-10, [[Project/Review-2026-11-09]] §4). Both were built and signed off in review; no caller needed the other forms

<a id="d184"></a>
### D184: Overflow in library code

*2026-11-10*

**Decision.** (with D175). The standard library's arithmetic on numbers it doesn't control follows one rule: (1) a parser of outside input (HTTP, tar, TOML, JSON, YAML, CSV, number parsing) returns its error for a number out of range, never traps or wraps; (2) an argument outside the range a function documents (a width, a capacity, a count, a duration) is a runtime error whose message names the argument; (3) arithmetic wraps, through the `wrapping_*` methods, only where the algorithm is defined to wrap (hashes, digests, checksums, random generators). Nothing may rely on a plain build's wrapping

**Rationale.** The owner's acceptance of the reviewed recommendation (2026-11-10, [[Project/Review-2026-11-09]] §4). D175 made such arithmetic trap where checked and wrap where plain: one chunked HTTP request killed a checked server and passed a plain one's body limit (H7); `to_hex`'s width, `Duration.abs`, `deque.with_capacity` and tar's pax numbers did the same (M18)

<a id="d183"></a>
### D183: An expected runtime error matches exactly on every runner

*2026-11-10*

**Decision.** ([[MYLA-312]]; changes the native prefix rule of [[Language/Attributes-and-testing]]). A case `[panic("boom")]` passes only when the call fails with exactly `boom`, natively as interpreted. Native runtime errors carry the interpreter's texts, values included (`map key 5 not found`, `index 7 out of bounds for length 3`), so any runtime error can be expected on both runners, and the parity tests compare stderr

**Rationale.** The owner's acceptance of the reviewed recommendation (2026-11-10, [[Project/Review-2026-11-09]] §4). The prefix rule let `panic("bo")` pass `[panic("boom")]` natively, and no spelling of an index error passed on both runners (M9)

<a id="d182"></a>
### D182: `Option` and `Result` are `Hash`

*2026-11-10*

**Decision.** ([[MYLA-379]]; with D163). The prelude derives `Hash` for both beside `Eq`, so an `Option` or `Result` of hashable types is a map key, and a derived key struct may have such a field

**Rationale.** The owner's acceptance of the reviewed recommendation (2026-11-10, [[Project/Review-2026-11-09]] §4). `Eq` without `Hash` refused a derived key struct with an `Option` field

<a id="d181"></a>
### D181: Handles are table indices with a generation

*2026-11-10*

**Decision.** `File`, `TcpStream`, `TcpListener`, `UdpSocket`, `Child` and `Notifier` hold an index into a runtime table and the generation of its entry, not a descriptor or an address. Closing a handle frees its entry and advances the generation, so an operation through a copy made before the close, or through a value built by hand, fails as an operation on a closed handle does (an `IoError` for a stream, a runtime error for a notifier) and never reaches the descriptor or the memory the entry is reused for. The entry holds what the platform uses (a descriptor, a Windows `HANDLE`, an address)

**Rationale.** The owner's acceptance of the reviewed recommendation (2026-11-10, [[Project/Review-2026-11-09]] §4). A copy of a closed `TcpStream` wrote into, and closed, whichever socket got its descriptor next (M13), and `Notifier { id: 4096 }` was a wild pointer in safe code (H8). An opaque handle type would stop forging only; a generation catches both, for every handle type at once

<a id="d180"></a>
### D180: Text on a socket

*2026-11-10*

**Decision.** ([[MYLA-399]]; follows D177). `TcpStream` stays in bytes, without `read_str_async` and `write_str_async`. std.net gains an async line reader over a socket, which doesn't block its worker as `io.buffered(s)` does, and `str` gains `s.bytes()` in the implicit std.str, so text goes to any stream as `w.write(line.bytes())` without an import

**Rationale.** The owner's acceptance of the reviewed recommendation (2026-11-10, [[Project/Review-2026-11-10]]). The removed methods gave a chunk, not a line: four socket programs written before and after needed the same hand-written line buffer. The missing piece is an async line, which no form had; a trait method can't be async yet ([[MYLA-434]]), so there is no async `Read`

<a id="d179"></a>
### D179: Libraries' bodies are read when first needed

*2026-11-10*

**Decision.** ([[MYLA-359]], [[MYLA-413]]). (1) The bodies of the implicit modules' functions are lexed and parsed when a program first needs them, for the built-in library and for one named with `--stdlib` or `MYLA_STDLIB`. An unread body carries a marker, and compiling one is an internal error. (2) Once that marker, the list of standard functions the back ends call by name, and `IoError` in a module of its own are in, an imported standard-library module's bodies are read the same way (MYLA-413). (3) A program's own modules are always read and checked whole. A broken body nobody calls is caught by `myla check` and `myla test` of its module, `test_std_modules`, the language server, and `scripts/update-seed.sh`, which checks the implicit modules whole

**Rationale.** The owner's acceptance of the reviewed recommendation (2026-11-10, [[Project/Review-2026-11-10]]). Every contributor and the burn suite run with `--stdlib lib`: limiting laziness to the built-in copy would leave the path they use to two tests and cost every tool run in the repository 61 M instructions again. For a program's own modules `myla check` must keep meaning that everything type-checks

<a id="d178"></a>
### D178: A method may share its name with a field that holds no function

*2026-11-10*

**Decision.** ([[MYLA-406]]; refines D45). `c.keys` is the field and `c.keys()` the method, as in Rust; there are no method values (D46), so `c.keys` without `()` is the field. A field of function type keeps D45's rule: a method of its name is an error at the declaration. Where `x.f(…)` finds a method and the receiver's field `f` holds a function at that instantiation (a field of type-parameter type, `struct Cell<T> { get: T }` with `T` a function type), the call is an error: `bind the field first: let g = x.f`. A field that holds no function, called with `()` where no method has its name, is `type 'Lru' has no method 'keys'` with `help: 'keys' is a field of type '[int32]', not a function: read it without '()'`

**Rationale.** The owner's acceptance of the reviewed recommendation (2026-11-10, [[Project/Review-2026-11-10]]). D45's rule forbade the getter named like its field, `#derive(Eq, Hash)` on a struct with a field `hash`, and `impl Format` on one with a field `format`; with no orphan rule, a module couldn't implement a trait for another's type whose field had the method's name. Rust's whole rule needs the parentheses of `(h.on)(x)`, which the parser drops, and would make the call-site error's silent case (a method added beside a function field retargets `x.f(…)`) the general one

<a id="d177"></a>
### D177: `Read` and `Write` deal in bytes only

*2026-11-09*

**Decision.** ([[MYLA-399]]; refines [[MYLA-338]]'s traits). `Read` is `read` alone and `Write` is `write` and `flush`: `read_str` and `write_str` leave the traits. `Buffered` pulls bytes and keeps its text methods (`read_line`, `read_exact`, `read_to_end`), `BufferedWriter` gains an inherent `write_str`, and a stream implements one method less.

**Rationale.** Since [[MYLA-369]] a `str` and a `[uint8]` convert in one copy, and the byte path is now the faster one natively (a median of 106 ms against 132 ms for 50 MB of lines), so a text method of its own on every stream no longer pays for itself.

<a id="d176"></a>
### D176: std.toml reads and writes TOML 1.0, and `#derive(Toml)`

*2026-11-09*

**Decision.** ([[MYLA-407]]; refines D73 (1) and D172). (1) `std.toml` parses all of TOML 1.0, not D73's subset; a manifest and a lock file are TOML 1.0 documents whose own rules refuse values they have no use for (`'package.version' must be a string`). (2) `Toml` gains `Float(float64)`, `DateTime(TomlDateTime)`, `Date(TomlDate)` and `Time(TomlTime)`, the date and time kinds as structs of their fields (equal by value; the spelling isn't kept). (3) `#derive(Toml)` writes `ToToml` and `FromToml` against std.toml as `#derive(Json)` writes std.json's, and both share the derive's code; D172's "TOML reaches typed values through its `Json` conversion" is superseded. Enums are externally tagged as in JSON; TOML has no null, so an `Option` is only a struct's field, left out when `None`; `toml.encode` returns a `Result`, as a document must be a table; an integer field doesn't take a float. (4) The derive stays in std.toml: only programs that import it pay for it (check time about 35 → 52 ms).

**Rationale.** The writer ([[MYLA-402]]) could write values the subset couldn't read back; the owner chose the whole format over a writer that refuses them. The toml-test suite's TOML 1.0 files (208 valid, 509 invalid) are the measure, and `tomllib` agrees on generated documents.

<a id="d175"></a>
### D175: Integer overflow traps where programs are developed and tested

*2026-11-09*

**Decision.** ([[MYLA-311]]; refines D4, keeps D6). An `+`, `-`, `*` (and unary `-`, and `<<` past the width?) on integers that overflows its operand's width is the runtime error `integer overflow` in the interpreter (`myla run`, `myla repl`), under `myla test` (interpreted and `--native`), and in a build with `--checked`; a plain `myla build` wraps as D4 says, with no check. Code that wraps on purpose says so with `std.int`'s `wrapping_add`, `wrapping_sub`, `wrapping_mul` (and `checked_*`, `saturating_*` for the other intents): hashes, the random generator, digests, `std.num`, `std.rt` and `selfhost/` move to them. `int` stays `int32` (D6)

**Rationale.** The owner's choice of the recommendation (2026-11-09), Rust's model. AoC's F2: `2147483647 + 1` gave `-2147483648` with no error, the one finding that can produce a wrong answer quietly. Trapping where code is run and tested catches it there; release builds pay nothing

<a id="d174"></a>
### D174: A string slice's bound is refused only inside a well-formed character

*2026-11-09*

**Decision.** ([[MYLA-390]]; refines D143). `s[a:b]` stays by bytes. A bound is the runtime error `a slice bound inside a character` only when it falls strictly inside a well-formed UTF-8 sequence (a lead byte with its continuation bytes, as `s.chars()` decodes it); a bound beside a byte that belongs to no well-formed sequence is allowed, so a `str` holding binary data or broken text can be sliced anywhere such bytes are. With a step other than 1 the rule is unchanged

**Rationale.** The owner's acceptance of the recommendation (2026-11-09). Strings are bytes (D164); the check looked only at the byte at the bound (`10xxxxxx`), so DNS replies, XML input and terminal bytes failed at random, and four modules copied through `StringBuilder.append` to avoid it

<a id="d173"></a>
### D173: `IoError`'s text

*2026-11-09*

**Decision.** ([[MYLA-379]]; D168). `IoError` gets `message()` and `Format`: a lowercase description with the cause after it in parentheses, `not found (NotFound)`, `permission denied (PermissionDenied)`, `connection refused (ConnectionRefused)`, `error 5 (Other(5))`. `f"{e}"` and the test reports show that text

**Rationale.** The owner's acceptance of the recommendation (2026-11-09). Every module error has `message()` and `Format` (D168) but `IoError`; the cause's name stays visible for whoever matches on it, and several modules' private name tables go

<a id="d172"></a>
### D172: Trait functions without `self`, and serialisation by derive

*2026-11-08*

**Decision.** ([[MYLA-354]]). (1) A trait may declare, and an impl define, a function without a receiver, `fun from_json(j: Json) -> Result<Self, JsonError>`, called on a type or a type parameter: `Point.from_json(j)`, `T.from_json(j)` under a bound `T: FromJson`; it is not called on a value. (2) `#derive(Json)` on a struct or enum generates `impl ToJson` (`fun to_json(self) -> Json`) and `impl FromJson` against `std.json`'s `Json`; `json.encode(v)` and `json.decode<T>(text)` build on them; YAML and TOML reach typed values through their `Json` conversions. Fields are named as written (no renames yet: fields have no attributes); an `Option` field is absent when `None` and reads back from an absent field or `null`; unknown fields are ignored; a missing field, a wrong type, an integer out of its type's range or an unknown variant is a `JsonError` with its path (`$.items[2].label`, D168). Enums are externally tagged: `"Red"` for a variant without payload, `{"Circle": [1, 2]}` (`{"Some": x}` for one payload) for one with. Writing is infallible: a non-finite float is `null`, a `uint64` beyond `int64` a float

**Rationale.** The owner's choice of the recommendation (2026-11-08), which they had been about to ask for. Decoding has to make a `T` with no `T` in hand, which needs a function on the type; the same feature gives `Default`/zero traits (`iter.sum` without its zero) and constructors in traits. One derive against `Json` serves the three formats without a new value type

<a id="d171"></a>
### D171: Iterators

*2026-11-08*

**Decision.** ([[MYLA-353]]): `trait Iterator<T> { fun next(var self) -> Option<T> }` in the prelude, and a bound may name a generic trait with its arguments (`I: Iterator<T>`; D55's one impl per type makes `I` fix `T`). `for x in e` over a type implementing `Iterator<T>` is `var it = e; while let Some(x) = it.next() { … }`; lists, maps, strings and ranges keep their own loops. The adapters (`map`, `filter`, `take`, …) and consumers (`to_list`, `sum`, `fold`, …) are functions of `std.iter`, chained with `|>`: `xs.iter() |> iter.map(f) |> iter.sum()`; `xs.iter()` is `std.list`'s, `m.iter()` `std.map`'s. An iterator is a value: a copy keeps its own position. The list methods stay eager

**Rationale.** The owner's choice of the recommendation (2026-11-08). Natively a lazy pipeline was 4 times faster than the eager list methods, in constant memory; it needs no trait default bodies (option B) and no wrapper type (option C). A thin wrapper type with methods (`iter.of(xs).map(f)`) can be added on top if someone asks for it. Interpreted, `next` is 3 times slower than the eager methods, so `std.list`'s own methods don't move onto iterators

<a id="d170"></a>
### D170: A module's type by its module's name in a type position or a bound

*2026-11-07*

**Decision.** ([[MYLA-371]]): with `import std.args as args`, `fun cli() -> args.Spec` and `let p: num.ParseIntError = …` name the module's exported type, as `args.parse(…)` names its function. A dotted name in a type is resolved as the expression `m.T` would be (a module bound by `import … as`, or a nested path of one); `from … import` stays the other way. The grammar's type rule, the checker's resolution, tree-sitter and the language server follow. A bound names a module's trait the same way, `T: json.ToJson`, `I: m.Pair<T>` ([[MYLA-398]], 2026-11-09), as an impl's trait already did (`impl json.ToJson for P`)

**Rationale.** The owner's choice of the recommendation (2026-11-07). D164 makes "import the module, call `m.f`" the standard library's form, and two wave 2 lanes met the second import line a result's type needed. Extended to bounds on 2026-11-09 ([[MYLA-398]]): a bound is the one position MYLA-371 left out, and the review of round 4 kept it in this row

<a id="d169"></a>
### D169: Explicit type arguments on a call, parsed speculatively

*2026-11-07*

**Decision.** ([[MYLA-315]]; revises D34): `mk<int>()`, `deque.new<str>()`, `xs.mapped<str>(f)`. After a name in an expression, `<` is tried as a type-argument list, kept when it closes with `>` and the next token is `(`, else read as a comparison (C#'s and Swift's rule; no turbofish). The arguments seed the call's substitution before its arguments and expected type do; a count that doesn't match the type parameters is an error. A method's explicit arguments name its own type parameters, not its impl's *Narrowed by D186: only in a call's argument list; a literal's elements and each f-string hole read comparisons.*

**Rationale.** The owner's choice of the speculative form (2026-11-07). Since MYLA-315 an expected type fixes most calls; this covers the rest (`let d = deque.new<int>()`, a call statement, an argument of a generic call whose parameter is still open) and reads as the type positions do

<a id="d168"></a>
### D168: The two shapes of a module's error

*2026-11-07*

**Decision.** (refines D164 (3)): a bare enum when its variants carry different data or none (`ParseIntError { Empty, InvalidDigit(int), Overflow }`, `EncodingError`, `UrlError`, `TimeError`); a struct with a `kind` enum when every error has the same position (`CsvError { kind: CsvErrorKind, line: int, col: int }`, `IniError`, `RegexError`, `JsonError`). Both have `message()` and implement `Format`

**Rationale.** The owner's acceptance of the recommendation (2026-11-07), after wave 2 used both: a position shared by every error is a field once, not one in each variant, and `e.line` needs no `match`

<a id="d167"></a>
### D167: A map key's bound is written

*2026-11-07*

**Decision.** (refines D163): a type parameter used as a map key, in a signature or a body, needs `Eq + Hash` written where it is declared (`fun counts<T: Eq + Hash>(xs: [T]) -> [T: int]`, `impl<K: Eq + Hash, V> [K: V]`); the prelude's `get` and `std.map` write it. Without it, `map key type must be Eq and Hash, found 'T': it needs the bound 'T: Eq + Hash'`

**Rationale.** The owner's choice once the seed knew `Hash` (the wave 2 seed, 2026-11-07): MYLA-313 implied the bound in signatures only because the seed of the day couldn't compile a written one in `std.map`. Written bounds are one rule for signatures and bodies, and the bound is where a reader looks

<a id="d166"></a>
### D166: `std.hash` is implicit

*2026-11-07*

**Decision.** (extends D164 (1)): the impls of `Hash` for the built-in types are seen wherever a map key is, so `std.hash` joins the six implicit modules (seven now). Its checksums (FNV-1a, CRC-32, Adler-32) move to a module of their own, imported as any other, with [[MYLA-359]]

**Rationale.** The owner's acceptance of the recommendation (2026-11-07). `#derive(Hash)` and compound keys must work without an import; the 8 ms per program it adds goes with MYLA-359's check-time work

<a id="d165"></a>
### D165: A string's characters, order and the arithmetic of `char`

*2026-11-07*

**Decision.** ([[MYLA-318]]; the owner's acceptance, 2026-11-07). (1) `for c in s` visits the characters of `s`, each a `char`, as `s.chars()` gives them (U+FFFD for a byte outside a well-formed sequence), decoded as the loop goes; the bytes stay `s[i]`. (2) `<`, `<=`, `>`, `>=` order strings byte by byte, unsigned, a prefix first, and `str` is `Ord`. (3) `c - d` on two chars is an `int32`; `c + n` and `c - n` with an `int32` `n` are a `char`, checked to be a Unicode scalar as `n as char` is; the char is the left operand, the integer an `int32` only, two chars don't add. A char literal of at most 127 is still an integer where one is expected and beside an integer it doesn't move (`s[i] - 'a'`, `'0' + d` with `d: uint8`), but `'a' + 1` is now the char `'b'` (it was the `int32` 98)

**Rationale.** Found by Advent of Code (F9 of [[Project/AoC-2015-2021]]). By character, not by byte: it is what `chars()` gives and what text loops want (a byte loop has `s[i]`), as in Swift, Python and Go's `range`; one meaning for `for` over every string, whatever its bytes. Byte-wise order is what `list_dir` already sorts by, Rust's and Go's, and needs no locale. A char's distance and its moves are what `'p' - 'a'` and Caesar shifts mean; the result types keep D4: a distance is an integer, a moved char a char, and only `int32`, the type of a plain integer literal and of `c - d`, moves one, so `c + (d - c)` is `d` with no cast. The literal rule keeps every byte idiom of the library (`'0' + d` on a `uint8`) as it was

<a id="d164"></a>
### D164: The standard library's conventions

*2026-11-07*

**Decision.** ([[MYLA-319]]). (1) Operations on built-in types (`str`, `char`, the integers, lists, maps, `Option`, `Result`) are methods, each in a `std` module's `impl` (`impl str` in `std.str`); `std.str`, `std.char`, `std.int`, `std.list`, `std.option` and `std.map` are imported into every program implicitly ([[MYLA-320]]), not into the modules of `std`, which import what they use. Everything else is a function of its module (`import std.path as path`, `path.join(a, b)`). (2) Strings are bytes: search, split and trim work on bytes, character classes are ASCII, Unicode comes later. (3) A function that can fail returns a `Result` with an error enum of its module, as `IoError` is (D129); `Option` means only "there is none". (4) Rust's names where Rust has the operation; a method that changes its receiver is a `var self` method (`xs.sort()`), one that returns a new value has a past participle or a noun (`xs.sorted()`). (5) Every public function has `#test` cases where it has values to compare, generic ones test functions (D162); a module's cases pass interpreted and natively (`test_std_modules`), and on aarch64 and wasm32 when it does I/O. (6) One wiki page per module below [[Language/Standard-library]], which is the index

**Rationale.** The owner's acceptance of the recommendations (2026-11-07), before the roadmap's first wave ([[Project/Standard-library-roadmap]]). Methods read like the built-ins and work today through an imported module's `impl`; bytes and ASCII are what Go and Rust do and what Myla's strings are; a page and a file per module let the lanes of a wave work at once

<a id="d163"></a>
### D163: Map keys are the types that are `Eq + Hash`

*2026-11-07*

**Decision.** ([[MYLA-313]]). A trait `Hash { fun hash(self, h: Hasher) -> Hasher }`, the hasher's state passed through by value (Myla has no `var` parameters), its algorithm `std.hash`'s; derivable, `#derive(Eq, Hash)`, a derived impl adding the fields or the variant and its payload in order. The integers, `char`, `bool` and `str` are `Hash`; a tuple, and a list, is `Hash` when its elements are; floats aren't (NaN is unequal to itself), so `#derive(Hash)` refuses a float field (a hand-written impl may hash `to_bits`). `#derive(Hash)` needs an `Eq` of the type, derived or written; that `a == b` gives equal hashes is the impl's promise, stated in the docs. A map's key type, and a generic `[K: V]`'s `K`, must be `Eq + Hash`. Natively a compound key gets a hash and an equality routine per key type, generated as the drop and copy routines are; primitive and `str` keys keep their fast path; the interpreter calls the trait's method. [[MYLA-310]] comes first, as both rewrite the map routines *"Floats aren't" superseded by D198: floats are `Hash`, and hashing a NaN is a runtime error.*

**Rationale.** The owner's acceptance of the proposal (2026-11-07), after Advent of Code packed every grid and state key by hand ([[Project/AoC-2015-2021]], F4). Value semantics make a key a copy, so no key changes inside a map, and lists can be keys too; insertion order (D105) hides the hash, so its algorithm and a per-map seed stay free to change. Rust's `Hash + Eq` and Swift's synthesised `Hashable`, without `&mut`

<a id="d162"></a>
### D162: Tests beyond `#test`

*2026-11-07*

**Decision.** ([[MYLA-303]]; changes D116 and D141). (1) A bare `#test` on a function without parameters is a *test function*, sugar for `#test()[()]`: it passes when it returns, fails on a runtime error or `exit`; a result of `Result<(), E>` fails on `Err(e)` with `e` rendered as `{}` shows it; reported by its name, `PASS  writes_and_reads`. (2) Under `myla test` a failed case unwinds: the deferred blocks between the failure and the case's function run, innermost first, as for a `return`; a deferred block that fails is reported with the case. Outside `myla test` D141 holds: a failure runs none. `std.test.temp_dir()` gives a fresh directory the runner removes when the case ends however it ends. (3) `std.test` has `expect`, `expect_eq`, `expect_ne`, `fail`, `temp_dir` and `program`; `[panic("message")]` and `[exit(n)]` are expected values: the case passes when the call ends in that runtime error (the message exact in the interpreter, by its prefix natively) or that exit status. (4) `#test` on an `async fun` runs the case as the entry task of a program of its own, every task it starts joined before the case ends; actor methods and async methods stay out. (5) In a project `myla test` runs `tests/*.my` after `src/`: a file whose trailing comment block has `// output:` (`// input:`, `// exit:`, `// stderr:`) is a test program whose output and exit status are compared; the others are files of `#test` cases; `std.test.program()` is the path of the project's program, which `myla test` builds first. (6) `myla test --native` and `--target <t>` run the cases natively through a generated harness that prints the interpreter's report. (7) `--only <text>` runs the cases whose name contains the text, `--list` names them; a case's standard output is shown only when it fails. No skips, no expected-failure marks, no random order

**Rationale.** The owner's choice of all seven recommendations (2026-11-07). One construct and a library, no new keyword or registry; a fixture is a value and a failure a runtime error, so the existing rules (`defer`, `?`, methods, `Format`) carry the whole system; the test programs are the convention the docs' blocks and the examples' pinned output already use

<a id="d161"></a>
### D161: Named warnings and `#allow`

*2026-11-07*

**Decision.** (the owner's choice for [[MYLA-285]]): each warning has a name, shown as `warning[primitive]: …` and sent as the editor diagnostic's code: `primitive` (D100) and `reentrancy` (D95) so far. `#allow(name, …)` on a function, a method or an `impl` block silences those warnings in it, `#allow(primitive(__poll, __spawn))` only those primitives. Errors can't be allowed (a raw-memory primitive in the list is an error); an unknown name is a warning. Names, not numbers: `#allow(primitive)` reads where it stands

**Rationale.** The interpreter runs a program's I/O through the primitives and drew 36 warnings nobody could act on; numbered codes would need a registry of every message for four warnings

<a id="d160"></a>
### D160: `SpawnError.InvalidInput`

*2026-11-07*

**Decision.** (the owner's decision on [[MYLA-295]]): a spawn given what no process can take, an environment variable's name that is empty or holds `=` or a NUL byte (or EINVAL from the system), is `Err(SpawnError.InvalidInput)`, as `IoError.InvalidInput` is for a path with a NUL byte (D153); the command runs nothing

**Rationale.** `Other(22)` said it in the platform's numbers; an exhaustive match on `SpawnError` names the new cause

<a id="d159"></a>
### D159: `print(x)` takes a value with its own form

*2026-11-07*

**Decision.** (the owner's decision on [[MYLA-291]]): a struct or enum implementing `Format`, or a `T: Format`, prints `x.format("")` and a newline, as `print(f"{x}")` does; the other non-scalar types stay an error

**Rationale.** `print(f"{x}")` took it and `print(x)` didn't: the trait's main use read worse than its workaround

<a id="d158"></a>
### D158: Node is the tested wasm32 host

*2026-11-07*

**Decision.** (the owner's decision on [[MYLA-297]]): the target suites run wasm32 programs under Node's WASI only; the Targets page says other WASI hosts such as `wasmtime` should work but are untested, and CI runs the browser page with Playwright

**Rationale.** A host claimed and never run is a promise nothing checks

<a id="d157"></a>
### D157: Whole free big cells go back to the system

*2026-11-07*

**Decision.** (the owner's decision on [[MYLA-284]], amending D106): a cell larger than an arena chunk is its own mapping, unmapped when freed on the native targets; the small-cell arenas stay per worker and keep their memory

**Rationale.** A big list freed should not stay resident for the program's life; the fast path for small cells is unchanged

<a id="d156"></a>
### D156: One seed per pull request

*2026-11-07*

**Decision.** (the owner's decision on [[MYLA-289]]; *superseded by D207: a seed only when needed*): a branch's commits may leave `bootstrap/seed*.s` behind the sources; the pull request's last commit brings them up to date, and CI and the pre-push hook check the tip only. A seed is still updated mid-branch when a new primitive must be in it before the standard library can use it

**Rationale.** 153 seed versions in six days were 110 of the pack's 117 MB; one per pull request keeps the self-certifying chain in the tree at about a twentieth of the growth

<a id="d155"></a>
### D155: A float prints in its shortest round-trip form

*2026-11-07*

**Decision.** (the owner's decision on [[MYLA-300]]): `print`, `str(x)` and an f-string hole without a spec give the fewest significant digits that read back to the same value, a `float32`'s as that `float32` (`0.1`, not `0.10000000000000001`; `0.1f32 + 0.2f32` is `0.3`), in plain digits from 1e-4 up to 1e16 and outside with an exponent written as a literal is (`1.5e-7`, `1e300`); a format spec keeps exact control

**Rationale.** What every mainstream language prints; 17 digits was a correct but unreadable default

<a id="d154"></a>
### D154: A negative slice bound is a runtime error

*2026-11-07*

**Decision.** (the owner's decision on [[MYLA-292]], changing D142's clamping for it): `xs[1:-1]` traps as `xs[-1]` does; `^n` counts from the end, and bounds past the end still clamp

**Rationale.** A negative bound is the `i - 1` slip `^` was adopted to catch; silently empty hid it

<a id="d153"></a>
### D153: A write that fails ends the program

*2026-11-07*

**Decision.** (the owner's decision on [[MYLA-287]], extending D146): `print`, `println`, `eprint` and the other writes without a result end the program with `runtime error: write failed: <cause>` and exit status 1 on any error but a broken pipe, which keeps D146's quiet end

**Rationale.** Output lost without a word (`prog > /dev/full` exiting 0) is worse than every Unix tool; Rust's `println!` panics there too

<a id="d152"></a>
### D152: The raw-memory primitives are the standard library's

*2026-11-07*

**Decision.** (the review of 2026-11-06, R4, [[MYLA-285]], narrowing D100): a program's call of `__load64`, `__store64`, `__alloc`, `__free`, `__addr_of`, `__copy_bytes`, `__call_code` or another of them is a type error; the I/O primitives keep D100's warning. The toolchain's tests of their code opt in with `gen_main --primitives`; a file of the standard library checked on its own (`myla check lib/std/rt.my`, with `--stdlib lib` or the embedded library: a file under a `std` directory holding `rt.my`) may call them, without D100's warning either

**Rationale.** Natively such a call was a bare crash with no runtime error; the checker already knew the set

<a id="d151"></a>
### D151: A builtin method's name is reserved on its kind

*2026-11-07*

**Decision.** (the owner's decision on [[MYLA-221]], the review's R3): an `impl` on a list, map, string or builder can't define a method named like one of that kind's builtin methods (`len`, `push`, `pop`, `contains`, `keys`, `remove`, `chars`, `append`, `append_byte`, `build`), as a program can't define a function of a builtin's name

**Rationale.** A program's `len` was called by the standard library's own code natively and not interpreted; reserving the names closes it in every runner at once

<a id="d150"></a>
### D150: Board and process rules

*2026-11-06*

**Decision.** (the owner's decision of 2026-11-01 in [[MYLA-214]], numbered with the review of 2026-11-06, [[Project/Review-2026-11]]). Agents put tasks into `review`; the owner moves them to `done`, or asks for it explicitly. No `decision` task type; the task types are the board's four (`bug`, `feature`, `improvement`, `chore`). Epic parents live in their epics' folders with a `## Children` list. One pull request per theme (an epic step or a review round), named after its tasks. `## Evidence` is the one evidence heading

**Rationale.** Recorded here so it can be cited: the rules were decided and written into [[Development/Conventions]] but not numbered, and the board drifted from them within days (seven tasks with undefined types, the epic parents elsewhere)

<a id="d149"></a>
### D149: The roadmap's scope stays as it is

*2026-11-06*

**Decision.** (the owner's decision of 2026-11-01 in [[MYLA-208]], option A, numbered with [[Project/Review-2026-11]]): the backlog of platforms, the C FFI, the website and the GUI stand, beside the open bugs; the order is the reflection's ([[Project/Reflection-2026-11]])

**Rationale.** Recorded here so it can be cited

<a id="d148"></a>
### D148: How decisions are recorded, for now

*2026-11-06*

**Decision.** (the owner's decision of 2026-11-01 in [[MYLA-205]], numbered with [[Project/Review-2026-11]]): a number at once, one table, newest first, until Genbeya has a decision mechanism; the heading-per-decision page ([[MYLA-193]]) and a provisional state wait for it. A decision made and changed within days gets D134's mark, not a new format

**Rationale.** Recorded here so it can be cited. The review's count: 50 decisions in six days, two changed the day they were made (D138 by D140, D135 by D141)

<a id="d147"></a>
### D147: A child process's program found on `PATH`, and its directory, environment and input given

*2026-11-06*

**Decision.** ([[MYLA-190]]). A program name without a `/` is looked up in `PATH` as `execvp` does, in `run` and in `Command` (Windows will add `PATHEXT`, [[MYLA-165]]). `Command` gains `cwd(dir)`, `env(name, value)`, `env_remove(name)`, `env_clear()` and `stdin(text)`: the child inherits the environment unless told otherwise, and its standard input is the whole text given (streaming waits for handles to spawned processes). `run(program, args)` stays the shortcut. On wasm32 all of it is `Unsupported`, as `run` is

**Rationale.** The owner's choice of the recommendations (2026-11-06): what every other language's process API does; a string for stdin matches how the output is captured

<a id="d146"></a>
### D146: Writes report their errors; a broken pipe ends the program

*2026-11-06*

**Decision.** ([[MYLA-190]]). `std.io.write(fd, s)` returns `Result<(), IoError>`. `print`, `println`, `eprint` and `eprintln` return nothing, as now, and a write of theirs to a closed pipe ends the program quietly, as Unix tools stop in `yes | head`, on every target

**Rationale.** The owner's choice of the recommendations (2026-11-06): an error a program can act on where it writes to a file descriptor, and no result to ignore at every `println`; Linux already ends the program by SIGPIPE, which the decision makes the rule on wasm32 too, where the error is ignored today

<a id="d145"></a>
### D145: `RtPair` removed from the IR

*2026-11-06*

**Decision.** ([[MYLA-264]]). The two-result `rt` (`%t, %t2 = rt name(%args)`) is no longer an instruction; with the operations every backend does in place now the typed `intr`, `rt` is one call of a runtime routine with at most one result

**Rationale.** The owner's approval (2026-11-06). Only a fallback for a program without std.rt's `map_put_slot` emitted it, which can't happen since std.rt is always loaded, and no runtime defined the routine it called; [[Architecture/IR]]'s stability rules ask a decision for removing an instruction

<a id="d144"></a>
### D144: `var self` methods on builtin types take the receiver by address

*2026-11-06*

**Decision.** ([[MYLA-221]]). A `var self` method of a list, map, string, builder, number, `bool` or `char` (`impl [T]`, `impl int`, …) gets the address of its caller's place, as a struct's `var self` method already does; what it writes to `self` is in that place on every way out (`return`, `?`, a failure, a `become` to another `var self` method of the same receiver). The call site's place is one a struct's `var self` method can take. In such a method `self = v` writes the receiver, the way a number or a list is changed as a whole; `self` stays unassignable in a struct's `var self` method and in a read-only one. An async one is refused for now (its receiver would have to come back from its frame, as a struct's does)

**Rationale.** The owner's acceptance of the proposal (2026-11-06). It is the convention structs already use, so the language gains no rule; the lowering gains a one-word value behind a pointer, which every backend translates. The other options were a hidden second result, which every exit must produce and a `become` must refuse or wrap, and refusing such methods

<a id="d143"></a>
### D143: The rest of slicing

*2026-11-05*

**Decision.** ([[MYLA-280]]; completes D142). A slice's bounds are clamped to the list, so a slice never fails (`xs[2:99]` is the rest of `xs`, `xs[5:2]` is empty); a single index out of range is still an error. A `str` is sliced by bytes, as `s[i]` and `len(s)` count them, and a bound inside a character is a runtime error. A slice is a value to read: assigning to one (`xs[1:3] = ys`) is not part of the language yet. Maps have no slices

**Rationale.** The owner's choice of the recommendations (2026-11-05): clamping is Python's rule and what slicing code expects; bytes keep `str` as it is everywhere else, and the boundary error is Rust's, which never makes an invalid string

<a id="d142"></a>
### D142: Slices, and `^` for counting from the end

*2026-11-05*

**Decision.** ([[MYLA-280]]). `xs[^1]` is the last element and `xs[^n]` the n-th from the end, in an index and in a slice's bounds: `xs[a:b]`, `xs[a:]`, `xs[:b]`, `xs[1:^1]` (both ends dropped). A slice's step is an ordinary signed integer, `xs[a:b:step]`: `xs[::2]` every second element, `xs[::-1]` reversed, and with a negative step the bounds default to the end and the start as in Python. A plain negative index stays an error, as it is today

**Rationale.** The owner's choice (2026-11-05) after comparing Python, Ruby, JavaScript, C#, Nim, D, Julia, Rust, Swift, Go, Kotlin and Zig: `^` (C#, Nim) gives Python's convenience without its trap, where `xs[i - 1]` at `i == 0` reads the last element without a word, and costs an ordinary index nothing; a step has no such trap, so it keeps Python's signed form

<a id="d141"></a>
### D141: When a deferred block runs, narrowed

*2026-11-05*

**Decision.** ([[MYLA-229]]; changes D135). A deferred block runs on every way its block ends that the program survives: its end, `return`, `?`, `break`, `continue`, `become`. A failure (D97) runs none. D135's "when its task is stopped at a suspension point" is dropped: under D96 nothing is stopped, and the only stop at a suspension point is D97's, while a failure ends the program. If a cancellation that stops a task comes, that stop runs the task's deferred blocks as it unwinds, as a `return` does, and is part of that decision

**Rationale.** The owner's choice of the recommendation (2026-11-05). It is what is built, and it stays right when a stopping cancellation comes; running deferred blocks while a failure ends the program would print after its report and clean up a program known to be broken (neither Swift nor Go does)

<a id="d140"></a>
### D140: A function without a result type returns `()`

*2026-11-05*

**Decision.** ([[MYLA-279]]; changes D138). `fun f()` and `fun f() -> ()` are the same: `(int) -> ()` is the type of a function without a result, `return` and `return ()` are the same, and a call of it is the value `()` (`let u = f()`, `f() == ()`)

**Rationale.** The owner's decision (2026-11-05), as Swift's `Void` is `()`: one notion instead of two, and every function's type can be written

<a id="d139"></a>
### D139: Format specs and the `Format` trait

*2026-11-05*

**Decision.** ([[MYLA-277]]; settles D113's "format width and precision in f-strings"). A hole is `{expression:spec}`, the spec in the source (an f-string or a constant `format` string), checked against the value's type at compile time: `[[fill]align][sign][#][0][width][.precision][kind]` as Rust has it, without run-time widths. Alignment `<` `>` `^` with any one `char` as fill, right for numbers and left for text by default; the width counts Unicode scalars and never truncates; precision only on floats, rounded on the exact binary value (ties to even); `+` and `0` (after the sign) on numbers; kinds `x X b o` on integers, a negative signed value as its two's complement at the type's width; `#` adds `0x`, `0b`, `0o`, counted in the width (`{255:#06x}` is `0x00ff`); width, fill and alignment also on `str`, `char` and `bool`; anything else in a spec is an error at its position. A non-constant `format` string reads no specs. A user's type implementing `trait Format { fun format(self, spec: str) -> str }` can stand in a hole: `{x}` calls `x.format("")`, `{x:spec}` passes the spec's text as it is, read when the program runs; `std.fmt.pad(text, spec)` applies fill, alignment and width for such a type. `print` still takes the five scalar types

**Rationale.** The owner accepted the proposal of [[MYLA-277]] and asked for `#` and a trait (2026-11-05). Rust's spec grammar is the most widely known; checking it at compile time is what an f-string allows; the string-spec trait is Python's `__format__`, the smallest design that gives a date or a money type its own shorthand

<a id="d138"></a>
### D138: A unit type `()`

*2026-11-05*

**Decision.** *Changed by D140: a function without a result type returns `()` too.* ([[MYLA-278]]; changes D35). `()` is a type with one value, also written `()`. Functions that succeed or fail with nothing to give return `Result<(), E>`: `write_to_file`, `make_dir`, the `remove_*` functions and `rename` return `Result<(), IoError>` instead of an `int32` that is always 0. A function without a return type still returns nothing, as before; `#test(...)[()]` names its value.

**Rationale.** The owner's choice of the recommendation (2026-11-05), from the open decisions of [[Project/Reflection-2026-11]] and the board. Every "succeeds or fails" API needs it, and an `int32` that is always 0 says something untrue.

<a id="d137"></a>
### D137: let-else, not `guard`

*2026-11-05*

**Decision.** ([[MYLA-256]]). `let P = e else { … }`: a refutable pattern binds for the rest of the block, and the `else` block must leave it (`return`, `become`, `break`, `continue`, `panic`, `unreachable`). Sugar over `match`, as `if let` is (D104 (5)). No `guard` keyword, and no plain-condition form: `if !c { return … }` already reads well.

**Rationale.** The owner's choice of the recommendation (2026-11-05), from the open decisions of [[Project/Reflection-2026-11]] and the board. No new keyword, and it reads as the `let` it is.

<a id="d136"></a>
### D136: Default parameter values

*2026-11-05*

**Decision.** ([[MYLA-255]]). A function's or method's trailing parameters may have defaults (`port: int = 80`); a call may leave out a suffix of them. A default is any expression that doesn't refer to other parameters, evaluated by the caller at each call. Defaults belong to the declaration, not to the function type: a function value of `connect` takes every argument. No named arguments for now (a decision of its own). The caller fills the arguments in, so the callee, its calling convention and `become`'s word count are unchanged.

**Rationale.** The owner's choice of the recommendation (2026-11-05), from the open decisions of [[Project/Reflection-2026-11]] and the board. Swift's model without its named arguments: the smallest form that removes most wrapper functions.

<a id="d135"></a>
### D135: `defer`, as Swift has it

*2026-11-05*

**Decision.** *(when a deferred block runs) narrowed by D141: not when a task is stopped at a suspension point; a cancellation that stops a task is a decision of its own.* ([[MYLA-229]]). `defer { … }` runs its block when the enclosing block ends, last registered first: at its end, at `return`, `?`, `break` and `continue`, and when its task is stopped at a suspension point (D96). Not on a failure, which ends the program (D97). The deferred block may not `await`, `return`, `break` or `continue`, and a `become` runs the function's pending deferred blocks before its call.

**Rationale.** The owner's choice of the recommendation (2026-11-05), from the open decisions of [[Project/Reflection-2026-11]] and the board. Block scope is what file handles and locks want (D113); running on a stopped task is what makes cleanup reliable with D96.

<a id="d134"></a>
### D134: Superseded parts of decisions are marked

*2026-11-05*

**Decision.** ([[MYLA-273]]). A row that a later decision changes in part starts with an italic note naming what changed and by which decision, as D19 and D71 already did; marked now: D2, D26, D29, D35, D58, D67, D82, D85, D86, D87, D108, D117, D119. The page's format stays as it is until [[MYLA-193]].

**Rationale.** The owner's choice of the recommendation (2026-11-05), from the open decisions of [[Project/Reflection-2026-11]] and the board. Ten short notes now, and they carry over into any later format.

<a id="d133"></a>
### D133: One worker may skip what only parallel workers need

*2026-11-05*

**Decision.** ([[MYLA-266]]). An implementation that can only ever run one worker (wasm32 today, D125 (4)) may leave out the deep copies at task boundaries and use plain counts for actor handles; the difference can show only in speed.

**Rationale.** The owner's choice of the recommendation (2026-11-05), from the open decisions of [[Project/Reflection-2026-11]] and the board. Values are immutable (D48, D92), so a copy that nobody else can observe changes no output.

<a id="d132"></a>
### D132: What a target can do: errors at run time, code per target at compile time

*2026-11-05*

**Decision.** ([[MYLA-266]], [[MYLA-245]]). A program finds a missing capability as an error (D129's `Unsupported`); the standard library and packages choose declarations per target at compile time (MYLA-245's code per target), replacing the loader's file substitution. A runtime query (`std.target`) only if a program needs one.

**Rationale.** The owner's choice of the recommendation (2026-11-05), from the open decisions of [[Project/Reflection-2026-11]] and the board. Errors are what programs handle anyway; choosing code at compile time keeps std's ports out of each other's way.

<a id="d131"></a>
### D131: `become` passes six words freely on every target

*2026-11-05*

**Decision.** ([[MYLA-272]]). The checker's rule stays as it is (D119): six argument words in registers, and on the stack no more words than the function received. Myla's own convention (D130) passes six words in registers on every target, Win64 included, so the rule is one number everywhere.

**Rationale.** The owner's choice of the recommendation (2026-11-05), from the open decisions of [[Project/Reflection-2026-11]] and the board. One rule, no program broken, and the language doesn't depend on one platform's register count.

<a id="d130"></a>
### D130: Myla's own calling convention per target; each platform's C convention only at C boundaries

*2026-11-05*

**Decision.** ([[MYLA-272]]; changes D119). Myla functions call each other the way the target's backend chooses: today's x86-64 (System V's integer registers, floats in general registers), aarch64 (x0–x7, floats in x registers, an aggregate result's address as the first word) and wasm32 (uniform `(i64…) -> i64` signatures). The C FFI ([[MYLA-166]], [[MYLA-241]]) converts at the boundary. On wasm32 the closure environment becomes a parameter instead of the memory word `myla_env`, which stands in the way of threads.

**Rationale.** The owner's choice of the recommendation (2026-11-05), from the open decisions of [[Project/Reflection-2026-11]] and the board. It is what the backends do and test; the FFI converting at the boundary is what Swift and Go do; it lets D131 hold everywhere.

<a id="d129"></a>
### D129: Errors as portable causes

*2026-11-05*

**Decision.** ([[MYLA-190]], [[MYLA-265]]; completes D113). `IoError` and `SpawnError` name the causes programs handle on every target (`NotFound`, `PermissionDenied`, `AlreadyExists`, `IsADirectory`, `NotADirectory`, `NotEmpty`, `Interrupted`, `Unsupported`, …), and `Other(code)` holds the rest with the platform's own code, documented as platform-specific. A capability a target lacks is `Unsupported` (wasm32's `std.process.run`).

**Rationale.** The owner's choice of the recommendation (2026-11-05), from the open decisions of [[Project/Reflection-2026-11]] and the board. The meaning of D113's "enum of causes"; Linux errno numbers in programs don't port to WASI, macOS or Windows.

<a id="d128"></a>
### D128: NaNs are canonical where their bits can be seen

*2026-11-05*

**Decision.** ([[MYLA-266]]). Arithmetic is unchanged, but `std.math.to_bits`, `copysign` and anything else that reads a float's sign or payload see every NaN as `0x7FF8000000000000`. Today `copysign(1.0, 0.0 / 0.0)` is -1 on x86-64 and 1 on aarch64 (measured); with D128 it is 1 everywhere.

**Rationale.** The owner's choice of the recommendation (2026-11-05), from the open decisions of [[Project/Reflection-2026-11]] and the board. Every target prints the same (std.math's promise), at the cost of a check in the few functions that read bits.

<a id="d127"></a>
### D127: The toolchain bootstraps on the machine it runs on: a seed per machine, the machine its default target

*2026-11-04*

**Decision.** ([[MYLA-276]]). (1) A seed per machine the toolchain builds on, each the compiler at its fixed point as that machine's assembly: `bootstrap/seed.s` for x86-64 Linux (as since D101), `bootstrap/seed-aarch64.s` for aarch64 Linux; `scripts/bootstrap.sh` (`just bootstrap`) picks the machine's by `uname -m` and needs only its GNU `as` and `ld`. (2) Both seeds are written from one machine, the other's as the compiler's output for that target, and checked by CI on x86-64 and on an arm64 runner. (3) The compiler's default target is the one it was built for (`std.platform.TARGET`), so tools bootstrapped on a machine build for it without `--target`; its own target goes through `as` and `ld`, another through clang and lld.

**Rationale.** The owner's request: clone the repository on a Raspberry Pi 4, run `just bootstrap` and start writing Myla, with no other tool and no extra arguments afterwards. A seed per machine is what lets a machine with only binutils start; cross-compiling from x86-64 needs a second machine, and a wasm seed would need a wasm runtime. The aarch64 seed is 19 MB of text (2 MB compressed), as its backend keeps every temporary in a frame cell; it shrinks with [[MYLA-257]]. Checked first: the aarch64 bootstrap under qemu with aarch64 binutils reaches its fixed point, the aarch64 compiler writes the x86-64 seed byte for byte, and every example built by the aarch64 `myla` matches the interpreter

<a id="d126"></a>
### D126: wasm32 keeps 8-byte layouts for now; D122's 4-byte pointers deferred

*2026-11-04*

**Decision.** ([[MYLA-158]], [[MYLA-260]]). wasm32 runs with 32-bit addresses (held zero-extended in i64 locals) and today's layouts: a pointer in memory is an 8-byte word, the upper half 0. The 4-byte layouts D122 decided come later, as a memory optimisation, together with packing struct fields, which touches the same code

**Rationale.** D122's reason was to avoid wasm's 64-bit memory (absent in Safari, a bounds check on every access); 32-bit addresses already do that. The 4-byte layouts would only halve pointer-heavy data on wasm, and they reach the lowering's pointer loads and stores, the ownership pass, closures, partial applications, composition, the deep copies and the wasm backend; struct-field packing reaches the same places, so the two are one piece of work. The owner's choice

<a id="d125"></a>
### D125: wasm32 on WASI preview 1, through clang and wasm-ld, a dispatch loop, one worker

*2026-11-04*

**Decision.** *(3) changed by D809: functions with vectors get nested loops.* ([[MYLA-158]], with D122). (1) A program talks to its host through `wasi_snapshot_preview1` imports: `std.platform` for wasm over them (output, files, arguments, environment, the clock, `poll_oneoff` for timers and reads; no processes: `std.process.run` gives an error); it runs in wasmtime and Node unchanged and in a browser through a small shim of the calls used. (2) The backend writes LLVM's wasm assembly, which `clang --target=wasm32-wasi` assembles and `wasm-ld` links, as the native targets go through an assembler and a linker; a writer of the binary format in Myla comes when the toolchain itself must build wasm in a page. (3) Control flow: each function a loop over a block-number local with `br_table`, correct for any IR, replaced by a stackifier (Ramsey's "Beyond Relooper") when speed matters. (4) Tasks run on one worker (the order of `MYLA_THREADS=1`), frame functions and `become` through `return_call`; no shared memory, so a static host can serve it. (5) Addresses are 32-bit (D122: the lowering takes the target's pointer size); temporaries are wasm locals, so the engine allocates registers.

**Rationale.** The owner's choice of the recommendations. WASI preview 1 is what runtimes and Node run today, and a browser needs only a shim; WASI 0.2's components need transpiling for browsers. The assembler and linker give symbols, relocations and the runtime linked in without a format writer first. The dispatch loop is the simple, cheap-to-replace start, as aarch64's allocation is (D117). Threads need cross-origin isolation in browsers. Checked first: a hand-written module with `fd_write`, a 10-million-deep `return_call` recursion and `proc_exit` ran under Node 22's WASI

<a id="d124"></a>
### D124: The reactor: idle workers poll; sleep, now and timeout first; cancelling wakes reactor waits

*2026-11-04*

**Decision.** ([[MYLA-258]], [[MYLA-230]]). (1) The API: `await task.sleep(ms)`, `time.now_ms()` and `time.now_ns()` (monotonic, a new `std.time`), `await task.timeout(ms, f)` giving `Some(result)` or `None`; `std.io`'s reads and `std.process.run` stay as they are (blocking), and async versions beside them (`read_line_async`, `run_async`, …) suspend the task inside tasks and block outside: only an async function can suspend, and making the existing ones async would put an `await` at every call (refined 2026-11-04, the owner's choice); a duration type when a second user needs it. (2) The timers (a heap under the queues' lock) and the watched descriptors live with the executor; an idle worker that sees either waits in the platform's poll with the nearest deadline as its timeout, one worker at a time, the others parked on the futex; a push wakes the poller through an event descriptor; a program that never sleeps or waits pays nothing. `exec_stuck` means nothing queued, no timer, no descriptor watched. (3) `std.platform` gains a clock, a sleep, a poller (`poller_new`, `poller_watch`, `poller_forget`, `poller_wait`, `poller_wake`) and non-blocking descriptors; on Linux epoll, eventfd and pidfds. (4) Cancelling a task wakes it in `sleep` or a suspending read (a read gives ECANCELED); `timeout` races the child against a sleeping sibling and awaits both; cancellation stays a request for code that computes (D96). (5) Real time in the interpreter and native code alike; `MYLA_TIME=virtual` gives the interpreter a clock that jumps to the next deadline when every task sleeps, for fast tests

**Rationale.** Polling from idle workers adds no thread and costs nothing until a program uses time or I/O; io_uring would not port. A timeout that can't interrupt a sleep or a read never fires around one, so cancellation has to reach the reactor's waits. One clock everywhere keeps the interpreter and native code agreeing on `now`; the virtual clock is for tests of timeout logic, behind a switch like `MYLA_SCHED`

<a id="d123"></a>
### D123: SSA with block parameters in the IR, after a prototype

*2026-11-03*

**Decision.** ([[MYLA-254]]). The IR moves to SSA form: each temporary defined once, values flowing into a block as its parameters (as Cranelift, MLIR and Swift's SIL do) instead of phi nodes. A pass after the lowering promotes the scalar slots that own nothing and whose address isn't taken; owning and aggregate slots stay slots, so the ownership verifier works on them as it does. First a prototype of that pass on today's IR measures what it removes; the form changes after it

**Rationale.** The optimisations D117 (3) plans (hoisting copy-on-write and bounds checks, propagating constants and copies, keeping a parameter in its register) all want each value defined once. Block parameters map onto wasm's locals and the register allocator's moves at edges; SSA only inside an optimisation pass would leave the backends without it, and no SSA would make each optimisation track every slot's writes itself

<a id="d122"></a>
### D122: Sizes per target, from a target description

*2026-11-03*

**Decision.** *Deferred in part by D126: wasm32 keeps 8-byte layouts for now.* ([[MYLA-254]]). The lowering takes the target's pointer size and alignment and computes sizes, field offsets, strides and cell layouts from them; each target gets its own IR, and the runtime in Myla is compiled per target. wasm uses its 32-bit memory

**Rationale.** wasm's 64-bit memory is missing in Safari and slower by design (a bounds check on every access), worth it only beyond 4 GB. The sizes are already computed in one place; symbolic sizes in the IR would only buy sharing an IR between targets, which a build for one target doesn't need

<a id="d121"></a>
### D121: A pointer kind for addresses in the IR

*2026-11-03*

**Decision.** ([[MYLA-254]]). A temporary holding an address (of a slot, a member, an element, a string, a symbol, or loaded from a pointer field) has the pointer kind, not `uint64`; arithmetic on it goes only through `offset`, which the verifier checks

**Rationale.** On wasm32 an address is an `i32` while an `int64` stays an `i64`; the optimisations of D117 (3) need to tell what may alias. The lowering knows which values are addresses, so it marks them once instead of each backend re-deriving it

<a id="d120"></a>
### D120: Memory accesses with a width

*2026-11-03*

**Decision.** ([[MYLA-254]], [[MYLA-247]]). The IR's loads and stores carry a width of 1, 2, 4 or 8 bytes, zero- or sign-extended on load (and `float32`); temporaries stay one class of 8-byte values. Lists store their elements at their natural size

**Rationale.** One rule instead of a family of narrow instructions; it maps directly onto each target (`movzbl`/`movb`, `ldrb`/`strb`, `i32.load8_u`/`i32.store8`). An element took 8 bytes whatever its type: the sieve's 40 million flags peaked at 817 MB against C's 40 MB

<a id="d119"></a>
### D119: Each target's C calling convention for Myla's own functions

*2026-11-03*

**Decision.** *Changed by D130: Myla's own convention per target, each platform's C convention only at C boundaries.* ([[MYLA-250]]). Arguments and results as the platform's C convention passes them: System V on Linux and macOS x86-64 (the first six integer words in `%rdi`…`%r9`, eight floats in `%xmm0`…`%xmm7`, the rest on the stack, which the caller pops; results in `%rax` or `%xmm0`; an aggregate result through a hidden pointer in `%rdi`), AAPCS64 on aarch64, Win64 on Windows, wasm's C convention on wasm. Between Myla functions a struct or tuple argument travels by pointer, as a borrow; C's classification of small structs applies only at `extern` and `#export` boundaries ([[MYLA-166]], [[MYLA-241]]). A closure's environment is a hidden parameter in the IR, mapped per backend: the platform's static-chain register where it has one (`%r10` on x86-64), an extra first parameter on wasm, so a function value's call stays a plain call. `become` (D87) stays a guaranteed tail call: on wasm by `return_call`; natively the checker rejects a tail call that would hand over more stack words than the caller received (none while the arguments fit the registers). The frame pointer stays: frame cells and parameters are addressed from `%rbp`, and so is the debug information

**Rationale.** The owner's choice among three conventions (MYLA-250): the benchmarks put call-heavy code at gcc `-O0`'s level (fib 4.7×, Ackermann 8.7× C with Myla's semantics), from arguments pushed and popped through memory. Of the three, only the platform's convention needs no adapters at the C boundary (the FFI, the runtime's platform layer, D117), is understood by debuggers, profilers and unwinders, and asks each new backend for one convention instead of two; its one cost, the stack-word rule for `become`, rarely applies. On wasm the registers-or-stack question doesn't arise (parameters are typed), which leaves the C convention as the natural choice there too

<a id="d118"></a>
### D118: The toolchain carries its standard library

*2026-11-02*

**Decision.** ([[MYLA-243]]). `myla`, `myla-lsp` and the compiler carry `lib/` (the standard library and the gdb script) as a generated module, `selfhost/embedded_std.my`, which `scripts/bootstrap.sh` writes from `lib/` with `tools/embed/main.my` before stage 1 and which is committed and checked like the seed. Its files are read from memory under the root `<myla>` (`<myla>/std/io.my`), through the loader's path for an editor's buffers: no file is written, on any platform. `--stdlib <dir>`, then `MYLA_STDLIB` (with `std.process.env` and its primitive `__getenv`), name a directory instead; the guess from `argv[0]` is gone. The language server answers in std's files and serves their text for `myla-std:` documents (`myla/stdSource`); the VS Code extension shows them and finds `myla` and `myla-lsp` on PATH. Libraries between Myla programs stay source packages ([[MYLA-241]]); shipping std as checked modules instead of source waits for measurements ([[MYLA-245]])

**Rationale.** The owner installed `myla` with a symbolic link and had to name `lib/` on every command, and the language server knew nothing of std: the tools looked for `lib/` next to the `build/` of `argv[0]`, which a command found on PATH doesn't name, and a user who installs only the executable has no `lib/`. Reading from memory works where there is no file system (wasm) and the same on Windows, which a cache directory or `/proc/self/exe` wouldn't; one string per file costs about the text itself (about 90 KB per binary), where a list of lines cost twice that

<a id="d117"></a>
### D117: No LLVM: Myla's own backends from its IR, the runtime in Myla

*2026-11-02*

**Decision.** *(4) narrowed by D125 (2): LLVM's assembler and linker (clang, ld.lld, wasm-ld) are allowed as external tools; its optimiser and code generation still aren't.* ([[MYLA-62]], [[MYLA-160]]; replaces the LLVM plan of [[MYLA-62]]). (1) Other CPUs and platforms come from backends of Myla's own written from the IR ([[Architecture/IR]]), as the x86-64 one is: wasm and aarch64 first. (2) The runtime moves from hand-written x86-64 assembly to Myla compiled through the IR, over a thin platform layer per target (Linux system calls, Windows' system DLLs, macOS's libSystem, a wasm host's imports, [[MYLA-162]]), so each new backend only has to translate the IR. (3) The optimisations Myla's costs call for (inlining, fewer reference-count operations, bounds checks proven away) are done on the IR, in SSA form where a pass wants it. (4) External tools stay allowed where a platform needs them (its assembler or linker, as `as` and `ld` today); LLVM is not one of them. Bringing it back takes a new decision, and only if measurements show a gap the IR can't close ([[MYLA-242]]). (5) Before the first new backend, the plan is de-risked: the gap to C measured, the runtime's port sized, and the IR's open points (a pointer kind, sizes per target) settled ([[MYLA-160]])

**Rationale.** The owner's decision after weighing what LLVM buys. Its optimiser helps less than it seems: Myla's main costs (reference counting, copy-on-write, bounds checks) are invisible to LLVM, which is why Swift optimises reference counting in its own IR. Its targets cost a C++ toolchain in a self-hosted project with no dependencies (D2, D101), slow compiles (the self-compile takes 0.8 s), interfaces that change every release, and a poor fit for Myla's own calling convention, guaranteed tail calls (D87) and suspended frames (D90). The C calling conventions a C FFI needs are left to the language front end by LLVM anyway. The expensive part of a new platform is the runtime, which LLVM doesn't port. Go and OCaml show that a language's own backends can reach many targets with fast compiles and good code

<a id="d116"></a>
### D116: `#test` on methods

*2026-11-01*

**Decision.** ([[MYLA-236]]). A method takes `#test` cases, written above it inside its `impl`; the receiver is the first argument (`#test(Counter { n: 2 }, 3)[5]` above `fun plus(self, k: int) -> int`), and for a `var self` method only the result is compared. The report names a case `Type.method #n` (the method's checked name: `int32.double` for a method on `int`). Not allowed: methods of a generic `impl` or with their own type parameters (as for generic functions), actor methods (the receiver is a running actor, not a value), `async` methods (as for functions), and any attribute but `#test` on a method. Cases run in source order, functions and methods alike

**Rationale.** The owner's decision: methods are 46 % of the self-hosted compiler's value-returning functions, and generated test cases ([[MYLA-184]], D109) need them; value semantics make the receiver an ordinary argument

<a id="d115"></a>
### D115: CI runs the burn suite against the bootstrapped toolchain

*2026-11-01*

**Decision.** ([[MYLA-216]]). The burn job bootstraps (from the seed, D101) and runs the suite with the resulting `build/myla` and `build/myla-lsp`; an artifact or cache shared with the bootstrap job only if measuring on a runner says the bootstrap costs too much ([[MYLA-235]])

**Rationale.** The owner's decision, following the review's recommendation: CI tests what users run; the bootstrap takes seconds

<a id="d114"></a>
### D114: Documentation plan

*2026-11-01*

**Decision.** ([[MYLA-213]]). First a burn test that extracts every `myla` block of the wiki and the README, checks it and compares its printed output with the comments ([[MYLA-233]]); then a tutorial of 10–15 chapters in the wiki following the examples' order, with a "Why Myla" page, written after the ergonomics round (D102 to D104) and reused by the website ([[MYLA-234]]); the standard-library reference is generated with the standard-library round (D113)

**Rationale.** The owner's decision, following the review's recommendation: protect the docs first; write the tutorial once the code it shows has stopped changing

<a id="d113"></a>
### D113: The standard-library round

*2026-11-01*

**Decision.** *Format specs settled by D139 (Rust's grammar); `std.str`, `std.char`, `std.sort` and the integer `min`/`max`/`abs` still to come ([[MYLA-189]]).* ([[MYLA-211]]). After D103 (methods on builtin types): the pure modules first, written in Myla (`std.str`, `std.char`, `std.sort`, `min`/`max`/`abs`, format width and precision in f-strings as `{x:>8.3}`), sorting through an `Ord` trait (derivable) plus `sort_by` with a comparator; then I/O and processes, which return `Result<T, IoError>` with an enum of causes, with an explicit `close` on file handles plus a scoped helper (`defer` follows D107). Each duplicated helper in the repository is deleted when its module lands ([[MYLA-189]], [[MYLA-190]])

**Rationale.** The owner's decision, following the review's recommendation: modules written in Myla cost nothing per implementation; only new primitives do

<a id="d112"></a>
### D112: Frame cells shared by scope

*2026-11-01*

**Decision.** ([[MYLA-210]]). In the native backend's frame layout, the slots of disjoint lexical scopes and of different `match` arms share frame cells; a liveness analysis only if measurements after that still show a need ([[MYLA-183]])

**Rationale.** The owner's decision, following the review's recommendation: the assembly backend stays the default and builds `build/myla`, so the gain (deeper recursion in the interpreter, smaller async frames) lands where users feel it

<a id="d111"></a>
### D111: Tree-sitter output in the repository

*2026-11-01*

**Decision.** ([[MYLA-209]]): the generated grammar, `src/parser.c` and the queries stay (the tree-sitter convention, so editors can build the grammar from the repository); the six language bindings and their packaging files go and are regenerated when a package is published ([[MYLA-232]]); generating everything in CI waits for a consumer

**Rationale.** The owner's decision, following the review's recommendation: keep what an editor needs, drop what nobody uses

<a id="d110"></a>
### D110: Depth-first scheduling

*2026-11-01*

**Decision.** ([[MYLA-207]]). Every runner runs the newest ready task of its own queue first (thieves take the oldest), and the interpreters run a child task as soon as it is spawned, so the order on one worker stays identical across runners; the order across several workers is unspecified; `MYLA_SCHED` (FIFO, LIFO or a seed) makes the stress suite reproducible and lets it explore interleavings ([[MYLA-231]]). Replaces the FIFO policy of the D9x runtime decisions

**Rationale.** The owner's decision, following the review's recommendation: FIFO expanded task trees breadth-first, 3.3 GB against 631 MB on one test; depth-first keeps memory proportional to the depth and the parity of order

<a id="d109"></a>
### D109: `#test` coverage of the self-hosted compiler: at least 80 %, softly enforced

*2026-11-01*

**Decision.** ([[MYLA-184]]). A burn test reports, per module of `selfhost/` and overall, the share of value-returning functions with `#test` cases, and warns (without failing) while the overall share is below 80 %; the convention in [[Development/Conventions]], the `myla` skill and [[Architecture/Self-hosted-compiler]] says so. `examples/` stays strictly enforced

**Rationale.** The owner's decision: the convention becomes measurable and true as a target; 95 of 1,259 functions (8 %) had cases on 2026-10-31

<a id="d108"></a>
### D108: Splitting the native backend

*2026-11-01*

**Decision.** *"Later by the LLVM backend" changed by D117: there is none; the other backends are Myla's own.* ([[MYLA-217]]). Now: one frame-layout record shared by the parts of the code generator (and later by the LLVM backend), and one visitor for the AST walks that collect names ([[MYLA-185]]). The runtime leaves `codegen.my` when it moves off assembly ([[MYLA-162]]), with no `.s` templates before that; the Python backend's runtime strings stay as they are (D101)

**Rationale.** The owner's decision, following the review's recommendation: the layout record is needed by any second backend; the runtime code is about to be rewritten anyway

<a id="d107"></a>
### D107: The next concurrency slice

*2026-11-01*

**Decision.** *The reactor came sooner, by D124.* ([[MYLA-212]]): the reentrancy warning of D95 through `self` methods ([[MYLA-171]]), a `yield` builtin ([[MYLA-228]]; named `task.yield()`, the owner's choice on 2026-11-02) and `defer` ([[MYLA-229]], its semantics a decision of their own). Sleep, timers, timeouts and suspending I/O on a reactor wait for the runtime off assembly ([[MYLA-230]], [[MYLA-162]]); async trait methods and a non-reentrant method kind wait for a program that needs them

**Rationale.** The owner's decision, following the review's recommendation: a known hole and small, general features first; a reactor is far cheaper to write once in the new runtime than twice in hand-written assembly

<a id="d106"></a>
### D106: Runtime memory

*2026-11-01*

**Decision.** ([[MYLA-206]]). The task runtime reserves one arena per worker that can exist (`MYLA_THREADS`, at most 32) instead of always 32; every worker stack gets a `PROT_NONE` guard page and an alternate signal stack of its own, so an overflow on a worker is reported as `runtime error: stack overflow` like one on the main stack ([[MYLA-172]]). Arenas that grow lazily wait for the runtime off assembly ([[MYLA-162]])

**Rationale.** The owner's decision, following the review's recommendation: the two small fixes now, the allocator rework where it is cheaper to write

<a id="d105"></a>
### D105: Maps iterate in insertion order

*2026-11-01*

**Decision.** ([[MYLA-179]]). Every walk over a map (`for k in m`, its keys, its entries) visits the keys in the order they were first inserted; removing a key and inserting it again moves it to the end. The same in every implementation

**Rationale.** The owner's decision: deterministic output that `#test` cases can pin, and the order the Python interpreter already had

<a id="d104"></a>
### D104: The ergonomics round

*2026-11-01*

**Decision.** ([[MYLA-215]]). (1) `if` is an expression: `let x = if c { a } else { b }`, each branch block ending in an expression, `else` required; no ternary operator ([[MYLA-222]]). (2) Compound assignment `+=`, `-=`, `*=`, `/=`, `%=`, `&=`, `|=`, `^=`, `<<=`, `>>=`, meaning `x = x op y` with the place evaluated once ([[MYLA-223]]). (3) A newline inside `()` or `[]`, inside the braces of a struct or map literal, or after a binary operator that ends a line does not end the statement; a line that starts with an operator still starts a new one ([[MYLA-224]]). (4) A trailing comma is allowed after the last element of every comma-separated list ([[MYLA-225]]). (5) `if let` and `while let`, as sugar over `match` ([[MYLA-226]]). (6) Checking generic bodies against their trait bounds waits until the standard library needs it ([[MYLA-227]])

**Rationale.** The owner's decision, following the review's recommendations: shorter everyday code; (1) to (5) are sugar the front end resolves, so the backends are untouched

<a id="d103"></a>
### D103: Builtin types have methods

*2026-11-01*

**Decision.** ([[MYLA-204]]). `impl` blocks on builtin types (`[T]`, `Map<K, V>`, `str`, `char`, the numeric types) are allowed in the standard library and in programs; the builtin collection and string functions become methods (`xs.push(v)`, `s.len()`, with `var self` where they change the receiver). The free forms stay, with a deprecation warning, until the repository's code has moved, then they go: one call style ([[MYLA-221]])

**Rationale.** The owner's decision: two styles for the same kind of call were the largest source of code that looks right and fails (the owner fell for it too); the standard library gets a natural home for `std.str` and the rest

<a id="d102"></a>
### D102: `float` is `float64`

*2026-11-01*

**Decision.** ([[MYLA-203]]; changes D19). The alias `float` means `float64`, and a float literal without a suffix is a `float64`; `float32` and the `f32` suffix stay ([[MYLA-220]])

**Rationale.** The owner's decision: 64 bits is the default of every language Myla's users know; float32 as the default surprised everyone and needed warnings in the docs

<a id="d101"></a>
### D101: The bootstrap starts from a committed assembly seed; the Python toolchain is frozen, then removed

*2026-11-01*

**Decision.** ([[MYLA-201]]; replaces D71). `bootstrap/seed.s` is the self-hosted compiler's own generated assembly: `as` and `ld` turn it into stage 1, which compiles `selfhost/`, and the stages go on to the fixed point as today ([[MYLA-218]]). The seed only has to compile the compiler's own source; what the compiler emits for programs (new system calls, IPC, a C FFI, LLVM output, other platforms) is not limited by it. The compiler's source uses a new construct only after a seed that knows it is committed (change the compiler, regenerate the seed, then use the construct). Other hosts bootstrap by cross-compiling from x86-64 Linux, or later from a seed of their own. The Python toolchain gets no new features from now on, and is removed with its interpreter once the seed bootstrap works and the gates compare the self-hosted interpreter with native code ([[MYLA-219]]); the self-hosted interpreter stays (the REPL, Myla in the browser). The branch `backup/python-toolchain-final` keeps the last state with the whole Python toolchain

**Rationale.** The owner's decision: a bootstrap that closes no door on later low-level integrations, without six implementations of every change. A seed built by the compiler has every capability the compiler has, where the Python backend was already behind; committing a generated stage 0 is what Go and Rust do with binaries. 6.2 MB of assembly text (0.6 MB compressed in Git) stays auditable, anyone can regenerate and compare it, and it needs only `as` and `ld` (D1)

<a id="d100"></a>
### D100: Calling a primitive from a program is a warning

*2026-11-01*

**Decision.** ([[MYLA-186]]). A call of one of the standard library's `__` primitives (`__write`, `__getcwd`, `__run`, …) from a function outside the standard library (one not named `std$…` after linking) is accepted, with a warning at the call in both checkers (`'__getcwd' is a primitive of the standard library, not meant to be called from a program`, and a help line); inside the standard library it is silent

**Rationale.** The owner's decision: rejecting them is too hard on code that knows what it does (a new std function in the making, the self-hosted interpreter, which implements them); a warning still tells everyone else

<a id="d99"></a>
### D99: An awaited `var self` method on a place in an actor writes back

*2026-11-01*

**Decision.** ([[MYLA-169]]; extends [[MYLA-142]]). Awaiting an async `var self` method of a struct whose receiver is a field of the actor's `self` (or a field or list element inside one) works as for a local place: the method gets a copy (deep, natively, since it runs off the actor), the indices of the place are computed once before the call, and the method's final `self` is written back to that place when it returns, with the actor held again. Changes the actor's other calls make to the same place while the method waits are replaced by the write-back

**Rationale.** The owner's decision: the same solution as for list elements. It keeps value semantics (the method's `self` is a value), it gives one answer in every implementation (the Python interpreter changed the field in place, the self-hosted interpreter wrote back, native code refused it), and the lost update is the reentrancy hazard D95 describes, now with a defined outcome

<a id="d98"></a>
### D98: An invalid `as char` traps at run time

*2026-11-01*

**Decision.** ([[MYLA-177]]). A cast from an integer to `char` gives the code point when it is a Unicode scalar value (0 to 0x10FFFF, not a surrogate 0xD800 to 0xDFFF), and is otherwise a runtime error at the cast: `invalid char: 55296 is not a Unicode scalar value` in the interpreters, `invalid char` from native code (whose messages carry no values, MYLA-17). Casts from `uint8` need no check

**Rationale.** The owner's decision, like an index out of range: a `char` is documented as a Unicode scalar, and an invalid one crashed the interpreter when printed and printed garbage natively

## October 2026

<a id="d97"></a>
### D97: A failure ends the program at once

*2026-10-31*

**Decision.** ([[MYLA-150]]; supersedes D89 (1)'s holding of a child's failure for its parent's `await` or scope end, and D94 (1) and (3)). (1) A failure (a panic, a runtime error or `exit`) in any task ends the program: the first one claims it, and every other task, the entry's too, is cancelled: it stops at its next suspension point as D94 (2) says. (2) Once no other task runs, the failure is reported as the entry's would be (a panic's message and place, `exit`'s code). (3) A later failure, and a cancelled task's stopping, isn't reported. (4) `task.cancel` used as a value, not called, is an error (D96)

**Rationale.** A failure can't be caught, so it always ended the program, but only once its parent awaited the failing child or ended its scope: a parent awaiting a looping child first, or `task.all` waiting for its first function while a later one failed, waited for ever. The user chose to let failures through at once for every child, as Swift's task groups do; which of two failures at about the same time is reported now depends on timing, and natively the per-subtree cancelling of D94 becomes one flag

<a id="d96"></a>
### D96: Cancelling a child task by asking it

*2026-10-31*

**Decision.** ([[MYLA-149]], from the concurrency stress tests, [[MYLA-144]]; supersedes D94 (4)). (1) `task.cancel(a)` of `std.task` takes the name of an `async let` of the calling function (not of a lambda in it), sets that child task's "asked to stop" flag and goes on; the compiler takes the call itself, as `push`. (2) `task.cancelled()` is true in a task asked to stop or below one (its children, started before or after the request); false elsewhere. (3) Nothing is stopped: the child checks the flag where it can stop safely and runs to its end, `await a` gives what it returned, scopes wait for their children as before; cancelling an ended child does nothing

**Rationale.** The stress test of a resource taken and given back (test 7) needs a program to stop a task without losing what it holds, and its stale result (test 9) to keep an old request from publishing. A cooperative flag, the user's choice, leaves every stop at a place the program chose, so cleanup is ordinary code and nothing new can be cut off midway (Swift's `Task.isCancelled`, Kotlin's `isActive`); functions of `std.task` add no syntax

<a id="d95"></a>
### D95: Warnings, and one for actor state changed across an await

*2026-10-31*

**Decision.** ([[MYLA-146]], from the concurrency stress tests, [[MYLA-144]]; D89 (2) unchanged). (1) Both checkers can give warnings: diagnostics that don't stop the program, printed (`warning: …`, with their place, notes and help, as errors are) by `myla run`, `build`, `check` and `test` of both CLIs before the program is run or built, published by the language server with severity 2, and given by `check --canonical` as `warn` lines before `ok`. (2) The first: in an actor's async method, a field of `self` changed (assigned, or by `push`, `pop`, `remove`, `append`) after an `await`, when a condition examined it (directly or through a local read from it) before that `await` and nothing examined or changed it since; or when it is set from a local read before the `await`. Each statement holding an `await` starts a new epoch; the walk goes through the method in order, both branches of a condition one after the other, loops once, lambdas left out

**Rationale.** Actors stay reentrant, so call cycles can't deadlock, but an invariant checked before an `await` can be broken after it: the stress test's shop sold its last item twice. The user chose a warning, which needed warnings; the rule catches the common shapes (a check, then a change after the `await`; a value read, then written back) and stays quiet for the two ways out (checking again after the `await`, changing the field before it)

<a id="d94"></a>
### D94: Failing scopes cancel their children

*2026-10-31*

**Decision.** *(1) and (3) superseded by D97: a failure ends the program at once; (4) by D96: `task.cancel` and `task.cancelled`.* ([[MYLA-147]], from the concurrency stress tests, [[MYLA-144]]; extends D89 (1)). (1) When a failure (a panic, a runtime error or `exit`) is raised in a task, its own or a child's at the child's `await` or its scope's end, every child task still running in the task's open scopes is cancelled, and with each its own children. (2) A cancelled task runs on until its next suspension point at which it gives up its worker (waiting for a child task, the turn after an awaited call, waiting for a busy actor) and stops there: the rest of its body doesn't run. An awaited call of an async function that doesn't suspend is no such point, and a task that never reaches one (a loop without such an `await`) is not stopped. (3) The failing task waits until its cancelled children have stopped, then the failure goes on as D89 says: to its parent's `await` or scope end, or in the entry's task to the end of the program. (4) Programs can't cancel or ask whether they are cancelled: no syntax and no library

**Rationale.** A child failing while its sibling looped forever left both interpreters waiting for the sibling at the scope's end, for ever, and native code ended the program without waiting, so a failing task's children could outlive their scope. Cancelling keeps "no task outlives its scope" and lets the failure through. Since Myla can't catch a failure, nothing needs a cancelled task's result or cleanup; an explicit API (tests 7 and 9 of the plan) waits for a decision of its own

<a id="d93"></a>
### D93: A lambda can't change what it captures

*2026-10-31*

**Decision.** ([[MYLA-145]], from the concurrency stress tests, [[MYLA-144]]; supersedes "mutation affects only the copy" of D48). Assigning to a captured variable, to a field or element of one, or changing it with `push`, `pop`, `remove`, `append` or a `var self` method, inside a lambda, is a type error in both checkers ("a lambda can't change 'x', a variable it captures: it holds a copy of its own"). A lambda's own parameters and locals stay changeable; shared state lives in an actor

**Rationale.** A change to a lambda's copy reached neither the variable nor, depending on the implementation, the lambda's next call: two callbacks counting into a captured counter left it at 0 without a word, and the implementations disagreed on whether the copy lasted between calls. Rejecting it turns a silent lost update into a compile-time error, as Swift does for the captures of concurrent closures

<a id="d92"></a>
### D92: The native runtime's threads: actor executors, deep copies by the sender, `MYLA_THREADS`

*2026-10-31*

**Decision.** ([[MYLA-137]], under D89 (2–4) and D90). (1) An actor has an executor, as in Swift: a running flag and a queue of frames waiting for it, at the end of its cell. A task entering the actor's code (a call into it, an async method's start and every resumption after an `await` in it) runs on if the actor is free, else queues its frame there and its worker moves on; leaving it (before every `await` in its code, and at the end) hands the actor to the next frame queued, which goes to the run queue still holding it. No worker ever waits for an actor. (2) Every suspension is a tail call into the runtime with the frame's resume point already stored (parking on a child, yielding a turn, entering an actor), so a frame is published only once its function has left it and another worker may resume it at once. (3) Values cross by deep copy (D89 (4)), made by the sender while it alone holds them: an `async let`'s captures by the parent into the child's environment, which the child takes over; an actor method's arguments by the method as it starts (its caller waits for it meanwhile), its result by the method before it leaves the actor. A child's result needs no copy: the child has ended. Actor handles are shared by design: their cells' counts are atomic. (4) The workers are one per CPU unless the environment variable `MYLA_THREADS` says how many; the tests that depend on the one-thread order run with `MYLA_THREADS=1`

**Rationale.** (1) The user's choice over a lock per actor: no worker blocks, at the cost of a hop through the actor's queue when it is busy and more runtime. (2) Storing the state after publishing would race with the worker that resumes the frame. (3) Copying where one thread holds the value is what keeps every other count plain; a child's domain is dead when its result is read. (4) Output order between tasks is undefined with several workers (D89 (3)); one worker keeps the order the self-hosted interpreter has, which the held-failure tests check

<a id="d91"></a>
### D91: Native concurrency: one thread first, the self-hosted backend first

*2026-10-31*

**Decision.** ([[MYLA-137]], [[MYLA-138]]; changes D89 (7) and the "both backends" of D89 (5)). (1) [[MYLA-138]] comes before [[MYLA-137]]: the stackless lowering of D90 runs first on an executor with one thread, so the concurrency parity programs run natively and are held to the interpreters; [[MYLA-137]] then makes the executor multi-threaded (OS threads, `futex`, a heap per thread), with the same programs and stress runs as its gate. (2) Only the self-hosted backend compiles concurrency for now; the Python backend, which has no IR, keeps refusing concurrent programs, and whether it ever compiles them is decided later

**Rationale.** (1) A runtime of threads, parking and per-thread heaps can only be tested through compiled async code; with one thread first, every later step has the parity programs as its gate, and a bug in the lowering isn't mistaken for a race. (2) D90 is a decision about the IR, which the Python backend doesn't have; it needs it only to bootstrap the self-hosted one, which compiles no concurrency

<a id="d90"></a>
### D90: Async functions in the IR: heap frames and continuations

*2026-10-31*

**Decision.** ([[MYLA-138]], under D85 and D89 (5)). (1) Every slot of an async function lives in its heap frame: a slot has a home, the stack or the frame, and a backend addresses a frame slot from the frame's pointer instead of `%rbp`; the instructions that reach slots (`addr`, `load`/`store`, `drop`, `init`, `moved`, `bind`) are unchanged. (2) A new terminator `suspend L`: the function stores where it stands and returns to the executor, which resumes it at `L`; for the verifier it is a `jmp L`, so owned slots stay owned across it. (3) Continuations, as Swift: an async function is called with a fresh frame holding its arguments and its caller's continuation (the caller's frame and resumption point); when it finishes it resumes its caller directly with a guaranteed tail call (D87). A task is a chain of frames, and the executor runs the frames that are ready. (4) To start with, a frame is a heap cell of the thread's heap, its size known statically (the IR is monomorphic); a per-task frame allocator can follow, measured

**Rationale.** (1) Putting every slot in the frame needs no liveness analysis, keeps the verifier checking ownership in async code, and leaves synchronous code untouched, as D89 (6) wants: only code that can suspend pays. (2) A terminator the verifier understands keeps the checks on every path, where a `ret` with a status would need an exemption. (3) Resuming the caller directly costs one jump per level when a chain finishes, where polling would walk the chain from the task's root again at every wake; `become` already gives the guaranteed tail calls it needs. (4) Static sizes make a frame an ordinary allocation; a faster allocator is an optimisation for later

<a id="d89"></a>
### D89: Concurrency: Swift-style actors, stackless and multi-threaded

*2026-10-31*

**Decision.** *(1)'s holding of a child's failure superseded by D97; (1)'s "no channels in the first version" ended by [[MYLA-351]]: `std.task` has channels, a library over generic actors and notifiers, not a construct of the language, and like them they can wait for each other (see the Concurrency page's guarantees); (3)'s FIFO replaced by D110 (depth-first); (7)'s phasing changed by D91.* ([[MYLA-61]]; the syntax and the rules follow on [[Language]] pages). (1) `async fun` may suspend; `await` marks every suspension; an `actor` is a reference type whose state only its own methods reach, and every call into it from outside is awaited; structured tasks only: `async let` and task groups, and a scope waits for its children; no detached tasks and no channels in the first version. (2) Actors are reentrant: a method that awaits doesn't hold the actor, so call cycles can't deadlock and an actor's state may change across an `await`. (3) Tasks run in parallel on a pool of OS threads; the order of output between tasks running at once is not defined, and each `print` writes its line at once. (4) Values crossing an actor or task boundary (a method's arguments and results, a child task's captures and result) are copied deeply, so no reference count is shared between threads: counts stay plain and each thread allocates from a heap of its own. They must be sendable: scalars, `str`, actor handles, and lists, maps, structs, tuples, enums and function values made of sendable values. (5) The native backends compile `async` functions stackless (state machines with heap frames); how the IR holds those frames is a decision of its own under D85. (6) The interpreters: the Python interpreter runs each task on a Python thread; the self-hosted interpreter keeps its synchronous tree walker for code that can't suspend and evaluates what lies on the path to an `await` (an async function's body, the statements and expressions containing one, which the checker marks) with an async evaluator, compiled stackless. (7) Phasing: the semantics first (the Language pages, both checkers, the Python interpreter), then the native runtime (threads, per-thread heaps, the executor), then the stackless lowering in both backends, then the self-hosted interpreter

**Rationale.** (1) Swift's model gives safety from the checker instead of the runtime failures the Rust prototype showed (channels that never closed, tasks killed at the end of `main`, actors deadlocking on themselves): isolation is static, and nothing outlives the scope that started it. (2) Reentrancy is what makes call cycles safe; non-reentrant actors deadlock in ways a checker can't rule out. (3) Parallelism is the point of tasks; a single-threaded executor was the simpler start, but a later switch would change what programs may assume. (4) Myla's value semantics make a deep copy the natural meaning of sending, and it keeps every retain and drop a plain instruction (atomic counts would slow single-threaded code too). (5) Stackless is Swift's way and keeps tasks cheap; it is D85's heaviest pressure point, so its IR form is decided when the lowering is designed. (6) Only code that can suspend pays for it, as in Swift. (7) The interpreter defines the semantics; the parity tests then hold every later step to it

<a id="d88"></a>
### D88: Aggregate parameters by value where `become` hands one over

*2026-10-29*

**Decision.** ([[MYLA-131]]). (1) A struct, tuple or enum (or a value of a type parameter) that a `become` passes to a function or method no longer has to be (a part of) one of the function's parameters. The checker records each parameter a `become` passes such a value to, as it records heap values (D87). Both native backends pass those parameters by value: the aggregate's words go into the argument words, owned by the callee, which drops what they hold at its end. Every caller of such a function copies the value there and retains what it holds; so do the adapter from the closure convention and partial applications. Every other aggregate parameter stays a borrowed pointer to the caller's storage. (2) Calls through a function value keep passing pointers, so `become` through one still needs its aggregate arguments to be (parts of) parameters. A `var self` receiver stays a pointer, and `become` still calls a `var self` method only on `self`. (3) The copy is taken into the outgoing words before the jump, so D87's rule against passing a part of `self` to a `var self` method goes

**Rationale.** (1) It lifts the restriction that hurt most (a state machine passing its next state, a recursion building a struct) at a cost only to the functions a `become` targets this way, and with D87's own mechanism, so both backends agree. Passing small aggregates by value everywhere was left out: 920 of the compiler's 955 non-`var self` aggregate parameters own heap memory, whose retain and drop may cost more than the pointer saves, and that would need measuring first. (2) A function value's convention is fixed by its type: by value for all of them would make every closure call copy. (3) The copy MYLA-123 takes for such a call no longer lives in the frame

<a id="d87"></a>
### D87: Guaranteed tail calls: `become`

*2026-10-29*

**Decision.** *(3)'s Python backend was retired by D101; the self-hosted toolchain keeps the guarantee.* ([[MYLA-128]], details: [[Language/Statements]]). (1) `become f(args)` (also `become x.m(args)`, `become g(args)` with `g` a function value) is a statement that ends the function like `return f(args)` and guarantees the call doesn't grow the stack, in every implementation (both interpreters, both native backends) and with `-g`; a `return` of a call stays an ordinary return, which the self-hosted backend still turns into a jump when it can. `become` is a reserved word. (2) The checker accepts it where a `return` could stand in a function's body (not a lambda's), when the callee's result type is the function's (or both have none) and no `?` follows the call; and it rejects an argument it couldn't pass without the caller's frame: a struct, tuple, enum or function value, or a value of a type parameter, that isn't (a part of) one of the function's parameters (those live in the caller's storage). A function value called this way must be (a part of) a parameter, and so must its arguments that may own heap memory (it only borrows them). A direct callee takes those owned: the checker records each parameter a `become` hands such a value to, and both native backends pass it owned (overriding D86's choice); a parameter a `become` passes on to a function value is borrowed, so one that is both is an error. A `var self` method is called only on `self`, and gets no struct, tuple or enum that is a part of `self`. (3) The interpreters run `become` on a trampoline (the loop that runs a function goes on with the callee and its arguments instead of recursing); the native backends drop the function's owners and jump (the self-hosted IR ends the block with a `become` terminator after the call); the Python backend too, which takes callee-pops (`ret $8n`) as the self-hosted one did ([[MYLA-126]]), owned parameters for the recorded ones, and an adapter from the closure convention that jumps

**Rationale.** (1) A guarantee the programmer can rely on needs a mark the checker can verify; an implicit guarantee for every call in tail position would have to hold for arguments that live in the frame the call leaves, and each failure would be a silent stack overflow. Rust's proposed `become` reads as what it does and covers mutual recursion and state machines, which a per-function `tailrec` doesn't. Debug builds keep it, or they would overflow where release builds don't. (2) What the checker accepts is what can be passed without the caller's frame: scalars, heap values handed over or kept alive by the caller's caller, and aggregates the caller's caller holds. A type parameter may stand for either, so it is checked as both. The checker records the handovers so both backends agree on the owned parameters. Lambdas are left out to keep the first version small (a lambda can call a function that uses `become`); a `var self` receiver other than `self`, or a part of it passed alongside, would need a write-back or a copy after the call. Owned aggregate parameters (a copy in the outgoing argument words) would lift the restriction on aggregates and are left for later. (3) The guarantee is the language's, so the reference implementations keep it too; the Python backend stays an independent check of the self-hosted one (D71)

<a id="d86"></a>
### D86: Owned parameters, chosen by the compiler

*2026-10-29*

**Decision.** *(5) changed by D119: the caller pops the arguments it pushed.* ([[MYLA-127]], details: [[Architecture/IR]], "Lowering ownership"). (1) A parameter of a function is either borrowed (as before: the caller keeps its reference, nothing in the callee drops it) or owned: the caller hands its reference over, the callee drops it on every exit unless it moves it on. The language has no keyword for it; the self-hosted compiler chooses, and the interpreters, which have no reference counts, see no difference. (2) It chooses owned for a parameter that is a string, list, map or builder when the function keeps it as a whole value (returns it, stores it in a `var`, a field, an element, a map or a payload, pushes it, or captures it) and its calls pass it a new value (a call's result, a concatenation, a list or map literal, or a variable right in a `return`, its last use) more often than another variable; aggregates, `self` and the parameters of lambdas stay borrowed. (3) A caller hands over an owned temporary and retains anything else; calls through function values keep borrowed parameters, so the adapter of a named function and a partial application retain what they pass to an owned parameter. (4) A last use moves: in a block, a retain of the whole value an owning slot (a local or an owned parameter) holds, followed by that slot's drop with nothing reading it in between, hands the slot's reference over; a slot something borrows from keeps its reference. (5) A tail call drops the owners nothing it passes depends on before it jumps, and every function pops the arguments its caller pushed (`ret $8n`), so a call in tail position can take owned arguments and any number of them

**Rationale.** (1) Which convention a parameter has changes no result, only who releases a reference, so it is an optimisation the compiler can choose; a keyword would ask programmers to reason about reference counts, which the language otherwise hides. (2) Owned pays where callers pass values they don't keep and the callee keeps them (no retain and drop around the call) and is what lets a recursion threading a list or string jump instead of call; it costs where callers pass variables they keep (a retain at each call site instead of one in the callee), which the census of call sites avoids. On the compiler compiling itself it changes neither the instructions nor the time, and its scan of every body costs about 1.4% of the self-compile. (3) Function values are called without knowing the callee, so their convention has to be fixed. (4) Without moving, an owned value would be retained by whoever takes it and released by the parameter, giving back the pair it saves; borrowers see the value through the owner's reference, so theirs must stay. (5) With the caller popping, a callee with more argument words than its caller couldn't reuse the frame (D85's pressure points)

<a id="d85"></a>
### D85: The IR is stable

*2026-10-28*

**Decision.** *(4) changed by D117: the runtime is Myla, compiled through the IR; (5)'s pressure points were met by D90, D92 and D120–D123.* ([[MYLA-109]], details: [[Architecture/IR]], "Stability"). (1) The instruction set, the terminators, the model of slots and temporaries and what each means ([[selfhost/ir.my]], the page's "The IR") are stable: a backend may rely on them. (2) A new instruction comes with its entry on the IR page, its text form, the verifier's rule and its code in every backend, in one change; changing what an existing instruction means, or removing one, needs a new decision. (3) Free to change without one: which instructions the lowering emits for a construct, and how a backend carries them out (instruction selection, registers, the frame), as long as the verifier accepts every function and the gates pass. (4) Not part of the IR, and so for each backend to provide: the runtime (hand-written x86-64 assembly, called with the System V argument registers), the per-type retain, drop and clone walks behind `retain`, `drop` and `cow`, and the thunks and environment release functions of function values; [[MYLA-62]]'s decision settles how an LLVM backend gets them. (5) Two pressure points are known, each a decision of its own when it comes: temporaries have one class, 8-byte values in general-purpose registers (floats are moved to `%xmm` for every operation; SIMD vectors or 128-bit integers would need wider temporaries, register classes and a caller-saved allocator); and addresses are untyped integer temporaries (`uint64`), which LLVM's provenance and alias analysis, and references in the language, would want as a pointer type, best settled with [[MYLA-62]]. Five structural assumptions are named with them: calls never end a block, so nothing leaves a function between instructions (unwinding drops on `panic` would need calls with an unwind successor and cleanup blocks the verifier follows); slots live in the stack frame (stackless coroutines, as C#'s and Python's state machines and Swift's async functions compile to, need the slots of a suspended function in a heap frame, by a lowering that hides them from the verifier and the allocator or by a new home for slots, and Swift's split functions also guaranteed tail calls and a second calling convention; stackful coroutines need only the runtime); `retain` and `cow` assume one thread (shared values would need atomic counts or a type that keeps them from being counted); sizes, offsets and the cell layout `elem`, `append` and `pop` assume are constants in the IR, which is therefore lowered per target; and the IR is monomorphic (decision 3 of D79), so code shared between instances would need sizes and walks from runtime type descriptors

**Rationale.** (1) Nothing in the instruction set changed after function values went through the IR ([[MYLA-106]]): making it the only path, the optimisations of [[MYLA-108]] and the instruction selection, register allocation and borrowing of [[MYLA-120]] to [[MYLA-122]] needed only the lowering or the backend, so the form has stopped moving where a second backend would feel it. (2) Every backend must understand every instruction, and the verifier is the oracle for ownership (D79, decision 7), so they change together or not at all. (3) Freezing the lowering or the backend's choices would stop the optimisations the IR exists for; the verifier and the parity gates already guard them. (4) These are the hand-written parts outside the IR today; they, more than the IR, are the work of reaching other targets (Windows, wasm). (5) Thought experiments with SIMD and references found the two limits, and ones with unwinding, coroutines, threads, a second target and shared generic code the five assumptions; naming them makes stable mean that changes are deliberate and these are the expected ones, not that nothing will change. References otherwise mostly need the instruction set the IR has (`addr`, loads and stores through pointers, which `var self` already uses); what they break are the language's guarantees the lowering relies on (immutable `let`s for [[MYLA-122]]'s borrowing, aliasing only through a `var self` receiver for [[MYLA-123]], no pointers into lists that grow or are copied on write)

<a id="d84"></a>
### D84: The checker goes on after a declaration's error

*2026-10-28*

**Decision.** ([[MYLA-110]], details: [[Architecture/Type-checker]], "Going on after a declaration's error"; supersedes D80 (2) on the declaration phases). (1) Every declaration phase records the error of each part and goes on: a type that fails (in a signature, field, payload, trait method, impl target, alias or const) becomes the **error type**; a declaration, field, variant, method or impl that can't be added (a duplicate, an impl for a type that failed) is left out with its body; a failed derive or non-conforming impl leaves its (trait, type) pair broken; a bad bound is left out and its function's body unchecked. (2) Bodies are checked as before; where one depends on the error type, a broken pair or something left out, its check **ends without an error**, rather than every operation accepting the error type. A parameter, field, payload or return type of the error type skips its argument or value, and a `let` annotated with a failed alias skips its value, so callers and the rest of the body are still checked. (3) Both checkers do the same, and the first error of a run is the one a single-error run reported, unless that one followed from a declaration error found later

**Rationale.** (1) A declaration's error says nothing about the others, so stopping at it hid the rest, and the error type keeps the tables complete for what didn't fail. (2) Teaching every check (188 type tests in each checker) to accept an error type silently, identically in two implementations, would be large and easy to get wrong, and a missed case reports an error that follows from another; ending the dependent check gives no false errors by construction, at the price of the rest of that body, and the skipped arguments and values keep the common case, a call of a function with one bad parameter, fully checked. (3) Editors, the gates and the error corpus rely on the first error; the exception only removes an error that was itself a follow-on

<a id="d83"></a>
### D83: Notes and help lines on errors

*2026-10-28*

**Decision.** ([[MYLA-65]], details: [[Architecture/Type-checker]], "Notes"). (1) An error carries a list of notes, each a `note` about a place in the error's file or a `help` line without a place; they are printed after the error, a note like an error (its `-->` and its line with carets), and both checkers give the same notes, compared by the checker gate through one canonical line per note after the error's. (2) The checkers add: where an immutable variable that is assigned to (or whose `var self` method is called) is declared; the first declaration a duplicate repeats; the return type a returned value doesn't match; and "did you mean" for unknown names, functions, types, fields and methods. (3) A suggestion is the closest candidate by optimal string alignment distance over UTF-8 bytes, if within a third of the name's length; ties go to the alphabetically first. (4) The error corpus names every note of an error (`//~ note:`, `//~ help:`, `//~ note span:`), so a file without them expects none

**Rationale.** (1) A second place is what the messages that most need context lack (Rust and Swift show it the same way), and keeping notes in the error's file covers every case the checkers have: a function's variables, a module's declarations. Comparing notes like messages keeps the two checkers from drifting. (2) These are the questions a reader asks of those errors: "where did I declare it?", "which one was first?", "why is that type expected?", "what did I mean?". (3) Counting a swap as one edit catches the commonest typo; a third of the length is the limit Rust uses, and without a minimum of one edit, one- and two-letter names, where everything is close, get no noise. Bytes and a fixed tie-break make the choice independent of table order and identical in both checkers. (4) Messages and notes can then only change on purpose

<a id="d82"></a>
### D82: gdb pretty-printers embedded in `-g` binaries; result types for `finish`

*2026-10-27*

**Decision.** *(2) changed by D119: results travel in System V's registers.* (1) Both compilers embed one Python file, `src/myla/debug/myla_gdb.py`, as an inline script in the `.debug_gdb_scripts` section of every `-g` binary (named `myla-printers`); gdb runs it when it loads the program, where its `auto-load safe-path` allows, and the docs say how to allow it or to `source` the file instead. It registers a global printer that shows the cells the DWARF describes (strings, lists, builders, maps) and pointers to them as values, follows pointers to structs and enums, and prints the 8-byte `float32` as a float; the DWARF stays as D75 has it, plus a map cell's slots. The VS Code adapter allows auto-loading for the program it debugs. (2) Every subprogram has its result type: a scalar's or a cell pointer's, for an aggregate a pointer to it (the hidden result pointer `%rax` returns), none for a float, which Myla returns in `%rax` and gdb would read from `%xmm0` ([[MYLA-66]])

**Rationale.** (1) gdb gives fields and array elements only fixed-size types, so only a printer can show nested heap values; it is the mechanism gdb has for language runtimes (Rust and the C++ standard library ship theirs the same way). Embedding it keeps the binary self-describing and the printer in step with the compiler that wrote its layout, with nothing to install or find; a script file named by path breaks when the binary or the toolchain moves. Auto-load's permission check is gdb's own protection against scripts in untrusted files, so it is documented rather than bypassed; `source` works without it. One file read by both compilers can't drift between them, and it stays ASCII to be copied byte for byte. (2) gdb's `finish` reads a result by the x86-64 ABI from the subprogram's type: Myla's integer and pointer results are where the ABI puts them, an aggregate small enough for registers isn't (it is always behind the pointer), and a float isn't (it is in `%rax`); a pointer type is the one honest description of the former, and no type is better than a wrong value for the latter

<a id="d81"></a>
### D81: The language server loads a document as its project does

*2026-10-27*

**Decision.** ([[MYLA-97]], details: [[Architecture/Editor-tooling]], "Projects"). (1) A document with a `myla.toml` in its directory or above is checked and resolved with the packages of that project (the project model's `load_project`, as `myla check` uses it) and, under `src/`, with `src/` as the project root; elsewhere in the project its own directory stays the root, with the packages. The resolver takes the loader's `LoadOptions`, so imports are found by one set of rules. (2) Git dependencies count only where they are checked out in `.myla/deps/`: the server never runs Git and never writes files; a locked dependency without a checkout is a diagnostic on the manifest, at its key. (3) A manifest or lock file that doesn't load is a diagnostic on that file, and the document is checked alone, as outside a project. (4) The context is made again for every check and request, not cached; manifest and lock file changes reported by the editor queue the open documents for a check. (5) The workspace index lists files with `std.fs` and skips `.myla/` as well as the directories it skipped before; the document's package directories are searched as extra roots

**Rationale.** (1) The editor should show the errors `myla check` prints, and a dependency's names should resolve wherever an import reaches them; scratch files next to `src/` are no part of the project commands, but nothing is lost by letting them import the dependencies. (2) Opening a file must not touch the network or the working tree (settled question 1 of [[Architecture/Project-tool]] keeps resolving references to `myla fetch` for the same reason); `myla build` or `myla fetch` checks out what is missing. (3) A broken manifest shouldn't hide the errors of the code, and its own error belongs where it can be fixed. (4) Finding and reading the manifests takes about 0.2 ms, much less than lexing the document, and without a cache there is nothing to invalidate. (5) `.myla/deps/` holds fetched code that belongs to a project's dependencies, so it is reached through the project, once per dependency, not as workspace files (where every old checkout would show up too)

<a id="d80"></a>
### D80: More than one error per run

*2026-10-27*

**Decision.** ([[MYLA-65]], details: [[Architecture/Lexer-and-parser]], [[Architecture/Type-checker]]). (1) **Parser:** a block, an impl or trait body and the program catch a syntax error, record it and resume at the next statement, member or declaration. The skip tracks the brackets opened since that statement, member or declaration began: a statement ends at a newline or `;` with no brace open (with only parentheses or brackets open, when the next line starts a statement, a declaration or with `}`), a member or declaration at a line starting a declaration with no brace open or at column 1, and a `}` closing the enclosing block or body ends either. When the last error is at a line starting a declaration, the block or body it is in is missing its `}` and is left without a further error. An error that is not after the last one recorded is dropped. (2) **Checker:** an error while building the tables (names, aliases, fields, signatures, traits, impls, bounds, constants) still ends the check; after that every declaration's attributes, the entry point, every function body and every method body are checked on their own, from a clean state, and the first error of each is collected. (3) At most 20 errors per run (`MAX_ERRORS`). (4) The errors keep the order they were found in, so the first is the error a single-error run reported; the CLI prints each as before, a blank line apart, then `error: aborting due to N previous errors`, and exits 1. Lex, module and runtime errors stay single. (5) The language server publishes every error for its file; the REPL reports each against the input

**Rationale.** (1) Resuming at statements and declarations is what hand-written parsers do and needs no grammar change; tracking brackets from the construct's start keeps a broken call or `match` spanning lines from giving an error per line, and the declaration keywords are reliable anchors in a language without nested functions. (2) A function's errors cannot affect another's, since signatures come from the tables, so collecting per function needs no change to how errors are raised (258 places in each checker) and gives no follow-on errors; going on after a table error needs an error type in both checkers, left for later ([[MYLA-110]]). (3) A badly broken file shouldn't flood the terminal. (4) The gates, the error corpus, editors and the REPL rely on the first error; sorting by position would move it. The summary says the list is complete

<a id="d79"></a>
### D79: A mid-level IR for the self-hosted backend

*2026-10-27*

**Decision.** ([[MYLA-67]], design: [[Architecture/IR]]). (1) Only the self-hosted backend gets it; the Python backend stays as it is, as the bootstrap's stage 1 and the independent reference. (2) Three-address code with explicit temporaries and frame slots on basic blocks, not SSA. (3) Close to the machine: 8-byte scalars with an explicit kind, aggregates in slots reached through addresses, loads and stores with offsets, explicit `retain`/`drop`/`cow`; monomorphic. (4) The handwritten runtime stays; only user code goes through the IR. (5) Migration behind `--ir`, function by function, with a fallback to the current path for constructs not lowered yet; the gates run the corpus both ways; the IR becomes the default once every function of the compiler goes through it, and the old emission code is then deleted. (6) First identical behaviour, a reference-count verifier and a text form; optimisations afterwards, each measured. (7) No IR interpreter for now

**Rationale.** (1) D71 makes the Python toolchain the reference; an IR in both doubles the work and removes the independent check. (2) The AST lowers into it directly and registers can still be allocated; SSA can be added for an optimisation that needs it. (3) It matches the layouts and the calling convention the runtime and the old path use, so functions from both paths interoperate during the migration. (4) The runtime is shared, tested and not where the ownership bugs were. (5) A function-by-function switch keeps every step small, testable and shippable instead of one large rewrite. (6) Behaviour is what the tests can hold fixed; optimising a moving target hides bugs. (7) The verifier and the existing differential tests cover what an interpreter would, for less code

<a id="d78"></a>
### D78: The VS Code extension debugs with its own adapter over gdb's MI

*2026-10-27*

**Decision.** The extension ships a Debug Adapter Protocol implementation written in TypeScript that drives `gdb --interpreter=mi3`, run in the extension host (and on stdio as `out/debugAdapter.js` for other clients); it depends on no other extension (cpptools, CodeLLDB). Before each session it builds the program with `myla build -g` into the extension's storage. The program runs through gdb's shell with its output redirected into files the adapter reads while it runs and at every stop. Runtime errors stop on a breakpoint on `__panic`, whose message and position the adapter reads from `%rdi`/`%rsi`. Values come from gdb's printing and variable objects, with the adapter showing heap strings and lists inside aggregates as values ([[MYLA-99]], [[MYLA-66]])

**Rationale.** `F5` works with this extension and gdb, nothing else to install or configure. The adapter knows Myla: function names without `myla_`, runtime errors as exceptions with their message, enums by their active variant, cells as values, which a generic C/C++ debugger extension doesn't. MI is gdb's stable machine interface, and the protocol logic stays testable without VS Code (unit tests against a fake gdb, an integration test against real gdb). Files instead of a pipe: a separate pipe for the program would need a pty, which Node can't create without a native module, and gdb's own stdout would mix the program's output with MI records

<a id="d77"></a>
### D77: The project model

*2026-10-27*

**Decision.** ([[MYLA-93]], [[MYLA-98]], details: [[Architecture/Project-tool]], "The project model"). (1) Package directories are absolute and lexically normalised paths, a relative one taken from the working directory, which `std.fs.current_dir()` reads through a new primitive `__getcwd` in all six places (both checkers, both interpreters, both backends); two requests name one package when the normalised directories are equal; symbolic links are not resolved. (2) A Git dependency whose locked commit isn't checked out is not an error: the result lists it in `Project.missing` (commit and target directory) and doesn't follow its dependencies, so `myla build` and `myla fetch` check those out and resolve again. One without a current lock entry is ``not locked: run `myla fetch` ``, unless the caller (`myla fetch`) asks for such dependencies in `Project.unlocked`. (3) Errors carry the position of what they are about: `std.toml` gains `parse_doc` with key and value positions; an error about a dependency points at its key in the manifest that asks for it. They print like compile errors (`manifest error:` / `lock file error:`, `-->`, the line, carets), without a position as `myla: <file>: <message>`. (4) A dependency on the root package by the root's own directory is the root (a cycle, allowed; it needs a library, gets no `--package`); any other source for the root's name is two versions

**Rationale.** (1) Absolute paths make the one-version rule's "same directory" a string comparison, whatever the spelling (`../x/../util/.`) or the requester's location; lexical normalisation matches how both loaders read paths. getcwd is one system call, as D64 wants of primitives, and it lets the self-hosted DWARF compile unit name the real directory as the Python backend does. (2) A missing checkout is the normal state of a fresh clone, which settled question 1 says builds must handle; reporting it as data lets [[MYLA-94]] and [[MYLA-95]] decide when to clone, with the directory already computed, instead of parsing an error. (3) A manifest error is a source error, so it should look like one and point at the place to edit; positions from the parser are exact where re-scanning the text would not be. (4) `import app` inside a dependency then reaches the root's library as a project module, which is what a cycle back to the root means

<a id="d76"></a>
### D76: Packages in the loaders, the details D73 (6) left open

*2026-10-27*

**Decision.** ([[MYLA-92]]). (1) A project `geo.my` or `geo/` shadowing a package is reported when an import names the package, at that import, like a project `std`; a project that never imports `geo` by name may keep such a file. (2) The package list is checked before loading, and its errors are module errors without a position, exit status 1, in both CLIs and in the APIs: a package named `std`, a name that isn't an ASCII letter followed by ASCII letters, digits and `_` (the manifest's rule) or is a keyword, a name given twice, an empty or missing directory, and a flag without `=`; the name ends at the first `=`. (3) A package's module ids are its name, then its path below the package directory; if package directories nest, the innermost wins, and the package comes before the project root. (4) `--package` goes before or after the file in both CLIs; `myla run` takes it out of the program's arguments like `--stdlib`. The project root is a parameter of both loaders' APIs (and `--root` of the test tools `interp_main` and `gen_main`), not a flag of the user CLIs: the project tool sets it in-process

**Rationale.** (1) A lazy check has the import's position for the caret and costs nothing for programs that don't use the package; it is what the `std` rule does. (2) The pairs come from a flag or from the project tool, so a malformed one is an input error like a bad import, and one kind of error is easiest to compare between the toolchains; a name that can't be written in an import would be a package nobody can use. (3) Ids must not depend on where a dependency was fetched (no commit hashes in symbols), and must be the same from both loaders. (4) The self-hosted CLI already took `--stdlib` anywhere; the root is only needed by `myla test`/`check` in project mode, which call the loader directly

<a id="d75"></a>
### D75: Debugging native binaries

*2026-10-27*

**Decision.** (1) A runtime error prints its position in every build: the first two lines of the interpreter's report, `runtime error: <message>` (without the values) and `  --> file:line:col` at the position the interpreter reports. Each check calls its trap with the address of a static 16-byte record `[file str][line][col]` (one per position); no line table or `-g` is needed. `panic`, `assert` and `unreachable` print the same prefix as the other runtime errors, as in the interpreter. The file is named as the compiling CLI names it in diagnostics (the entry file as given; the Python CLI's other modules relative to the working directory, the self-hosted loader's paths). (2) `-g` describes every function's parameters and variables, each in a lexical block from its binding to the end of its scope, in DWARF the compiler writes itself, and the compile unit says its language is Rust. Scalars, structs, tuples, enums (as Rust variant parts), and `str`, builder and list variables (through computed locations) print as values; a heap value inside an aggregate or a list is a pointer to a description of its cell ([[MYLA-65]], [[MYLA-66]])

**Rationale.** (1) A message without a position sends people to `myla run` to find out where; mapping a return address through the DWARF line table would work only in `-g` builds and needs a table lookup in the runtime. A record costs 16 bytes and a check a `leaq` and a `call`: the self-hosted compiler's assembly grows by 1.8%. (2) Rust's printing rules are Myla's (`char`, `uint8` as a number, enums, tuples, slices), so any gdb shows values with no script to load; gdb gives array elements and fields only fixed-size types (a value-dependent one fails an internal assertion), so nested heap values stay pointers until a pretty-printer exists

<a id="d74"></a>
### D74: Diagnostics underline a range

*2026-10-27*

**Decision.** Tokens carry where they end, and every syntax node the range of the tokens the parser consumed for it, from the first to the end of the last (so a binary expression, a call or a field access includes its left operand, and parentheses belong to the enclosing expression); a lex error runs from its position to where the lexer stopped. An error raised at a token or node takes its range, and the rendering underlines the range's part on the error's line, to the line's end when the range goes on. The error's position (`--> file:line:col`) stays what it was, also where it isn't the range's start (an operator, a call's `(`); nodes the checker synthesizes have no range and get one caret. Both toolchains record the same ranges, and the self-hosting gates compare them ([[MYLA-65]])

**Rationale.** Ranges at the source are exact, cheap to record while parsing and need no re-parsing when an error is shown; the parser is the only place that knows where a node ends. Keeping positions unchanged keeps every existing position test and the language server's anchors valid; moving them to the range's start is a separate step. The cost: the self-hosted compiler's peak memory grows from 78 to 93 MB and its time by about 10 % when it compiles itself

<a id="d73"></a>
### D73: A project tool like cargo

*2026-10-27*

**Decision.** ([[MYLA-64]], design: [[Architecture/Project-tool]]). (1) **Manifest** `myla.toml`, a TOML subset: tables, strings, integers, booleans, string arrays, inline tables; a build configuration section may come later if someone asks for it. (2) **Layout:** `src/main.my` is the program's entry by default; the project root stays the entry file's directory (D57 unchanged), so `src/`; a single file without a manifest works as today. (3) **Libraries:** a dependency named `geo` appears as a package `geo` whose root module is its `src/geo.my`; `import geo` and `from geo.shapes import Circle` work as with a local package directory; a package may have a library, a `main.my`, or both. (4) **Dependencies:** local paths and Git (tag, branch or commit), no registry; a lock file pins Git dependencies to commits; one version per package name, two is an error; no semver solving. (5) **Fetched dependencies** live per project in `.myla/deps/<name>-<commit>/`; no global cache. (6) **Compilers:** both loaders accept `--package name=dir`, computed by the project tool from the manifest and the lock file; a non-relative import is looked up in the project, then the packages, then the standard library; a project module with a dependency's name is an error, like shadowing `std`. (7) **Commands** of the self-hosted `build/myla`, run without a file inside a project: `myla new <name>`, `build`, `run`, `test`, `check`, `fetch` (resolve and lock dependencies), `clean`; commands with a file work as today; the Python CLI gets no project mode (D71). (8) **Defaults:** output in `build/<name>`; `myla test` runs the tests of every `.my` file under `src/`; `myla new` writes a `.gitignore` with `build/` and `.myla/`; no manifest fields for a language version or edition yet. The design page's twelve questions were settled as it proposed (approved the same day): builds check out locked commits but only `myla fetch` resolves and writes the lock file; a library imports its own modules relatively; every package is visible to every module; `rm -rf`/`mv` through `std.process`; `myla new` without `git init` or `--lib`; `myla run` interprets; the manifest is found from the current directory upwards; file mode reads no manifest; unknown manifest keys are errors; `version` is required; `myla test` compiles shared modules per file; no shorthand dependencies

**Rationale.** (1) TOML is what cargo and Python projects use, so people know it, and Python's `tomllib` is a reference to test a parser against; a subset is enough for names, paths and Git references and keeps the parser small. (2) cargo's layout is familiar, and keeping D57 means the loaders don't change for single files. (3) A dependency looks like a local package, so there is one import rule to learn. (4) Paths and Git cover sharing code without running a registry; one version per name keeps module names unique without a solver. (5) A project-local directory needs no `HOME` or other environment, is removed with the project, and is easy to inspect. (6) A flag keeps the compilers free of manifest parsing, so both toolchains stay simple and testable alike. (7) The everyday CLI is the self-hosted one (D71); file mode keeps scripts and the tests working. (8) Conventions instead of configuration until someone needs more

<a id="d72"></a>
### D72: Unicode identifiers and one escape set

*2026-10-27*

**Decision.** An identifier is `_` or an XID_Start character, then XID_Continue characters (Unicode's identifier syntax), compared as written, without normalization; keywords and number literals stay ASCII. Both lexers classify characters by one generated table (`scripts/gen_unicode_tables.py`, from Unicode 15.1), not by the host's Unicode library. Characters, strings and f-strings take the same escapes: `\n \t \r \0 \\ \" \'` and `\u{…}` (a scalar: not a surrogate, at most `10FFFF`) ([[MYLA-84]], [[MYLA-86]])

**Rationale.** Names in any script are what people expect of a language in 2026, and Rust and Python agree on XID; normalizing would make two spellings one name and needs Unicode decomposition tables in the self-hosted lexer. A fixed table keeps the two lexers, and Python 3.12 and 3.13 (different Unicode versions), from disagreeing. Protocol code needs `"\r\n"`, and one escape set is one rule to learn

<a id="d71"></a>
### D71: The Python toolchain stays as the bootstrap and the semantics reference

*2026-10-27*

**Decision.** *Replaced by D101.* The Python toolchain stays as the bootstrap and the semantics reference: stage 1 of the bootstrap compiles the self-hosted compiler with it, and its checker and interpreter are the oracle the self-hosting gates and the `myla test` parity gate compare with; its commands (`run`, `test`, `build`, `check`, `tokenize`, `parse`) stay for that. Everyday use is the self-hosted CLI (`build/myla run/test/build/repl`) and `build/myla-lsp`. Tools other than the compiler exist only in Myla: the Python language server and `myla lsp` are removed ([[MYLA-83]])

**Rationale.** The bootstrap needs a compiler that isn't written in Myla, and the gates need an independent implementation to compare with; a second implementation of a tool without such a role only doubles the work, and the Python server's role as a parity reference ended when the Myla one went beyond it (scopes, types, semantic tokens)

<a id="d70"></a>
### D70: The language server tells a value's type from the source, without the checker

*2026-10-27*

**Decision.** The language server tells a value's type from the source, without the checker: annotations, literals, function and method results (type parameters bound by matching parameter types against argument types), fields (type arguments substituted), elements, tuple parts, `?`, operators, `self`. Types are kept as written text (`[P]`, `Option<P>`); unknown is empty and falls back to the lookup by name. Completion resolves a patched text (a placeholder at the cursor, or the line cut to the receiver chain) ([[MYLA-80]], [[MYLA-51]])

**Rationale.** Completion happens on text that doesn't type-check or parse; a syntactic guess covers the receivers people write (78 of 79 member accesses in the examples, all agreeing with the checker) at a fraction of a check's cost

<a id="d69"></a>
### D69: The language server written in Myla resolves names by scope from its own walk …

*2026-10-27*

**Decision.** The language server written in Myla resolves names by scope from its own walk over the parsed document, keyed by identifier token positions, rather than through the checker: locals, parameters, type parameters, match and lambda bindings, the file's declarations, imports found by the loader's rules, variants and fields named through their type. Members reached through a value stay unresolved until the server has types, and fall back to the lookup by name; references to a global are its name's occurrences less those that resolve elsewhere and other files' locals ([[MYLA-80]], [[MYLA-51]])

**Rationale.** The checker stops at the first error and records types, not which declaration each use means; a walk works on any document that parses, type errors and all, and is fast enough per request (cached per text). The differences from the Python server's answers are the point of [[MYLA-51]]

<a id="d68"></a>
### D68: The language server's semantic tokens come from the compiler's lexer, not a …

*2026-10-27*

**Decision.** The language server's semantic tokens come from the compiler's lexer, not a separate highlighter: token kinds give keywords, types, numbers, strings and operators; comments are found between tokens; identifiers are classified from the outline and their neighbours (no scopes yet). Legend: the standard LSP token types namespace…decorator and the modifiers declaration, readonly ([[MYLA-80]])

**Rationale.** One definition of the lexical syntax for the compiler and the editor, so highlighting can't drift from what compiles (the task's goal); scope-based classification comes with the checker-based lookups of [[MYLA-51]]

<a id="d67"></a>
### D67: The language server written in Myla syncs documents in full and debounces without threads

*2026-10-27*

**Decision.** *"No threads in Myla" changed by D89: tasks run on worker threads; the language server still needs none.* The language server written in Myla syncs documents in full and debounces without threads: a primitive `__poll(fd, timeout_ms)` (one `poll(2)`) behind `Reader.ready` lets the loop wait 0.4 s for more input after a change; opening and saving check at once. A check runs the self-hosted loader with every open document's text as an override ([[MYLA-80]])

**Rationale.** No threads in Myla; full sync needs no range arithmetic and is fast enough for source files; the checker is fast enough to run per change (0.5 ms for a small file, 230 ms for the largest compiler module)

<a id="d66"></a>
### D66: `std.json` follows Python's `json`

*2026-10-27*

**Decision.** `std.json` follows Python's `json`: `Json` has `Int` and `Float` numbers, objects are ordered member lists (duplicates kept), errors carry Python 3.13's messages and positions, and `to_string` writes Python's compact form with shortest floats. Number conversion moves from the self-hosted compiler to `std.num`, which both use ([[MYLA-79]])

**Rationale.** One reference to test against byte for byte (values, text and errors); member lists keep order, which maps don't define; one exact float conversion instead of two

<a id="d65"></a>
### D65: Part of a string is taken with `append(sb, s, start, end)`, which appends the …

*2026-10-27*

**Decision.** Part of a string is taken with `append(sb, s, start, end)`, which appends the bytes `s[start..end]` to a builder; out-of-range bounds are a runtime error like an index. No slicing syntax and no new builtin name ([[MYLA-85]])

**Rationale.** Interpreted code otherwise copies byte by byte (31 s per MB of lines in the Python interpreter); a new name like `slice` would reserve it and break existing declarations; the builder already normalises split UTF-8 in the interpreter

<a id="d64"></a>
### D64: Reading is one primitive, `__read(fd, n)` (one `read(2)`, `""` at the end, …

*2026-10-27*

**Decision.** Reading is one primitive, `__read(fd, n)` (one `read(2)`, `""` at the end, errno through `__io_errno`), and a buffered `std.io.Reader` written in Myla on top of it (`read_line`, `read_exact`, `read_to_end`); output stays unbuffered, and the interpreter flushes before it reads ([[MYLA-78]])

**Rationale.** One small primitive per implementation, the rest shared Myla code; a struct holds the buffer because Myla has no globals; unbuffered output keeps request/response protocols (the language server) from deadlocking

<a id="d63"></a>
### D63: The syntax has one machine-readable description, `grammar/myla.ebnf`

*2026-10-27*

**Decision.** The syntax has one machine-readable description, `grammar/myla.ebnf`; the tree-sitter grammar and its highlight keywords are generated from it by a Myla tool, and tests tie it to the compiler (its terminals lex as the self-hosted lexer's tokens, the self-hosted parser accepts programs sampled from it, tree-sitter parses the whole corpus). The parsers stay hand-written ([[MYLA-77]])

**Rationale.** The parsers' error messages need hand-written code, so the grammar can't be derived from them; a hand-written editor grammar drifted (it still followed the Rust dialect)

<a id="d62"></a>
### D62: `str` is reference-counted

*2026-10-27*

**Decision.** in native code, like lists and maps: strings built at run time (`+`, `format`, f-strings, `build`, rendering, I/O) are freed when the last owner drops them; a map holds a reference to each `str` key. Literals are cells in the binary whose count never reaches zero, so retain and drop need no branch. Supersedes the "arena-resident, never freed" note on `str` from D41's era. ([[MYLA-18]])

**Rationale.** A long-running program that builds strings, such as a language server, otherwise exhausts the 1 GiB arena; the compiler itself needed 2.6× the memory

<a id="d61"></a>
### D61: Optional semicolons

*2026-10-26*

**Decision.** a `;` may stand for the line break that ends a statement or a declaration: between the statements of a block, between top-level declarations, between the methods of an `impl` or a trait, and after a bare `return`. A run of `;` and line breaks is one separator, so a trailing `;` is harmless. Everywhere else (`f(a; b)`, `[1; 2]`, struct fields, match arms) it is an error. (refines D1; MYLA-76)

**Rationale.** Short declarations and bodies read better on one line (`fun abs(x: int) -> int { if x < 0 { return -x }; return x }`); line breaks stay the normal style. A separate token, not a newline, so it can't slip into the places where line breaks are skipped

<a id="d60"></a>
### D60: A partial application evaluates its parts once, when it is made

*2026-10-26*

**Decision.** in `f(a, _)`, `recv.m(a, _)` and `fv(a, _)`, the receiver and the filled arguments are evaluated left to right when the partial is created, and each call of the partial reuses those values; a variable contributes its value at that moment. (refines D51; MYLA-75)

**Rationale.** What D51's "captured by value" says, and what the self-hosted interpreter and code generator already did; the Python toolchain re-evaluated the arguments at every call (or never, for an unused partial)

<a id="d59"></a>
### D59: Float → integer casts saturate

*2026-10-26*

**Decision.** `x as T` truncates toward zero and clamps to the range of `T`; NaN gives `0`, `+inf`/`-inf` give the maximum/minimum. Applies to every integer width, `uint64` included (values from 2^63 up are exact). (MYLA-6)

**Rationale.** The same rule as Rust; total (no trap, no undefined value), so the interpreter, const folding and native code can agree. Wrapping a truncated float has no hardware equivalent above 2^63, and `cvttsd2si` alone yields 2^63 for anything out of range

## June 2026

<a id="d58"></a>
### D58: String interpolation `f"…{expr}…"` (sugar over `format`)

*2026-06-28*

**Decision.** *"No format specs" was for v0.5; D113 adds width and precision (`{x:>8.3}`, [[MYLA-277]]).* an `f"…"` prefix; arbitrary expressions inside `{ }`; `{{`/`}}` are literal braces; **no** format specs in v0.5 (parity with `format`); single-line only. Lowers at parse time to `format(fmt, args…)` (lexer balanced-brace split, each slice re-parsed as an expression).

**Rationale.** Opt-in prefix keeps plain strings / existing `format` calls untouched; zero new runtime, reuses the `format` checks + both backends; the lexer scan is the only real cost so it lands last. [v0.5-modules-and-runtime.md](../Archive/v0.5-modules-and-runtime.md) §7

<a id="d57"></a>
### D57: Package/module resolution corner cases

*2026-06-28*

**Decision.** files=modules, dirs=packages; an optional `foo/foo.my` package-root module defines a package's public surface via `pub import` (no implicit glob re-export); a file/dir name clash in one parent → compile error; the **project root = the entry-file's directory** (no manifest yet); reserved roots (`std`, prelude) are **shadow-protected** (a project dir shadowing one is an error); `from a.b import c` resolves **module-before-item**; import cycles are allowed (only `const`-init cycles error, D28).

**Rationale.** Pins the filesystem↔namespace mapping left open by D17/D22 with the simplest unambiguous rules; reuses D54 re-exports for package surfaces instead of inventing `__init__` semantics. [v0.5-modules-and-runtime.md](../Archive/v0.5-modules-and-runtime.md) §1.4

<a id="d56"></a>
### D56: Floats pulled into v0.5 scope

*2026-06-28*

**Decision.** implement `float32`/`float64` (+ the `float` alias and `f32`/`f64` literal suffixes) as designed in D19, in v0.5 alongside modules & runtime. (schedules D19/D20)

**Rationale.** The self-hosted compiler/stdlib and numeric code benefit; v0.5 is the natural home now that the integer/abstraction tiers are complete

<a id="d55"></a>
### D55: Generic traits (restricted) scheduled for v0.5

*2026-06-28*

**Decision.** a `trait` may take type parameters (`trait Comparable<T>`) but is implementable **at most once per type** — no multiple `impl`s of the same trait for one type with different arguments, hence **no overload resolution**. Needs trait-parameter substitution in conformance + `(trait, type)` method-table keying, but no new dispatch model. Full multi-impl / argument-overloaded generic traits, trait objects, and user-defined bounds remain deferred. (refines D53)

**Rationale.** Adds the generic traits the self-hosted compiler wants without importing argument overloading, which conflicts with name-only method dispatch (D46)

<a id="d54"></a>
### D54: Re-exports via a `pub`-prefixed import

*2026-06-28*

**Decision.** `pub` is a uniform prefix modifier on an import statement, marking the name(s) it binds as part of the module's public surface (`pub import a.b.c as c`, `pub from .x import foo`). A `pub import` **requires `as <ident>`** (the export must be a simple identifier — no auto-binding the last path segment, per D22); `from … import name` already binds a simple name. No separate `use` keyword. Re-exports obey the existing collision rules (D22). (resolves the open `pub use` question)

**Rationale.** Reuses the existing `pub` visibility modifier as one orthogonal "make this binding public" prefix; avoids a `use` keyword Myla lacks and the last-segment footgun D22 rejected

<a id="d53"></a>
### D53: Generic trait bounds (limited)

*2026-06-28*

**Decision.** a type parameter may carry built-in-trait bounds `T: Trait` (`+`-combined); operators/methods named by the bound are usable on `T`, checked at the **call site** during monomorphization (no dynamic dispatch). User-defined trait bounds + trait objects deferred to v0.5. (X9)

**Rationale.** Enough for generic numeric/`Eq` code in the self-hosted compiler without a full bounds system

<a id="d52"></a>
### D52: Operator overloading via a fixed built-in trait set

*2026-06-28*

**Decision.** (`Add/Sub/Mul/Div/Rem/Eq/Ord`): `a OP b` desugars **uniformly** to the trait method, resolving to a user `impl` or the type's built-in implicit default (primitives ship defaults; zero runtime cost when unoverridden). `#derive(Eq)` synthesizes structural equality (allow-list = `Eq` first, then `Ord`); lifts the D37 primitives-only restriction for implementing types. (X8) *Extended by D200: the arithmetic traits take the right operand's and the result's types (`Mul<R, O>`, a bare `Mul` the same-type one), with `Neg`, `Index` and `IndexSet` beside them.*

**Rationale.** Ergonomic operators + structural equality without committing to a broad trait system

<a id="d51"></a>
### D51: Partial application

*2026-06-28*

**Decision.** `f(…, _, …)`: `_` holes in call-argument position desugar to a lambda over the holes (left-to-right), filled/receiver args captured by value; works on method calls too. **No implicit auto-currying** (a missing non-`_` arg is still an arity error). (X7)

**Rationale.** Explicit and loud; keeps arity mistakes from silently becoming partial applications

<a id="d50"></a>
### D50: `|>` pipeline + `>>` composition

*2026-06-28*

**Decision.** `|>` is a new lowest-precedence, left-associative operator splicing the left value as the **first** argument; `>>` composes when both operands are function-typed, else right-shifts (operand-typed, D24). (X6)

**Rationale.** Unambiguous functional plumbing that reuses the existing `>>` token

<a id="d49"></a>
### D49: Function-value representation

*2026-06-28*

**Decision.** a 16-byte `(code_ptr, env_ptr)` fat value; `env_ptr` → a refcounted heap cell of captures; non-capturing lambdas & plain `fun`s use `env_ptr = 0`; one calling convention `code_ptr(env_ptr, args…)`. Forward-compatible with `ref` capture (D15) as an additive change (box `ref`-captured locals, store box pointers in the env). (X5)

**Rationale.** The OCaml/Rust closure representation; lets `ref` land later without redesign

<a id="d48"></a>
### D48: Closures capture by value

*2026-06-28*

**Decision.** (snapshot copy at creation, retaining heap captures into the env; mutation affects only the copy). By-reference `ref` capture deferred. (X4, refines D15)

**Rationale.** Simple codegen now; clear additive path to `ref`

<a id="d47"></a>
### D47: Method receivers

*2026-06-28*

**Decision.** `self` is read-only by value; `var self` mutates and **requires a mutable lvalue receiver** (same rule as `push`/`m[k]=v`, D40) — no mutating calls on temporaries or `let` bindings. (X3, refines D27)

**Rationale.** Consistent with the binding-mutability + lvalue rules already in the language

<a id="d46"></a>
### D46: No UFCS

*2026-06-28*

**Decision.** methods live in a **per-type namespace**; `recv.method(args)` is the only surface call form (`T::method` is internal lowering). Complementary to the functional operators (method chaining ↔ `|>`; `_` works on method calls; wrap a method in a lambda to compose). A method-reference value / UFCS may be added later as a non-breaking extension. (X2)

**Rationale.** Avoids polluting the value namespace / colliding with builtins (`len`/`push`); the restrictive choice is reversible

<a id="d45"></a>
### D45: No orphan rule / no origin restriction on `impl`

*2026-06-28*

**Decision.** any trait (user or built-in) is implementable for any type (user or built-in) — user-on-builtin, builtin-on-user, and builtin-on-builtin all allowed; inherent + trait `impl` allowed on any named type incl. builtins; method names unique per type and distinct from fields; at most one *user* impl per `(Trait, T)`, which **overrides** any built-in implicit default; whole-program coherence. (X1) *"Distinct from fields" refined by D178: a method may share its name with a field that holds no function.*

**Rationale.** Myla is inspired by Rust, not a copy — "simplicity over safety": free mix-and-match, the author takes responsibility

<a id="d44"></a>
### D44: Out-of-range shift amounts

*2026-06-27*

**Decision.** Out-of-range shift amounts: a **constant** amount `>= width` is a compile error; a **runtime** amount is **masked to the operand width** (`n & (width-1)`) rather than trapping (refines the v0.3 "runtime trap" sketch). `<<`/`>>` are parsed as two column-adjacent `<`/`>` tokens, not lexed as single tokens, so nested generic closers (`Option<List<int>>`) keep working.

**Rationale.** Masking keeps the interpreter and native backend trivially in parity and matches the hardware shift instructions; the common (constant) mistake is still caught at compile time

<a id="d43"></a>
### D43: Add `0x`/`0b`/`0o` integer literals (with `_` separators + type suffixes) in v0.3

*2026-06-27*

**Decision.** Add `0x`/`0b`/`0o` integer literals (with `_` separators + type suffixes) in v0.3. (W6)

**Rationale.** Bitmasks and byte/char tables read far better in hex; pairs with the new bitwise ops

<a id="d42"></a>
### D42: v0.3 strings are byte-oriented

*2026-06-27*

**Decision.** v0.3 strings are **byte-oriented**: `s[i] -> uint8`, char literals `'a'`/`'\n'` are their byte code (ASCII only); the dedicated Unicode **`char`** type stays in v0.5. (W5)

**Rationale.** What a byte-level lexer needs; keeps Unicode complexity out of v0.3

<a id="d41"></a>
### D41: `str` `+` concatenation is allowed (produces a new immutable `str`)

*2026-06-27*

**Decision.** `str` `+` concatenation is **allowed** (produces a new immutable `str`); `StringBuilder` is provided for hot loops to avoid O(n²). (W4)

**Rationale.** Ergonomic for the compiler's many small concatenations; builder covers the loop case

<a id="d40"></a>
### D40: Mutating collection ops are in-place on a mutable (`var`) lvalue

*2026-06-27*

**Decision.** Mutating collection ops are **in-place on a mutable (`var`) lvalue**: `xs[i] = v`, `push(xs, x)`, `pop`, `insert`/`remove`/`m[k] = v` (built-in intrinsics, since methods arrive in v0.4). (W3)

**Rationale.** Extends the lvalue assignment we already have for struct fields; ergonomic

<a id="d39"></a>
### D39: v0.3 ships list `[T]` + map `[K

*2026-06-27*

**Decision.** v0.3 ships **list `[T]` + map `[K: V]`**; **sets are deferred** (a set can be a thin map later). (W2)

**Rationale.** Lists/maps are what the self-hosted lexer/parser/checker need; sets aren't yet

<a id="d38"></a>
### D38: Lists & maps have value semantics with copy-on-write under RC

*2026-06-27*

**Decision.** Lists & maps have **value semantics with copy-on-write** under RC: a copy shares the cell (refcount bump) and any write through a mutable lvalue clones cells with refcount > 1 first; deep immutability (D14) holds. (W1)

**Rationale.** Consistent with struct/enum/tuple value semantics, but avoids O(n) copies when threading collections through the compiler

<a id="d37"></a>
### D37: Structural equality is deferred

*2026-06-27*

**Decision.** Structural equality is deferred: `==`/`!=` stay **primitives-only** (int/bool/str/char) in v0.2; structs/enums/tuples are compared via `match`. A derivable `Eq` / structural `==` arrives with traits (v0.4). (V8)

**Rationale.** Avoids committing equality semantics before traits exist

<a id="d36"></a>
### D36: `?` requires the enclosing function to return the same carrier as the operand …

*2026-06-27*

**Decision.** `?` requires the enclosing function to return the **same carrier** as the operand (Result→Result, Option→Option); no cross-carrier / error-type coercion in v0.2 — traits may generalize it later. (V7)

**Rationale.** Simple and explicit; cleaner once traits land

<a id="d35"></a>
### D35: Tuples have arity ≥ 1

*2026-06-27*

**Decision.** *"No unit type" changed by D138: `()` is a type.* Tuples have **arity ≥ 1**; the 1-tuple is written `(x,)` (type `(T,)`), the trailing comma disambiguating from grouping. **No unit `()` type** yet (void stays "no return type"). (V6)

**Rationale.** 1-tuples may be needed; a unit type can come later

<a id="d34"></a>
### D34: Generic type arguments are explicit only in type positions (`Option<int>`)

*2026-06-27*

**Decision.** Generic type arguments are explicit only in **type positions** (`Option<int>`); at call sites they are **inferred** (no `f<int>(x)` expression syntax, to dodge the `<` ambiguity); annotate the binding if inference is insufficient. (V5)

**Rationale.** Avoids turbofish ambiguity; keeps expressions clean

<a id="d33"></a>
### D33: v0.2 `match` pattern set

*2026-06-27*

**Decision.** v0.2 `match` pattern set: wildcard `_`, binding, literal (int/bool/str/char), enum variant, tuple, struct, nested, **or-patterns `|`**, and **guards `if`**; redundant arms are an error. `@`-bindings and range patterns deferred. (V4)

**Rationale.** Covers AST-walking needs; room to grow

<a id="d32"></a>
### D32: Enum variant payloads are positional only in v0.2 (`Add(Expr, Expr)`)

*2026-06-27*

**Decision.** Enum variant payloads are **positional only** in v0.2 (`Add(Expr, Expr)`); struct-style named-field variants come later. (V3)

**Rationale.** Smaller first cut; wrap a struct if names are needed

<a id="d31"></a>
### D31: Variant qualification

*2026-06-27*

**Decision.** Variant qualification: construct as **`Enum.Variant(...)`**; `match` patterns may use bare / `.Variant` (scrutinee type is known); the **prelude** exports `Option`/`Result` variants unqualified. (V2)

**Rationale.** Explicit construction, ergonomic patterns + common types

<a id="d30"></a>
### D30: `match` is an expression

*2026-06-27*

**Decision.** (arms are an expression or a block-with-value; also usable as a statement when discarded) — the first value-producing block construct, relaxing the statement-orientation of D1. (V1)

**Rationale.** Pattern matching that yields a value is essential for AST-walking code

<a id="d29"></a>
### D29: Freestanding (no-libc) runtime

*2026-06-27*

**Decision.** *The runtime changed by D117: `std.rt` in Myla over `std.platform`, one platform module per target.* Freestanding (no-libc) runtime: `std.fs`/`std.io`/`std.process` are thin syscall wrappers (`open`/`read`/`write`/`close`/`exit`, `argv` from `_start`). Process-spawning (driving `as`/`ld` via `fork`/`execve`) is **deferred until after a self-hosted code generator works** — the compiler emits asm and a shell wrapper links it first. (C7)

**Rationale.** Honors D2; keeps the hard part (`exec`) off the critical path

<a id="d28"></a>
### D28: Module-level `const NAME

*2026-06-27*

**Decision.** Module-level `const NAME: T = <const expr>` only (compile-time constant, file-scoped); **no** top-level mutable/runtime bindings. (C6)

**Rationale.** Gives keyword/precedence tables a home without global init-order issues

<a id="d27"></a>
### D27: Mutating methods take a `var self` receiver (mirrors `let`/`var`)

*2026-06-27*

**Decision.** Mutating methods take a **`var self`** receiver (mirrors `let`/`var`); `recv.method(args)` desugars to `Method(recv, args)` with static dispatch. (C5)

**Rationale.** Consistent with the binding-mutability spelling

<a id="d26"></a>
### D26: Explicit numeric conversions via `x as T`

*2026-06-27*

**Decision.** *The shift rule changed by D44: only a constant amount `>= width` is an error; a run-time amount is masked.* Explicit numeric conversions via **`x as T`**; narrowing wraps (mod 2^width), widening sign/zero-extends by source signedness, equal-width sign reinterpret is a no-op; shifting by ≥ width is an error. (C4)

**Rationale.** Visible, intentional conversions given no implicit mixing (D4)

<a id="d25"></a>
### D25: Add a dedicated `char` type (Unicode scalar value) with char literals (`'a'`, `'\n'`)

*2026-06-27*

**Decision.** Add a dedicated **`char`** type (Unicode scalar value) with char literals (`'a'`, `'\n'`); the lexer / string iteration is UTF-8 codepoint-aware; raw byte access stays available via a bytes view. (C3)

**Rationale.** UTF-8 correctness in the self-hosted lexer

<a id="d24"></a>
### D24: `>>` serves both

*2026-06-27*

**Decision.** right-shift and function composition, disambiguated **by operand type** at type-check time (integer operands → shift; function operands → compose); `<<` is left-shift. (C2, refines D8)

**Rationale.** Avoids inventing a token; operand context makes intent unambiguous

<a id="d23"></a>
### D23: Self-hosting is the destination (v1.0), reached through feature milestones …

*2026-06-27*

**Decision.** Self-hosting is the **destination (v1.0)**, reached through feature milestones v0.2–v0.5 + bring-up v0.6–v0.9; retires the old "v0.1 = self-host" framing. (C1)

**Rationale.** Self-hosting depends on the post-v0.0 features (see self-hosting.md §2)

<a id="d22"></a>
### D22: Import resolution

*2026-06-27*

**Decision.** Import resolution: leading-dot count selects the search base (no dot = builtins like `std` or project root; `.` = current file's directory; `..` = parent; `...` = grandparent; etc.). Any granularity importable (package/dir, module/file, function, const, struct, trait, ...). `import a.b.c` binds the **full path** `a.b.c`; use `import a.b.c as c` to rebind. `pub` marks exports (private by default). Name collisions are **errors** — resolve with aliases, no automatic resolution.

**Rationale.** Explicit and predictable; avoids the footgun of magically binding the last path segment

<a id="d21"></a>
### D21: `str` in v0.0 is length-prefixed, immutable, UTF-8 (pointer+length), supporting …

*2026-06-27*

**Decision.** `str` in v0.0 is **length-prefixed, immutable, UTF-8** (pointer+length), supporting only literals + `print`. `StringBuilder`, string interpolation, views/slices, byte-indexing, and `format` come later (v0.3)

**Rationale.** Keeps the bootstrap minimal while guaranteeing a performant, ergonomic string story before self-hosting

<a id="d20"></a>
### D20: Type names use full `intN`/`uintN`/`floatN`

*2026-06-27*

**Decision.** Type names use full `intN`/`uintN`/`floatN`; literal suffixes use short `iN`/`uN`/`fN` (e.g. `255u8`, `123i64`, `3f32`)

**Rationale.** Readable type names, terse literal disambiguation

<a id="d19"></a>
### D19: Floats are `float32`/`float64`

*2026-06-27*

**Decision.** *`float` changed by D102.* Floats are `float32`/`float64`; `float` is an alias for `float32`; literal suffixes `f32`/`f64` (e.g. `1.04f64`, `6f32`)

**Rationale.** Mirrors the sized-integer model

<a id="d18"></a>
### D18: Operator overloading via traits to start

*2026-06-27*

**Decision.** Operator overloading via traits to start; fully custom operators postponed to beyond 1.0

**Rationale.** Get things working first; custom operators are a large parser commitment

<a id="d17"></a>
### D17: Python-like imports, explicit only (no wildcards), from builtins or project files

*2026-06-27*

**Decision.** Python-like imports, explicit only (no wildcards), from builtins or project files

**Rationale.** Familiar, explicit (resolution rules later refined in D22)

<a id="d16"></a>
### D16: Error handling via `Result`/`Option` enums + `?` propagation operator (no exceptions)

*2026-06-27*

**Decision.** Error handling via `Result`/`Option` enums + `?` propagation operator (no exceptions)

**Rationale.** Fits the ADT direction; explicit error flow

<a id="d15"></a>
### D15: Closures capture by value first

*2026-06-27*

**Decision.** Closures capture by value first; by-reference planned later via a `ref` keyword (e.g. `func(ref a)`)

**Rationale.** Simple codegen now, clear path to by-ref

<a id="d14"></a>
### D14: Collections use deep immutability

*2026-06-27*

**Decision.** Collections use deep immutability: `let` is immutable in binding and contents; mutation needs `var`

**Rationale.** Predictable; safe sharing under reference counting

<a id="d13"></a>
### D13: Generics implemented via monomorphization

*2026-06-27*

**Decision.** Generics implemented via monomorphization

**Rationale.** Simple native codegen, no boxing, no runtime type tags

<a id="d12"></a>
### D12: Memory model

*2026-06-27*

**Decision.** Memory model: reference counting first (once we leave all-on-stack)

**Rationale.** Simple and predictable; revisit if needed

<a id="d11"></a>
### D11: Integer literals default to `int` (= `int32`)

*2026-06-27*

**Decision.** Integer literals default to `int` (= `int32`); optional type suffixes disambiguate (`255u8`, `123i64`); float suffixes later

**Rationale.** Ergonomic default with explicit override

<a id="d10"></a>
### D10: Pull `#main` / `#test(...)[...]` attributes into v0.0 (v0.0.0/0.0.1) so the …

*2026-06-27*

**Decision.** Pull `#main` / `#test(...)[...]` attributes into v0.0 (v0.0.0/0.0.1) so the parser/AST carry attribute metadata from the start; fixed built-in attribute set (not user macros)

**Rationale.** Flagged as needed early; cheap if designed in, costly to retrofit

<a id="d9"></a>
### D9: Drop `++`/`--` operators from the core

*2026-06-27*

**Decision.** Drop `++`/`--` operators from the core; once custom operators exist (post-1.0), a user may define `++` deliberately

**Rationale.** Avoids the prefix/postfix footgun while leaving the door open

<a id="d8"></a>
### D8: Functional style uses `|>` (pipeline), `>>` (composition), `_` partial application

*2026-06-27*

**Decision.** Functional style uses `|>` (pipeline), `>>` (composition), `_` partial application; juxtaposition-composition and implicit auto-currying are rejected

**Rationale.** Unambiguous grammar, keeps arity errors loud

<a id="d7"></a>
### D7: Primitives are explicitly sized integers (`int8`..`int64`, `uint8`..`uint64`)

*2026-06-27*

**Decision.** Primitives are explicitly sized integers (`int8`..`int64`, `uint8`..`uint64`); no dynamic/bignum integers

**Rationale.** Fixed widths map to registers/memory; predictable self-hosting

<a id="d6"></a>
### D6: `int` is a built-in transparent type alias for `int32`

*2026-06-27*

**Decision.** `int` is a built-in transparent type alias for `int32`

**Rationale.** Ergonomic default while staying explicitly sized

<a id="d5"></a>
### D5: Support user `typealias Name = Type` (transparent, not new-type) in v0.0

*2026-06-27*

**Decision.** Support user `typealias Name = Type` (transparent, not new-type) in v0.0

**Rationale.** Cheap; needed to express `int`; improves readability

<a id="d4"></a>
### D4: Integer overflow wraps per operand width

*2026-06-27*

**Decision.** Integer overflow wraps per operand width; no implicit mixing/widening between integer types

**Rationale.** Simple codegen; explicit conversions keep semantics clear

<a id="d3"></a>
### D3: Function keyword is `fun` (not `fn`)

*2026-06-26*

**Decision.** Function keyword is `fun` (not `fn`)

**Rationale.** Owner preference

<a id="d2"></a>
### D2: Native backend targets x86-64, emits GAS assembly, links via `as`/`ld`, no libc

*2026-06-26*

**Decision.** *Targets changed by D117, D125 and D127: aarch64 Linux and wasm32 too, through clang and lld where the machine isn't the target; each machine bootstraps from its own seed.* Native backend targets x86-64, emits GAS assembly, links via `as`/`ld`, no libc

**Rationale.** Honors no-dependency vision; syscalls cover v0.0 I/O

<a id="d1"></a>
### D1: v0.0 is statically typed, statement-oriented, value-semantics structs, …

*2026-06-26*

**Decision.** v0.0 is statically typed, statement-oriented, value-semantics structs, tree-walking interpreter + direct-to-asm compiler

**Rationale.** Simplicity; faithful interpreter/compiler parity for self-hosting

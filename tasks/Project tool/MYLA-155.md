---
id: MYLA-155
title: Language server - Git dependencies of a checkout, and myla.toml documents
type: improvement
status: done
priority: low
labels: [lsp, project-tool]
---
Split from [[MYLA-97]], whose two open points nothing else tracks:

- [x] A Git dependency's own Git dependencies are checked out under the root package's `.myla/deps/`. Opening a file of a Git checkout makes the checkout's `myla.toml` the project, whose dependencies then show as not checked out: the server should remember which project led there
- [x] An open `myla.toml` isn't checked itself (the extension's client syncs only `myla` documents): its diagnostics should reach it directly

## Evidence

Checked at `e70eda2` first: both still held ([[Architecture/Editor-tooling]] said "Not yet: a Git checkout opened on its own is its own project"; `context_of` took the nearest `myla.toml`; the extension's `documentSelector` named only `myla` documents, and the server checked any synced document as Myla).

- A file of a Git checkout, `<root>/.myla/deps/<name>-<commit>/…`, is loaded with the project whose `.myla` holds it (`project_manifest`, `checkout_root` in `tools/lsp/projects.my`), with its package's `src/` as the root. Derived from the path rather than remembered, so it holds for a file opened first, or after a restart. Its own `myla.toml` is no longer the project, whose Git dependencies are checked out in the consumer's `.myla/deps/`.
- An open `myla.toml` is checked itself (`manifest_problems`, `Server.check_manifest`): its errors as typed (`parse_manifest` of the editor's text) and, once the text is what the file holds, the project's errors and a dependency not checked out, each published for its file; the server answers no symbol, name, completion or semantic-token request for it (`is_manifest`). The VS Code extension syncs it (`{ scheme: "file", pattern: "**/myla.toml" }` in `extension.ts`'s `documentSelector`).
- Tests written first in `tests/burn/_lsp_scenarios.py`'s `ProjectScenarios`: `test_a_file_of_a_git_checkout_resolves_with_the_project_that_fetched_it` failed with `cannot resolve import 'shade'`, `test_an_open_manifest_is_checked_itself` with the manifest checked as Myla (`expected a declaration (struct/actor/fun/…`). After: both pass, for the server built by `myla_tool` and the self-hosted build (`TestMylaLspProjects`, `…SelfHosted`: 22 tests); the whole `tests.burn.test_lsp` passes (177 tests, 147 s). `build/myla test tools/lsp/projects.my` 7/7 (3 new cases of `checkout_root`), `tools/lsp/server.my` 8/8 (2 of `is_manifest`).
- Not run: the extension's own `npm run typecheck`/tests (no `node_modules` here); the change is one `DocumentFilter` entry.
- [[Architecture/Editor-tooling]] says both.

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).

---
id: MYLA-188
title: "Language server: bare completion dumps the workspace, no cancellation, no pathological-input tests"
type: improvement
status: done
priority: low
labels: [lsp]
---
Found by the October 2026 review of the whole project ([[Project/Review-2026-10]]). Beyond the crash on deep nesting ([[MYLA-182]]):

- a completion request at a statement start returns every declaration of the workspace (1,554 items in 855 ms with the repository open; keywords first), where completion by type (`p.`) returns two items in 0 ms;
- the server is single-threaded by design (D67), so a slow check (1.5 s for a 20,000-line file) blocks every request meanwhile; the protocol's `$/cancelRequest` is ignored;
- `tests/burn/test_lsp.py` covers no pathological input (deep nesting, a 10 MB file, thousands of open documents) and asserts no latency.

- [x] Bare completion scoped to the document and its imports, or paginated (`isIncomplete`): the locals in scope (which include the imports), the keywords and the document's declarations always; of the workspace's other files only names that start as the word typed, at most 100 (`WORKSPACE_PAGE`), `isIncomplete` when some were left out. With the repository as workspace, a completion at a statement's start in `examples/hello.my`: 7,015 items before, 46 after (2.3 s / 35 ms before for the first and a later request, 2.1 s / 17 ms after; the first reads the workspace)
- [x] Requests answered between the phases of a long check, or cancelled: both. The server reads every waiting message before handling one (`drain`); a `$/cancelRequest` for a waiting request answers it -32800. `answer_waiting` after the loader and between documents answers waiting read-only requests up to the first notification. Probe: a document importing a 4 MB module (check 1.3 s), a hover on another document sent 0.3 s into it: answered at 1,532 ms (with the diagnostics) before, at 683 ms after (diagnostics at 1,331 ms)
- [x] Size and depth tests with time bounds: `test_lsp.TestMylaLspLimits`, 6 tests (bare completion in a 2,000-function workspace, a cancelled request, a request during a check, nesting 5,000 deep, a 66,000-line document, 500 open documents), bounds about ten times the measured times. Against the old server 4 fail (completion unbounded and complete, no -32800, hover after the diagnostics, 546 items), the depth and size ones pass; all 6 pass now, and `test_lsp`: 186 tests OK. Measured beyond the tests, a 10 MB document: check 7.1 s, hover 4.5 s, completion 11.3 s, semantic tokens 8.1 s ([[Architecture/Editor-tooling]])

Uses round 8's syntax in `tools/lsp/server.my` (`reads_only` continues its lines with a leading `||`, D315); the seeds know it. `scripts/bootstrap.sh` reaches its fixed point (37,963,358 bytes, 2026-12-02).

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).

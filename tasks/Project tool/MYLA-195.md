---
id: MYLA-195
title: myla.lock stores URLs as written; myla new --lib
type: improvement
status: done
priority: low
labels: [project-tool]
---
Found by the October 2026 review of the whole project ([[Project/Review-2026-10]]). Two small gaps found while driving the project tool end to end (everything documented worked):

- `myla.lock` stores a path dependency's URL as written (`…/app/../geo`), so two spellings of one directory look like two dependencies and the lock reads "not current"; normalising as D77 (1) does for package directories would avoid it
- there is no `myla new --lib`, so making a dependency means deleting `src/main.my` by hand (D73 chose not to, and may stay so)

- [x] Normalise the recorded URL of a path dependency (a Git dependency's local URL)
- [x] `--lib`, or the page saying how to make a library (already: `myla new --lib`, MYLA-244)

## Evidence

Checked at `e70eda2` first. The second point was done already: `myla new --lib <name>` exists since [[MYLA-244]] (`project_new(name, lib)` in `selfhost/project_cmd.my`, `lib_template`), documented in [[Getting-started]], [[Architecture/Project-tool]] and the skill's `reference/toolchain.md`. The first still held: a Git dependency's URL went into the request key, the lock comparison (`same_git`, textual) and `myla.lock` as written, so `../repos/./util/` and `../repos/x/../util` were "two versions" and a local URL was relative to wherever `myla` ran.

- `canonical_git_url(base, url)` in `selfhost/project.my`: a local repository's path is taken from the directory of the manifest that names it and normalised (as a path dependency's directory, D77 (1)); a `file://` URL's path is normalised; a remote URL (`https://`, `ssh://`, scp-like `host:path`) is kept as written. `resolve_project` keys, reports and locks the canonical URL, and compares a lock entry's URL canonically (from the lock file's directory), so an old entry with another spelling is still current. 7 `#test` cases (`build/myla test selfhost/project.my`: 120/120, `--native` too).
- `test_project.test_git_repository_spelt_differently_is_one_version`, written first: before, `manifest error: two versions of package 'util': git ../repos/./util/ … and git ../repos/x/../util (required by geo)`; after, `unlocked util git {root}/repos/util`, `file:///srv/x/../far.git` as `file:///srv/far.git`, `https://example.org/a/../net.git` unchanged, and a lock entry spelt `{root}/repos/../repos/util` current (`missing util git {root}/repos/util …`).
- `tests.burn.test_project`, `test_project_fetch` (58 tests) and `test_project_commands` (20) pass; `scripts/bootstrap.sh`: byte-identical fixpoint.
- [[Architecture/Project-tool]]: the `git` key and the paths paragraph say so.

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).

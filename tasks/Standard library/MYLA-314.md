---
id: MYLA-314
title: "The standard library's extensions (the umbrella of the roadmap's tasks)"
type: feature
status: done
priority: high
labels: [stdlib]
---
Found by Advent of Code ([[Project/AoC-2015-2021]], F5). There is no `split`, `trim`, `join`, `lines`, `sort`, integer `abs`/`min`/`max`, set, queue or heap. The agent's `lib/aoc/text.my` was imported in about 150 of 175 solutions, and any real program needs these first. Its `md5.my` dominated three of the six slowest days.

[[Project/Standard-library-roadmap]] lists 68 candidate modules with their use, size and order. Its plan ([[Project/Standard-library-roadmap#The plan]]) groups the rows into the tasks of this folder, in four waves, with the lane rules that let several agents work at once. This task tracks the waves.

- [x] Wave 1, foundations: [[MYLA-319]] (the conventions, the owner's decision), [[MYLA-320]] (the implicit imports), [[MYLA-325]] (the docs split and the module test), [[MYLA-321]] `std.str`, [[MYLA-322]] `std.char` and `std.int`, [[MYLA-323]] `std.list`, [[MYLA-324]] `std.option` and `std.map`; [[MYLA-336]] (the platform primitives) and [[MYLA-310]] beside them
- [x] Wave 2, collections, hashes and formats: [[MYLA-326]] to [[MYLA-335]], [[MYLA-338]]; [[MYLA-315]], [[MYLA-313]] and [[MYLA-318]] on the compiler track
- [x] Wave 3, streams and the middle tier: [[MYLA-337]], [[MYLA-339]] to [[MYLA-345]], [[MYLA-353]]
- [x] Wave 4, networks and larger formats: [[MYLA-346]] to [[MYLA-352]], [[MYLA-354]]
- [ ] The rows with no task yet (#10, #32, #39, #40, #55, #67) planned

## Evidence

**Board audit, 2026-12-03:** moved from `todo` to `review`. Every child of the four waves is `done` (MYLA-313, 315, 316, 318..354, checked one by one); only MYLA-317 (interpreter speed, not a std module) is open. The last box ("rows with no task yet planned") is a planning remark. Umbrella; `todo`/`high` is wrong for a finished umbrella.

Reviewed 2026-12-31 (D975): Waves done. Of the six rows, unicode, cache, TOML writer and bench are in lib/std (MYLA-402 to 404 done); std.crypto (#39) and std.tls (#40) have no task: Standard-library-roadmap.md:115,185. The last two rows are [[MYLA-2603]].

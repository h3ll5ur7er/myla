---
id: MYLA-739
title: "The website's downloads offer myla.exe"
type: feature
status: done
priority: low
labels: [website, ci, windows]
---
Found while building [[MYLA-708]]. On a push to master CI's `windows` job uploads `myla.exe` and `myla-lsp.exe` as the artifact `myla-x86_64-windows-<sha>` (a zip of the two, as an artifact is; D207), but the `pages` job downloads only `myla-*-linux-<sha>` and the vsix, and `website/scripts/downloads.mjs` knows `x86_64-linux`, `aarch64-linux` and `vscode` (`myla-<platform>.tar.gz`): the downloads page has no Windows build.

- [x] `pages` needs `windows` and downloads its artifact; `downloads.mjs` names a `x86_64-windows` platform (a `.zip`, not a tarball) and the page offers it

## Evidence (round 8, lane X)

- `website/scripts/downloads.mjs` exports `publish()`: a `.exe` in the `myla-x86_64-windows-<sha>` artifact's directory is platform `x86_64-windows`; myla.exe and myla-lsp.exe go into `myla-x86_64-windows.zip` (written by the script itself with zlib, deflated, UTF-8 names), listed in `manifest.json` with its size and sha256.
- `website/scripts/test/downloads.test.mjs` (fails before: `downloads.mjs` has no `publish`, and knows no Windows platform): the four downloads from an artifacts tree as download-artifact unpacks it; `unzip -tq` accepts the zip and `unzip -p` gives both tools back byte for byte. 2/2 pass.
- `.github/workflows/ci.yml`, job `pages` only: `needs` gains `windows`, and one `download-artifact` step with `pattern: myla-x86_64-windows-${{ github.sha }}` (so the files land in a directory named after the artifact). Not run here: it runs on a push to master.
- The download page has a Windows x86-64 card; the buttons say Download (the file name moved to the line below, as four cards in a row had the long names overflow). `e2e/site.spec.ts` "the download page offers the Windows tools" (a manifest served by the test) passes; screenshots at 390 px and 1280 px with a manifest made by `downloads.mjs` from fake artifacts: four cards in a row on the desktop, one column on the phone, no sideways scroll (`scrollWidth - innerWidth` = 0 at both).

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).

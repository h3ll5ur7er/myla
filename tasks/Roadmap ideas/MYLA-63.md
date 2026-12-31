---
id: MYLA-63
title: Declarative GUI system inspired by SwiftUI
type: feature
status: done
priority: low
labels: [gui, library, design]
---
A SwiftUI-like way to build user interfaces: views as values composed from smaller views, state that re-renders what depends on it, as few dependencies as possible.

> [!NOTE]
> **On hold** (2026-10-25) until the rest fits: correct toolchains, the IR, concurrency ([[MYLA-61]]) and a project tool ([[MYLA-64]]) come first.

A design brainstorm (2026-11-18, brought up to date with master on 2026-11-27), nothing decided yet: [[Project/GUI-plan]]. Decided since: the window layer is `std.window` (D314). Its foundations are tasks of round 8 ([[Project/Follow-up-plan#round-8-2026-12-01]]): [[MYLA-976]] to [[MYLA-986]], the language changes [[MYLA-589]] and [[MYLA-987]] to [[MYLA-991]], and [[MYLA-992]].

## Graphics without libc

- **Software rendering is fully possible without libc**: draw into memory and hand it to the display through a Wayland `wl_shm` buffer or X11 shared memory (both plain socket protocols plus `mmap`), or directly to the screen through the kernel's DRM/KMS "dumb buffer" ioctls on `/dev/dri/card0` (no display server, driver-independent).
- **OpenGL and Vulkan are not practical without C libraries.** They are C APIs whose implementation is the GPU vendor's user-space driver (Mesa or NVIDIA's), loaded as shared libraries that depend on libc. The kernel interface underneath (DRM ioctls and command buffers) is different for every GPU family; talking to it directly means writing a GPU driver.
- So hardware acceleration needs a **C FFI** ([[MYLA-166]], from Myla's own backends, D117): the System V calling convention (Myla's internal convention is stack-based), C struct layout, callbacks, and a dynamically linked executable (an interpreter `/lib64/ld-linux-x86-64.so.2` and `-lvulkan`). Myla's own runtime can stay libc-free while the process loads libc indirectly through the driver, which is the approach Go takes. macOS and Windows require system libraries for any graphics anyway.

## What it would need first

- **Talking to a display without libc**: the Wayland wire protocol over a Unix socket with shared-memory buffers (no library needed), or X11 over a socket; or a first target that is simpler, such as a terminal UI or an HTML canvas.
- **Drawing and text**: a software rasteriser, and font loading and shaping, the hardest part without dependencies.
- **Language features**: SwiftUI leans on result builders (a DSL for view trees), property wrappers for state and protocols with associated types. Myla's closures, pipelines and value semantics cover some of it; a builder syntax probably needs user macros or a dedicated feature.
- **An event loop**: overlaps with concurrency ([[MYLA-61]]).
- File descriptors, sockets and `mmap` in the standard library.

## Done when

- [x] A design sketch (target platform, rendering approach, the view/state model in Myla syntax) on a wiki page ([[UI]]; the library is lib/ui)
- [x] A first prototype target chosen ([[UI]]; the library is lib/ui)

## Evidence

**Board audit, 2026-12-03:** moved from `backlog` to `review`. Both "done when" boxes are met many times over: the design is [[Project/GUI-plan]] (D313, D314), the prototype target chosen (software rendering, std.window on X11/Windows), and the framework itself is built in round 9 (`lib/ui`, MYLA-1182..1188, D349..D363, accepted 2026-12-03). The "On hold (2026-10-25)" note is stale. Umbrella: close once MYLA-1182..1188 are accepted; or rewrite as the GUI epic with the open `ui:` tasks as children.

Reviewed 2026-12-31 (D975): lib/ui is the framework (lib/ui/by.my native 13/13), std.window runs on X11, Wayland and Windows (probes.py show); GUI-plan and UI pages; its On hold note is stale; follow-up is tracked in the ui tasks.

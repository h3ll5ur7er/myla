---
id: MYLA-984
title: "std.net: Unix-domain stream sockets"
type: feature
status: todo
priority: medium
labels: [stdlib, net, platforms, gui]
---
X11 and Wayland are reached through a Unix socket ([[Project/GUI-plan/Gaps#platform]]); so are Docker, databases and language servers. `std.net` has TCP and UDP.

No new primitive is needed: an address crosses the platform layer as a record (family 4 or 6, port, bytes; `sockaddr_of` in [[lib/std/platform.my]]), and the `__sock_*` primitives pass it as a string. A third family for a path fits the same calls, so the interpreter forwards it unchanged and no seed is staged.

- **Owns:** `lib/std/net.my`, `lib/std/platform.my` and `platform_windows.my`, `platform_wasm.my` (the socket functions only), `docs/Language/Standard-library/Net.md`, [[Language/Targets]]' socket row
- **Package:** W of round 8, first
- Work by the lane rules of [[Project/Follow-up-plan#round-8-2026-12-01]]: touch only the files this task owns; don't commit seeds or `selfhost/embedded_std.my`.

- [ ] The address record's third family: a path, and Linux's abstract names (a leading NUL); `sockaddr_un` built and read in the platform module; the test first
- [ ] `net.UnixStream` (`connect(path)`, the `Read`/`Write` and async methods `TcpStream` has, `shutdown`, `close`) and `net.UnixListener` (`bind(path)`, `accept`), sharing `TcpStream`'s code
- [ ] Windows: `AF_UNIX` exists since Windows 10 1803; built if Winsock's overlapped calls take it, else `Unsupported` with the reason in the task. wasm32: `Unsupported`
- [ ] The interface test of the platform modules ([[tests/burn/test_platform_interface.py]]) passes; std.net's cases on both runners and on aarch64
- [ ] Passing a descriptor (`SCM_RIGHTS`) is not part of this task: Wayland needs it, X11 doesn't

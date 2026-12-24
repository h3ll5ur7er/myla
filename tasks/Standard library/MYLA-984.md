---
id: MYLA-984
title: "std.net: Unix-domain stream sockets"
type: feature
status: done
priority: medium
labels: [stdlib, net, platforms, gui]
---
X11 and Wayland are reached through a Unix socket ([[Project/GUI-plan/Gaps#platform]]); so are Docker, databases and language servers. `std.net` has TCP and UDP.

No new primitive is needed: an address crosses the platform layer as a record (family 4 or 6, port, bytes; `sockaddr_of` in [[lib/std/platform/platform.my]]), and the `__sock_*` primitives pass it as a string. A third family for a path fits the same calls, so the interpreter forwards it unchanged and no seed is staged.

- **Owns:** `lib/std/net.my`, `lib/std/platform.my` and `platform_windows.my`, `platform_wasm.my` (the socket functions only), `docs/Language/Standard-library/Net.md`, [[Language/Targets]]' socket row
- **Package:** W of round 8, first
- Work by the lane rules of [[Project/Follow-up-plan#round-8-2026-12-01]]: touch only the files this task owns; don't commit seeds or `selfhost/embedded_std.my`.

- [x] The address record's third family: a path, and Linux's abstract names (a leading NUL); `sockaddr_un` built and read in the platform module; the test first
- [x] `net.UnixStream` (`connect(path)`, the `Read`/`Write` and async methods `TcpStream` has, `shutdown`, `close`) and `net.UnixListener` (`bind(path)`, `accept`), sharing `TcpStream`'s code
- [x] Windows: `AF_UNIX` exists since Windows 10 1803; built if Winsock's overlapped calls take it, else `Unsupported` with the reason in the task. wasm32: `Unsupported`
- [x] The interface test of the platform modules ([[tests/burn/test_platform_interface.py]]) passes; std.net's cases on both runners and on aarch64 (aarch64: checked, not run: no qemu on the machine)
- [x] Passing a descriptor (`SCM_RIGHTS`) is not part of this task: Wayland needs it, X11 doesn't

## What was built (2026-12-02, round 8 lane W)

**The claim holds, for what a stream needs.** `__sock_open` passes the family as an integer and `__sock_bind`/`__sock_connect` pass the record as a string, in std.rt and in the interpreter (`interp.my` forwards `strs[0]` to the tool's own std.rt), so a record of a new family reaches `std.platform` unchanged: no primitive, no seed, no change to std.rt. One limit: `__sock_addr` and `__sock_recv_from` give a record in std.rt's fixed room of 19 bytes, which a path doesn't fit, so for a Unix-domain socket `record_into` gives the byte 1 alone and std.net keeps the path it connected to (`peer_path()`). Giving the path back would mean a larger room in std.rt (not this lane's file); nothing needs it yet.

- **The record:** the byte 1 and the path's bytes. [[lib/std/platform/platform.my]]'s `sock_open` takes family 1 (`AF_UNIX`); `sockaddr_of` builds a `sockaddr_un` in a block of 112 bytes (`SOCKADDR_ROOM`), its length `2 + path + 1` for a path (at most 107 bytes) and `2 + path` for an abstract name (at most 108 with its NUL); anything longer, or an empty path, is `INVALID_INPUT`.
- **std.net:** `unix_listen(path)`, `unix_connect(path)`, `unix_connect_async(path)`; `UnixListener` (`accept`, `accept_async`, `path`, `set_timeout`, `close`) and `UnixStream` (`Read`, `Write`, `read_async`, `write_async`, `peer_path`, `shutdown`, `set_read_timeout`, `set_write_timeout`, `close`). The names are `unix_listen`/`unix_connect`, not `bind`/`connect`: `net.connect` is TCP's. TCP's stream code became functions over a handle (`accept_on`, `connect_on`, `recv_on`, `send_on`, their async twins, `shutdown_on`), which both kinds call; `TcpStream`'s behaviour is unchanged (`tests.burn.test_net`: 29 tests OK after the change).
- **Windows:** `Unsupported` (`sock_open`'s family check, a comment saying why): its non-blocking sockets connect and accept through `ConnectEx` and `AcceptEx`, documented for TCP, and no Windows runner was at hand ([[MYLA-1040]]). **wasm32:** `Unsupported` as every socket is.
- **Docs:** [[Language/Standard-library/Net#sockets-in-the-file-system]] with a tested block (`HELLO`/`true`, the same from `myla run` and the built program), the primitive's row, [[Language/Targets]]' new row, the skill's `reference/stdlib.md` (both copies).

**Evidence.**

- Before: `python3 -m unittest tests.burn.test_net_unix` failed (`module 'std.net' does not export 'UnixListener'`). After: `Ran 3 tests … OK (skipped=1)`: an echo between tasks over a path, the blocking forms, a second close `Other(9)`, `AddrInUse`, `ConnectionRefused` for a stale file, `NotFound`, `InvalidInput` for a 125-byte path and an empty one, an abstract name (gone with its socket), the file left behind and removed; interpreter and native output equal. A Python `AF_UNIX` server and client on the other side, both runners: `hello from python` / `python asks` both ways.
- `MYLA_TEST_TARGET=wasm32-wasi python3 -m unittest tests.burn.test_net_unix.UnixUnsupported`: OK (`Unsupported` twice, under Node). The Windows twin needs Wine or the runner; neither is on this machine.
- `build/myla test lib/std/net.my --stdlib lib`: 102/102; `--native`: 102/102. `build/myla check lib/std/net.my --stdlib lib --target aarch64-linux` and `--target x86_64-windows`: ok. aarch64 runs the same platform module; there is no qemu here to run it.
- `python3 -m unittest tests.burn.test_net tests.burn.test_platform_interface`: 29 tests OK.

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).

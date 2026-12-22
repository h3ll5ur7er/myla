# std.net

Talk to other computers: open TCP connections, wait for them, send UDP packets, and find the address of a name such as `example.org`. For web pages and web services, use [[Language/Standard-library/Http]], which is built on this module.

- **TCP** is a connection: bytes arrive complete and in order. A server `listen`s and `accept`s, a client `connect`s.
- **UDP** sends single packets, which can get lost.

A connection is a stream like a file ([[Language/Standard-library/Io#streams]]). Most functions exist twice: a plain one that waits, and one ending in `_async` for tasks, which lets other tasks go on. Failures are `IoError`s. On WebAssembly everything is `Unsupported`.

[TOC]

## Addresses

| Item | Meaning |
| --- | --- |
| `enum IpAddr { V4(uint8, uint8, uint8, uint8), V6(uint16 × 8) }` | An IPv4 address's four bytes, or IPv6's eight 16-bit groups. `Eq`, `Hash` (a map key) and `Format`: `192.168.0.1`; IPv6 in RFC 5952's short form, lower-case, the longest run of zero groups as `::`, an IPv4-mapped one as `::ffff:192.0.2.1`. Methods `is_ipv4()`, `is_ipv6()`, `is_loopback()`, `is_unspecified()`, `octets() -> [uint8]` (4 or 16, network order) |
| `struct SocketAddr { ip: IpAddr, port: int }` | An address and a port. `Eq`, `Hash`, `Format`: `127.0.0.1:80`, `[::1]:8080` |
| `addr(ip, port) -> SocketAddr` | The two together |
| `loopback()`, `loopback_v6()`, `unspecified()`, `unspecified_v6()` | `127.0.0.1`, `::1`, `0.0.0.0` and `::` (every address of the machine, to bind to) |
| `parse_ip(s: str) -> Result<IpAddr, AddrParseError>` | Dotted decimal (each part 0 to 255, no leading zeros), or IPv6's forms of RFC 4291: eight hex groups, `::` once, the last 32 bits dotted. No zone (`%eth0`) |
| `parse_addr(s: str) -> Result<SocketAddr, AddrParseError>` | `1.2.3.4:80` or `[v6]:port`; an IPv6 address without brackets is `MissingPort` |
| `enum AddrParseError { Empty, InvalidIp, InvalidPort, MissingPort }` | Why a text isn't one. `Eq`, `message()`, `Format` |

```myla
import std.net as net

fun main() {
    for s in ["10.0.0.1", "2001:DB8:0:0:1:0:0:1", "::ffff:192.0.2.1", "1.2.3"] {
        match net.parse_ip(s) {
            Ok(ip) => print(f"{ip} loopback {ip.is_loopback()}")
            Err(e) => print(f"{s}: {e}")
        }
    }
    match net.parse_addr("[::1]:8080") {
        Ok(a) => print(f"{a} is port {a.port} of {a.ip}")
        Err(e) => print(f"{e}")
    }
}
// output:
// 10.0.0.1 loopback false
// 2001:db8::1:0:0:1 loopback false
// ::ffff:192.0.2.1 loopback false
// 1.2.3: invalid IP address
// [::1]:8080 is port 8080 of ::1
```

## TCP and UDP

| Item | Meaning |
| --- | --- |
| `listen(a: SocketAddr) -> Result<TcpListener, IoError>` | Listening on `a` (port 0: one the system picks); the address is reused while old connections to it linger. `AddrInUse`, `AddrNotAvailable`. Up to 128 connections wait to be accepted |
| `listen_with(a, backlog: int)` | `listen` with up to `backlog` connections waiting to be accepted; the system may take fewer (Linux: `net.core.somaxconn`, 4096 by default). A `backlog` below 1 is a runtime error |
| `TcpListener`: `accept()`, `accept_async()` (async) | The next connection, a `TcpStream`; `set_timeout(ms)` bounds `accept`'s wait (`TimedOut`) |
| `TcpListener`: `local_addr()`, `close()` | Its address; closed |
| `connect(a)`, `connect_timeout(a, ms)`, `connect_async(a)` (async) | A connection: `ConnectionRefused`, `HostUnreachable`, `NetworkUnreachable`, `TimedOut` |
| `connect_host(host: str, port: int)` | `lookup(host)`'s addresses tried in turn |
| `TcpStream` | A `Read` and a `Write` of `std.io` ([[Language/Standard-library/Io#streams]]): `copy` and `read_all` take it, and `buffered(s)` reads its lines outside tasks (in a task it blocks its worker: use `line_reader`; a blocking wait that held its worker for a second while other tasks wait for one says so on stderr). A read gives what one receive gives, `[]` at the end of the stream; a write sends every byte. A copy is the same connection, and `close` closes it for every copy; a second close, through it or a copy, is `Other(9)` |
| `TcpStream`: `read_async(n)`, `write_async(b)` (async) | The read and the write, the task waiting; bytes, as `Read` and `Write` deal in |
| `TcpStream`: `peer_addr()`, `local_addr()`, `shutdown(how)`, `set_nodelay(on)`, `set_read_timeout(ms)`, `set_write_timeout(ms)`, `close()` | `how` is `Shutdown.Read`, `Write` or `Both`; after `Write` the peer reads the end. A timeout (negative: none, the default) makes a blocking wait `TimedOut` |
| `line_reader(s: TcpStream) -> LineReader` | Lines of text from `s`, of any length: a peer that never sends `"\n"` makes it hold all it sends, about three times its size (a 512 MiB line: 1.59 GB) |
| `line_reader_with(s, max_line: int) -> LineReader` | Lines of at most `max_line` bytes, without their `"\n"`: a longer one is `InvalidData` once more than `max_line` bytes of it are there, and so is every read after it, so the reader holds no more than about `max_line` and a read's 4 KiB (a peer sending 64 MiB without `"\n"` to a limit of 1 MiB: 5.9 MB, where `line_reader` peaked at 230 MB). A negative `max_line` is a runtime error; the largest `int` is a limit like another (it overflowed) |
| `LineReader`: `read_line_async()` (async), `read_line()` | The next line without its `"\n"` (a `"\r"` before it kept, as `io.Buffered.read_line` keeps it), a last line without one too, which `cut_off()` then tells apart; `None` at the end of the stream. The async form waits with the task suspended, as `read_async` does; a cancelled task gets `Cancelled`, the bytes read so far kept. Each byte is copied a bounded number of times, however long its line |
| `LineReader`: `cut_off()` | Whether the line given last ended at the end of the stream without a `"\n"`: a peer that closed in the middle of a line |
| `LineReader`: `rest()` | The bytes read past the last line given (a body after a protocol's header lines), taken out of the reader |
| `udp_bind(a) -> Result<UdpSocket, IoError>` | A UDP socket bound to `a` |
| `UdpSocket`: `send_to(b, to)`, `send_str_to(s, to)` | One datagram: its length |
| `UdpSocket`: `recv_from(n)`, `recv_str_from(n)`, `recv_from_async(n)`, `recv_str_from_async(n)` (async) | The next datagram, at most `n` bytes of it (the rest dropped), and its sender |
| `UdpSocket`: `local_addr()`, `set_read_timeout(ms)`, `set_broadcast(on)`, `close()` | A second close is `Other(9)` |

An async form waits with the task suspended and the other tasks running, on the reactor: `accept_async`, a connect in progress, a read with nothing there yet, a write with the buffer full. Outside a task it blocks, as its twin does. A task asked to stop (`task.cancel`, `task.timeout`) stops waiting and gets `Cancelled`. A failure is an `IoError` ([[Language/Standard-library/Fs]]), whose network causes are `ConnectionRefused`, `ConnectionReset`, `ConnectionAborted`, `NotConnected`, `AddrInUse`, `AddrNotAvailable`, `TimedOut`, `HostUnreachable`, `NetworkUnreachable` and `InvalidData`; a peer that went away mid-write is `BrokenPipe` or `ConnectionReset`, an IPv6 the machine lacks `Unsupported`.

```myla
import std.net as net
from std.net import TcpListener
import std.bytes as bytes

async fun echo_once(l: TcpListener) -> int {
    var s = match await l.accept_async() {
        Ok(s) => s
        Err(e) => { return -1 }
    }
    var n = 0
    while true {
        let chunk = match await s.read_async(4096) {
            Ok(c) => c
            Err(e) => { return -1 }
        }
        if chunk.len() == 0 {
            break
        }
        n += chunk.len()
        let w = await s.write_async(chunk)
    }
    let c = s.close()
    return n
}

#main
async fun main() {
    var l = match net.listen(net.addr(net.loopback(), 0)) {
        Ok(l) => l
        Err(e) => { panic("can't listen") }
    }
    let at = match l.local_addr() {
        Ok(a) => a
        Err(e) => { panic("no address") }
    }
    async let served = echo_once(l)
    var s = match await net.connect_async(at) {
        Ok(s) => s
        Err(e) => { panic("can't connect") }
    }
    let w = await s.write_async(bytes.from_str("ping"))
    match await s.read_async(10) {
        Ok(back) => print(bytes.to_str(back))
        Err(e) => print("no answer")
    }
    let sh = s.shutdown(net.Shutdown.Write)
    print(await served)
    let c = s.close()
    let d = l.close()
}
// output:
// ping
// 4
```

A line protocol in tasks reads through a `LineReader` and writes to the stream itself, a copy of which is the same connection. `io.buffered(s).read_line()` would block its worker until the line came, and with one worker (`MYLA_THREADS=1`, a machine of one CPU, the interpreter) the peer never ran:

```myla
import std.net as net
from std.net import TcpListener, TcpStream
import std.bytes as bytes

async fun shout(l: TcpListener) -> int {
    var s = match await l.accept_async() {
        Ok(s) => s
        Err(e) => { return -1 }
    }
    var lines = net.line_reader(s)
    var n = 0
    while let Ok(Some(line)) = await lines.read_line_async() {
        let w = await s.write_async(bytes.from_str(line.to_upper() + "\n"))
        n += 1
    }
    let c = s.close()
    return n
}

#main
async fun main() {
    var l = match net.listen(net.addr(net.loopback(), 0)) {
        Ok(l) => l
        Err(e) => { panic("can't listen") }
    }
    let at = match l.local_addr() {
        Ok(a) => a
        Err(e) => { panic("no address") }
    }
    async let served = shout(l)
    var s = match await net.connect_async(at) {
        Ok(s) => s
        Err(e) => { panic("can't connect") }
    }
    var back = net.line_reader(s)
    for word in ["ping", "pong"] {
        let w = await s.write_async(bytes.from_str(word + "\n"))
        match await back.read_line_async() {
            Ok(Some(line)) => print(line)
            _ => print("no answer")
        }
    }
    let sh = s.shutdown(net.Shutdown.Write)
    print(await served)
    let c = s.close()
    let d = l.close()
}
// output:
// PING
// PONG
// 2
```

Every blocking call of this module (a read, a write, an accept, `connect_timeout`) holds its worker that way while it waits.

## Unix-domain sockets

A stream between programs of one machine, named by a path: X11 and Wayland listen on one, so do Docker and many databases. A path is a file the listener makes, or on Linux a name in the abstract namespace, written with a leading NUL (`"\0name"`), which no file holds and which goes away with its socket. Linux only: on Windows and wasm32 every operation is `Unsupported` (Windows has `AF_UNIX` streams, but its sockets connect and accept through `ConnectEx` and `AcceptEx`, made for TCP).

| Item | Meaning |
| --- | --- |
| `unix_listen(path: str) -> Result<UnixListener, IoError>` | Listening at `path`, whose socket file it makes: `AddrInUse` when the file exists, `NotFound` when its directory doesn't, `InvalidInput` for an empty path or one past 107 bytes (108 for an abstract name with its NUL). The file stays when the listener closes: remove it with `fs.remove_file`. Up to 128 connections wait to be accepted |
| `UnixListener`: `accept()`, `accept_async()` (async), `path()`, `set_timeout(ms)`, `close()` | As `TcpListener`'s; `path()` is where it listens |
| `unix_connect(path)`, `unix_connect_async(path)` (async) | A connection: `NotFound` for no such file, `ConnectionRefused` when nobody listens on it any more (and for an abstract name nobody holds), `PermissionDenied` |
| `UnixStream` | A `Read` and a `Write`, as a `TcpStream` is, with `read_async(n)`, `write_async(b)`, `shutdown(how)`, `set_read_timeout(ms)`, `set_write_timeout(ms)`, `close()`; `peer_path()` is the path it was connected to, `""` for a stream a listener accepted (its peer is usually unnamed). `TcpStream`'s code: both call the same functions over a handle |

Passing descriptors (`SCM_RIGHTS`, which Wayland needs) and datagrams over a path aren't here yet.

```myla
import std.net as net
from std.net import UnixListener
import std.bytes as bytes
import std.fs as fs

async fun shout(l: UnixListener) {
    var s = (await l.accept_async()).expect("accept")
    let got = (await s.read_async(64)).expect("read")
    let w = await s.write_async(bytes.from_str(bytes.to_str(got).to_upper()))
    let c = s.close()
}

#main
async fun main() {
    var l = net.unix_listen("demo.sock").expect("listen")
    async let served = shout(l)
    var c = (await net.unix_connect_async("demo.sock")).expect("connect")
    let w = await c.write_async(bytes.from_str("hello"))
    print(bytes.to_str((await c.read_async(64)).expect("read")))
    await served
    let a = c.close()
    let b = l.close()
    print(fs.exists(l.path()))
    let r = fs.remove_file("demo.sock")
}
// output:
// HELLO
// true
```

## Names

Without libc there is no getaddrinfo: `lookup` reads the hosts file, then asks the name servers over UDP (RFC 1035), an A query and then an AAAA one.

| Item | Meaning |
| --- | --- |
| `lookup(name: str) -> Result<[IpAddr], IoError>` | `system_resolver().lookup(name)` |
| `struct Resolver { hosts_path: str, servers: [SocketAddr], timeout_ms: int, attempts: int }` | Where to look: the hosts file (`""`: none), then the name servers, each query waited for `timeout_ms` (2000) and tried `attempts` times (2) |
| `system_resolver()`, `resolver(hosts_path, servers)` | The system's (its hosts file and the `nameserver` lines of its resolver's configuration, as the platform gives them: on Linux `/etc/hosts` and `/etc/resolv.conf`), or one of your own |
| `Resolver`: `lookup(name)` | An address itself; else the hosts file's entries for the name (its case ignored, a trailing dot allowed, Windows' line ends too); else, for `localhost` and the names below it (`db.localhost`), `127.0.0.1` and `::1`, as RFC 6761 has them, with no hosts file too; else the first server's answer, IPv4's addresses first. `NotFound`: no such name, or no records, or no server to ask; `TimedOut`: no server answered; `InvalidData`: none gave a usable answer; `InvalidInput`: a name DNS can't carry (an empty label, one past 63 bytes, a name past 253). A reply from elsewhere or with another id is ignored |
| `hosts_lookup(text, name) -> [IpAddr]`, `nameservers(text) -> [SocketAddr]` | The two parsers, for a hosts file's and a resolv.conf's text |

So are `LineReader`'s `line` and `took`, the steps of `read_line` (the next line if the buffer holds one; the bytes of one read added).

## Pitfalls

- **One `read` isn't one message.** TCP delivers bytes, perhaps in other pieces than they were sent. Read lines, or send the length first.
- **`AddrInUse`**: another program, or an earlier run of yours, uses the port.
- **`127.0.0.1` accepts connections from this computer only.** For others, listen on `0.0.0.0`.
- **In a task, use the `_async` functions** and `net.line_reader`; the plain ones hold up other tasks.
- **Close connections**, with `defer`.
- **Nothing is encrypted.** TLS isn't available.

## See also

[[Language/Standard-library/Http]], [[Language/Standard-library/Task]], [[Language/Standard-library/Ioerror]].

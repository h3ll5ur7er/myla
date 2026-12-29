# std.net

Talk to other computers: open connections, wait for them, send single packets, and find the address of a name such as `example.org`. For web pages and web services, use [[Language/Standard-library/Http]], which is built on this module.

- **TCP** is a connection, like a phone call: everything arrives, in order. One side listens, the other connects.
- **UDP** sends single packets, like postcards: quick, but one can get lost.

This program is both sides. The server reads one line and sends it back in capitals:

```myla
import std.net as net
from std.net import TcpListener
from std.io import buffered
import std.bytes as bytes

async fun shout(l: TcpListener) {
    var s = (await l.accept_async()).expect("accept")
    var lines = buffered(s)
    while let Ok(Some(line)) = await lines.read_line_async() {
        let _ = await s.write_async(bytes.from_str(line.to_upper() + "\n"))
    }
    let _ = s.close()
}

#main
async fun main() {
    // port 0: any free port
    var l = net.listen(net.addr(net.loopback(), 0)).expect("listen")
    let address = l.local_addr().expect("address")
    async let server = shout(l)

    var s = (await net.connect_async(address)).expect("connect")
    let _ = await s.write_async(bytes.from_str("hello\n"))
    var lines = buffered(s)
    if let Ok(Some(line)) = await lines.read_line_async() { print(line) }
    let _ = s.close()

    await server
    let _ = l.close()
}
// output:
// HELLO
```

Failures are `IoError`s. On WebAssembly everything gives `Unsupported`.

**Two forms.** Most functions that wait exist twice: a plain one, and one ending in `_async` for tasks. While an `_async` function waits, other tasks go on.

[TOC]

## Addresses

An address (`IpAddr`) names a computer; a `SocketAddr` adds a port, the number of one service on it.

```myla
import std.net as net

fun main() {
    print(net.addr(net.loopback(), 8080))
    for text in ["10.0.0.1", "::1", "1.2.3"] {
        match net.parse_ip(text) {
            Ok(ip) => print(f"{ip}: this computer? {ip.is_loopback()}")
            Err(e) => print(f"{text}: {e}")
        }
    }
    if let Ok(a) = net.parse_addr("[::1]:8080") { print(a.port) }
}
// output:
// 127.0.0.1:8080
// 10.0.0.1: this computer? false
// ::1: this computer? true
// 1.2.3: invalid IP address
// 8080
```

| Function | Gives |
| --- | --- |
| `addr(ip: IpAddr, port: int) -> SocketAddr` | an address with a port; its fields are `ip` and `port` |
| `loopback() -> IpAddr`, `loopback_v6()` | this computer: `127.0.0.1`, `::1` |
| `unspecified() -> IpAddr`, `unspecified_v6()` | `0.0.0.0`, `::`: listen on all of this computer's addresses |
| `parse_ip(s: str) -> Result<IpAddr, AddrParseError>` | the address in a text |
| `parse_addr(s: str) -> Result<SocketAddr, AddrParseError>` | the same with a port, `1.2.3.4:80` or `[::1]:80` |

An `IpAddr` is `V4` with four `uint8` or `V6` with eight `uint16`. Its methods are `is_ipv4()`, `is_ipv6()`, `is_loopback()`, `is_unspecified()` and `octets() -> [uint8]` (the 4 or 16 bytes). Both address types can be compared, printed, and used as map keys.

An `AddrParseError` is `Empty`, `InvalidIp`, `InvalidPort` or `MissingPort`; `message()` says it in words.

## TCP

### Connect

| Function | Does |
| --- | --- |
| `connect(a: SocketAddr) -> Result<TcpStream, IoError>`, `connect_async(a)` | connects to an address |
| `connect_timeout(a: SocketAddr, ms: int) -> Result<TcpStream, IoError>` | gives up after `ms` milliseconds with `TimedOut` |
| `connect_host(host: str, port: int) -> Result<TcpStream, IoError>` | looks up the name and connects |

Usual errors: `ConnectionRefused` (nobody listens there), `HostUnreachable`, `NetworkUnreachable`, `TimedOut`.

### Listen

| Function or method | Does |
| --- | --- |
| `listen(a: SocketAddr) -> Result<TcpListener, IoError>` | waits for connections on this address; port 0 means any free port |
| `listen_with(a: SocketAddr, backlog: int) -> Result<TcpListener, IoError>` | with room for `backlog` connections not accepted yet (128 for `listen`) |
| `accept() -> Result<TcpStream, IoError>`, `accept_async()` | the next connection |
| `local_addr() -> Result<SocketAddr, IoError>` | the address, with the port that was chosen |
| `set_timeout(ms: int)` | the longest that `accept` waits |
| `close()` | stops listening |

### Read and write

A `TcpStream` is a stream of bytes, like a file. `io.copy`, `io.read_all` and `buffered` take it ([[Language/Standard-library/Io#streams]]).

| Method of `TcpStream` | Does |
| --- | --- |
| `read(n: int) -> Result<[uint8], IoError>`, `read_async(n)` | up to `n` bytes that have arrived; `[]` when the other side is done |
| `write(b: [uint8]) -> Result<int, IoError>`, `write_async(b)` | sends all the bytes |
| `flush()` | nothing to do for a connection |
| `shutdown(how: Shutdown)` | ends one direction: `Shutdown.Write` ("I am done sending"), `Read` or `Both` |
| `close()` | closes the connection, for all copies of the value |
| `local_addr()`, `peer_addr()` | the address of this side, of the other side |
| `set_read_timeout(ms: int)`, `set_write_timeout(ms: int)` | the longest that a plain `read` or `write` waits; negative for no limit |
| `set_nodelay(on: bool)` | sends small pieces at once instead of collecting them |

### Lines

Many protocols send lines of text. `io.buffered(s)` collects the bytes of a stream and gives whole lines ([[Language/Standard-library/Io#reading]]). Write to the stream itself, as the first example on this page does.

| Method of `Buffered` | Does |
| --- | --- |
| `read_line() -> Result<Option<str>, IoError>`, `read_line_async()` | the next line without its `\n`, or `None` at the end |
| `set_max_line(max_line: int)` | refuses a line longer than `max_line` bytes with `InvalidData` |
| `cut_off() -> bool` | whether the last line had no `\n`, because the other side stopped in the middle |
| `rest() -> [uint8]` | the bytes read after the last line |

A line that ends with `\r\n` keeps its `\r`; `trim_end()` removes it. Use `set_max_line` for clients you don't know: without a limit, one endless line fills the memory.

### Any connection

A `TcpStream` and a `UnixStream` both have the traits `AsyncRead`, `AsyncWrite` and `Close` of [[Language/Standard-library/Io#streams]]. A function or a field that takes either says so:

```myla
import std.net as net
import std.task as task
from std.io import AsyncRead, AsyncWrite, Close, buffered_async

typealias Connection = any AsyncRead + AsyncWrite + Close

async fun greet(c: Connection) {
    var out = c
    var lines = buffered_async(c)
    if let Ok(Some(name)) = await lines.read_line_async() {
        let _ = await out.write_async(f"hello, {name}".bytes())
    }
    let _ = out.close()
}

#main
async fun main() {
    var l = net.listen(net.addr(net.loopback(), 0)).expect("listen")
    var s = (await net.connect_async(l.local_addr().expect("address"))).expect("connect")
    let _ = await s.write_async("Ada\n".bytes())
    await greet((await l.accept_async()).expect("accept"))
    print((await s.read_async(100)).expect("read").len())
    let _ = s.close()
    let _ = l.close()
}
// output:
// 10
```

## UDP

```myla
import std.net as net

fun main() {
    let any = net.addr(net.loopback(), 0)
    var a = net.udp_bind(any).expect("bind")
    var b = net.udp_bind(any).expect("bind")
    let _ = a.send_str_to("hello", b.local_addr().expect("address"))
    if let Ok((text, sender)) = b.recv_str_from(1000) {
        print(f"{text} from {sender.ip}")
    }
    let _ = a.close()
    let _ = b.close()
}
// output:
// hello from 127.0.0.1
```

| Function or method | Does |
| --- | --- |
| `udp_bind(a: SocketAddr) -> Result<UdpSocket, IoError>` | a socket on this address |
| `send_to(b: [uint8], to: SocketAddr)`, `send_str_to(s: str, to: SocketAddr)` | sends one packet and gives its length |
| `recv_from(n: int)`, `recv_str_from(n: int)`, `recv_from_async(n)`, `recv_str_from_async(n)` | the next packet and its sender; what is beyond `n` bytes is lost |
| `set_read_timeout(ms: int)` | the longest that receiving waits |
| `set_broadcast(on: bool)` | allows sending to everyone in the local network |
| `local_addr()`, `close()` | its address; closes it |

## Names

`lookup("example.org")` gives the addresses of a name, IPv4 first. It looks in the system's hosts file, then asks its name servers.

```myla
import std.net as net

fun main() {
    print(net.lookup("localhost").unwrap_or([])[0])
    print(net.lookup("127.0.0.1").unwrap_or([]).len())
}
// output:
// 127.0.0.1
// 1
```

| Function | Does |
| --- | --- |
| `lookup(name: str) -> Result<[IpAddr], IoError>` | the addresses of a name; also a method of `Resolver` |
| `system_resolver() -> Resolver` | how the system looks names up |
| `resolver(hosts_path: str, servers: [SocketAddr]) -> Resolver` | your own choice of hosts file (`""` for none) and name servers |
| `hosts_lookup(text: str, name: str) -> [IpAddr]` | finds a name in the text of a hosts file |
| `nameservers(text: str) -> [SocketAddr]` | the servers in the text of a `resolv.conf` |

A `Resolver` has the fields `hosts_path`, `servers`, `timeout_ms` (2000, per question) and `attempts` (2). Errors: `NotFound` (no such name, or no server to ask), `TimedOut` (no server answered), `InvalidData` (no usable answer), `InvalidInput` (not a possible name).

## Sockets in the file system

On Linux, two programs on one computer can talk over a path instead of a port. Docker and many databases do. On other systems these functions give `Unsupported`.

```myla
import std.net as net
from std.net import UnixListener
import std.bytes as bytes
import std.fs as fs

async fun greet(l: UnixListener) {
    var s = (await l.accept_async()).expect("accept")
    let _ = await s.write_async(bytes.from_str("welcome"))
    let _ = s.close()
}

#main
async fun main() {
    var l = net.unix_listen("demo.sock").expect("listen")
    async let server = greet(l)
    var s = (await net.unix_connect_async("demo.sock")).expect("connect")
    print(bytes.to_str((await s.read_async(64)).expect("read")))
    await server
    let _ = s.close()
    let _ = l.close()
    let _ = fs.remove_file("demo.sock")
}
// output:
// welcome
```

| Function or method | Does |
| --- | --- |
| `unix_listen(path: str) -> Result<UnixListener, IoError>` | makes the socket file and listens; `AddrInUse` if the file is there |
| `unix_connect(path: str) -> Result<UnixStream, IoError>`, `unix_connect_async(path)` | connects; `NotFound` without the file, `ConnectionRefused` if nobody listens any more |
| `UnixListener` | has `accept`, `accept_async`, `set_timeout`, `close` as above, and `path() -> str` |
| `UnixStream` | has the methods of a `TcpStream` except those for addresses and `set_nodelay`; `peer_path() -> str` is the path it was connected to |

The file stays when the listener closes; remove it with `fs.remove_file`. A path has at most 107 bytes. A path that starts with `\0` names a socket without a file.

## Pitfalls

- **One `read` isn't one message.** Bytes may arrive in other pieces than they were sent. Read lines, or send the length first.
- **`AddrInUse`**: another program, or an earlier run of yours, uses the port.
- **`127.0.0.1` accepts connections from this computer only.** For others, listen on `net.unspecified()`.
- **In a task, use the `_async` functions**, for lines `await lines.read_line_async()`. A plain function holds up other tasks; if the other side of the connection is one of them, the program hangs.
- **Cancelling a task** ends its waiting: the function gives `Cancelled`.
- **Close connections**, with `defer`. Closing twice gives `Other(9)`.
- **Nothing is encrypted.** TLS isn't available.

## See also

[[Language/Standard-library/Http]], [[Language/Standard-library/Task]], [[Language/Standard-library/Ioerror]].

# Details of network and formats

What [[Architecture/Reference-notes]] describes, from the second pass over the specialised pages ([[MYLA-1784]]): the sentences and table cells of the reader-facing pages, as they were at `79fd1cf7`, whose substance is on no other page after the pages were rewritten. They are limits, formats, algorithms and behaviour in corner cases, for whoever changes the module.

[TOC]

## Http

- Only plain `http://` works: `https://` gives `Unsupported`. On WebAssembly nothing can be sent or received. Bodies are strings of bytes; JSON comes from [[Language/Standard-library/Json]].
- `get(url: str) -> Result<Response, HttpError>`, `fetch(url)`: `GET url`, over a connection of its own (`fetch` is the same, its first name)
- `send(r: Request)`: The request `r`, over a connection of its own (`Connection: close`)
- `get_async(url)`, `fetch_async(url)`, `post_async(url, body)`, `send_async(r)` (async): The same, the task waiting
- `client() -> Client`: A client that keeps its connection open between requests (keep-alive)
- `Client`: `send(r)`, `get(url)`, `post(url, body)`, and `send_async`, `get_async`, `post_async` (async): A request over the connection kept from the last one, when it goes to the same host and port and the server allowed it, else over a new one
- `request(method: str, url: str) -> Request` makes a request, which these methods change, each giving a new one:
- `with_header(name, value)`: A header field added (after those it has)
- `with_timeout(ms)`: A time limit for the whole exchange, redirects included (none by default): `TimedOut` then
- `with_redirects(n)`: At most `n` redirects followed (5 by default; 0: the 3xx response is given back)
- `with_decompress(on)`: `Accept-Encoding` sent and the body decoded (`true` by default), or neither
- The client adds `Host`, `Content-Length` when there is a body, and `Accept-Encoding: gzip, deflate`. It sends no `User-Agent`; add one with `with_header` when a server wants it.
- **Redirects** are followed: 301, 302, 303, 307 and 308 with a `Location`, resolved against the URL by `url.resolve` (RFC 3986, section 5.2, dot segments removed: [[Language/Standard-library/Url]]), with the URL's fragment when the `Location` has none (RFC 9110, section 10.2.2); a 303, and a 301 or 302 to a `POST`, becomes a `GET` without a body; another host gets no `Authorization`, `Proxy-Authorization` and `Cookie`. Past the limit it is `TooManyRedirects`. `response.url` is the URL the response came from.
- **Keep-alive.** A `Client` uses its connection again when the server allows it. If the server had closed it meanwhile, a `GET` or another request that is safe to repeat is sent once more; a `POST` is never sent twice.
- **Time limits.** The sync forms give each wait (connecting, sending, receiving) what is left of the request's time; the async ones run the exchange under `task.timeout`.
- `serve_with(l: TcpListener, o: ServerOptions, handler: async (Request) -> Response) -> Result<int, HttpError>` (async): Requests on the listener `l` answered by the async `handler`, as `o` says; the number answered
- `response(status: int, body: str) -> Response`: A response with the status's reason phrase and the body; `with_header(name, value)` and `with_trailer(name, value)` add to it
- `max_header_bytes`: 65536: A request's head (and its trailers) at most: 431 past it
- `max_body_bytes`: 16777216: A request's body at most (16 MiB): 413 past it, and past 2,147,483,647 bytes (a `str`'s most) whatever the limit. The bodies of the requests kept waiting for more of them share `workers` times it: past that, 503
- `keep_alive_ms`: 60000: How long after it was accepted a connection takes new requests (negative: as long as the client keeps it)
- `read_ms`: 20000: How long a request's head may take from its first byte, and its body from the head's end, with that time again after each 16 KiB of it (a body comes at 800 bytes a second at least): then 408 and the connection closed
- **It stops** when its task is cancelled (`task.cancel`, `task.timeout`) or after `max_requests` answers. Open connections are closed then.
- **Many connections, few workers.** Up to `workers` handlers run at once. Connections that are silent or slow don't take one, so they can't block the server.
- **Slow clients.** A connection that sends no request in `idle_ms` is closed. A request that takes longer than `read_ms` is answered with 408; a client that doesn't read its answer within `write_ms` is cut off.
- **Requests that can't be read** are answered without calling the handler: 400 (malformed), 413 (body too large), 431 (headers too large), 501, 503 (too many large bodies waiting), 505 (another HTTP version). A handler's answer that can't be sent, such as a header with a line break, becomes a 500.
- **Written for you:** `Content-Length` or chunks, `Connection`, and the status's usual words. A `HEAD` request gets the headers only.
- To find out why connections close, set the environment variable `MYLA_HTTP_TRACE`: the server then writes what happens to them to the error output.
- `router(base: str) -> Router`: A router of the routes under `base` (`"/api"`; `""` or `"/"` for the root). The base is literal: a brace in it is a runtime error
- `Router`: `route(method, path, handler)`; `get`, `post`, `put`, `patch`, `delete(path, handler)`: `handler` for the requests of `method` (`"*"`: any) whose path below the base matches the pattern `path`; one added for the same method and pattern replaces the earlier one. A `GET` route answers `HEAD` too (the server sends the head alone). A malformed pattern is a runtime error naming it (below)
- `Router`: `mount(sub: Router)`: `sub` below this router's base, at `sub`'s base, with `sub`'s middleware around its routes. `sub` is copied as it is when mounted: routes added to it later don't count
- `Router`: `wrap(middleware: ((Request) -> Response) -> (Request) -> Response)`: Middleware around the router's routes: the first added is outermost and sees the request first. It can answer itself (refuse a request without a token), change the request before passing it on, or the response after
- `Router`: `handler() -> (Request) -> Response`: The router with its middleware, as a handler. Taken when called: middleware and routes added after don't count
- `Router`: `dispatch(req) -> Response`: The route's response, without the middleware
- `Request`: `param(name) -> Option<str>`, `param_int(name) -> Option<int>`: The path parameter the route matched, percent-decoded; as an `int` (`None` when it isn't one)
- `Request`: `query_param(name) -> Option<str>`: The query's first value for `name`, decoded
- `json<O: ToJson>(f: (Request) -> Result<O, Response>) -> (Request) -> Response`: A handler answering 200 with `f`'s value as JSON (`Content-Type: application/json`), or with the `Err`'s response as it is
- `json_response(status, body)`, `json_error(status, message)`: A response of a JSON text; of `{"error": message}`
- A pattern is made of the parts between the `/`:
- When several routes fit, the most specific one answers, whatever the order they were added in: `/items/new` before `/items/{name}`, `/users/{id:int}` before `/users/{name}`. A `/` at the end makes no difference. A path that exists for other methods only gets 405, an unknown one 404. A pattern that is wrong stops the program when it is added, with the reason.
- `static_files` serves the files below its directory and nothing else: `..` can't lead out, hidden files (`.env`, `.git`) are 404 unless you set `dot_files`, and a symbolic link is followed only when it stays inside. Large files are sent in pieces, so they don't fill the memory.
- Routes are kept in a map by method and pattern, and a request tries each: a router of a few dozen routes costs a few dozen pattern matches a request. A mounted router passes the rest of the path to the sub-router in the reserved parameter `%rest`, and `static_files` its file in `%file`; a handler sees only the parameters of the route that answered. Handlers are sync: an async handler (one that awaits a database) needs `serve_with` and its own dispatch until routers take async handlers.
- `struct Headers { items: [(str, str)] }`: Header fields in order, repeats allowed, names kept as written. `Eq`
- `Headers`: `get(name) -> Option<str>`, `get_all(name) -> [str]`, `has(name)`, `has_token(name, token)`, `len()`: Names compared without ASCII case; `has_token` looks in the comma-separated values (`has_token("Connection", "close")`)
- `Headers`: `add(name, value)`, `set(name, value)`, `remove(name)`: Changed in place (`var`): added at the end; every field of the name replaced by one, where the first was; every one taken out
- `struct Request { method, url, version, headers, body, trailers, peer, timeout_ms, max_redirects, decompress, max_header_bytes, max_body_bytes, params }`: A request. The server's handler gets `url` as the target came (`/path?query`) and `peer`, the client's `SocketAddr`; the fields after `peer` but `params` are the client's; `params` are the path parameters a router matched (`param(name)`)
- `Request`: `path()`, `query() -> [(str, str)]`, `query_param(name)`, `header(name)`, `text()`, `bytes()`, `param(name)`, `param_int(name)`: The path without the query; the query's pairs decoded ([[Language/Standard-library/Url]]), a name's first value; a header's first value; the body as text and bytes; a path parameter (the router)
- `struct Response { status, reason, version, headers, body, trailers, url, file }`: A response. `Eq`. `file` is the path of a file its body is sent from (`static_files`'), `""` for none: `body` is empty then, and the server sends the file as it reads it, 64 KiB at a time
- `Response`: `header(name)`, `is_success()`, `text()`, `bytes()`: A header's first value; 200 to 299; the body as UTF-8 text (each byte that isn't valid UTF-8 replaced by U+FFFD) and as bytes, a `file`'s read
- `parse_request(text) -> Result<Request, HttpError>`: A whole request: its line, headers and body (by `Content-Length`, or chunked with trailers)
- `parse_response(text, method = "GET") -> Result<Response, HttpError>`: A whole response to a request with the method (a `HEAD`'s has no body): by `Content-Length`, chunked, or to the end of `text`
- `reason(status) -> str`: The standard reason phrase (RFC 9110), "" for a status it doesn't name
- Messages are read strictly, as RFC 9112 has it. A header with a line break or a NUL, a request with two `Host` fields, and lengths that contradict each other are errors, because accepting them would let an attacker confuse two servers. When you write a message, header names and values are checked in the same way.
- `InvalidUrl(str)`: A URL that doesn't parse, is relative, or has no host
- `Unsupported(str)`: `https`, another scheme, a transfer coding other than chunked, an HTTP version other than 1.x, `sockets` (wasm32)
- `Closed`: The peer closed the connection before a message began
- `BadHeader`: A header line that isn't one; a header to send that would break the message
- `BadLength`: A `Content-Length` that isn't a number, or two that differ
- `BadChunk`: A chunk size that isn't hex, malformed chunk extensions, a chunk line past 4 KiB, a chunk not followed by its line end
- `HeadersTooLarge`, `BodyTooLarge`: Past the limit (a body's as received, and as each decoding step gives it)
- `Decode(CompressError)`: A gzip or deflate body that doesn't decompress
- **Text from users in HTML** must be escaped, and a file name from an address must not leave your folder. The router's static files take care of the latter.

## Net

- **TCP** is a connection: bytes arrive complete and in order. A server `listen`s and `accept`s, a client `connect`s.
- `enum IpAddr { V4(uint8, uint8, uint8, uint8), V6(uint16 × 8) }`: An IPv4 address's four bytes, or IPv6's eight 16-bit groups. `Eq`, `Hash` (a map key) and `Format`: `192.168.0.1`; IPv6 in RFC 5952's short form, lower-case, the longest run of zero groups as `::`, an IPv4-mapped one as `::ffff:192.0.2.1`. Methods `is_ipv4()`, `is_ipv6()`, `is_loopback()`, `is_unspecified()`, `octets() -> [uint8]` (4 or 16, network order)
- `struct SocketAddr { ip: IpAddr, port: int }`: An address and a port. `Eq`, `Hash`, `Format`: `127.0.0.1:80`, `[::1]:8080`
- `loopback()`, `loopback_v6()`, `unspecified()`, `unspecified_v6()`: `127.0.0.1`, `::1`, `0.0.0.0` and `::` (every address of the machine, to bind to)
- `parse_ip(s: str) -> Result<IpAddr, AddrParseError>`: Dotted decimal (each part 0 to 255, no leading zeros), or IPv6's forms of RFC 4291: eight hex groups, `::` once, the last 32 bits dotted. No zone (`%eth0`)
- `parse_addr(s: str) -> Result<SocketAddr, AddrParseError>`: `1.2.3.4:80` or `[v6]:port`; an IPv6 address without brackets is `MissingPort`
- `listen(a: SocketAddr) -> Result<TcpListener, IoError>`: Listening on `a` (port 0: one the system picks); the address is reused while old connections to it linger. `AddrInUse`, `AddrNotAvailable`. Up to 128 connections wait to be accepted
- `TcpListener`: `accept()`, `accept_async()` (async): The next connection, a `TcpStream`; `set_timeout(ms)` bounds `accept`'s wait (`TimedOut`)
- `connect(a)`, `connect_timeout(a, ms)`, `connect_async(a)` (async): A connection: `ConnectionRefused`, `HostUnreachable`, `NetworkUnreachable`, `TimedOut`
- `connect_host(host: str, port: int)`: `lookup(host)`'s addresses tried in turn
- `TcpStream`: `peer_addr()`, `local_addr()`, `shutdown(how)`, `set_nodelay(on)`, `set_read_timeout(ms)`, `set_write_timeout(ms)`, `close()`: `how` is `Shutdown.Read`, `Write` or `Both`; after `Write` the peer reads the end. A timeout (negative: none, the default) makes a blocking wait `TimedOut`
- `LineReader`: `read_line_async()` (async), `read_line()`: The next line without its `"\n"` (a `"\r"` before it kept, as `io.Buffered.read_line` keeps it), a last line without one too, which `cut_off()` then tells apart; `None` at the end of the stream. The async form waits with the task suspended, as `read_async` does; a cancelled task gets `Cancelled`, the bytes read so far kept. Each byte is copied a bounded number of times, however long its line
- `LineReader`: `rest()`: The bytes read past the last line given (a body after a protocol's header lines), taken out of the reader
- `udp_bind(a) -> Result<UdpSocket, IoError>`: A UDP socket bound to `a`
- `UdpSocket`: `send_to(b, to)`, `send_str_to(s, to)`: One datagram: its length
- `UdpSocket`: `recv_from(n)`, `recv_str_from(n)`, `recv_from_async(n)`, `recv_str_from_async(n)` (async): The next datagram, at most `n` bytes of it (the rest dropped), and its sender
- `UdpSocket`: `local_addr()`, `set_read_timeout(ms)`, `set_broadcast(on)`, `close()`: A second close is `Other(9)`
- A line protocol in tasks reads through a `LineReader` and writes to the stream itself, a copy of which is the same connection. `io.buffered(s).read_line()` would block its worker until the line came, and with one worker (`MYLA_THREADS=1`, a machine of one CPU, the interpreter) the peer never ran:
- `unix_listen(path: str) -> Result<UnixListener, IoError>`: Listening at `path`, whose socket file it makes: `AddrInUse` when the file exists, `NotFound` when its directory doesn't, `InvalidInput` for an empty path or one past 107 bytes (108 for an abstract name with its NUL). The file stays when the listener closes: remove it with `fs.remove_file`. Up to 128 connections wait to be accepted
- `UnixListener`: `accept()`, `accept_async()` (async), `path()`, `set_timeout(ms)`, `close()`: As `TcpListener`'s; `path()` is where it listens
- `unix_connect(path)`, `unix_connect_async(path)` (async): A connection: `NotFound` for no such file, `ConnectionRefused` when nobody listens on it any more (and for an abstract name nobody holds), `PermissionDenied`
- `UnixStream`: A `Read` and a `Write`, as a `TcpStream` is, with `read_async(n)`, `write_async(b)`, `shutdown(how)`, `set_read_timeout(ms)`, `set_write_timeout(ms)`, `close()`; `peer_path()` is the path it was connected to, `""` for a stream a listener accepted (its peer is usually unnamed). `TcpStream`'s code: both call the same functions over a handle
- Passing descriptors (`SCM_RIGHTS`, which Wayland needs) and datagrams over a path aren't here yet.
- Without libc there is no getaddrinfo: `lookup` reads the hosts file, then asks the name servers over UDP (RFC 1035), an A query and then an AAAA one.
- `struct Resolver { hosts_path: str, servers: [SocketAddr], timeout_ms: int, attempts: int }`: Where to look: the hosts file (`""`: none), then the name servers, each query waited for `timeout_ms` (2000) and tried `attempts` times (2)
- `system_resolver()`, `resolver(hosts_path, servers)`: The system's (its hosts file and the `nameserver` lines of its resolver's configuration, as the platform gives them: on Linux `/etc/hosts` and `/etc/resolv.conf`), or one of your own
- `hosts_lookup(text, name) -> [IpAddr]`, `nameservers(text) -> [SocketAddr]`: The two parsers, for a hosts file's and a resolv.conf's text
- **In a task, use the `_async` functions** and `net.line_reader`; the plain ones hold up other tasks.

## Dbus

- A `Value` is one D-Bus value of any type. An array and a dictionary carry their elements' signatures, so an empty one still has a type.
- `Int16(int16)`, `Uint16(uint16)`, `Int32(int32)`, `Uint32(uint32)`, `Int64(int64)`, `Uint64(uint64)`, `Double(float64)`: `n`, `q`, `i`, `u`, `x`, `t`, `d`
- `Str(str)`, `Path(str)`, `Signature(str)`: `s`, `o`, `g`: a string (UTF-8, no NUL), an object path, a signature
- `Fd(uint32)`: `h`: a file descriptor's index among a message's; this module passes no descriptors
- `Bytes([uint8])`: `ay`: an `ay` is read as `Bytes`; `Array("y", …)` is written the same
- `Array(str, [Value])`: `a<t>`: the elements' signature and the elements
- `Dict(str, str, [(Value, Value)])`: `a{kv}`: the keys' signature, the values', the entries
- `Value` is `Eq` and has a text form close to GVariant's: `'text'`, `uint32 7`, `[1, 2]`, `{'Name': <'x'>}`, `(1, 'x')`, `<5>`, `@as []`, `objectpath '/a'`.
- `v.signature() -> str`, `signature_of(vs: [Value]) -> str`: A value's signature; a body's (the values one after another)
- `v.as_str()`, `as_bool()`, `as_int() -> Option<int64>`, `as_double()`, `as_bytes()`: The value read as a Myla value: `as_str` takes a string, a path or a signature, `as_int` an integer of any width (a `uint64` past `int64` is `None`). Every reader looks through variants
- `v.items() -> Option<[Value]>`, `v.entries() -> Option<[(Value, Value)]>`, `v.inner()`: An array's elements or a struct's fields; a dictionary's entries; a variant's content
- `v.get(key: str) -> Option<Value>`: The value under a string key of an `a{sv}` (or `a{ss}`…), its variant opened
- `v.as_strs()`, `v.as_refs() -> Option<[(str, str)]>`, `v.as_ints() -> Option<[int64]>`: `as`; `a(so)` (AT-SPI's references: a bus name and a path); a struct's or an array's integers (`(iiii)`, `au`)
- `strs(xs: [str])`, `dict_sv(entries: [(str, Value)])`, `refs(xs: [(str, str)])`, `ints(xs: [int])`: Building `as`; `a{sv}` (each value wrapped in a variant); `a(so)`; a struct of `int32`s, such as a box's `(iiii)`
- `valid_signature(s)`, `single_type(s)`, `valid_path(p)`, `valid_member(s)`, `valid_interface(s)`, `valid_bus_name(s)`: The specification's rules: a signature of at most 255 bytes, 32 arrays and 32 structs deep; one complete type; `/` or `/a/b_1`; `GetRole`; `org.a11y.atspi.Accessible`; `:1.42` or `org.a11y.Bus`
- `struct Message { kind, flags, serial, path, interface, member, error_name, reply_serial, destination, sender, signature, body }`: A message: `kind` a `MessageKind` (`Call`, `Return`, `Error`, `Signal`), the header fields (`""` or `0` where absent), the body's values. `Eq`
- `m.reply(args)`, `m.error(name, text)`: The return or the error replying to the call `m`
- `m.arg(i)`, `m.expects_reply()`, `m.error_text()`: The `i`th value; whether a call waits for a reply (not `NO_REPLY_EXPECTED`); an error's text
- `encode(m) -> Result<[uint8], DbusError>`: The message's bytes, little-endian, its serial `m.serial` (not 0) and the body's signature. `Invalid` for what a bus would refuse: an invalid path or name, a field the kind needs missing, a value that doesn't fit its array's signature, a string with a NUL or that isn't UTF-8, more than 128 MiB
- `decode(b: [uint8]) -> Result<Message, DbusError>`: Exactly one message of either byte order. `Malformed` for anything else (below)
- `message_length(b) -> Result<int, DbusError>`: The length of the message `b` starts with, once its first 16 bytes are there (0 before)
- `marshal(vs: [Value])`, `unmarshal(sig, b, big: bool)`: A body's values alone, aligned from offset 0
- What a broken or hostile peer sends is an error, never a runtime error or a hang: every length read is checked against the bytes there and against the limits (`MAX_MESSAGE` 128 MiB, `MAX_ARRAY` 64 MiB, `MAX_DEPTH` 64 containers in a value, variants included); a signature is validated before it is used; padding must be zeros, a boolean 0 or 1, a string NUL-ended, UTF-8 and without a NUL, an object path valid; a message must fill its length exactly, its header fields have their types, and the fields its kind needs be there. The cases in `lib/std/dbus/cases.my` read GLib's bytes (`Gio.DBusMessage`, both byte orders) and pin this module's, which GLib reads back.
- `connect(address, timeout_ms = 25000)` (async): A `Bus`: the socket of `address` connected, `AUTH EXTERNAL` with the process's uid (`std.process.uid()`; without one the bus takes the socket's credentials), `BEGIN`, `Hello`, all within the timeout
- `session(timeout_ms)`, `system(timeout_ms)` (async): The session bus (`DBUS_SESSION_BUS_ADDRESS`, else `$XDG_RUNTIME_DIR/bus`) and the system bus (`DBUS_SYSTEM_BUS_ADDRESS`, else `/var/run/dbus/system_bus_socket`)
- `parse_address(s) -> Result<[BusAddress], DbusError>`, `session_address()`, `system_address()`: An address's sockets in order: `unix:path=…`, `unix:abstract=…` (a path starting with NUL, as std.net takes it), `;`-separated, `%`-escaped; other transports (`tcp:`, `autolaunch:`) are left out
- `bus.run()` (async): **The connection's task**: it reads every message and hands each reply to the call waiting for it, each signal to the subscriptions it matches, each method call to its object in a task of its own; run it beside the code that uses the bus (`async let conn = bus.run()`). `Ok` once `close` ended it; why it ended otherwise. It closes the socket
- `bus.close()` (async): Nothing more is read; the calls being answered are answered and what was sent goes out, then `run` returns. A handler may close its own connection
- `bus.unique_name()`, `bus.ended()` (async), `bus.dropped_signals()` (async): `:1.42`; why the connection ended, `None` while it runs; how many signals a full subscription dropped
- `enum DbusError { Address(str), Io(IoError), Auth(str), Malformed(str), Invalid(str), Remote(name, text), TimedOut, Closed, Unsupported(str) }`: `Eq`, `message()`, `name()` (a remote error's), `Format`
- `bus.call(destination, path, interface, member, args, timeout_ms = 25000)` (async): The reply's values; an error reply is `Remote(name, text)`, no reply in time `TimedOut`, the end of the connection `Closed`. The calling task waits suspended; nothing blocks a worker
- `bus.call_message(m, timeout_ms)`, `bus.send(m)` (async): A whole call and its reply message; any message sent without waiting (its serial)
- `bus.emit(path, interface, member, args)`, `bus.emit_properties_changed(path, interface, changed, invalidated)` (async): A signal; `org.freedesktop.DBus.Properties.PropertiesChanged`
- `rule()` and `.sender(s)`, `.path(p)`, `.path_namespace(p)`, `.interface(i)`, `.member(m)`, `.arg0(s)`; `r.text()`: A match rule (every field "" matches anything) and the bus's text of it, `type='signal',interface='…'`
- `bus.subscribe(r)` (async) → `Subscription`; `s.next()`, `s.next_timeout(ms)` (async); `bus.unsubscribe(s)`: The signals `r` matches (`AddMatch`), each subscription's own, also filtered here (a well-known sender followed to its owner); `next` gives `None` once the connection ends. A subscription holds 1024 signals not yet taken; past that it drops the next ones rather than hold up the connection
- `bus.request_name(name, flags = 0)` → `NameReply` (`PrimaryOwner`, `InQueue`, `Exists`, `AlreadyOwner`), `bus.release_name(name)` (async): `NAME_ALLOW_REPLACEMENT`, `NAME_REPLACE_EXISTING`, `NAME_DO_NOT_QUEUE`
- `bus.get_property`, `get_all_properties` (an `a{sv}`), `set_property`, `introspect`, `ping` (async): `org.freedesktop.DBus.Properties`, `Introspectable` and `Peer` of another peer
- `enum Reply { Return([Value]), Error(name, text) }`, `failed(text)`: Its answer: a method's results, a property's value (one), a `Set`'s nothing; an error (`failed` is `org.freedesktop.DBus.Error.Failed`)
- `bus.export(path, interfaces, handler)`, `bus.export_tree(prefix, interfaces, handler)` (async): The object at `path`, or at `prefix` and every path below it (one handler for a tree of elements, AT-SPI's `/org/a11y/atspi/accessible/<id>`: the handler reads the path from its request); exporting at a path again replaces it
- `ERROR_FAILED`, `ERROR_UNKNOWN_METHOD`, … , `PEER`, `INTROSPECTABLE`, `PROPERTIES`, `BUS_NAME`, `BUS_PATH`, `BUS_INTERFACE`, `DEFAULT_TIMEOUT_MS`: The standard names

## Toml

- Read one into a struct with `#derive(Toml)`, or into a document whose values you look up. All of TOML 1.0 is supported: every kind of string and number, dates and times, arrays, inline tables, tables and arrays of tables.
- `enum Toml { Str(str), Int(int64), Float(float64), Bool(bool), DateTime(TomlDateTime), Date(TomlDate), Time(TomlTime), Array([Toml]), Table([(str, Toml)]) }`: A TOML value. A table keeps its keys in the order they were defined; an array of tables is an `Array` of `Table`s; the document is a `Table`. `==` compares what they hold, a NaN equal to a NaN, so that a document read back equals itself
- `struct TomlDate { year: int32, month: int32, day: int32 }`: A local date, `1979-05-27`: the year 1 to 9999, the day within its month
- `struct TomlTime { hour: int32, minute: int32, second: int32, nanosecond: int32 }`: A local time, `07:32:00.5`: seconds 0 to 59, the fraction cut off after nine digits
- `struct TomlDateTime { date: TomlDate, time: TomlTime, offset: Option<int32> }`: A date-time: the offset from UTC in minutes (`Some(0)` for `Z`, `Some(-480)` for `-08:00`), `None` for a local one
- `enum TomlErrorKind { Syntax, MissingField, WrongType, OutOfRange, UnknownVariant }`: What is wrong, as `JsonErrorKind` says it ([[Language/Standard-library/Json]])
- `key_pos(d: TomlDoc, path: [str]) -> Option<TomlPos>`: Where the key of the key path is (`["dependencies", "geo", "path"]`, also inside an inline table; of a dotted key `geo.path`, the part that names it); for a table, its header (the one that opened it, else the first header or dotted key that implied it); inside an array of tables, the last element's
- `struct TomlPos { line: int32, col: int32, end_line: int32, end_col: int32 }`: From `line`:`col` to just before `end_line`:`end_col`, counted like `TomlError`'s position
- `to_string(doc: Toml) -> str`: The TOML text of the document, a table ([Writing]); a value that isn't a table as `inline_string` writes it
- `inline_string(v: Toml) -> str`: The value on one line, as it stands right of `=`: `"text"`, `'C:\dir'`, `42`, `0.1`, `-inf`, `true`, `1979-05-27T07:32:00Z`, `["a", 1]`, `{ x = 1 }`
- What the parser holds a document to is TOML 1.0's grammar and its rules on tables, as `tomllib` keeps them:
- **Keys** are bare (`A`–`Z`, `a`–`z`, `0`–`9`, `_`, `-`), basic or literal strings, and may be dotted, `site."google.com" = true`, with white space around the dots. A key is defined once in its table (`'a' is defined twice`). A dotted key defines the tables on its way; those can take more dotted keys in the same section, and a header may open a sub-table of one (`[fruit.apple.texture]` after `apple.color = …`), but not the table itself (`table 'fruit.apple' is defined by dotted keys already`), and a later section can't add to it with dotted keys.
- **Tables:** `[a.b]` creates `a` if it must, and opens `b`; a table is opened by a header once (`table 'a' is defined twice`), and `[a]` may still come after `[a.b]`. `[[a]]` adds a table to the array of tables `a`; the headers and keys after it go to that last element (`[a.b]` is a table of it). An inline table, `{ x = 1, y.z = 2 }`, is complete: nothing adds to it later, as nothing adds to an array (`'a' is not a table that can be extended`).
- **Integers** are `int64`: decimal, with `+` or `-`, no leading zeros; `0x`, `0o`, `0b` without a sign; `_` between two digits. One beyond `int64` is `integer out of range`, which TOML asks of a parser that can't hold it (`tomllib` reads it as a big integer).
- **Floats** are the correctly rounded `float64` (`std.num.parse_float`): an integer part, then a fraction, an exponent or both (`1e06`, `6.626e-34`, `1_000.5`), or `inf` and `nan` with a sign or none. Too large a number is infinite, as `tomllib` reads it.
- **Dates and times** are RFC 3339's with TOML's freedoms: `T`, `t` or a space between the date and the time, `Z` or `z`, seconds required (TOML 1.0), any number of digits in the fraction (nine kept). A date that isn't one is an error that says why: `the day must be 01 to 28 in 2023-02`, `the second must be 00 to 59` (no leap second, as `tomllib` and [[Language/Standard-library/Time]] have none), `the year must be 0001 to 9999`.
- **Arrays** hold any values, of mixed types, over several lines with comments and a trailing comma.
- **Why dates and times are structs of their fields.** A program that reads a date wants its year, a time its hour; `==` should say that `1979-05-27 07:32:00Z` and `1979-05-27T07:32:00+00:00` are the same date-time, as TOML says; and the writer can always write a value from its fields, so `parse(to_string(doc)) == doc` holds without the original text. Three variants, not one with optional parts or four: a date-time always has a date and a time, and whether it is local is its `offset`; a lone date or time is its own struct. What the fields lose is the spelling: `.500` is written `.5`, `-00:00` and `+00:00` as `Z`, a space as `T`. The structs are std.data.toml's own rather than `std.time.DateTime`, which is UTC only and would make every program that imports std.data.toml (the compiler among them) import std.time.
- `to_string` writes a document so that `parse` reads it back as the same value, the keys in the same order: `parse(to_string(doc)) == doc` for every `doc` that `parse` gives. A table's key/value pairs come under its header, one a line, then its tables under headers of their own (`[dependencies.geo]`) and its arrays of tables as `[[bin]]` sections, one an element, a blank line before each. A header ends the table above it, so a table that comes before a key/value pair of its table is written inline (`point = { x = 1 }`), which keeps the order; a table that holds only tables gets no header of its own (`[git.color]` without a `[git]` first).
- **Keys** are bare when they can be, else basic strings; the writer writes no dotted keys.
- **Strings** are basic strings, `"…"`, with `\"`, `\\`, `\b`, `\t`, `\n`, `\f`, `\r` and `\u00XX` for the other control characters; a string with a `"` or a `\` that needs no other escape is a literal string, `'…'`, which reads better (`'C:\dir'`). No multi-line strings: a line break is `\n`. A string's bytes are written as they are, so one that isn't UTF-8 makes a text that isn't TOML.
- **Integers** are decimal; **floats** in their shortest form that reads back (`0.1`, `1e+16`, `-0.0`, `inf`, `nan`); **booleans** `true` and `false`; **dates and times** as RFC 3339 writes them, `1979-05-27T07:32:00.5-08:00`, `Z` for a zero offset, the fraction as long as it needs; **arrays** inline, `[a, b]`, unless every element is a table.
- A `Toml` value `parse` never gives, a table with a key twice, is written twice, which TOML refuses.
- `trait ToToml { fun to_toml(self) -> Toml }`: A value's TOML form. Writing never fails
- `encode<T: ToToml>(v: T) -> Result<str, TomlError>`: `to_string(v.to_toml())`, or a `WrongType` error when that isn't a table, as a document must be (a number, a list, a variant without payload)
- `wrong_type(expected: str, found: Toml) -> TomlError`: For an impl written by hand: `expected a version, found the integer 3` at the value
- What the derive writes, as `#derive(Json)` does but for what TOML lacks:
- **A struct** is a table of its fields, named as they are written, in their order (as a document, its tables and arrays of tables come under headers, the rest as key/value pairs). An `Option` field is left out when it is `None` and reads back as `None` when absent. Any other field must be there; keys the struct has no field for are ignored.
- **TOML has no null**, so an `Option` is a struct's field and nothing else: an `Option` in a list, a map, an enum's payload or another `Option` has no TOML form, and the derive refuses it, `cannot derive Toml for struct 'Row': field 'cells' has type '[Option<int32>]', which isn't ToToml and FromToml (TOML has no null: an 'Option' can only be a struct's field, left out when 'None')`. There is no `impl ToToml for Option<T>`.
- **An enum** is externally tagged, as in JSON: a variant without payload is its name, `"Off"`; one with one payload a table of one key, `{ Every = 15 }`; one with more a table whose key holds the array of them, `{ Window = [9, 17] }` (TOML 1.0's arrays may mix types). So a variant with a payload is a table, and `encode` makes a document of it (`Every = 15`); a variant without one is a string, which no document is, and `encode` refuses it (`$: expected a table for a TOML document, found a string`), as `encode` of a number or a list. Inside a document every variant has its place.
- `int8` … `int64`, `uint8` … `uint32`: an integer: an integer in the type's range (`128` for an `int8` is `OutOfRange`); a float is `WrongType`, as TOML keeps the two apart
- `uint64`: an integer; above `int64`'s range, which is TOML's, the nearest float: a value that isn't a float64 (not a multiple of 2048 there) comes back as that float's: the same, or a whole float from 2^63 up to below 2^64. An integer beyond `int64` in the text is `integer out of range`
- `bool`, `str`: `true`/`false`, a string: the same
- `char`: a string of the one character: a string of exactly one character
- `[T]`: an array: an array, each item's index in an error's path
- **Errors and paths** are std.data.json's: `$` the whole value, `.name` a member, `[2]` an element of an array (of tables too), `["a b"]` a key that isn't a name; `{e}` writes `$.servers[0].port: 70000 is out of range for uint16`. A text that isn't TOML is a `Syntax` error with its line and column and no path. An impl by hand writes both impls with the helpers above, as std.data.json's page shows for JSON.

## Yaml

- `enum Yaml { Null, Bool(bool), Int(int64), Float(float64), Str(str), List([Yaml]), Map([(str, Yaml)]) }`: A map keeps its entries in order; its keys are the text of scalars (`1: a` has the key "1"). `#derive(Eq)`
- `parse(text: str) -> Result<Yaml, YamlError>`: The one document of `text`, below; an empty one is `Null`
- `to_string(v: Yaml) -> str`: `v` in block style, below
- `resolve(text: str) -> Yaml`: A plain scalar's value by the core schema, below
- `v.as_int()`, `v.as_float()`, `v.as_str()`, `v.as_bool()`, `v.as_list()`, `v.as_map()`: Typed getters, as `Json`'s: `as_float` takes an `Int` too, `as_map` gives the entries in order
- `struct YamlError { kind: YamlErrorKind, line: int, col: int }`: What is wrong and where, below
- Block mappings (`key: value`) and sequences (`- item`), nested by indentation, a sequence also at its key's indentation, and compact forms (`- - a`, `- key: v`).
- Flow sequences `[a, b]` and mappings `{a: 1, b}`, over several lines, with a trailing comma; `[k: v]` is a list holding a map of one entry.
- Plain scalars over several lines, single-quoted (`''` is a quote) and double-quoted scalars with every escape of YAML 1.2 (`\n`, `\t`, `\xXX`, `\uXXXX`, `\UXXXXXXXX`, `\N`, `\_`, `\L`, `\P`, a `\` at a line's end, …). Lines fold as YAML folds them: a line break is a space, an empty line a line feed.
- Literal `|` and folded `>` block scalars with an indentation digit and the chomping indicators `-` (strip) and `+` (keep). Without a digit the first line with content sets the indentation; a scalar with no such line (`a: |`, then a line of spaces, then `b: 1`) takes the longest of its empty lines', so it is empty (`""`, or `"\n"` kept), as YAML 1.2 (8.1.1.1) and PyYAML read it.
- Comments, a leading `---`, a trailing `...` (repeated or not), a byte order mark, an empty key (`: v`), and LF, CRLF or CR line ends.
- Not supported, each with an error of its own: anchors (`&a`), aliases (`*a`), tags (`!t`, `!!str`), directives (`%YAML`), explicit keys (`? k`), a list or map as a key (`[a]: b`), and a second document. A key given twice in one map is an error too; `1: a` and `"1": b` are the same key. Collections can be nested 100 levels deep.
- A plain scalar (unquoted, not a block scalar) is resolved by YAML 1.2's core schema; a quoted or block scalar is always a `Str`.
- `[-+]?[0-9]+`: `Int`, or a `Float` outside int64, as in `std.data.json`
- `[-+]?(\.[0-9]+\|[0-9]+(\.[0-9]*)?)([eE][-+]?[0-9]+)?`, `[-+]?.inf`, `.nan` (also `.Inf`, `.INF`, `.NaN`, `.NAN`): `Float`
- `parse(to_string(v))` gives `v` back, but NaN, which isn't equal to itself, and a map with a repeated key (which only `from_json` can make), which `parse` refuses. A string must be UTF-8 for other parsers to read it.
- `Anchor`, `Alias`, `Tag`, `Directive`: `&a`, `*a`, `!t` or `%YAML`, which the subset leaves out
- `ComplexKey`: A flow sequence or mapping used as a key
- `Tab`: A tab where indentation must be spaces
- `Indentation`: A line indented where its block doesn't allow it
- `MultilineKey`: An implicit key over more than one line
- `DuplicateKey`: A key the mapping already has (at the second)
- `UnclosedQuote`, `UnclosedFlow`: A quoted scalar or a flow collection without its end (at its start)
- `MissingComma`: Something other than `,` or the closing bracket after an entry of a flow collection
- `BlockScalarHeader`: Something other than an indentation digit, a chomping indicator and a comment after `\|` or `>`
- `Unexpected`: A character that can't start or continue anything where it is
- `OutOfRange`: A value `0o…` or `0x…` outside int64's range, `mask: 0xFFFFFFFFFFFFFFFF`

## Xml

- It checks that the document is well-formed. It doesn't read DTDs, and it treats a namespace prefix as part of the name: `svg:rect` is simply a name.
- Everything of XML 1.0 (fifth edition) but the DTD: elements, attributes, text, CDATA sections, comments, processing instructions and the XML declaration. The parser checks the well-formedness constraints that don't need a DTD:
- Elements nest, an end tag names the open element, and there is one root element, with only comments, processing instructions and whitespace around it.
- A tag doesn't give an attribute twice, and needs whitespace between attributes. A value is quoted and holds no `<`.
- Names are XML's (fifth edition): a letter, `_` or `:` first, in any script.
- A reference is to a character XML allows (`&#65;`, `&#x20AC;`) or to one of the five predefined entities, `&lt;` `&gt;` `&amp;` `&apos;` `&quot;`. Any other is an error.
- Every character is one XML allows: no control characters but tab, LF and CR, no U+FFFE or U+FFFF, no lone surrogates, and the bytes are well-formed UTF-8.
- A comment holds no `--`, text holds no `]]>`, a processing instruction isn't named `xml` in any case, and the declaration stands at the very start, with a version `1.` and digits, then optionally an encoding and `standalone="yes"` or `"no"`, in that order.
- What XML asks of a processor before it parses is done too: CRLF and a lone CR become LF everywhere (2.11), and in an attribute value a literal tab, LF or CR becomes a space (3.3.3; a `&#10;` stays a line end). An attribute's value is normalized no further, as without a DTD every attribute is CDATA.
- **The DOCTYPE** is read and skipped: its name, its external id and its internal subset, whose declarations are scanned to their `>` (quotes, comments and processing instructions included) but not used. So no entity is declared, no attribute has a default, and a reference to an entity the subset declares is an `UndefinedEntity` error. A DTD may come later.
- **Namespaces** aren't processed: a prefix stays part of the name (`svg:rect`), and `xmlns` attributes are attributes.
- `parse(text: str) -> Result<Element, XmlError>`: The root element. The declaration, the DOCTYPE and what stands outside the root are dropped
- `enum Node { Element(Element), Text(str), Comment(str), Pi(str, str) }`: A piece of content; `Pi` holds the target and the data
- `struct Document { declaration: Option<Declaration>, doctype: Option<str>, prolog: [Node], root: Element, epilog: [Node] }`: `doctype` is what stands between `<!DOCTYPE` and its `>`, trimmed; `prolog` and `epilog` hold the comments and processing instructions before and after the root
- `struct Declaration { version: str, encoding: str, standalone: str }`: The declaration's values; `encoding` and `standalone` are `""` when it doesn't give them
- `e.text() -> str`: The text inside, its descendants' included, in order (Python's `itertext`, joined)
- Text holds the characters with the references replaced. A CDATA section is text: the tree joins it with the text around it, so no two `Text` nodes follow each other and an empty CDATA section is no node. Whitespace between elements is text too, as in Python's `ElementTree`; `pretty` drops it when it writes. Comments and processing instructions inside the root stay in the tree.
- `reader(text)` is an `XmlReader` at the start of a text; `r.read_event()` gives the next `Event`, or the error at the first place the text isn't well-formed. It is a value: keep it in a `var`. It is also an `Iterator<Result<Event, XmlError>>`, which ends before `Eof` and after an error (`for ev in xml.reader(text) { … }`). `parse` builds its tree from these events.
- `Doctype(str)`: The DOCTYPE, as `Document.doctype` holds it
- `Start(str, [(str, str)])`: A start tag: the name and the attributes. An empty element `<a/>` gives a `Start` and an `End`
- `Text(str)`: Character data, the references replaced; whitespace outside the root gives none
- `Comment(str)`, `Pi(str, str)`: A comment, a processing instruction (target and data)
- `Eof`: The end, after the root; it comes again if asked for
- `stream_reader(r)` reads from a stream, such as a `File`, in pieces, so the document needn't fit into memory. It is an `XmlStreamReader<R>` with the same `read_event` and the same iterator. A long text may come as several `Text` events. An error is given when the stream has ended. If the stream itself fails, the error is of kind `Io`, and `r.io_error()` gives the cause; you may call `read_event` again to go on.
- `pretty(e: Element, indent: int = 2) -> str`: The same with each child on a line of its own, indented by `indent` more spaces a level (with 0 or less, not indented)
- `escape_text(s: str) -> str`: `s` as element text: `&`, `<` and `>` as references, a CR as `&#13;`
- `escape_attr(s: str) -> str`: `s` as an attribute value in double quotes: `&`, `<`, `>` and `"` as references, a tab, LF and CR as `&#9;`, `&#10;` and `&#13;`
- Attributes are written in double quotes, in their order, and an element without content as `<a/>`. A CR in text and a tab, LF or CR in a value are written as references because a parser would turn them into LF and spaces; so what `to_string` writes, `parse` reads back as the same tree, which the burn test checks for every document it reads. `pretty` writes an element that holds text other than whitespace as `to_string` does, so its text stays as it is (mixed content isn't indented); in the others it drops the whitespace-only text and puts each child on its own line. Names, comments and processing instructions are written as they are: a comment holding `--`, data holding `?>` or a name that isn't one gives text that doesn't parse.
- `UnexpectedEnd`: The text ends inside markup or with an element still open (the position is the end)
- `Expected(str)`: Something else stands where the text says: `'='`, `'>'`, `"a quote"`, `"whitespace"`, …
- `InvalidName`: A name expected: a tag's, an attribute's, a processing instruction's
- `DuplicateAttribute`: An attribute given twice (at the second)
- `InvalidReference`: A `&` that doesn't start a reference, or a character reference to a character XML doesn't allow (`&#0;`)
- `UndefinedEntity`: A reference to an entity other than the five predefined ones
- `MisplacedDeclaration`: An XML declaration after the start, or a processing instruction named `xml` in another case
- `InvalidDeclaration`: A declaration without a version, with a malformed value or with its parts out of order
- `UnsupportedEncoding`: An encoding other than UTF-8, US-ASCII and ISO-8859-1, or UTF-16
- `MisplacedMarkup`: A DOCTYPE after the start or a second one, or CDATA outside the root

## Csv

- `parse` gives rows of fields, `parse_records` uses the first row as names, and `stream_reader` reads a big file row by row.
- `parse_with(text: str, delim: char) -> Result<[[str]], CsvError>`: The same with another delimiter, such as `'\t'` or `';'`
- `parse_records(text: str) -> Result<[[str: str]], CsvError>`: The records after the first, each a map from the first record's names to its fields, in the header's order; empty for an empty text or one with only the header
- The dialect is RFC 4180's, and where the RFC leaves a choice, Go's `encoding/csv` and Python's `csv` with `strict=True` decide it:
- A record is a line of fields split by the delimiter. It ends at CRLF, LF or a lone CR, or at the end of the text. A blank line is no record, and no line end is needed at the end.
- A field that starts with `"` is quoted. It ends at the next lone `"`, and `""` inside it stands for one `"`. It may hold delimiters and line ends, which stay as written (a CRLF inside quotes stays a CRLF). After its closing quote comes a delimiter, a line end or the end of the text.
- Spaces are part of a field, quoted or not. `parse` takes records with different numbers of fields; `parse_records` doesn't.
- The delimiter must be an ASCII character and neither `"` nor a line end: another one is a runtime error, since it is the program's mistake and not the text's.
- `stream_reader_with<R: Read>(r: R, delim: char) -> CsvStreamReader<R>`: The same with another delimiter, as for `parse_with`
- `io_error(self) -> Option<IoError>`: Why the stream failed, after an `Io` error
- `next(var self) -> Option<Result<[str], CsvError>>`: The `Iterator`'s: `Some(Ok(record))` for each, `Some(Err(e))` once if the text is broken or the stream fails, then `None`
- It gives the same records and errors as `parse_with`. After an error it gives nothing more.
- `AfterQuote`: Something other than a delimiter or a line end after a quoted field's closing `"`: `a delimiter or a line end expected after '"'`
- `FieldCount`: `parse_records`: a record with more fields than the header (at the first extra field) or fewer (at the end of the record): `a record with another number of fields than the header`
- `DuplicateName`: `parse_records`: a name the header has twice (at the second): `a name the header has twice`
- `Io`: A stream reader's stream failed (at the end of what it read); `io_error()` gives the cause: `the stream failed`
- `write(rows: [[str]]) -> str`: The records as CSV text, each ended by CRLF
- A field is quoted only when it must be: when it holds the delimiter, a `"` or a line end, or when it is the only field of its record and empty, since a blank line would be no record. A `"` inside is doubled. `parse` reads back what `write` writes, but for a record without fields, which is a blank line.

## Ini

- INI has no standard. This module reads the common dialect, close to Python's `configparser` without its interpolation, its continuation lines and its lower-casing of keys. Each line, trimmed of ASCII whitespace, is one of these:
- a section header, `[name]`: the name is what is between the brackets, trimmed, and must not be empty;
- a key and its value, split at the first `=` or `:`, both trimmed: `port = 8080` and `port: 8080` are the same, and `url = a=b` gives the key `url` the value `a=b`.
- `new() -> Ini`: A document without sections or keys
- `struct Ini`: The sections, each a map from its keys to their values; use the methods below
- `BadSection`: A line that starts with `[` but doesn't end with `]`, or a header without a name
- `NoSeparator`: A line that is none of the four kinds above
- `EmptyKey`: A `=` or `:` with no key before it
- `write(doc: Ini) -> str` writes the keys of "" first, then each section after a blank line, its header and its keys, every key as `key = value` on a line of its own. `parse` reads back what it writes, but for what the dialect can't hold: a name or a value with a line end or with spaces at an end, a key that holds `=` or `:` or starts with `[`, `;` or `#`, or a section name "". `set` doesn't check them.

## Url

- `percent_encode(s: str, safe: str = "") -> str`: `s` with every byte that is neither unreserved nor one of `safe`'s written `%XX`, in upper-case hex
- `percent_decode(s: str) -> Result<str, UrlError>`: `s` with every `%XX` replaced by its byte, in either case; a `+` stays a `+`
- `query_encode(pairs: [(str, str)]) -> str`: `key=value` pairs joined by `&`, each part form-encoded: a space as `+`, every other byte but the unreserved ones as `%XX`
- `query_decode(s: str) -> Result<[(str, str)], UrlError>`: The pairs between the `&`s, empty pieces skipped, each split at its first `=` (the value is "" without one), `+` read as a space and `%XX` decoded
- The unreserved bytes are RFC 3986's: the ASCII letters and digits, `-`, `.`, `_` and `~`. They never need encoding; every other byte is encoded, the bytes of a UTF-8 character one by one (`é` is `%C3%A9`). Decoding gives the bytes as they are, UTF-8 or not, since strings are bytes.
- `user_info: Option<str>`: What comes before `@` in the authority; `None` without an `@`
- `host: Option<str>`: The host, an IPv6 address without its brackets; `None` without an authority (`mailto:a@b.c`), `Some("")` for an empty one (`file:///etc/hosts`)
- `port: Option<int>`: The port, 0 to 65535, written without a leading zero; `None` without one
- `query: Option<str>`: After `?`, up to `#`; `None` without a `?`. `query_decode` reads a form's pairs from it
- A host in brackets is an IPv6 address (with a dotted IPv4 address as its last 32 bits allowed, `::ffff:192.0.2.128`) or RFC 3986's `IPvFuture` (`v7.fe80::a+en1`); zone identifiers aren't read. `to_str` puts a host with a `:` in brackets, so an `IPvFuture` host without a `:` loses them.
- `ftp://ftp.is.co.za/rfc/rfc1808.txt`: `ftp`: `ftp.is.co.za`: `/rfc/rfc1808.txt`
- `ldap://[2001:db8::7]/c=GB?objectClass?one`: `ldap`: `2001:db8::7`: `/c=GB`: `objectClass?one`
- `telnet://192.0.2.16:80/`: `telnet`: `192.0.2.16`: 80: `/`
- `urn:oasis:names:specification:docbook:dtd:xml:4.1.2`: `urn`: `oasis:names:…:4.1.2`
- `foo://example.com:8042/over/there?name=ferret#nose`: `foo`: `example.com`: 8042: `/over/there`: `name=ferret`: `nose`
- `resolve(base: str, reference: str) -> Result<str, UrlError>`: The reference resolved against the URL `base`: the URL a link (or a redirect's `Location`) in a document from `base` points to. The error is `parse`'s, of either text
- `Url.resolve(self, r: Url) -> Url`: The same on parsed URLs, `self` the base
- It is RFC 3986's algorithm (section 5.2), strict: a reference with a scheme is absolute (`http:g` stays `http:g`); one with an authority takes only the base's scheme; an empty path keeps the base's path, and its query unless the reference has one; a path that starts with `/` replaces the base's, any other goes after the base's last `/`. The dot segments are then removed (section 5.2.4): each `.`, and each `..` with the segment before it, never above the root. The fragment is always the reference's. The time is linear in the length of the texts. [[Language/Standard-library/Http]]'s client resolves its redirects so.
- `BadPercent(int)`: A `%` without two hex digits after it
- `BadHost(int)`: A host in brackets that has no `]`, isn't an IP literal, or is followed by something other than a port
- `BadPort(int)`: A port that isn't decimal digits, or is past 65535

## Regex

- The search is fast for every pattern and text. In exchange, two features of some other languages are missing: backreferences (`\1` inside a pattern) and lookaround (`(?=…)`).
- `escape(s: str) -> str`: `s` with every byte that means something in a pattern escaped: a pattern that matches `s` itself
- `struct Match { start: int, end: int, text: str }`: A match: its byte offsets in the text, and its text
- `is_match(s: str) -> bool`: Whether `s` has a match
- `find_at(s: str, start: int) -> Option<Match>`: The first match that starts at `start` or later; the text before `start` still counts for `^` and `\b`
- `find_all(s: str) -> [Match]`: Every match, left to right, none overlapping the one before
- `replace(s: str, with: str) -> str`: `s` with its first match replaced by `with`, expanded (below)
- `replacen(s: str, with: str, limit: int) -> str`: `s` with its first `limit` matches replaced, every one for -1: `replace` is `replacen(s, with, 1)`, `replace_all` is `replacen(s, with, -1)`
- `split(s: str) -> [str]`: The pieces between the matches: `n` matches give `n + 1` pieces, empty ones included, as `str.split` gives them
- `get(i: int) -> Option<Match>`: Group `i`'s match, `None` if it didn't take part in the match or doesn't exist; group 0 is the whole match
- `text(i: int) -> str`: Group `i`'s text, `""` if it didn't take part
- `a`, `\.`, `\\`: The byte itself; a `\` before any ASCII punctuation (or a space) makes it literal
- `\x41`, `\x{41}`, `\101`: A byte in hexadecimal or octal (`\0` and up to three octal digits; `\1` alone would be a backreference, and is an error)
- `.`: Any byte but `\n`; any byte with the `s` flag
- `[abc]`, `[a-z]`, `[^a-z]`: A byte of the class, or not of it. A `]` first in a class is literal, and so is a `-` first or last
- `\d \w \s`: `[0-9]`, `[0-9A-Za-z_]`, `[\t\n\f\r ]` (RE2's `\s`, without `\v`); `\D \W \S` the bytes outside them. They work in classes too: `[\d.]`
- `^`, `$`: The start and the end of the text; of a line too with the `m` flag (`$` before a `\n`). Without `m`, `$` doesn't match before a final `\n`, unlike Python's
- `\b`, `\B`: A boundary between a word byte (`\w`) and another byte or an end of the text, and a position that isn't one
- `(re)`, `(?P<name>re)`, `(?<name>re)`: A group, numbered from 1 by its `(`; a named one, whose name is letters, digits and `_`
- `x{n}`, `x{n,}`, `x{n,m}`: Exactly `n`, at least `n`, from `n` to `m` (counts up to 1000). A `{` that doesn't start a count is literal: `a{,3}`
- `x*?`, `x+?`, `x??`, `x{n,m}?`: The same, as few as possible
- `(?i)`, `(?m)`, `(?s)`, `(?U)`: Flags for the rest of the group: ASCII case folding, multi-line `^` and `$`, `.` matching `\n`, and lazy repetitions by default (`x*?` greedy). `(?i-s)` sets one and clears another; `(?i:re)` sets them for `re` only
- Two repetitions in a row (`a**`, `x{2}{3}`) are an error, as in Go; write `(?:a*)*`.
- A search finds the leftmost-first match, as RE2, Go, Rust and Perl do: the match that starts first, and among those starting there the one an alternative or a repetition prefers. `a|ab` finds `a` in `ab`, `a+` takes as much as it can and `a+?` as little. A group inside a repetition holds its last iteration, and one that didn't take part in the match is `None`. The cases of RE2's own search tests give the same matches and groups here (below).
- `find_all` takes Go's and Rust's rule for empty matches: an empty match right after a match doesn't count, so `a*` on `baaac` finds 0-0, 1-4 and 5-5. After an empty match the next search starts a character on, a whole UTF-8 sequence. `split` gives the pieces around what `find_all` finds.
- In the replacement of `replace` and `replace_all`, `$1` or `${1}` is group 1's text, `$name` or `${name}` a named group's, and `$$` a `$`. A name is the longest run of letters, digits and `_`, so `$1x` names a group `1x`; write `${1}x`. A group that doesn't exist or didn't take part gives nothing, and a `$` that starts no name stays as it is.
- A class and `.` match one byte. `.` on `é`, two bytes in UTF-8, matches half of it: `a.b` doesn't match `aéb`, `a..b` does. A class can't hold a non-ASCII character (`[é]` is the error `NonAsciiInClass`), but bytes: `[\x80-\xff]+` matches runs of non-ASCII characters.
- A non-ASCII character in a pattern outside a class is the sequence of its bytes, repeated as one: `é+` matches `éé`.
- Case folding, `\w`, `\b` and the POSIX classes are ASCII.
- `compile` gives one of these for a pattern that doesn't compile.
- `struct RegexError { kind: ErrorKind, pos: int }`: The reason, and the byte offset in the pattern of the construct at fault. `e.message()` is the reason in words, and `f"{e}"` gives `missing closing ) at 1`
- `enum ErrorKind`: `MissingParen`, `UnexpectedParen`, `MissingBracket`, `InvalidEscape`, `InvalidClassRange`, `InvalidPosixClass`, `NonAsciiInClass`, `MissingRepeatArgument`, `InvalidNestedRepeat` (`a**`), `InvalidRepeatCount` (above 1000, or `{3,2}`), `InvalidGroup` (lookaround, `(?P=n)`), `InvalidGroupName`, `DuplicateGroupName`, `InvalidFlags`, `NestingTooDeep` (groups more than 100 deep), `TooLarge` (a program of more than 100,000 instructions, `((a{1000}){1000})`)
- **`compile` gives a `Result`**, because a pattern can be wrong. Compile once, outside the loop.
- **A dot in a name** must be escaped: `example\\.org`.
- **Positions are bytes**, ready for `text[m.start:m.end]`.

## Encoding

- `hex_encode(b: [uint8]) -> str`: Two lower-case hex digits a byte
- `hex_decode(s: str) -> Result<[uint8], EncodingError>`: The bytes of hex digits in either case; an odd number of them is `BadLength`
- `base64_encode(b: [uint8]) -> str`: Standard Base64 (`+` and `/`), padded with `=` to a multiple of four
- `base64_url_encode(b: [uint8], pad: bool = true) -> str`: URL-safe Base64 (`-` and `_`), without the padding if `pad` is false
- `base64_decode(s: str) -> Result<[uint8], EncodingError>`: The bytes of standard Base64; the padding is required
- `base64_url_decode(s: str) -> Result<[uint8], EncodingError>`: The bytes of URL-safe Base64, padded or not
- Decoding is strict, so a text decodes only if it is what encoding gives. Every byte must be of the alphabet: no line breaks, no spaces, no mix of the two alphabets. A padding must be complete (`Zg==`, not `Zg=`) and only at the end. The bits the last character leaves over must be zero: `Zh==` is an error, though it would give the same byte as `Zg==`.
- `BadLength(int)`: A length no encoding gives: an odd number of hex digits, or Base64 with one character after the last group of four. The position is the length
- `BadPadding(int)`: A padding that is missing (in `base64_decode`), short, superfluous or inside the text; the position is where it starts or should start
- `TrailingBits(int)`: The last character's unused bits aren't zero

## Uuid

- `v7() -> Uuid`: A UUID of the time now, version 7: the wall clock's Unix time in milliseconds (`time.now_utc()`) and 74 bits of the system's entropy. A clock before 1970 is a failure
- `generator(rng: random.Rng) -> Generator`: A source of UUIDs whose random bits come from `rng`: `generator(random.seeded(1))` makes the same UUIDs on every run
- `parse(s: str) -> Result<Uuid, UuidError>`: The UUID in the text `s`, in the canonical form, the hex digits in either case. Braces, a `urn:uuid:` and the form without hyphens are errors
- `from_bytes(b: [uint8]) -> Result<Uuid, UuidError>`: The UUID of the 16 bytes `b`, in the order `u.bytes()` gives them
- `nil() -> Uuid`, `max() -> Uuid`: The UUID of every bit 0, of every bit 1
- `g.v4() -> Uuid`: A version 4 UUID of two numbers of the generator's `Rng`. Needs a `var` place
- `g.v7(unix_ms: int64) -> Uuid`: A version 7 UUID of the time `unix_ms` and two numbers of the generator's `Rng`. A time outside 0 to 2^48 - 1 (the year 10889) is a failure. Needs a `var` place
- `u.to_str() -> str`: The canonical text, 8-4-4-4-12 lowercase hex digits; `print(u)` and `f"{u}"` write it too (`Format`; the spec is ignored)
- `u.bytes() -> [uint8]`: The 16 bytes, in the order of the text
- `u.version() -> int`: The version: 4, 7, or another for a UUID that was read (0 for the nil UUID, 15 for the max one)
- `u.unix_ms() -> Option<int64>`: The Unix time in milliseconds of a version 7 UUID; `None` for another version
- A `Generator` is a value, as its `Rng` is: keep it in a `var` or a struct field, as [[Language/Standard-library/Random]] says. Its v7 takes the time from its caller, so a test can fix it; `time.now_utc()` gives the time now.

## Bytes

- Work with raw bytes. The first part turns text into bytes and back. The [second part] reads and writes binary formats: numbers of two, four or eight bytes in either order ([ByteReader], [ByteWriter]), and single bits ([bit readers], [bit writers]).
- `encode_char(c: char) -> [uint8]`: The one to four UTF-8 bytes of `c`
- `decode_char(b: [uint8], at: int) -> Option<(char, int)>`: The character that starts at `b[at]` and its length in bytes; `None` if none starts there or `at` is outside `b`
- Every read gives an `Option`: `None` when the data is too short, and then nothing is read (the position stays where it was). So a decoder of untrusted input can't end in a runtime error by reading too far, and turns each `None` into its own error: `let Some(w) = r.u32_be() else { return Err(ImageError.Truncated) }`, or `?` in a function that returns an `Option`. Parameters are immutable, so a decoder keeps its reader in a field of its own struct and reads in `var self` methods (`self.r.u16_be()`).
- `ByteReader { data: [uint8], pos: int }` reads `data` from `pos` on. `pos` is public and may be set by hand; outside `0..data.len()` nothing can be read. `be` is big-endian, the most significant byte first (PNG, JPEG, TIFF's "MM", fonts), `le` little-endian (BMP, GIF, TIFF's "II", RIFF).
- `reader(data: [uint8]) -> ByteReader`: A reader at position 0
- `r.remaining() -> int`: The bytes left: `data.len() - pos`, or 0 at the end or with `pos` outside the data
- `r.has(n: int) -> bool`: Whether `n` more bytes can be read; `false` for `n < 0`
- `r.seek(p: int) -> bool`: To position `p`, from 0 to `data.len()` (the end); `false`, and nothing changed, outside that
- `r.skip(n: int) -> bool`: `n` bytes on, or back for a negative `n`; `false`, and nothing changed, if that leaves `0..data.len()`
- `r.take_rest() -> [uint8]`: All the bytes left (a copy); the position is then the end
- `r.eat(sig: [uint8]) -> bool`: Whether the next bytes are `sig` (a signature, a tag); if so they are read, else nothing is
- `r.u8() -> Option<uint8>`, `r.i8() -> Option<int8>`: The next byte, unsigned or two's complement
- `r.u16_be()`, `r.u16_le() -> Option<uint16>`: Two bytes
- `r.i16_be()`, `r.i16_le() -> Option<int16>`: Two bytes, two's complement
- `r.u24_be()`, `r.u24_le() -> Option<uint32>`: Three bytes (OpenType's `uint24`), in the low 24 bits
- `r.u32_be()`, `r.u32_le() -> Option<uint32>`: Four bytes
- `r.i32_be()`, `r.i32_le() -> Option<int32>`: Four bytes, two's complement
- `r.u64_be()`, `r.u64_le() -> Option<uint64>`: Eight bytes
- `r.i64_be()`, `r.i64_le() -> Option<int64>`: Eight bytes, two's complement
- `r.f32_be()`, `r.f32_le() -> Option<float32>`: Four bytes as an IEEE 754 single (std.float's `from_bits32`)
- `r.f64_be()`, `r.f64_le() -> Option<float64>`: Eight bytes as an IEEE 754 double (`from_bits`)
- A `uint32` length turns negative as an `int` past 2^31 - 1 (`len as int`), and `take` and `skip` refuse a negative count, so `r.take(len as int)` is safe as it is.
- `ByteWriter { out: [uint8] }` appends to `out`. The `put_` methods take the value in the type the reader gives back (`put_u24_*` writes the low 24 bits of a `uint32`).
- `w.len() -> int`: The bytes written so far: where the next one goes
- `w.put_u8(v: uint8)`, `w.put_i8(v: int8)`: One byte
- `w.put_u16_be(v: uint16)`, `put_u16_le`, `put_i16_be(v: int16)`, `put_i16_le`: Two bytes
- `w.put_u24_be(v: uint32)`, `put_u24_le`: The low three bytes of `v`
- `w.put_u32_be(v: uint32)`, `put_u32_le`, `put_i32_be(v: int32)`, `put_i32_le`: Four bytes
- `w.put_u64_be(v: uint64)`, `put_u64_le`, `put_i64_be(v: int64)`, `put_i64_le`: Eight bytes
- `w.put_zeros(n: int)`: `n` zero bytes (padding); none for `n <= 0`
- `w.set_u8(at: int, v: uint8)`, `set_u16_be`, `set_u16_le`, `set_u32_be`, `set_u32_le`: Bytes written before replaced, from `at` on: a length or an offset filled in once it is known. Outside `0..len()` this is a runtime error, as an index is: the encoder chose `at`
- Two types with the same methods: `MsbBitReader` takes each byte's highest bit first (JPEG, TIFF's LZW, PNG's packed samples), `LsbBitReader` its lowest bit first (DEFLATE, GIF's LZW). A value of `k` bits read at once is the same as `k` reads of one bit, put together highest first for the MSB reader, `(b1 << (k - 1)) | … | bk`, and lowest first for the LSB one, `b1 | (b2 << 1) | …`. Both keep up to 63 bits in a `uint64` buffer and load bytes into it when a read needs more.
- `msb_reader(data: [uint8], start: int = 0) -> MsbBitReader`: A reader of `data`'s bits from byte `start` on (a `start` outside the data is moved to 0 or the end); `data` isn't copied
- `jpeg_reader(data: [uint8], start: int = 0) -> MsbBitReader`: A reader of the JPEG entropy-coded segment that starts at `start`: [below]
- `b.bits(k: int) -> Option<uint32>`: The next `k` bits, `k` from 0 to 32 (`bits(0)` is `Some(0)`); `None`, and nothing read, if fewer are left or `k` is outside 0 to 32
- `b.peek(k: int) -> uint32`: The next `k` bits (0 to 32) without reading them; past the end of the data they are 0 bits, and outside 0 to 32 the result is 0. For a Huffman decoder, which looks ahead by its longest code: `let v = b.peek(16)`, the code's length `n` from a table, then `b.skip_bits(n)`
- `b.skip_bits(k: int) -> bool`: `k` bits passed over, any number of them; `false`, and nothing read, if fewer are left or `k < 0`
- `b.align_byte()`: The rest of the byte being read passed over; nothing at a byte's start. PNG's rows, DEFLATE's stored blocks
- `b.bits_left() -> int64`: The bits not read yet (an `int64`: 8 bits a byte overflow an `int` past 256 MiB)
- `b.byte_pos() -> int`: The position in `data` of the byte that holds the next bit; after `align_byte`, of the next byte to read; `data.len()` at the end. Where a byte-level parser goes on after a bit stream
- `b.refill()`: Bytes loaded into the buffer until it holds at least 56 bits or the data ends. The reads call it themselves
- `m.marker() -> Option<uint8>`: `MsbBitReader` only. JPEG: the marker (the byte after its 0xFF) where the segment ends, known from the start, before the bits up to it are read; `None` if the data ends without one, and always for `msb_reader`
- `m.marker_pos() -> int`: Where that marker is: the position of the 0xFF just before its code; `data.len()` without one
- `m.skip_marker() -> Option<uint8>`: JPEG: past the marker where the segment ends (a restart marker), the bits not read before it dropped, and on to the next segment; gives the marker, or `None` (nothing changed) without one
- In JPEG's entropy-coded data (ITU T.81, B.1.1.5 and F.1.2.3) a byte 0xFF is written as 0xFF 0x00, and 0xFF followed by any other byte is a marker, maybe after fill bytes 0xFF. `jpeg_reader` scans the segment once when it is made (a pass over its bytes, much less than decoding them), so it knows where the data ends and how many of its bytes are stuffing: `bits_left()` counts only the data, `marker()` is known at once, and reads past the marker give `None` (and `peek` 0 bits), as if the data ended there. A 0xFF at the very end of the data, with nothing after it, is no data either. `byte_pos()` counts the 0x00 after each 0xFF, so at the end of the segment it is where the marker's bytes (its fill bytes first) begin.
- A scan with restart markers decodes its restart interval, then checks for the marker and goes on:
- At the end of the scan, `marker_pos()` is where the byte-level parser goes on (EOI, or the next scan's tables and SOS). Each scan of a progressive JPEG gets a `jpeg_reader(data, start)` of its own on the same `data`, which isn't copied.
- `MsbBitWriter` and `LsbBitWriter` write bits as the readers read them, so `put_bits(v, k)` and then `bits(k)` give the low `k` bits of `v` back.
- `jpeg_writer() -> MsbBitWriter`: A writer of JPEG entropy-coded data: each 0xFF byte written is followed by 0x00, and the padding is 1 bits (T.81, F.1.2.3)
- `w.put_bits(v: uint32, k: int)`: The low `k` bits of `v`, `k` from 0 to 32 (outside that a panic: the encoder chose `k`); the higher bits of `v` are ignored
- `w.align_byte()`: The byte being written filled up: with 0 bits, with 1 bits for `jpeg_writer`
- `w.put_bytes(b: [uint8])`: After `align_byte`, `b` as it is, not stuffed
- `w.put_marker(code: uint8)`: `MsbBitWriter` only. After `align_byte`, the marker 0xFF `code` (a restart marker RSTn is 0xD0 to 0xD7)
- `w.bit_len() -> int64`: The bits written, padding included, stuffing not
- `w.finish() -> [uint8]`: The bytes, the last one filled up as `align_byte` does (the writer is left so)
- **Little or big endian**: the order of the bytes of a number depends on the format. Network and picture formats are often big (`be`), Windows formats little (`le`).

## Unicode

- A **grapheme cluster** is what a reader calls one character. It can consist of several `char`s: a letter with its accent, or a flag.
- A grapheme cluster is what a reader takes for one character: a letter with its accents, a flag of two regional indicators, an emoji with its skin tone or a family joined by ZWJs, a Hangul syllable of jamo, `\r\n`. These are UAX #29's *extended* grapheme clusters, the Indic conjunct rule GB9c included. A text cursor moves by them, and a deletion takes one away.
- `graphemes(s: str) -> [str]`: The clusters of `s`, in order
- `grapheme_ranges(s: str) -> Graphemes`: The same as byte ranges `(start, end)`, lazily: an `Iterator<(int, int)>`
- `next_grapheme(s: str, at: int) -> int`: Where the cluster that starts at `at` ends; `s.len()` from the end. `at` should be a boundary
- `prev_grapheme(s: str, at: int) -> int`: Where the cluster that ends at `at` starts; 0 from the start. It looks back only to the nearest boundary no context can undo (a break that needs no regional indicators, ZWJ or Indic conjunct before it), then forward
- `line_breaks(s: str) -> [LineBreak]` gives the offsets where a line may start, in order, with `required` true where it must: after a hard line break (`\n`, `\r\n`, `\r`, U+0085, U+2028, U+2029, form feed, vertical tab) and at the end of the text. The start is never one; an empty string has none. `LineBreak { at: int, required: bool }` is `Eq`, and `f"{b}"` writes `7` or `14!`.
- The rules are UAX #14's default ones (LB1 to LB31, revision 51), with the regular expression for numbers of its Example 7 in place of LB25, which is what the conformance file expects: `$(12.35)` and `12.54¢` stay whole. Classes the algorithm leaves to an implementation are resolved as LB1 suggests: AI, SG and XX to AL, SA to CM when it is a mark (Mn, Mc) and to AL otherwise, CJ to NS. A line breaker that fits text to a width takes the last opportunity that fits; that layout is left to the caller (see [[Language/Standard-library/Text]] for ASCII word wrap).
- The full mappings of the UCD, without a language's tailoring: `to_upper("ß")` is `"SS"`, `to_lower("İ")` is `"i\u{307}"`. Lithuanian, Turkish and Azeri rules (the dotted and dotless i) are not applied.
- `to_upper(s: str) -> str`: `s` in upper case
- `to_lower(s: str) -> str`: `s` in lower case; a capital sigma that ends a word (a cased letter before it, none after it, case-ignorable characters skipped) becomes `ς` (Final_Sigma)
- `to_title(s: str) -> str`: The first cased character of each word in title case, the rest in lower case. A word starts after a character that is neither cased nor case-ignorable, so an apostrophe stays inside one: `"o'neil"` is `"O'neil"`, and `"2nd"` is `"2Nd"` as in Python
- `fold(s: str) -> str`: `s` case-folded (CaseFolding.txt's statuses C and F): two strings equal but for case fold to the same string. It is not a normalisation: `"é"` and `"e\u{301}"` stay different
- `char_to_upper(c: char) -> str`, `char_to_lower`, `char_to_title`, `char_fold`: The same for one character, as a string: a full mapping may be several characters (`'ŉ'` is `"ʼN"`). A lone capital sigma lowers to `σ`
- `category(c: char) -> Category`: The general category: an enum of the 30 two-letter values (`Lu`, `Ll`, `Lt`, `Lm`, `Lo`, `Mn`, `Mc`, `Me`, `Nd`, `Nl`, `No`, `Pc`, `Pd`, `Ps`, `Pe`, `Pi`, `Pf`, `Po`, `Sm`, `Sc`, `Sk`, `So`, `Zs`, `Zl`, `Zp`, `Cc`, `Cf`, `Cs`, `Co`, `Cn`), `Eq` and `Hash`. `f"{c}"` and `c.abbrev()` give the two letters, `c.name()` the long name (`Uppercase_Letter`). A `char` is never a surrogate, so `Cs` doesn't come back; unassigned code points are `Cn`
- `is_alphabetic(c: char) -> bool`: The derived property Alphabetic: letters, letter numbers and the marks that are part of a letter (Devanagari's vowel signs)
- `is_numeric(c: char) -> bool`: Of the categories Nd, Nl or No, as Rust's `char::is_numeric`; CJK ideographs that have numeric values in Unihan are not
- `is_whitespace(c: char) -> bool`: The property White_Space (25 characters: ASCII's, U+0085, the no-break and typographic spaces, U+2028, U+2029, U+3000); U+200B isn't one
- `char_width(c: char) -> int`: The columns a terminal gives `c`: 0 for controls, nonspacing and enclosing marks, formats (but the soft hyphen U+00AD) and the Hangul vowels and final consonants that join a syllable; 2 for East Asian Wide and Fullwidth characters (UAX #11), the emoji of Emoji_Presentation among them; 1 for the rest, ambiguous characters too
- `width(s: str) -> int`: The sum of the characters' widths, as `wcswidth` counts; a byte that is no character takes 1
- **The same `é` can be written in two ways** (one code point or two), which `==` tells apart. Normalization isn't available, nor are sorting by a language's rules and right-to-left text.

## I18n

- Usually you don't call this module for messages yourself: `myla i18n gen` turns your catalogs into a module of functions, and you write `cat.text(msg.files_deleted(3))`. The lesson [[Tutorial/Translating-a-program]] shows the whole way; this page is for looking things up. How each language writes numbers and dates comes from [[Language/Standard-library/Locale]].
- A `Catalog` resolves them. It is the domain's **layers**, the requested locale's first, then those along its tag (`de-CH`, then `de`), then the reference locale's; a message comes from the first layer that has it, numbers and dates in that layer's locale's way (a fallback in the requested locale's own language, en-US's text taken from en-GB, is formatted as the requested locale formats). A program usually gets one from its generated module (`msg.catalog("de-CH")`, `msg.catalog_for(i18n.system_locales())`).
- `message(domain, key) -> Message`: A message without arguments; `m.with_int(name, v)`, `with_float`, `with_str`, `with_time(name, t: DateTime)` add one (the generated functions write the struct whole)
- `catalog_of(domain, requested: [str], sources: [Source], reference: str) -> Catalog`: The catalog for a reader who wants the tags `requested`, most wanted first: the best of `sources` by `negotiate`, the shipped ones along its tag, then `reference`. `requested[0] == "qps"` gives the pseudo-locale. What the generated `catalog` and `catalog_for` call; a `Source` is a shipped locale's `tag`, its catalog's `text` and its data's function `locale`
- `single(domain, source, loc: Locale) -> Catalog`: A catalog of one layer, the catalog text `source` in the locale `loc`
- `layer(tag, source, loc) -> Layer`: The messages and terms of `source` that parsed (`parse_catalog` reports the others)
- `parse_catalog(source) -> ([Entry], [CatalogError])`: The entries of a catalog file and its errors, each with its line, column, what is wrong and how to fix it; an entry with an error is left out, the rest kept. `\r\n` line ends are read
- `cat.text(m: Message) -> str`: The message's text: its arguments in place, each select's variant chosen (an exact key, then the plural category, then the default). One that no layer has is `{key}`, one of another domain `{domain:key}`, a missing argument `{$name}`: never a failure
- `cat.has(key) -> bool`, `cat.locale() -> Locale`: Whether a layer has the message; the first layer's locale
- `cat.tag`, `cat.domain`, `cat.layers`, `cat.pseudo`: The negotiated tag, the domain, the layers, whether it is `qps`
- A broken or hostile catalog gives errors, never a failure or unbounded work: placeables nest at most 12 deep (`placeables nested deeper than 12; split the message`), one message resolves at most 200 placeables (the rest shows as `{…}`), and a message that references itself, through others or a term, shows the reference as `{name}`.
- **Messages** `id = pattern`, **terms** `-id = pattern` (shared text, no parameters, not seen by the program), **attributes** `.name = pattern` on the indented lines after a message (a message may have only attributes). A message's or attribute's id becomes a Myla function's name, so the generator wants `[a-z][a-z0-9_]*`; terms and variant keys may use Fluent's whole `[A-Za-z][A-Za-z0-9_-]*`.
- **Patterns**: text on the line after `= ` and on indented lines after it; their common indentation goes, as does whitespace at the end; a blank line in between is kept. `{ "…" }` writes text the syntax would otherwise take (a brace, leading spaces), with the escapes `\\`, `\"`, `\uXXXX` and `\UXXXXXX`.
- **Placeables**: a variable `{ $name }`, a message `{ id }` or its attribute `{ id.attr }` (it sees the same arguments), a term `{ -id }` (it sees none), a number literal, `NUMBER($v, …)` with `minimumIntegerDigits`, `minimumFractionDigits`, `maximumFractionDigits` (0 to 20), `useGrouping: "false"`, `style: "percent"` or `"currency"` with `currency: "EUR"`, `type: "ordinal"`, and `DATETIME($v, dateStyle: …, timeStyle: …)` with `"full"`, `"long"`, `"medium"` or `"short"`. A number variable alone is `NUMBER`'s default: grouped, up to three fraction digits; a time alone is a short date.
- **Selects** on a variable or a `NUMBER(…)`: variants `[key] pattern` one a line and exactly one default `*[key]`; a key is an exact number (`[0]`), a plural category (`[one]`, CLDR's cardinal rules, ordinal with `type: "ordinal"`, by the number as it is shown: `1.0` is `other` in English) or any name for a text (`[female]`). An exact key wins over a category; selects nest.
- **Comments**: `#`, `##`, `###` and a space. A `#` comment right above a message is its comment; in the reference's, a `Variables:` line and then `$name (type) - text` lines give the arguments' types, Mozilla's convention: `int`, `int64`, `float`, `str`, `DateTime` (or Fluent's `Number`, `String`, `Date`). Without one, a variable is an `int` where it selects by a number or a category, a `float` in `NUMBER`, a `DateTime` in `DATETIME`, else a `str`.
- `signatures(entries, file) -> ([Signature], [Finding])`: The reference's messages (attributes as `id.attr`) with their arguments (`Param { name, ty }`, those of the messages they reference included) in the comment's order, then the order of use; errors for names no Myla function can have (`'files-deleted' can't be a Myla function's name; write files_deleted`), keywords, duplicates, unknown types, conflicting uses, references to nothing, cycles, terms that use variables
- `untranslated(entries, sigs) -> [str]`: The reference's messages the catalog lacks
- A `Finding` is `{ error: bool, line: int, text: str }` (line 0: the whole file); a `CatalogError` is `{ line, col, text }` with `message()` and `Format` (`3:9: a select needs exactly one default variant, *[other] …; it has none`).
- A `Locale` is a `LocaleData` (CLDR's subset for one locale, [[Language/Standard-library/Locale]]) with its plural rules parsed once (`locale_of(d)`; the `std.locale.*` modules' `locale()` calls it): the design round's probe parsed them at every call, 1.7 ms a message interpreted.
- `number(x, loc, min_fraction = 0, max_fraction = 3) -> str`: `x` with the locale's grouping, decimal sign and minus, rounded half away from zero on its shortest decimal (ICU's default): `1,234,567.891` (en-GB), `1'234'567.891` (de-CH), `1 234 567,891` (fr, a narrow no-break space), `1234` (it, which groups from five digits)
- `integer(n: int64, loc)`, `number_with(x, o: NumberOptions, loc)`: An integer; a number by all of `NUMBER`'s options
- `percent(x, loc, max_fraction = 0) -> str`: `0.256` as `26%` (en-GB, de-CH), `26 %` (de, fr)
- `currency(amount, code, loc) -> str`: An amount of an ISO 4217 currency in the currency's digits: `-€1,234.50` (en-GB), `CHF-1'234.50` (de-CH), `-1 234,50 €` (fr); EUR, USD, GBP, CHF, JPY, VND, CAD, AUD, CNY and SEK with the locale's symbols, others as the code before the number. No currency names
- `date(t, style, loc)`, `time_of_day(t, style, loc)`, `date_time(t, date_style, time_style, loc)`: A `DateTime` in the locale's pattern of `Style.Full`, `Long`, `Medium` or `Short`: `Friday, 25 December 2026`, `25.12.26`, `9:30 PM`, `25 December 2026 at 21:30`; Gregorian, UTC (the long and full times name UTC)
- `list(xs, loc)`, `list_or(xs, loc)`: `a, b and c` (en-GB), `a, b, and c` (en-US), `a, b und c`; `a, b or c`
- `relative(n: int64, unit: Unit, loc)`: `n` units from now: the locale's word for it where it has one (`yesterday`, `vorgestern`, `aujourd’hui`), else its pattern for the past or the future by `n`'s plural category (`3 days ago`, `in 1,000 days`); `Unit` is `Second` to `Year`, `Quarter` included
- `parse_rules(text) -> Result<Rules, str>`: Plural rules in CLDR's syntax (`one: i = 1 and v = 0; few: …`, operands n i v w f t e c, `%`, ranges, `and`, `or`)
- `loc.plural(n)`, `loc.plural_of(x, min_fraction, max_fraction)`, `loc.ordinal_of(n)`: The cardinal category of an integer, of a float as it is shown, the ordinal category: a `Plural` (`Zero` … `Other`, `key()` its name)
- `operands(text)`, `operands_of_int(n)`: CLDR's operands of a number
- `parse_tag(s) -> Result<Tag, str>`: BCP 47's language, script, region and variants, `-` or `_` between them and in any case; a POSIX locale's `.UTF-8` and `@euro` dropped; extensions dropped. `Tag.to_str()` is the canonical form: `de_ch` is `de-CH`, `ZH-hant-tw` `zh-Hant-TW`
- `canonical(s) -> str`, `fallbacks(tag) -> [str]`: The canonical form (or `s` as it is); CLDR's truncation, `de-Latn-CH` → `de-Latn` → `de`
- `negotiate(requested, available, default) -> str`: For each requested tag, the first available one along its fallbacks; then one of the same language (`de-AT` finds `de-CH`, `en-AU` the first English one); else `default`
- **A select without `*[other]`** is an error: every choice needs a default.

## Locale

- Each module has `locale() -> i18n.Locale`, which you use, and `data() -> i18n.LocaleData`, the raw record below.
- `plural`, `ordinal`: CLDR's cardinal and ordinal plural rules: `one: i = 1 and v = 0`, ``
- `decimal`, `group`, `minus`, `min_grouping`: Number symbols; the least count of digits before a group separator (it: 2, so `1234` but `12.345`): `.`, `'`, `-`, 1
- `currencies`: `Currency { code, positive, negative, digits }` for EUR, USD, GBP, CHF, JPY, VND, CAD, AUD, CNY and SEK, the patterns with `#` for the number: `CHF #`, `CHF-#`, 2
- `months_wide`, `months_abbr`, `days_wide`: Month names (January first) as dates use them, weekday names (Monday first): `Januar`, `Jan.`, `Montag`
- `date_patterns`, `time_patterns`, `datetime_patterns`: Full, long, medium and short, in CLDR's pattern syntax; the date-time ones with `{1}` the date and `{0}` the time: `d. MMMM y`, `HH:mm`, `{1}' um '{0}`
- `am`, `pm`, `utc_short`, `utc_long`: Day periods; UTC's names in the long and full times: `AM`, `PM`, `UTC`, `Koordinierte Weltzeit`
- `list_and`, `list_or`: List patterns: start, middle, end, two: `{0}, {1}`, `{0} und {1}`
- `relative`: Relative times: `day:-1` → `gestern`, `day:past:one` → `vor {0} Tag`
- There is no CLDR release in the repository, so it asks Node's `Intl`, which carries ICU and CLDR (when it ran: Node v22.23.5, ICU 78.3, **CLDR 48.0**; each module names its versions): number symbols and patterns from `NumberFormat.formatToParts`, currencies, month and weekday names, date and time patterns rebuilt in CLDR's syntax from `DateTimeFormat.formatToParts` (every field checked against the name tables, a pattern that doesn't rebuild stops the generator), list patterns from `ListFormat`, relative times from `RelativeTimeFormat` (the named ones where `numeric: "auto"` differs from the number's form).
- `Intl` doesn't give the plural rules' text, only their choices: the rules in the generator were **typed from memory** in CLDR's syntax and are checked against `Intl.PluralRules` before anything is written, over the integers 0 to 3,000 and millions, decimals with one to three fraction digits, and every integer's ordinal; a rule that chooses otherwise stops the generator. They are:
- en: `one: i = 1 and v = 0`: `one: n % 10 = 1 and n % 100 != 11; two: n % 10 = 2 and n % 100 != 12; few: n % 10 = 3 and n % 100 != 13`
- fr: `one: i = 0,1; many: e = 0 and i != 0 and i % 1000000 = 0 and v = 0 or e != 0..5`: `one: n = 1`
- it: `one: i = 1 and v = 0; many: e = 0 and i != 0 and i % 1000000 = 0 and v = 0 or e != 0..5`: `many: n = 11,8,80,800`
- `e` (the exponent of a compact number) is always 0 here. Two things in CLDR 48 that differ from what one might expect: de-CH groups with an ASCII apostrophe (`1'234.50`, U+0027), not with `’`, and en-US puts a narrow no-break space (U+202F) before `AM` and `PM`; std.i18n follows CLDR in both.

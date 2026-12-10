# std.dbus

D-Bus in plain Myla ([[MYLA-1584]], D453): a client and a peer that serves objects, over `std.net`'s Unix sockets, without libdbus or libc. It is what the AT-SPI2 bridge of [[Project/Proposals/Accessibility]] speaks, and serves desktop notifications and the XDG portals as well. The wire format works on every target; a connection needs Unix sockets, so on Windows and wasm32 `connect`, `session` and `system` are `Unsupported`.

[TOC]

## Values

A `Value` is one D-Bus value of any type. An array and a dictionary carry their elements' signatures, so an empty one still has a type.

| Variant | Signature | Holds |
| --- | --- | --- |
| `Byte(uint8)`, `Bool(bool)` | `y`, `b` | |
| `Int16(int16)`, `Uint16(uint16)`, `Int32(int32)`, `Uint32(uint32)`, `Int64(int64)`, `Uint64(uint64)`, `Double(float64)` | `n`, `q`, `i`, `u`, `x`, `t`, `d` | |
| `Str(str)`, `Path(str)`, `Signature(str)` | `s`, `o`, `g` | a string (UTF-8, no NUL), an object path, a signature |
| `Fd(uint32)` | `h` | a file descriptor's index among a message's; this module passes no descriptors |
| `Bytes([uint8])` | `ay` | an `ay` is read as `Bytes`; `Array("y", …)` is written the same |
| `Array(str, [Value])` | `a<t>` | the elements' signature and the elements |
| `Dict(str, str, [(Value, Value)])` | `a{kv}` | the keys' signature, the values', the entries |
| `Struct([Value])` | `(…)` | one field at least |
| `Variant(Value)` | `v` | |

`Value` is `Eq` and has a text form close to GVariant's: `'text'`, `uint32 7`, `[1, 2]`, `{'Name': <'x'>}`, `(1, 'x')`, `<5>`, `@as []`, `objectpath '/a'`.

| Item | Meaning |
| --- | --- |
| `v.signature() -> str`, `signature_of(vs: [Value]) -> str` | A value's signature; a body's (the values one after another) |
| `v.as_str()`, `as_bool()`, `as_int() -> Option<int64>`, `as_double()`, `as_bytes()` | The value read as a Myla value: `as_str` takes a string, a path or a signature, `as_int` an integer of any width (a `uint64` past `int64` is `None`). Every reader looks through variants |
| `v.items() -> Option<[Value]>`, `v.entries() -> Option<[(Value, Value)]>`, `v.inner()` | An array's elements or a struct's fields; a dictionary's entries; a variant's content |
| `v.get(key: str) -> Option<Value>` | The value under a string key of an `a{sv}` (or `a{ss}`…), its variant opened |
| `v.as_strs()`, `v.as_refs() -> Option<[(str, str)]>`, `v.as_ints() -> Option<[int64]>` | `as`; `a(so)` (AT-SPI's references: a bus name and a path); a struct's or an array's integers (`(iiii)`, `au`) |
| `strs(xs: [str])`, `dict_sv(entries: [(str, Value)])`, `refs(xs: [(str, str)])`, `ints(xs: [int])` | Building `as`; `a{sv}` (each value wrapped in a variant); `a(so)`; a struct of `int32`s, such as a box's `(iiii)` |
| `valid_signature(s)`, `single_type(s)`, `valid_path(p)`, `valid_member(s)`, `valid_interface(s)`, `valid_bus_name(s)` | The specification's rules: a signature of at most 255 bytes, 32 arrays and 32 structs deep; one complete type; `/` or `/a/b_1`; `GetRole`; `org.a11y.atspi.Accessible`; `:1.42` or `org.a11y.Bus` |

## Messages and the wire format

| Item | Meaning |
| --- | --- |
| `struct Message { kind, flags, serial, path, interface, member, error_name, reply_serial, destination, sender, signature, body }` | A message: `kind` a `MessageKind` (`Call`, `Return`, `Error`, `Signal`), the header fields (`""` or `0` where absent), the body's values. `Eq` |
| `method_call(destination, path, interface, member, args)`, `signal(path, interface, member, args)` | A call and a signal |
| `m.reply(args)`, `m.error(name, text)` | The return or the error replying to the call `m` |
| `m.arg(i)`, `m.expects_reply()`, `m.error_text()` | The `i`th value; whether a call waits for a reply (not `NO_REPLY_EXPECTED`); an error's text |
| `encode(m) -> Result<[uint8], DbusError>` | The message's bytes, little-endian, its serial `m.serial` (not 0) and the body's signature. `Invalid` for what a bus would refuse: an invalid path or name, a field the kind needs missing, a value that doesn't fit its array's signature, a string with a NUL or that isn't UTF-8, more than 128 MiB |
| `decode(b: [uint8]) -> Result<Message, DbusError>` | Exactly one message of either byte order. `Malformed` for anything else (below) |
| `message_length(b) -> Result<int, DbusError>` | The length of the message `b` starts with, once its first 16 bytes are there (0 before) |
| `marshal(vs: [Value])`, `unmarshal(sig, b, big: bool)` | A body's values alone, aligned from offset 0 |

What a broken or hostile peer sends is an error, never a runtime error or a hang: every length read is checked against the bytes there and against the limits (`MAX_MESSAGE` 128 MiB, `MAX_ARRAY` 64 MiB, `MAX_DEPTH` 64 containers in a value, variants included); a signature is validated before it is used; padding must be zeros, a boolean 0 or 1, a string NUL-ended, UTF-8 and without a NUL, an object path valid; a message must fill its length exactly, its header fields have their types, and the fields its kind needs be there. The cases in `lib/std/dbus.my` read GLib's bytes (`Gio.DBusMessage`, both byte orders) and pin this module's, which GLib reads back.

```myla
import std.dbus as dbus
from std.dbus import Value

fun main() {
    var m = dbus.signal("/org/example", "org.example.Box", "Moved", [dbus.ints([10, 20, 300, 200]), dbus.dict_sv([("Name", Value.Str("box"))])])
    m.serial = 7u32
    let bytes = dbus.encode(m).expect("a valid message")
    match dbus.decode(bytes) {
        Ok(back) => {
            print(f"{back.signature}: {back.body[0]} {back.body[1]}")
            print(f"name {back.body[1].get("Name").expect("Name")}, same {back == m}")
        }
        Err(e) => print(f"{e}")
    }
    var cut = bytes
    cut.pop()
    match dbus.decode(cut) {
        Ok(_) => print("decoded")
        Err(e) => print(f"{e}")
    }
}
// output:
// (iiii)a{sv}: (10, 20, 300, 200) {'Name': <'box'>}
// name 'box', same true
// malformed message: cut short
```

## Connecting

| Item | Meaning |
| --- | --- |
| `connect(address, timeout_ms = 25000)` (async) | A `Bus`: the socket of `address` connected, `AUTH EXTERNAL` with the process's uid (`std.process.uid()`; without one the bus takes the socket's credentials), `BEGIN`, `Hello`, all within the timeout |
| `session(timeout_ms)`, `system(timeout_ms)` (async) | The session bus (`DBUS_SESSION_BUS_ADDRESS`, else `$XDG_RUNTIME_DIR/bus`) and the system bus (`DBUS_SYSTEM_BUS_ADDRESS`, else `/var/run/dbus/system_bus_socket`) |
| `parse_address(s) -> Result<[BusAddress], DbusError>`, `session_address()`, `system_address()` | An address's sockets in order: `unix:path=…`, `unix:abstract=…` (a path starting with NUL, as std.net takes it), `;`-separated, `%`-escaped; other transports (`tcp:`, `autolaunch:`) are left out |
| `bus.run()` (async) | **The connection's task**: it reads every message and hands each reply to the call waiting for it, each signal to the subscriptions it matches, each method call to its object in a task of its own; run it beside the code that uses the bus (`async let conn = bus.run()`). `Ok` once `close` ended it; why it ended otherwise. It closes the socket |
| `bus.close()` (async) | Nothing more is read; the calls being answered are answered and what was sent goes out, then `run` returns. A handler may close its own connection |
| `bus.unique_name()`, `bus.ended()` (async), `bus.dropped_signals()` (async) | `:1.42`; why the connection ended, `None` while it runs; how many signals a full subscription dropped |
| `enum DbusError { Address(str), Io(IoError), Auth(str), Malformed(str), Invalid(str), Remote(name, text), TimedOut, Closed, Unsupported(str) }` | `Eq`, `message()`, `name()` (a remote error's), `Format` |

## Calling, signals, names

| Item | Meaning |
| --- | --- |
| `bus.call(destination, path, interface, member, args, timeout_ms = 25000)` (async) | The reply's values; an error reply is `Remote(name, text)`, no reply in time `TimedOut`, the end of the connection `Closed`. The calling task waits suspended; nothing blocks a worker |
| `bus.call_message(m, timeout_ms)`, `bus.send(m)` (async) | A whole call and its reply message; any message sent without waiting (its serial) |
| `bus.emit(path, interface, member, args)`, `bus.emit_properties_changed(path, interface, changed, invalidated)` (async) | A signal; `org.freedesktop.DBus.Properties.PropertiesChanged` |
| `rule()` and `.sender(s)`, `.path(p)`, `.path_namespace(p)`, `.interface(i)`, `.member(m)`, `.arg0(s)`; `r.text()` | A match rule (every field "" matches anything) and the bus's text of it, `type='signal',interface='…'` |
| `bus.subscribe(r)` (async) → `Subscription`; `s.next()`, `s.next_timeout(ms)` (async); `bus.unsubscribe(s)` | The signals `r` matches (`AddMatch`), each subscription's own, also filtered here (a well-known sender followed to its owner); `next` gives `None` once the connection ends. A subscription holds 1024 signals not yet taken; past that it drops the next ones rather than hold up the connection |
| `bus.request_name(name, flags = 0)` → `NameReply` (`PrimaryOwner`, `InQueue`, `Exists`, `AlreadyOwner`), `bus.release_name(name)` (async) | `NAME_ALLOW_REPLACEMENT`, `NAME_REPLACE_EXISTING`, `NAME_DO_NOT_QUEUE` |
| `bus.get_property`, `get_all_properties` (an `a{sv}`), `set_property`, `introspect`, `ping` (async) | `org.freedesktop.DBus.Properties`, `Introspectable` and `Peer` of another peer |

```myla fragment
import std.dbus as dbus
from std.dbus import Value

#main
async fun main() {
    let bus = match await dbus.session() {
        Ok(b) => b
        Err(e) => {
            print(f"no session bus: {e}")
            return
        }
    }
    async let conn = bus.run()
    match await bus.call(dbus.BUS_NAME, dbus.BUS_PATH, dbus.BUS_INTERFACE, "ListNames", []) {
        Ok(vs) => print(f"{vs[0].as_strs().unwrap_or([]).len()} names")
        Err(e) => print(f"{e}")
    }
    let changes = (await bus.subscribe(dbus.rule().interface("org.freedesktop.DBus").member("NameOwnerChanged"))).expect("AddMatch")
    if let Some(m) = await changes.next_timeout(1000) {
        print(f"{m.body[0]} changed owner")
    }
    await bus.close()
    let ended = await conn
}
```

## Serving objects

An object is exported at a path with the interfaces it has and one async handler. The connection answers `org.freedesktop.DBus.Peer` (`Ping`, `GetMachineId`), `Introspectable` (from the interfaces' descriptions, with the child nodes that lead to other exported objects) and `Properties` (`Get`, `GetAll`, `Set` through the handler) itself, checks a call against the interface's description before the handler sees it, and answers what nobody serves with the standard errors: `UnknownObject`, `UnknownInterface`, `UnknownMethod`, `InvalidArgs` (a call's signature isn't the method's), `UnknownProperty`, `PropertyReadOnly`. A reply whose values aren't the method's result signature is `Failed`, as is one the protocol can't carry. Each call runs in a task of its own, so a handler may call out over the same connection; a handler that panics ends the program, as any task's failure does (D97).

| Item | Meaning |
| --- | --- |
| `interface(name)` and `.method(name, args, result)`, `.property(name, signature)`, `.writable_property(name, signature)`, `.signal(name, signature)` | An interface's description, `Eq` |
| `enum Request { Call(Message), Get(path, interface, property), Set(path, interface, property, Value) }` | What a handler is asked |
| `enum Reply { Return([Value]), Error(name, text) }`, `failed(text)` | Its answer: a method's results, a property's value (one), a `Set`'s nothing; an error (`failed` is `org.freedesktop.DBus.Error.Failed`) |
| `bus.export(path, interfaces, handler)`, `bus.export_tree(prefix, interfaces, handler)` (async) | The object at `path`, or at `prefix` and every path below it (one handler for a tree of elements, AT-SPI's `/org/a11y/atspi/accessible/<id>`: the handler reads the path from its request); exporting at a path again replaces it |
| `bus.unexport(path)` (async) | No longer served |
| `introspection_xml(interfaces, children)` | The introspection document |
| `ERROR_FAILED`, `ERROR_UNKNOWN_METHOD`, … , `PEER`, `INTROSPECTABLE`, `PROPERTIES`, `BUS_NAME`, `BUS_PATH`, `BUS_INTERFACE`, `DEFAULT_TIMEOUT_MS` | The standard names |

```myla fragment
import std.dbus as dbus
import std.task as task
from std.dbus import Value, Request, Reply

#main
async fun main() {
    let bus = (await dbus.session()).expect("a session bus")
    async let conn = bus.run()
    let counter = dbus.interface("org.example.Counter").method("Add", "i", "i").property("Count", "i")
    let made = await bus.export("/org/example/counter", [counter], async (req: Request) => {
        return match req {
            Call(m) => Reply.Return([Value.Int32(m.body[0].as_int().unwrap_or(0i64) as int + 1)])
            Get(path, iface, name) => Reply.Return([Value.Int32(5)])
            Set(path, iface, name, v) => dbus.failed("read-only")
        }
    })
    let named = await bus.request_name("org.example.Counter")
    await task.sleep(60000)
    await bus.close()
    let ended = await conn
}
```

`gdbus call --session -d org.example.Counter -o /org/example/counter -m org.example.Counter.Add 41` then answers `(42,)`.

## How it works

- **The connection** is a `Bus` value whose copies share an actor (the serials, the calls waiting by serial, the exported objects, the subscriptions), a channel of encoded messages that one writer task sends in order, and the socket. `run` is a task group: its body reads, decodes and dispatches; method calls are spawned into the group; the writer runs beside it. When reading ends (the peer hung up, a malformed message, `close`), every call waiting gets the reason at once and every subscription ends, then the group waits for the calls being answered, the writer sends what is queued and the socket is shut.
- **A call** takes a serial, registers a channel of one under it, queues its bytes and waits on the channel with `recv_timeout`; the reader hands the reply over by `try_send`, so it never waits for the caller. A timeout forgets the serial (a late reply is dropped).
- **Authentication** writes `\0AUTH EXTERNAL <the uid's digits in hex>`, reads `OK <guid>` (lines of at most 16 KiB), then sends `BEGIN` and `Hello` in one write and reads until `Hello`'s reply; what came after it is the reader's first bytes. No Unix descriptors are negotiated.
- **Tested** by `tests/burn/test_dbus.py` against a private `dbus-daemon` on a temporary socket (never the user's bus), interpreted and natively, on aarch64 under qemu (`scripts/test-target.py`): a client of the bus and of its own object, two programs calling each other, `dbus-send` and `gdbus` calling a Myla service, a large message, and a Python program in a bus's place that refuses, stalls, floods or sends what is no message. CI's Linux jobs install `dbus-daemon`, `dbus-bin` and `libglib2.0-bin` for it.

Not yet: passing Unix descriptors (`h` values are indices only), the `DBUS_COOKIE_SHA1` and `ANONYMOUS` mechanisms, TCP addresses, connections without a bus (peer to peer: `connect` always says `Hello`, and there is no listener), method calls answered in order (they run concurrently).

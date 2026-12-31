# std.dbus

D-Bus is how programs on a Linux desktop talk to each other and to the system: show a notification, ask for the network's state, control a music player. With this module your program can call other programs, listen to their signals, and offer functions itself.

This asks the desktop to show a notification:

```myla fragment
import std.dbus as dbus
from std.dbus import Value

#main
async fun main() {
    let bus = (await dbus.session()).expect("no desktop session")
    async let connection = bus.run()
    let result = await bus.call(
        "org.freedesktop.Notifications",   // which program
        "/org/freedesktop/Notifications",  // which of its objects
        "org.freedesktop.Notifications",   // which group of functions
        "Notify",                          // which function
        [Value.Str("demo"), Value.Uint32(0), Value.Str(""), Value.Str("Hello"),
         Value.Str("from Myla"), dbus.strs([]), dbus.dict_sv([]), Value.Int32(5000)])
    match result {
        Ok(values) => print(f"notification {values[0]}")
        Err(e) => print(f"failed: {e}")
    }
    await bus.close()
    let _ = await connection
}
```

It needs Linux. On Windows and WebAssembly, connecting gives `Unsupported`.

[TOC]

## The words of D-Bus

- A **bus** connects programs. Each user has a *session bus* for the desktop; the whole machine has a *system bus*.
- A program is reached by its **bus name**, such as `org.freedesktop.Notifications`.
- It offers **objects**, each at a **path** such as `/org/example/counter`.
- An object has **interfaces**: groups of **methods** (functions to call), **properties** (values to read and perhaps set) and **signals** (news it sends out).
- Values have types, written as short **signatures**: `s` is a string, `i` an `int32`.

## Connect

| Function | Does |
| --- | --- |
| `session(timeout_ms: int = 25000) -> Result<Bus, DbusError>` (async) | connects to the user's session bus |
| `system(timeout_ms: int = 25000) -> Result<Bus, DbusError>` (async) | connects to the system bus |
| `connect(address: str, timeout_ms: int = 25000) -> Result<Bus, DbusError>` (async) | connects to the bus at an address such as `unix:path=/run/bus` |

**`run` does the work.** Start it beside your code with `async let connection = bus.run()`; without it no answer arrives.

| Method of `Bus` | Does |
| --- | --- |
| `run() -> Result<(), DbusError>` (async) | reads and hands out what arrives, until the connection ends |
| `close()` (async) | sends what is waiting, then ends the connection |
| `unique_name() -> str` | your program's own name on the bus, such as `:1.42` |
| `ended() -> Option<DbusError>` (async) | why the connection ended, `None` while it runs |

## Call a method

`bus.call(destination, path, interface, member, args)` gives the list of results. The names come from the other program's documentation, or from `introspect`.

```myla fragment
let result = await bus.call(dbus.BUS_NAME, dbus.BUS_PATH, dbus.BUS_INTERFACE, "ListNames", [])
if let Ok(values) = result {
    print(values[0].as_strs().unwrap_or([]).len())
}
```

| Method of `Bus` (all async) | Does |
| --- | --- |
| `call(destination: str, path: str, interface: str, member: str, args: [Value], timeout_ms: int = 25000) -> Result<[Value], DbusError>` | calls a method and waits for its results |
| `get_property(destination: str, path: str, interface: str, name: str) -> Result<Value, DbusError>` | reads a property |
| `get_all_properties(destination: str, path: str, interface: str) -> Result<Value, DbusError>` | reads all of them, as a dictionary |
| `set_property(destination: str, path: str, interface: str, name: str, v: Value) -> Result<(), DbusError>` | sets one |
| `introspect(destination: str, path: str) -> Result<str, DbusError>` | the object's description, as XML |
| `ping(destination: str) -> Result<(), DbusError>` | whether the program answers |

## Values

A `Value` holds one value together with its D-Bus type. The type must match what the other side expects: `Int32` and `Uint32` are different.

```myla
import std.dbus as dbus
from std.dbus import Value

fun main() {
    let options = dbus.dict_sv([("name", Value.Str("box")), ("width", Value.Int32(300))])
    print(options)
    print(options.signature())
    print(options.get("width").expect("width").as_int().unwrap_or(0))
}
// output:
// {'name': <'box'>, 'width': <300>}
// a{sv}
// 300
```

| Variant | Signature | Holds |
| --- | --- | --- |
| `Str(str)` | `s` | text |
| `Bool(bool)` | `b` | true or false |
| `Byte(uint8)`, `Int16`, `Uint16`, `Int32`, `Uint32`, `Int64`, `Uint64` | `y`, `n`, `q`, `i`, `u`, `x`, `t` | a whole number of that size |
| `Double(float64)` | `d` | a number with a fraction |
| `Path(str)`, `Signature(str)` | `o`, `g` | an object's path; a signature |
| `Bytes([uint8])` | `ay` | bytes |
| `Array(str, [Value])` | `a` and the type | the items' signature, the items |
| `Dict(str, str, [(Value, Value)])` | `a{…}` | the keys' and the values' signature, the entries |
| `Struct([Value])` | `(…)` | several values together |
| `Variant(Value)` | `v` | a value whose type the receiver learns from the message |
| `Fd(uint32)` | `h` | the number of an open file; the file itself can't be sent |

Functions that build common ones:

| Function | Builds |
| --- | --- |
| `strs(xs: [str]) -> Value` | a list of strings, `as` |
| `dict_sv(entries: [(str, Value)]) -> Value` | named options of any type, `a{sv}` |
| `ints(xs: [int]) -> Value` | a struct of `int32`, such as a rectangle, `(iiii)` |
| `refs(xs: [(str, str)]) -> Value` | references to objects, `a(so)` |

Methods to take a value apart. Each gives `None` when the value has another type, and looks inside a `Variant` by itself:

| Method of `Value` | Gives |
| --- | --- |
| `as_str()`, `as_bool()`, `as_int()`, `as_double()`, `as_bytes()` | the value as `str`, `bool`, `int64`, `float64`, `[uint8]` |
| `as_strs()`, `as_ints()`, `as_refs()` | a list of `str`, of `int64`, of `(str, str)` |
| `get(key: str) -> Option<Value>` | the entry of a dictionary |
| `items() -> Option<[Value]>`, `entries() -> Option<[(Value, Value)]>` | an array's or struct's values; a dictionary's entries |
| `inner() -> Value` | what a `Variant` holds |
| `signature() -> str` | its type; `signature_of(vs: [Value])` gives that of several |

## Listen to signals

Describe the signals you want with a `rule()`, subscribe, then take them one by one:

```myla fragment
let rule = dbus.rule().interface("org.freedesktop.DBus").member("NameOwnerChanged")
let changes = (await bus.subscribe(rule)).expect("subscribe")
while let Some(message) = await changes.next() {
    print(f"{message.body[0]} came or went")
}
```

| Function or method | Does |
| --- | --- |
| `rule() -> Rule` | fits every signal; narrow it with the next ones |
| `sender(s)`, `path(p)`, `path_namespace(p)`, `interface(i)`, `member(m)`, `arg0(s)` | only from this program, this object, this object and those below it, this interface, with this name, with this first value |
| `text() -> str` | the rule as the bus gets it |
| `bus.subscribe(r: Rule) -> Result<Subscription, DbusError>` (async) | starts listening |
| `next() -> Option<Message>` (async) | the next signal; `None` when the connection has ended |
| `next_timeout(ms: int) -> Option<Message>` (async) | the same, or `None` when none came in time |
| `bus.unsubscribe(s: Subscription) -> Result<(), DbusError>` (async) | stops listening |
| `bus.dropped_signals() -> int` (async) | how many were lost, because more than 1024 waited |

## Offer your own object

Describe the interface, then `export` it at a path with one handler for all requests. With a name of your own, others can find you.

```myla fragment
import std.dbus as dbus
import std.task as task
from std.dbus import Value, Request, Reply

#main
async fun main() {
    let bus = (await dbus.session()).expect("no session bus")
    async let connection = bus.run()
    let counter = dbus.interface("org.example.Counter").method("Add", "i", "i").property("Count", "i")
    let _ = await bus.export("/org/example/counter", [counter], async (r: Request) => {
        return match r {
            Call(m) => Reply.Return([Value.Int32(m.body[0].as_int().unwrap_or(0) as int + 1)])
            Get(path, interface, name) => Reply.Return([Value.Int32(5)])
            Set(path, interface, name, value) => dbus.failed("read-only")
        }
    })
    let _ = await bus.request_name("org.example.Counter")
    await task.sleep(60000)
    await bus.close()
    let _ = await connection
}
```

Try it from a terminal: `gdbus call --session -d org.example.Counter -o /org/example/counter -m org.example.Counter.Add 41` prints `(42,)`.

| Function or method | Does |
| --- | --- |
| `interface(name: str) -> Interface` | an empty description |
| `method(name, args, result)`, `property(name, signature)`, `writable_property(name, signature)`, `signal(name, signature)` | adds one, with the signatures of its values |
| `bus.export(path: str, interfaces: [Interface], handler: async (Request) -> Reply) -> Result<(), DbusError>` (async) | offers an object |
| `bus.export_tree(prefix: str, interfaces: [Interface], handler: async (Request) -> Reply) -> Result<(), DbusError>` (async) | offers all paths at and below `prefix` with one handler |
| `bus.unexport(path: str) -> bool` (async) | stops offering it |
| `bus.request_name(name: str, flags: uint32 = 0) -> Result<NameReply, DbusError>` (async) | takes a name |
| `bus.release_name(name: str) -> Result<(), DbusError>` (async) | gives it back |
| `bus.emit(path: str, interface: str, member: str, args: [Value]) -> Result<(), DbusError>` (async) | sends a signal |
| `bus.emit_properties_changed(path: str, interface: str, changed: [(str, Value)], invalidated: [str]) -> Result<(), DbusError>` (async) | tells others that properties have changed |

- **The handler** gets a `Request`: `Call(message)`, `Get(path, interface, property)` or `Set(path, interface, property, value)`. It answers with a `Reply`: `Return(values)` or `Error(name, text)`; `failed(text)` is a general error.
- Calls that don't fit your description are refused before they reach the handler. Reading the description (`introspect`) and `ping` work without your help.
- Each request runs in a task of its own, so a handler may call other programs.
- **`request_name`** gives a `NameReply`: `PrimaryOwner` (it is yours), `AlreadyOwner`, `InQueue` (you get it when the owner leaves) or `Exists`. The flags `NAME_ALLOW_REPLACEMENT`, `NAME_REPLACE_EXISTING` and `NAME_DO_NOT_QUEUE` can be combined with `|`.

## Errors

`DbusError` can be printed and compared. `message()` says it in words.

| Error | Cause |
| --- | --- |
| `Remote(str, str)` | the other program answered with an error: its name (also `name()`) and text |
| `TimedOut` | no answer in time |
| `Closed` | the connection has ended |
| `Io(IoError)`, `Address(str)`, `Auth(str)` | connecting failed: the socket, the address, the login |
| `Invalid(str)` | what you wanted to send isn't allowed, for example a wrong path |
| `Malformed(str)` | what arrived isn't valid |
| `Unsupported(str)` | no D-Bus on this system |

## Messages

The parts above are enough for most programs. Below them are messages, which you can build, send and take apart yourself:

```myla
import std.dbus as dbus

fun main() {
    var m = dbus.signal("/org/example", "org.example.Box", "Moved", [dbus.ints([10, 20])])
    m.serial = 7
    let bytes = dbus.encode(m).expect("a valid message")
    if let Ok(back) = dbus.decode(bytes) { print(f"{back.member} {back.body[0]}") }
    if let Err(e) = dbus.decode(bytes[0:20]) { print(e) }
}
// output:
// Moved (10, 20)
// malformed message: cut short
```

A `Message` has `kind` (a `MessageKind`: `Call`, `Return`, `Error`, `Signal`), `path`, `interface`, `member`, `destination`, `sender`, `body` (the values), `signature`, `error_name`, `serial`, `reply_serial` and `flags` (`NO_REPLY_EXPECTED`, `NO_AUTO_START`, `ALLOW_INTERACTIVE_AUTHORIZATION`).

| Function or method | Does |
| --- | --- |
| `method_call(destination: str, path: str, interface: str, member: str, args: [Value]) -> Message` | a call |
| `signal(path: str, interface: str, member: str, args: [Value]) -> Message` | a signal |
| `m.reply(args: [Value]) -> Message`, `m.error(name: str, text: str) -> Message` | the answer to a call |
| `m.arg(i: int) -> Option<Value>`, `m.error_text() -> str`, `m.expects_reply() -> bool` | one value; an error's text; whether an answer is wanted |
| `bus.call_message(m: Message, timeout_ms: int = 25000) -> Result<Message, DbusError>` (async) | sends a call and gives the whole answer |
| `bus.send(m: Message) -> Result<uint32, DbusError>` (async) | sends without waiting; gives the serial number |
| `encode(m: Message) -> Result<[uint8], DbusError>`, `decode(b: [uint8]) -> Result<Message, DbusError>` | to bytes and back; set `serial` to something other than 0 first |
| `message_length(b: [uint8]) -> Result<int, DbusError>` | how long the message at the start of `b` is; 0 if fewer than 16 bytes are there |
| `marshal(vs: [Value]) -> Result<[uint8], DbusError>`, `unmarshal(sig: str, b: [uint8], big: bool = false) -> Result<[Value], DbusError>` | only the values to bytes and back; `big` for big-endian bytes |

Checks and descriptions:

| Item | Is |
| --- | --- |
| `valid_path(p)`, `valid_bus_name(s)`, `valid_interface(s)`, `valid_member(s)`, `valid_signature(s)`, `single_type(s)` | whether a text is a valid path, name, signature, or the signature of exactly one value |
| `introspection_xml(ifaces: [Interface], kids: [str]) -> str` | the XML description of an object |
| `parse_address(s: str) -> Result<[BusAddress], DbusError>` | the sockets in an address, each with `path` and `guid` |
| `session_address() -> Result<str, DbusError>`, `system_address() -> str` | the address `session` and `system` use |
| `MethodInfo`, `PropertyInfo`, `SignalInfo` | the entries of an `Interface` |
| `BUS_NAME`, `BUS_PATH`, `BUS_INTERFACE` | the names of the bus itself |
| `PEER`, `INTROSPECTABLE`, `PROPERTIES` | the names of the standard interfaces |
| `ERROR_FAILED`, `ERROR_UNKNOWN_METHOD`, `ERROR_UNKNOWN_OBJECT`, `ERROR_UNKNOWN_INTERFACE`, `ERROR_UNKNOWN_PROPERTY`, `ERROR_PROPERTY_READ_ONLY`, `ERROR_INVALID_ARGS` | the names of the standard errors |
| `DEFAULT_TIMEOUT_MS`, `MAX_MESSAGE`, `MAX_ARRAY`, `MAX_DEPTH` | the limits: 25 seconds, 128 MiB, 64 MiB, 64 levels |

## Pitfalls

- **Nothing ever answers**: `bus.run()` isn't running beside your code.
- **Not everything of D-Bus is here**: messages can't carry file descriptors, a program can't listen for connections without a bus, and only local addresses with the system's own sign-in work.
- **No desktop, no session bus**: on a server or in a container `session()` fails.
- **Values have exact types.** A method that wants a `Uint32` refuses an `Int32`; look at the signature in the other program's documentation.
- **Options (`a{sv}`) hold variants.** `dict_sv` wraps them for you.
- **Close the connection** when you are done.

## See also

[[Language/Standard-library/Net]], [[Language/Standard-library/Task]].

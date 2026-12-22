# std.http

Load web pages, talk to web services, and write web servers. The client fetches and sends data; the server calls a function of yours for each request, and a router picks the function by the address.

Only plain `http://` works: `https://` gives `Unsupported`. On WebAssembly nothing can be sent or received. Bodies are strings of bytes; JSON comes from [[Language/Standard-library/Json]].

[TOC]

```myla
import std.http as http
from std.http import Request, Response
import std.net as net

fun handle(r: Request) -> Response {
    if r.path() == "/hello" {
        return http.response(200, f"hello, {r.query()[0].1}").with_header("Content-Type", "text/plain")
    }
    if r.method == "POST" {
        return http.response(201, f"got {r.body.len()} bytes")
    }
    return http.response(404, "no such page")
}

async fun client(port: int) {
    let base = f"http://127.0.0.1:{port}"
    var c = http.client()
    match await c.get_async(base + "/hello?name=Ada") {
        Ok(r) => print(f"{r.status} {r.header("Content-Type").unwrap_or("")}: {r.text()}")
        Err(e) => print(f"error: {e}")
    }
    match await c.post_async(base + "/upload", "some data") {
        Ok(r) => print(f"{r.status} {r.reason}: {r.text()}")
        Err(e) => print(f"error: {e}")
    }
    match await c.get_async(base + "/nowhere") {
        Ok(r) => print(f"{r.status} {r.reason}")
        Err(e) => print(f"error: {e}")
    }
    c.close()
    match await http.fetch_async("https://example.com/") {
        Ok(r) => print("fetched")
        Err(e) => print(f"error: {e}")
    }
}

#main
async fun main() {
    var l = match net.listen(net.addr(net.loopback(), 0)) {
        Ok(l) => l
        Err(e) => { panic("can't listen") }
    }
    let port = match l.local_addr() {
        Ok(a) => a.port
        Err(e) => { panic("no address") }
    }
    // a server that answers three requests and returns, beside the client
    async let served = http.serve_n(l, 3, handle)
    await client(port)
    match await served {
        Ok(n) => print(f"served {n}")
        Err(e) => print(f"server: {e}")
    }
    let c = l.close()
}
// output:
// 200 text/plain: hello, Ada
// 201 Created: got 9 bytes
// 404 Not Found
// error: unsupported: https
// served 3
```

## The client

| Function | Result |
| --- | --- |
| `get(url: str) -> Result<Response, HttpError>`, `fetch(url)` | `GET url`, over a connection of its own (`fetch` is the same, its first name) |
| `post(url: str, body: str)` | `POST url` with the body |
| `send(r: Request)` | The request `r`, over a connection of its own (`Connection: close`) |
| `get_async(url)`, `fetch_async(url)`, `post_async(url, body)`, `send_async(r)` (async) | The same, the task waiting |
| `client() -> Client` | A client that keeps its connection open between requests (keep-alive) |
| `Client`: `send(r)`, `get(url)`, `post(url, body)`, and `send_async`, `get_async`, `post_async` (async) | A request over the connection kept from the last one, when it goes to the same host and port and the server allowed it, else over a new one |
| `Client`: `close()` | The kept connection closed |

(`exchange_async`, `follow_async`, `exchange`, `reusable`, `kept` and `finish` are the client's own steps.)

`request(method: str, url: str) -> Request` makes a request, which these methods change, each giving a new one:

| Method | The request with |
| --- | --- |
| `with_header(name, value)` | A header field added (after those it has) |
| `with_body(body)` | The body |
| `with_timeout(ms)` | A time limit for the whole exchange, redirects included (none by default): `TimedOut` then |
| `with_redirects(n)` | At most `n` redirects followed (5 by default; 0: the 3xx response is given back) |
| `with_decompress(on)` | `Accept-Encoding` sent and the body decoded (`true` by default), or neither |
| `with_limits(header_bytes, body_bytes)` | The response's limits: a head of 64 KiB and a body of 1 GiB by default. The body's counts the bytes received, before decoding: a small gzip body can decode to much more. A body is a `str`, so it has 2,147,483,647 bytes at most whatever the limit: a longer one is `BodyTooLarge`. A negative limit is a runtime error naming it |

What a client sends, besides the request line and the request's own headers: `Host` (first, from the URL, unless the request has one), `Accept-Encoding: gzip, deflate` unless the request has one or doesn't decompress, `Connection: close` from `send` and the functions (not from a `Client`), and `Content-Length` when there is a body (or the method is `POST`, `PUT` or `PATCH`) and it isn't chunked. A request with `Transfer-Encoding: chunked` has its body sent in chunks, with its `trailers`, and no `Content-Length`; another transfer coding is `Unsupported`, as the client doesn't apply it. The framing is always the body's: a `Content-Length` of the request's own is replaced by the body's length, so the head can't disagree with what follows it; two `Host` fields, or one that isn't a host and port, are `BadHeader`, as the server refuses them. No `User-Agent` is sent unless you add one.

What it does with the response:

- **Informational responses** (1xx but 101) are skipped. Their heads count against the response's head limit (`with_limits`), so a server that sends them without end gives `HeadersTooLarge`.
- **Redirects** are followed: 301, 302, 303, 307 and 308 with a `Location`, resolved against the URL by `url.resolve` (RFC 3986, section 5.2, dot segments removed: [[Language/Standard-library/Url]]), with the URL's fragment when the `Location` has none (RFC 9110, section 10.2.2); a 303, and a 301 or 302 to a `POST`, becomes a `GET` without a body; another host gets no `Authorization`, `Proxy-Authorization` and `Cookie`. Past the limit it is `TooManyRedirects`. `response.url` is the URL the response came from.
- **Compressed bodies** (`Content-Encoding: gzip`, `x-gzip`, `deflate` as zlib or raw DEFLATE, several in turn) are decoded through [[Language/Standard-library/Compress]], and lose their `Content-Encoding` and `Content-Length` headers, as Go's client does. An unknown coding is left as it is. Each decoding step gives at most the request's body limit (`with_limits`, 1 GiB by default), as `max_output`: a body of a few kilobytes that stands for gigabytes (a decompression bomb, two codings too) is `BodyTooLarge`, not decoded whole.
- **Keep-alive.** A `Client` keeps the connection after a response that allows it (HTTP/1.1 without `Connection: close`, HTTP/1.0 with `Connection: keep-alive`, a body with a length). A request over a kept connection that the server had closed meanwhile (the connection ends, or is reset, before any byte of a response) is sent again, once, on a new connection, if its method is idempotent (`GET`, `HEAD`, `OPTIONS`, `TRACE`, `PUT`, `DELETE`, RFC 9110 section 9.2.2): the server may have acted on the request before it closed, so a `POST` or `PATCH` is never sent twice (RFC 9112, section 9.3.1). Before such a request goes over a kept connection, the client looks, without waiting, whether the server closed it meanwhile, and uses a new one if so; a server that closes it after that look gives the request's error (`Closed`, or `Io(ConnectionReset)`).
- **Time limits.** The sync forms give each wait (connecting, sending, receiving) what is left of the request's time; the async ones run the exchange under `task.timeout`.

## The server

| Function | Result |
| --- | --- |
| `serve(addr: SocketAddr, handler: (Request) -> Response) -> Result<(), HttpError>` (async) | Requests on `addr` answered by `handler`, with the default options, until the task is cancelled |
| `serve_with(l: TcpListener, o: ServerOptions, handler: async (Request) -> Response) -> Result<int, HttpError>` (async) | Requests on the listener `l` answered by the async `handler`, as `o` says; the number answered |
| `serve_n(l: TcpListener, n: int, handler: (Request) -> Response) -> Result<int, HttpError>` (async) | `n` requests answered, then it returns: the form for tests |
| `server_options() -> ServerOptions` | The defaults |
| `response(status: int, body: str) -> Response` | A response with the status's reason phrase and the body; `with_header(name, value)` and `with_trailer(name, value)` add to it |

`ServerOptions` has these fields:

| Field | Default | Meaning |
| --- | --- | --- |
| `workers` | 64 | How many requests are served at once, each by a task of its own; a connection waiting for its next request, or for the rest of one begun, holds none |
| `max_connections` | 1024 | How many connections are kept open between their requests at most (negative: no limit): past it, the kept one that has waited longest since it last got on is closed for the new one |
| `max_requests` | -1 | The requests answered before it returns (negative: no limit); one whose answer couldn't be sent, its connection closed under it, isn't counted, and a request beyond those being answered waits until they are |
| `max_header_bytes` | 65536 | A request's head (and its trailers) at most: 431 past it |
| `max_body_bytes` | 16777216 | A request's body at most (16 MiB): 413 past it, and past 2,147,483,647 bytes (a `str`'s most) whatever the limit. The bodies of the requests kept waiting for more of them share `workers` times it: past that, 503 |
| `keep_alive_ms` | 60000 | How long after it was accepted a connection takes new requests (negative: as long as the client keeps it) |
| `idle_ms` | 5000 | How long a connection waits for a request to begin, its first and each next one: then it is closed without an answer |
| `read_ms` | 20000 | How long a request's head may take from its first byte, and its body from the head's end, with that time again after each 16 KiB of it (a body comes at 800 bytes a second at least): then 408 and the connection closed |
| `write_ms` | 30000 | How long a response may take to send each 64 KiB of it: then the connection is closed (meanwhile it waits parked) |

Each time is in milliseconds; a negative one is no limit.

The server runs `workers` tasks, and a keeper task when `idle_ms`, `keep_alive_ms`, `read_ms` or `write_ms` limits a connection. A connection waiting for a request, its first or its next, is parked on the reactor: a socket watched with no task, no worker and no frame held, its deadline beside it. So is a connection whose request has begun and whose next bytes haven't come: its parser, with what it read, is kept for the worker that takes it up when they come, and its deadline is the request's `read_ms`. The listener is parked the same way. When a parked socket becomes readable (a request began, or the client closed it), the reactor puts it on the server's ready list and wakes one worker: on the listener the worker accepts what waits (up to 64 connections, each parked at once) and parks the listener again; on a connection it reads the request, calls the handler, sends the response, serves the next request at once if the client sent it already (pipelining), and parks the connection again. So `workers` is how many requests are served at once, and silent, idle or dribbling connections don't take any: 64 silent connections, renewed every 4.5 s, kept a default server from answering anyone before, and so did 64 that each sent one byte, renewed every 19 s; hundreds now don't delay a request. `max_connections` bounds the connections kept: past it, the kept one that has waited longest since it last got on is closed (its client opens another when it has a request): one waiting for a request since it was parked, one whose request has begun since its head began or 16 KiB more of its body came. With the one whose time runs out first, 1,024 connections that each sent one byte (parked for `read_ms`) made every new one (parked for `idle_ms`) the one closed: 99 of 100 clients went unanswered; now each new one closes one of theirs. Structured concurrency is why the workers are a fixed pool: no task outlives the scope that starts it, so a task started for each new connection would keep its frame until the server returned. The handler, and what it captures, is copied into each worker (values cross into tasks as copies): keep large data out of its captures, or use few workers.

It stops when its task is cancelled (`task.cancel`, `task.timeout`: every wait in it ends), when `max_requests` requests were answered (it cancels its workers then), or when accepting fails for good; the connections still open, parked or not, are closed then. A connection is closed when the client closes it, after a request that says `Connection: close` (or an HTTP/1.0 one without `keep-alive`), and when one of its time limits passes:

- **Waiting for a request** (`idle_ms`, and `keep_alive_ms` after the connection was accepted): the connection is closed without an answer, by the keeper (unless its input has come by then, its wake-up only late: then it is served), which looks every quarter of the shortest of the two and `read_ms` (from 10 ms to a second), so the limit is kept to within that. The parked connections are kept in the order of their deadlines, so a look costs what it closes. A response sent from a little before `keep_alive_ms` (a tenth of it, at most a second) says `Connection: close`, so a keep-alive client doesn't send a request that won't be read.
- **Reading a request** (`read_ms`): the head must come within it from its first byte; the body within it from the head's end, and again after each 16 KiB. Then the request is answered `408 Request Timeout` and the connection closed: by the worker that takes it up when more comes after the time, or by the keeper's look when nothing does. Between its pieces the request waits parked, so a client that dribbles its head (slowloris) or its body holds no worker. The bodies kept so are what the workers held before: `workers` times `max_body_bytes` at most (1 GiB by default); a body that would take them past it is answered `503 Service Unavailable` and its connection closed. `keep_alive_ms` doesn't cut a request that began: a slow upload is read whole.
- **The handler** has no time limit.
- **Sending a response** (`write_ms`): a client that doesn't read (or takes more than `write_ms` for each 64 KiB) has its connection closed: by the worker that takes it up when its socket takes a little more after the time, or by the keeper's look. While it waits its response is parked and holds no worker.

A worker reads what the socket has and sends what it takes without waiting; a request in pieces is parked between them, its parser kept in an actor of the server's by the connection, which reads each next piece on in place (an actor call each time it waits, none for a request that comes whole; a piece crosses into the actor, not the body so far: taking the request out and putting it back copied it twice, so a byte dribbled after 15 MB cost two copies of 15 MB), and a response its socket doesn't take at once is parked the same way, in an actor of the server's that sends each next piece in place (its pieces cross into the actor once, when it is parked); only a wait to send more past the room for parked responses (`workers` times `max_body_bytes`) is a task's with its time limit (`task.timeout`), and never the last worker's that isn't so waiting, which parks its response within twice the room, so that a parked response always has a worker to go on with it when every other one waits on a client that reads the parked one first, so a request that comes and goes at once costs no task, no timer and no actor call.

With `MYLA_HTTP_TRACE` set (to anything) in its environment, a server writes what happens to its parked sockets to the standard error, one line each, `http-trace`, the milliseconds since it began and the event: each park (its handle, its client's port, its deadline in the same milliseconds, its tag and the count parked), each socket a worker takes ready, each look of the keeper (how long its sleep took of the quarter it asked) and each socket it found expired (whether it was readable then) and dropped. It is a test's tool for a connection kept past its time; a request costs a line or two, so a server under load is slowed by it.

What the server writes: the status line (`HTTP/1.1`, the response's `reason` or the status's standard phrase), the response's headers but its framing, then `Content-Length`, or `Transfer-Encoding: chunked` with the trailers when the response has trailers and the client speaks HTTP/1.1; `Connection: close` when it closes, `Connection: keep-alive` to an HTTP/1.0 client it keeps. A `HEAD` gets the head alone, with the body's length (or the response's own `Content-Length`). 1xx, 204 and 304 have no body. A request with `Expect: 100-continue` gets `100 Continue` before its body is read. A request that can't be read is answered with its status and closed: 400 (malformed, no `Host` in HTTP/1.1, two `Host` fields or one that isn't a host and port), 408 (not read within `read_ms`), 413, 431, 501 (a transfer coding other than chunked), 503 (a body past the room for the bodies kept), 505 (HTTP/2 and others); a response the handler made that can't be sent (a header with CR or LF) is a 500.

## The router

A router answers each request with the route that matches it best: a route is a method, a path pattern and a handler, `(Request) -> Response`; a router holds its routes under a base path and is a handler itself (`r.handler()`), so it is what `serve` takes, routers nest (`mount`), static files are a route (`static_files`) and middleware is a function from a handler to a handler (`wrap`). Typed endpoints are functions of `#derive(Json)` types ([[Language/Standard-library/Json]]) that `json` and `json_body` make handlers of.

```myla
import std.http as http
from std.http import Request, Response

#derive(Json)
struct User {
    id: int,
    name: str,
}

#derive(Json)
struct NewUser {
    name: str,
}

fun get_user(req: Request) -> Result<User, Response> {
    let id = req.param_int("id").unwrap_or(0)
    if id == 7 { return Ok(User { id: 7, name: "ada" }) }
    return Err(http.json_error(404, f"no user {id}"))
}

fun create_user(req: Request, u: NewUser) -> Result<User, Response> {
    return Ok(User { id: 8, name: u.name })
}

fun logged(next: (Request) -> Response) -> (Request) -> Response {
    return (req: Request) => {
        let resp = next(req)
        print(f"{req.method} {req.path()} -> {resp.status}")
        return resp
    }
}

fun main() {
    var api = http.router("/api")
    api.get("/users/{id:int}", http.json(get_user))
    api.post("/users", http.json_body(create_user))
    var app = http.router("")
    app.get("/", (req: Request) => http.response(200, "home"))
    app.mount(api)
    app.wrap(logged)
    let h = app.handler()
    // `await http.serve(addr, h)` serves it; here it is called directly
    print(h(http.request("GET", "/api/users/7")).text())
    let created = h(http.request("POST", "/api/users").with_body("{\"name\": \"bob\"}"))
    print(created.text())
    let wrong = h(http.request("PUT", "/api/users"))
    print(wrong.header("Allow").unwrap_or("-"))
}
// output:
// GET /api/users/7 -> 200
// {"id":7,"name":"ada"}
// POST /api/users -> 200
// {"id":8,"name":"bob"}
// PUT /api/users -> 405
// POST
```

| Item | Meaning |
| --- | --- |
| `router(base: str) -> Router` | A router of the routes under `base` (`"/api"`; `""` or `"/"` for the root). The base is literal: a brace in it is a runtime error |
| `Router`: `route(method, path, handler)`; `get`, `post`, `put`, `patch`, `delete(path, handler)` | `handler` for the requests of `method` (`"*"`: any) whose path below the base matches the pattern `path`; one added for the same method and pattern replaces the earlier one. A `GET` route answers `HEAD` too (the server sends the head alone). A malformed pattern is a runtime error naming it (below) |
| `Router`: `mount(sub: Router)` | `sub` below this router's base, at `sub`'s base, with `sub`'s middleware around its routes. `sub` is copied as it is when mounted: routes added to it later don't count |
| `Router`: `static_files(prefix, dir, dot_files = false)` | The regular files below the directory `dir` at `prefix`, for `GET`: `/assets/app.css` is `dir/app.css`, its `Content-Type` by its extension (`content_type(name)`), sent from the file as it is read; anything else is 404 (below) |
| `Router`: `wrap(middleware: ((Request) -> Response) -> (Request) -> Response)` | Middleware around the router's routes: the first added is outermost and sees the request first. It can answer itself (refuse a request without a token), change the request before passing it on, or the response after |
| `Router`: `handler() -> (Request) -> Response` | The router with its middleware, as a handler. Taken when called: middleware and routes added after don't count |
| `Router`: `dispatch(req) -> Response` | The route's response, without the middleware |
| `Request`: `param(name) -> Option<str>`, `param_int(name) -> Option<int>` | The path parameter the route matched, percent-decoded; as an `int` (`None` when it isn't one) |
| `Request`: `query_param(name) -> Option<str>` | The query's first value for `name`, decoded |
| `json<O: ToJson>(f: (Request) -> Result<O, Response>) -> (Request) -> Response` | A handler answering 200 with `f`'s value as JSON (`Content-Type: application/json`), or with the `Err`'s response as it is |
| `json_body<I: FromJson, O: ToJson>(f: (Request, I) -> Result<O, Response>) -> (Request) -> Response` | `json`, with the body decoded to an `I` first: a body that isn't one is 422 with the decoder's error, `{"error": "$.title: missing field"}` |
| `json_response(status, body)`, `json_error(status, message)` | A response of a JSON text; of `{"error": message}` |

A pattern is segments between `/`: a literal (`users`), `{name}` (any one segment), `{name:int}` (one of digits, perhaps after a `-`) or, last, `{name:path}` (the rest of the path, any number of segments, perhaps none). A name is letters, digits and `_`, each used once in a pattern. Anything else is a runtime error when the route is added, naming the pattern and what is wrong: `/files/{p:path}/meta` (`{p:path} isn't the last segment, and a path parameter takes the rest of the path`), `/items/{id:integer}` (an unknown kind), `/items/x{id}` and `/items/{id` (a brace in a segment that isn't a parameter), `/a/{id}/b/{id}`. Empty segments don't count: `/users/7/` is `/users/7`. A path matches when every segment does. Of the routes matching a request's path and method, the most specific answers, whatever the order they were added in: each literal segment counts 3, `{name:int}` 2, `{name}` 1, `{name:path}` 0, and the highest sum wins, the route added first among equals; a mounted router counts like the literal segments of its base. So `/items/new` answers `GET /items/new` beside `/items/{name}`, and `/users/{id:int}` takes `/users/7` while `/users/{name}` takes `/users/me`. A path that some route matches for other methods only is 405 with `Allow` listing them; any other, 404 (`not found`).

`static_files` serves regular files under its directory only. The file's part of the path is percent-decoded and split on every separator of the target (`/`, and on Windows `\` too); an empty segment or `.` is dropped and `..` takes the segment before it off, so a path that would leave the directory is 404 (`/assets/sub/../app.css` is `app.css`; `/assets/..%5csecret` on Windows is 404). Also 404: a dot file's segment (`.env`, `.git/config`) unless `dot_files`, one with a control character, and on Windows one with `<>:"|?*` (a drive, a stream such as `app.css::$DATA`), one ending in a dot or a space (Windows drops them: `app.css.` would be `app.css`), a device's name (`nul`, `CON.txt`, `com1`: the name up to its first dot, in any case) and a short name's `~` and digit (`TOPSEC~1.TXT` may name a dot file). Each part of the path is then looked at without following a link: a directory, then a regular file, else 404. A symbolic link below the directory (a junction too, on Windows) is followed only when where it leads (`fs.canonical`) is under where the directory leads, and the rules above take the path from there: a link to `app.css` or to a directory beside it is served, a link out of the directory, to a dot file (unless `dot_files`) or to a FIFO is 404. On Windows a link that names the directory in another case than its own is refused. A FIFO, a device or a socket is never opened (opening a FIFO would hold a worker until something wrote to it). The server opens the file when it sends the response, without waiting and without following a link at its end, and looks at what it opened: its size is `Content-Length`, and anything but a regular file is 404, so a FIFO or a link swapped in since is refused at once and sends it 64 KiB at a time, so a large file costs no more memory than a small one; a file that shrinks while it is sent closes the connection.

Routes are kept in a map by method and pattern, and a request tries each: a router of a few dozen routes costs a few dozen pattern matches a request. A mounted router passes the rest of the path to the sub-router in the reserved parameter `%rest`, and `static_files` its file in `%file`; a handler sees only the parameters of the route that answered. Handlers are sync: an async handler (one that awaits a database) needs `serve_with` and its own dispatch until routers take async handlers.

## Messages

| Item | Meaning |
| --- | --- |
| `struct Headers { items: [(str, str)] }` | Header fields in order, repeats allowed, names kept as written. `Eq` |
| `headers() -> Headers` | None |
| `Headers`: `get(name) -> Option<str>`, `get_all(name) -> [str]`, `has(name)`, `has_token(name, token)`, `len()` | Names compared without ASCII case; `has_token` looks in the comma-separated values (`has_token("Connection", "close")`) |
| `Headers`: `add(name, value)`, `set(name, value)`, `remove(name)` | Changed in place (`var`): added at the end; every field of the name replaced by one, where the first was; every one taken out |
| `struct Request { method, url, version, headers, body, trailers, peer, timeout_ms, max_redirects, decompress, max_header_bytes, max_body_bytes, params }` | A request. The server's handler gets `url` as the target came (`/path?query`) and `peer`, the client's `SocketAddr`; the fields after `peer` but `params` are the client's; `params` are the path parameters a router matched (`param(name)`) |
| `Request`: `path()`, `query() -> [(str, str)]`, `query_param(name)`, `header(name)`, `text()`, `bytes()`, `param(name)`, `param_int(name)` | The path without the query; the query's pairs decoded ([[Language/Standard-library/Url]]), a name's first value; a header's first value; the body as text and bytes; a path parameter (the router) |
| `struct Response { status, reason, version, headers, body, trailers, url, file }` | A response. `Eq`. `file` is the path of a file its body is sent from (`static_files`'), `""` for none: `body` is empty then, and the server sends the file as it reads it, 64 KiB at a time |
| `Response`: `header(name)`, `is_success()`, `text()`, `bytes()` | A header's first value; 200 to 299; the body as UTF-8 text (each byte that isn't valid UTF-8 replaced by U+FFFD) and as bytes, a `file`'s read |
| `parse_request(text) -> Result<Request, HttpError>` | A whole request: its line, headers and body (by `Content-Length`, or chunked with trailers) |
| `parse_response(text, method = "GET") -> Result<Response, HttpError>` | A whole response to a request with the method (a `HEAD`'s has no body): by `Content-Length`, chunked, or to the end of `text` |
| `format_request(r) -> Result<str, HttpError>` | The request as a `Client` sends it |
| `format_response(r) -> Result<str, HttpError>` | The response as the server sends it to an HTTP/1.1 client |
| `reason(status) -> str` | The standard reason phrase (RFC 9110), "" for a status it doesn't name |

Reading follows RFC 9112. A line ends with CRLF or a bare LF; empty lines before a message are skipped; a header line is `name: value`, the name a token without space before the colon, the value trimmed of spaces and tabs; a line that begins with a space or a tab goes on the previous value (obsolete folding). A value (or a reason phrase) with a NUL or a CR that doesn't end the line is refused, `BadHeader` (`BadStartLine`): another parser could take the CR for a line's end (RFC 9110, section 5.5). A request with two `Host` fields, or one that isn't a host and perhaps a port, is `BadHeader` (RFC 9112, section 3.2). The body: none for a `HEAD`'s response and for 1xx, 204 and 304; chunked when `Transfer-Encoding` ends with `chunked` (chunk extensions checked against RFC 9112's grammar, `;name` or `;name=value` with a token or a quoted string, and otherwise ignored; a chunk line past 4 KiB is `BadChunk`; trailers kept); else `Content-Length` (repeated or listed values must agree); else, in a response, to the end of the connection, and none in a request. A message with both `Transfer-Encoding` and `Content-Length` uses the chunks, and its connection isn't used again; in a request the `Content-Length` must still be a length (`Content-Length: zz` beside chunked is `BadLength`, 400). Writing always uses CRLF, and checks what it writes: a method or header name that isn't a token, or a value with CR, LF or NUL, is `BadHeader` (no header injection).

## Errors

`HttpError` is a bare enum, with `message()` and `Format`; it is `Eq` (two errors are equal when their messages are).

| Variant | Meaning |
| --- | --- |
| `InvalidUrl(str)` | A URL that doesn't parse, is relative, or has no host |
| `Unsupported(str)` | `https`, another scheme, a transfer coding other than chunked, an HTTP version other than 1.x, `sockets` (wasm32) |
| `Io(IoError)` | The connection failed: `ConnectionRefused`, `ConnectionReset`, … ([[Language/Standard-library/Net]]) |
| `TimedOut` | The time given ran out |
| `Closed` | The peer closed the connection before a message began |
| `Truncated` | The connection ended inside a message |
| `BadStartLine` | A request or status line that isn't one |
| `BadHeader` | A header line that isn't one; a header to send that would break the message |
| `BadLength` | A `Content-Length` that isn't a number, or two that differ |
| `BadChunk` | A chunk size that isn't hex, malformed chunk extensions, a chunk line past 4 KiB, a chunk not followed by its line end |
| `HeadersTooLarge`, `BodyTooLarge` | Past the limit (a body's as received, and as each decoding step gives it) |
| `TooManyRedirects` | More redirects than the request allows |
| `Decode(CompressError)` | A gzip or deflate body that doesn't decompress |

## Pitfalls

- **`https://` addresses fail.** Most public web services need them; put a proxy in front, or use a service in your own network.
- **A status such as 404 is not an error**: the answer is `Ok`. Look at `status`.
- **In a task, use the `_async` functions**, so that other tasks go on.
- **A server on `127.0.0.1`** is reachable from this computer only.
- **Text from users in HTML** must be escaped, and a file name from an address must not leave your folder. The router's static files take care of the latter.
- **Set a time limit** for calls to other servers.

## See also

[[Language/Standard-library/Url]], [[Language/Standard-library/Json]], [[Language/Standard-library/Net]], [[Language/Standard-library/Task]].

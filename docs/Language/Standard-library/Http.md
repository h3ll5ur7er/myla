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

The client adds `Host`, `Content-Length` when there is a body, and `Accept-Encoding: gzip, deflate`. It sends no `User-Agent`; add one with `with_header` when a server wants it.

What it does with the response:

- **Informational responses** (1xx but 101) are skipped. Their heads count against the response's head limit (`with_limits`), so a server that sends them without end gives `HeadersTooLarge`.
- **Redirects** are followed: 301, 302, 303, 307 and 308 with a `Location`, resolved against the URL by `url.resolve` (RFC 3986, section 5.2, dot segments removed: [[Language/Standard-library/Url]]), with the URL's fragment when the `Location` has none (RFC 9110, section 10.2.2); a 303, and a 301 or 302 to a `POST`, becomes a `GET` without a body; another host gets no `Authorization`, `Proxy-Authorization` and `Cookie`. Past the limit it is `TooManyRedirects`. `response.url` is the URL the response came from.
- **Compressed bodies** (`Content-Encoding: gzip`, `x-gzip`, `deflate` as zlib or raw DEFLATE, several in turn) are decoded through [[Language/Standard-library/Compress]], and lose their `Content-Encoding` and `Content-Length` headers, as Go's client does. An unknown coding is left as it is. Each decoding step gives at most the request's body limit (`with_limits`, 1 GiB by default), as `max_output`: a body of a few kilobytes that stands for gigabytes (a decompression bomb, two codings too) is `BodyTooLarge`, not decoded whole.
- **Keep-alive.** A `Client` uses its connection again when the server allows it. If the server had closed it meanwhile, a `GET` or another request that is safe to repeat is sent once more; a `POST` is never sent twice.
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

How it behaves:

- **It stops** when its task is cancelled (`task.cancel`, `task.timeout`) or after `max_requests` answers. Open connections are closed then.
- **Many connections, few workers.** Up to `workers` handlers run at once. Connections that are silent or slow don't take one, so they can't block the server.
- **Slow clients.** A connection that sends no request in `idle_ms` is closed. A request that takes longer than `read_ms` is answered with 408; a client that doesn't read its answer within `write_ms` is cut off.
- **Your handler has no time limit.** Set one inside it with `task.timeout`.
- **Requests that can't be read** are answered without calling the handler: 400 (malformed), 413 (body too large), 431 (headers too large), 501, 503 (too many large bodies waiting), 505 (another HTTP version). A handler's answer that can't be sent, such as a header with a line break, becomes a 500.
- **Written for you:** `Content-Length` or chunks, `Connection`, and the status's usual words. A `HEAD` request gets the headers only.

To find out why connections close, set the environment variable `MYLA_HTTP_TRACE`: the server then writes what happens to them to the error output.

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

A pattern is made of the parts between the `/`:

| Part | Fits |
| --- | --- |
| `users` | exactly this |
| `{name}` | any one part |
| `{name:int}` | a whole number |
| `{name:path}` | all the rest; only as the last part |

When several routes fit, the most specific one answers, whatever the order they were added in: `/items/new` before `/items/{name}`, `/users/{id:int}` before `/users/{name}`. A `/` at the end makes no difference. A path that exists for other methods only gets 405, an unknown one 404. A pattern that is wrong stops the program when it is added, with the reason.

`static_files` serves the files below its directory and nothing else: `..` can't lead out, hidden files (`.env`, `.git`) are 404 unless you set `dot_files`, and a symbolic link is followed only when it stays inside. Large files are sent in pieces, so they don't fill the memory.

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

Messages are read strictly, as RFC 9112 has it. A header with a line break or a NUL, a request with two `Host` fields, and lengths that contradict each other are errors, because accepting them would let an attacker confuse two servers. When you write a message, header names and values are checked in the same way.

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

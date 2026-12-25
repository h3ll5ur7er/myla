# std.http

Load web pages, talk to web services, and write web servers.

- The **client** sends a request and gives you the response.
- The **server** calls a function of yours for each request and sends back what it returns.
- The **router** picks the function by the address.

This handler answers one page. A handler is an ordinary function, so you can try it without a network:

```myla
import std.http as http
from std.http import Request, Response

fun handle(r: Request) -> Response {
    if r.path() == "/hello" {
        let name = r.query_param("name").unwrap_or("you")
        return http.response(200, f"hello, {name}")
    }
    return http.response(404, "no such page")
}

fun main() {
    let answer = handle(http.request("GET", "/hello?name=Ada"))
    print(answer.status)
    print(answer.text())
    print(handle(http.request("GET", "/nowhere")).status)
}
// output:
// 200
// hello, Ada
// 404
```

Only `http://` addresses work; `https://` gives the error `unsupported: https`. A WebAssembly program can't use the network, so there every request fails.

[TOC]

## Load a page

`http.get(url)` gives a `Result` with the [response](#the-response):

```myla
import std.http as http

fun main() {
    match http.get("https://example.com/") {
        Ok(r) => print(f"{r.status}: {r.text().len()} bytes")
        Err(e) => print(f"failed: {e}")
    }
}
// output:
// failed: unsupported: https
```

| Function | Sends |
| --- | --- |
| `get(url: str) -> Result<Response, HttpError>` | `GET url`; `fetch(url)` is another name for it |
| `post(url: str, body: str) -> Result<Response, HttpError>` | `POST url` with a body |
| `send(r: Request) -> Result<Response, HttpError>` | a request you have built, see below |

In an `async` function, use `get_async`, `fetch_async`, `post_async` and `send_async` with `await`. Other tasks go on while they wait.

## Build a request

`request(method, url)` makes a `Request`. Its `with_…` methods each give a changed copy, so you can chain them:

```myla
import std.http as http

fun main() {
    let r = http.request("PUT", "http://localhost:8080/notes/3")
        .with_header("Content-Type", "text/plain")
        .with_body("buy milk")
        .with_timeout(2000)
    print(f"{r.method} {r.url}")
    print(r.header("content-type").unwrap_or("none"))
    // match http.send(r) { … } sends it
}
// output:
// PUT http://localhost:8080/notes/3
// text/plain
```

| Method of `Request` | Sets |
| --- | --- |
| `with_header(name: str, value: str)` | one more header |
| `with_body(body: str)` | the body |
| `with_timeout(ms: int)` | the most time the whole exchange may take, in milliseconds; without it, there is no limit |
| `with_redirects(n: int)` | how many redirects to follow: 5 unless you change it, 0 for none |
| `with_decompress(on: bool)` | whether to ask for compressed answers and unpack them (`true` unless you change it) |
| `with_limits(header_bytes: int, body_bytes: int)` | how large the answer may be: 64 KiB of headers and 1 GiB of body unless you change it |

`Host`, `Content-Length` and `Accept-Encoding` are added for you. `User-Agent` isn't; add one when a server asks for it.

What the client does with an answer:

- **Redirects** are followed. `response.url` says where you ended up. After a redirect to another host, `Authorization`, `Proxy-Authorization` and `Cookie` are not sent. A `POST` that is redirected with status 301, 302 or 303 goes on as a `GET` without a body.
- **Compressed bodies** (gzip, deflate) are unpacked. The body limit counts for the unpacked size too, so a small answer can't fill your memory.

## Many requests to one server

A `Client` keeps its connection open, so the next request to the same host is faster:

```myla
import std.http as http
from std.http import Request, Response
import std.net as net

fun handle(r: Request) -> Response {
    return http.response(200, f"{r.method} {r.path()} {r.body}")
}

async fun talk(port: int) {
    let base = f"http://127.0.0.1:{port}"
    var c = http.client()
    if let Ok(r) = await c.get_async(base + "/one") { print(r.text()) }
    if let Ok(r) = await c.post_async(base + "/two", "some data") { print(r.text()) }
    c.close()
}

#main
async fun main() {
    // a small server for the example; port 0 means "any free port"
    var l = net.listen(net.addr(net.loopback(), 0)).expect("can't listen")
    let port = l.local_addr().expect("no address").port
    async let served = http.serve_n(l, 2, handle)
    await talk(port)
    print(await served == Ok(2))
    let _ = l.close()
}
// output:
// GET /one 
// POST /two some data
// true
```

A `Client` (made with `client()`) has the methods `get`, `post`, `send`, `get_async`, `post_async`, `send_async`, which work like the functions, and `close()`. If the server has closed the connection in the meantime, a `GET` is sent again over a new one. A `POST` is never sent twice.

## The response

| Member of `Response` | Gives |
| --- | --- |
| `status: int` | the number: 200 is fine, 404 is "not found" |
| `reason: str` | the words after it, `Not Found` |
| `is_success() -> bool` | whether the status is 200 to 299 |
| `text() -> str` | the body as text |
| `bytes() -> [uint8]` | the body as bytes, for pictures and other data |
| `header(name: str) -> Option<str>` | the first header with this name |
| `headers`, `trailers` | [all headers](#headers), before and after the body |
| `url: str` | the address it came from |
| `version`, `body`, `file` | the HTTP version; the body as it came; the file a static answer is sent from |

## Write a server

`serve` answers requests until the program ends or its task is cancelled:

```myla fragment
#main
async fun main() {
    if let Err(e) = await http.serve(net.addr(net.loopback(), 8080), handle) {
        print(f"server failed: {e}")
    }
}
```

Now `http://127.0.0.1:8080/hello` in a browser on this computer reaches `handle`. To be reachable from others, use `net.unspecified()` in place of `net.loopback()`.

| Function | Does |
| --- | --- |
| `serve(addr: SocketAddr, handler: (Request) -> Response) -> Result<(), HttpError>` (async) | serves on this address with the default options |
| `serve_n(l: TcpListener, n: int, handler: (Request) -> Response) -> Result<int, HttpError>` (async) | answers `n` requests, then returns; useful in tests |
| `serve_with(l: TcpListener, o: ServerOptions, handler: async (Request) -> Response) -> Result<int, HttpError>` (async) | serves with your options and an `async` handler; gives the number of answers |
| `response(status: int, body: str) -> Response` | an answer; add to it with `with_header(name, value)` and `with_trailer(name, value)` |

What your handler finds in the `Request`:

| Member of `Request` | Gives |
| --- | --- |
| `method: str` | `GET`, `POST`, … |
| `path() -> str` | the path without the query, `/hello` |
| `query_param(name: str) -> Option<str>` | one value from the query, decoded |
| `query() -> [(str, str)]` | all of them |
| `header(name: str) -> Option<str>`, `headers` | one header; [all](#headers) |
| `text() -> str`, `bytes() -> [uint8]`, `body` | the body |
| `param(name: str) -> Option<str>`, `param_int(name: str) -> Option<int>`, `params` | the parts of the path a [router](#the-router) matched |
| `peer: Option<SocketAddr>` | the client's address |
| `url`, `version`, `trailers` | the address as it was sent, the HTTP version, headers after the body |

The other fields (`timeout_ms`, `max_redirects`, `decompress`, `max_header_bytes`, `max_body_bytes`) are what the client's `with_…` methods set.

### Options

`server_options()` gives a `ServerOptions` with the defaults. Change what you need and pass it to `serve_with`. Times are in milliseconds; a negative number means "no limit".

| Field | Default | Limits |
| --- | --- | --- |
| `workers` | 64 | handlers running at the same time |
| `max_connections` | 1024 | connections kept open; past it, the one idle for longest is closed |
| `max_requests` | -1 | answers before the server returns |
| `max_header_bytes` | 65536 | a request's headers; larger gives status 431 |
| `max_body_bytes` | 16777216 | a request's body (16 MiB); larger gives 413 |
| `idle_ms` | 5000 | how long a connection may be silent before a request |
| `read_ms` | 20000 | how long the headers may take, and each 16 KiB of the body; longer gives 408 |
| `write_ms` | 30000 | how long the client may take to receive each 64 KiB |
| `keep_alive_ms` | 60000 | how long one connection may send new requests |

Good to know:

- A silent or slow client doesn't take a worker, so it can't block the others.
- **Your handler has no time limit.** Set one inside with `task.timeout`.
- Malformed requests are answered for you (400, 413, 431, 501, 503 or 505); your handler doesn't see them.
- `Content-Length` and `Connection` are written for you. A `HEAD` request gets the headers without the body.
- Set the environment variable `MYLA_HTTP_TRACE` to see on the error output why connections close.

## The router

A router maps methods and paths to handlers. Its `handler()` is what you give to `serve`:

```myla
import std.http as http
from std.http import Request, Response

fun show_user(r: Request) -> Response {
    let id = r.param_int("id").unwrap_or(0)
    return http.response(200, f"user {id}")
}

fun main() {
    var app = http.router("")
    app.get("/", (r: Request) => http.response(200, "home"))
    app.get("/users/{id:int}", show_user)
    let handle = app.handler()
    // await http.serve(address, handle)
    print(handle(http.request("GET", "/users/7")).text())
    print(handle(http.request("GET", "/nothing")).status)
    print(handle(http.request("POST", "/users/7")).status)
}
// output:
// user 7
// 404
// 405
```

An unknown path gives 404. A path that exists only for other methods gives 405.

A part of a path pattern between two `/` can be:

| Part | Fits |
| --- | --- |
| `users` | exactly this |
| `{name}` | any one part |
| `{name:int}` | a whole number |
| `{name:path}` | all the rest; only at the end |

The most specific route answers, whatever the order: `/items/new` wins over `/items/{name}`. A `/` at the end makes no difference. A wrong pattern stops the program when you add it, with the reason.

| Function or method | Does |
| --- | --- |
| `router(base: str) -> Router` | a router for the paths under `base`, such as `"/api"`; `""` for all |
| `get`, `post`, `put`, `patch`, `delete` `(path: str, handler: (Request) -> Response)` | adds a route for this method; a `GET` route answers `HEAD` as well |
| `route(method: str, path: str, handler: (Request) -> Response)` | the same for any method; `"*"` means all. The same method and pattern again replaces the route |
| `mount(sub: Router)` | adds all routes of another router below its base |
| `static_files(prefix: str, dir: str, dot_files: bool = false)` | serves the files in a folder |
| `wrap(middleware)` | puts a function [around every handler](#middleware) |
| `handler() -> (Request) -> Response` | the finished router |
| `dispatch(req: Request) -> Response` | answers one request without the middleware |

`mount` and `handler` take the router as it is at that moment. Add your routes first.

### JSON

With `json` and `json_body`, a handler works with your own types. It returns `Ok(value)`, or `Err` with the response to send instead:

```myla
import std.http as http
import std.data.json as json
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

fun get_user(r: Request) -> Result<User, Response> {
    let id = r.param_int("id").unwrap_or(0)
    if id == 7 { return Ok(User { id: 7, name: "Ada" }) }
    return Err(http.json_error(404, f"no user {id}"))
}

fun create_user(r: Request, u: NewUser) -> Result<User, Response> {
    return Ok(User { id: 8, name: u.name })
}

fun main() {
    var api = http.router("/api")
    api.get("/users/{id:int}", http.json(get_user))
    api.post("/users", http.json_body(create_user))
    let handle = api.handler()
    print(handle(http.request("GET", "/api/users/7")).text())
    print(handle(http.request("GET", "/api/users/9")).text())
    let post = http.request("POST", "/api/users")
    print(handle(post.with_body("{\"name\": \"Bob\"}")).text())
    print(handle(post.with_body("{}")).text())
}
// output:
// {"id":7,"name":"Ada"}
// {"error":"no user 9"}
// {"id":8,"name":"Bob"}
// {"error":"$.name: missing field"}
```

| Function | Gives |
| --- | --- |
| `json<O: ToJson>(f: (Request) -> Result<O, Response>) -> (Request) -> Response` | a handler that sends `f`'s value as JSON |
| `json_body<I: FromJson, O: ToJson>(f: (Request, I) -> Result<O, Response>) -> (Request) -> Response` | the same, with the request's body read as an `I` first; a body that doesn't fit gives status 422 |
| `json_response(status: int, body: str) -> Response` | an answer from JSON text you have |
| `json_error(status: int, message: str) -> Response` | the answer `{"error": message}` |

### Files

`app.static_files("/assets", "public")` serves `public/app.css` as `/assets/app.css`. Only files inside the folder are served: `..` can't lead out, and hidden files such as `.env` give 404 unless you pass `dot_files: true`. A symbolic link works only if it stays inside. The `Content-Type` comes from the file name; `content_type(name: str) -> str` tells which.

### Middleware

Middleware is a function that takes a handler and returns one. Use it for logging, checking a password, or adding a header to every answer:

```myla
import std.http as http
from std.http import Request, Response

fun logged(next: (Request) -> Response) -> (Request) -> Response {
    return (r: Request) => {
        let answer = next(r)
        print(f"{r.method} {r.path()} -> {answer.status}")
        return answer
    }
}

fun main() {
    var app = http.router("")
    app.get("/", (r: Request) => http.response(200, "home"))
    app.wrap(logged)
    let handle = app.handler()
    print(handle(http.request("GET", "/")).text())
}
// output:
// GET / -> 200
// home
```

The middleware added first is outermost: it sees the request first and the answer last. It may answer without calling `next`.

Router handlers can't be `async`. If a handler has to wait, for a database for example, use `serve_with` and choose the function yourself.

## Headers

`Headers` keeps names and values in order. Capitals in names don't matter, and a name may occur more than once.

| Function or method | Does |
| --- | --- |
| `headers() -> Headers` | an empty one |
| `get(name: str) -> Option<str>`, `get_all(name: str) -> [str]` | the first value; all values |
| `has(name: str) -> bool`, `len() -> int` | whether it is there; how many there are |
| `has_token(name: str, token: str) -> bool` | whether a list with commas contains the word |
| `add(name: str, value: str)` | one more at the end |
| `set(name: str, value: str)` | replaces all with this name |
| `remove(name: str)` | removes all with this name |

The pairs are in the field `items`.

## Messages as text

For tests and tools, messages can be read from and written to text without a network:

```myla
import std.http as http

fun main() {
    let text = "HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nhi"
    if let Ok(r) = http.parse_response(text) { print(f"{r.status} {r.text()}") }
    print(http.reason(404))
}
// output:
// 200 hi
// Not Found
```

| Function | Does |
| --- | --- |
| `parse_request(text: str) -> Result<Request, HttpError>` | reads a request |
| `parse_response(text: str, method: str = "GET") -> Result<Response, HttpError>` | reads the response to a request with this method |
| `format_request(r: Request) -> Result<str, HttpError>`, `format_response(r: Response) -> Result<str, HttpError>` | the text that would be sent |
| `reason(status: int) -> str` | the usual words for a status, `""` for an unknown one |

Reading is strict: contradicting lengths or two `Host` headers are errors. A header to send may not contain a line break.

## Errors

`HttpError` says why there is no answer. Print it (`f"{e}"`, `e.message()`), compare it with `==`, or `match` it:

| Error | Cause |
| --- | --- |
| `InvalidUrl(str)` | the address is wrong or has no host |
| `Unsupported(str)` | `https`, another scheme or HTTP version, or no network (WebAssembly) |
| `Io(IoError)` | the connection failed, for example `ConnectionRefused` |
| `TimedOut` | the time was up |
| `Closed`, `Truncated` | the other side closed the connection before or during the message |
| `HeadersTooLarge`, `BodyTooLarge` | more than the limits allow |
| `TooManyRedirects` | more redirects than allowed |
| `BadStartLine`, `BadHeader`, `BadLength`, `BadChunk` | the message isn't valid HTTP; `BadHeader` also for a header of yours that can't be sent |
| `Decode(CompressError)` | the compressed body is damaged |

## Pitfalls

- **`https://` addresses fail.** Most public web services need them. Put a proxy in front, or use a service in your own network.
- **A status such as 404 is not an error**: the result is `Ok`. Look at `status` or `is_success()`.
- **A `get` without `with_timeout` can wait forever.** Set a limit for calls to other servers.
- **In a task, use the `_async` functions.** The others stop all tasks while they wait.
- **A server on `127.0.0.1`** is reachable from this computer only.
- **Text from users in an HTML page** must be escaped, or they can insert scripts.

## See also

[[Language/Standard-library/Url]], [[Language/Standard-library/Json]], [[Language/Standard-library/Net]], [[Language/Standard-library/Task]].

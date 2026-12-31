"""Burn test: `std.http`, an HTTP/1.1 client and server (MYLA-347).

- the Myla server answers Python's `http.client` and `urllib` (keep-alive on
  one connection, `HEAD`, a chunked upload, trailers, a large body) and raw
  sockets (`Expect: 100-continue`, pipelining, bare LF line ends, HTTP/1.0,
  a malformed request, a head and a body past the limits, no `Host`);
- the Myla client talks to Python's `http.server` with a handler of this
  test's: plain, chunked (with a trailer) and close-delimited bodies, gzip
  and deflate ones, redirects (followed, left to the caller, a loop),
  repeated headers, keep-alive, a kept connection the server dropped, and
  the errors: a malformed status line, a body cut short, a bad chunk, a
  head past the limit, a body past it, a timeout, a refused connection,
  `https`, a URL that isn't one;
- the server's time limits (idle, read, write, keep-alive) against silent,
  dribbling, slow-uploading and non-reading clients and a slow handler,
  and 64 silent connections, renewed, against a default server (MYLA-422,
  MYLA-468);
- a client that sends a POST over a kept connection the server dropped
  only once, a GET again (MYLA-422);
- a Myla client and server in one program, three clients at once on the
  reactor.

Each Myla program runs in the self-hosted interpreter and built for the
test's target (`MYLA_TEST_TARGET`: aarch64 under qemu, whose loopback
networking works; on wasm32 there are no sockets, and `HttpOnWasm` checks
that a request and a server are `Unsupported` instead)."""
import gzip
import http.client
import http.server
import os
import socket
import subprocess
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.parse
import urllib.request
import zlib

from ._native import (BUILD_TARGET,
    CAN_BUILD_NATIVE,
    ON_WINDOWS,
    SKIP_REASON,
    TEST_TARGET,
    Program,
    build_and_run_full,
    native_build,
    run_argv,
    selfhost_run,
    write_program,
)
from ._tools import STDLIB_ROOT, selfhost_tool

# (wasm32; Windows has them since MYLA-706)
NO_SOCKETS = TEST_TARGET == "wasm32-wasi"
NO_SOCKETS_WHY = f"{TEST_TARGET} has no sockets (HttpOnWasm checks they are Unsupported)"

PRELUDE = r"""import std.http as http
from std.http import Request, Response, HttpError, Headers
import std.net as net
from std.process import args

fun int_of(s: str) -> int {
    var v = 0
    for c in s {
        v = v * 10 + (c - '0')
    }
    return v
}

fun show(r: Result<Response, HttpError>) -> str {
    return match r {
        Ok(resp) => {
            var sb = StringBuilder()
            let body = resp.text()
            if body.len() > 60 {
                sb.append(f"{resp.status} {resp.reason} ({body.len()} bytes)")
            } else {
                sb.append(f"{resp.status} {resp.reason} [{body}]")
            }
            for name in ["Content-Type", "Content-Encoding", "Content-Length", "Transfer-Encoding", "Set-Cookie", "Location"] {
                for v in resp.headers.get_all(name) {
                    sb.append(f" {name}={v}")
                }
            }
            for kv in resp.trailers.items {
                sb.append(f" trailer {kv.0}={kv.1}")
            }
            sb.build()
        }
        Err(e) => f"error: {e}"
    }
}

"""

# --- the Myla client against Python's http.server --------------------------------

CLIENT = PRELUDE + r"""
#main
async fun main() {
    let port = int_of(args()[1])
    let refused = int_of(args()[2])
    let silent = int_of(args()[3])
    let base = f"http://127.0.0.1:{port}"
    print(show(http.fetch(base + "/plain")))
    print(show(http.fetch(base + "/chunked")))
    print(show(http.get(base + "/close")))
    print(show(http.fetch(base + "/gzip")))
    print(show(http.send(http.request("GET", base + "/gzip").with_decompress(false))))
    print(show(http.fetch(base + "/gzip-chunked")))
    print(show(http.fetch(base + "/deflate")))
    print(show(http.fetch(base + "/redirect")))
    print(show(http.send(http.request("GET", base + "/redirect").with_redirects(0))))
    print(show(http.fetch(base + "/loop")))
    print(show(http.post(base + "/see-other", "form=1")))
    print(show(http.post(base + "/echo", "posted body")))
    print(show(http.send(http.request("PUT", base + "/echo?x=1").with_header("X-Custom", "a").with_header("x-custom", "b").with_body("put"))))
    print(show(http.send(http.request("HEAD", base + "/plain"))))
    print(show(http.fetch(base + "/cookies")))
    print(show(http.fetch(base + "/status/404")))
    print(show(http.fetch(base + "/big?n=300000")))

    // keep-alive: three requests over one connection, then one the server
    // closes after its answer, then one over a connection it dropped
    var c = http.client()
    var ports: [str] = []
    for i in 0..3 {
        match c.get(base + "/whoami") {
            Ok(r) => ports.push(r.body)
            Err(e) => ports.push(f"{e}")
        }
    }
    print(f"one connection: {ports[0] == ports[1] && ports[1] == ports[2]}")
    print(show(c.get(base + "/drop")))
    print(show(c.get(base + "/plain")))
    match c.get(base + "/whoami") {
        Ok(r) => print(f"a new connection after the drop: {r.body != ports[0]}")
        Err(e) => print(f"{e}")
    }
    c.close()

    // the async forms
    print(show(await http.fetch_async(base + "/chunked")))
    print(show(await http.post_async(base + "/echo", "async body")))
    var a = http.client()
    let first = await a.get_async(base + "/whoami")
    let second = await a.get_async(base + "/whoami")
    match first {
        Ok(f) => match second {
            Ok(s) => print(f"async keep-alive: {f.body == s.body}")
            Err(e) => print(f"{e}")
        }
        Err(e) => print(f"{e}")
    }
    a.close()

    // errors
    print(show(http.fetch(base + "/malformed")))
    print(show(http.fetch(base + "/truncated")))
    print(show(http.fetch(base + "/badchunk")))
    print(show(http.fetch(base + "/hugeheader")))
    // informational responses are skipped, their heads counted against the
    // head's limit (MYLA-549): a few, then the response; 30,000 of them
    print(show(http.fetch(base + "/hints")))
    print(show(http.fetch(base + "/many-1xx")))
    print(show(await http.fetch_async(base + "/many-1xx")))
    print(show(http.send(http.request("GET", base + "/big?n=5000").with_limits(65536, 4096))))
    // a gzip bomb: 64 MiB of zeros in 64 KiB, past a limit of 1 MiB once
    // decoded (MYLA-472)
    print(show(http.send(http.request("GET", base + "/bomb").with_limits(65536, 1048576))))
    print(show(http.send(http.request("GET", base + "/slow").with_timeout(300))))
    print(show(await http.send_async(http.request("GET", base + "/slow").with_timeout(300))))
    print(show(http.send(http.request("GET", f"http://127.0.0.1:{silent}/").with_timeout(200))))
    print(show(http.fetch(f"http://127.0.0.1:{refused}/")))
    print(show(await http.fetch_async(f"http://127.0.0.1:{refused}/")))
    print(show(http.fetch("https://127.0.0.1/")))
    print(show(http.fetch("not a url")))
    print(show(http.fetch("http:///nohost")))
}
"""

CLIENT_OUT = """200 OK [plain text] Content-Type=text/plain Content-Length=10
200 OK [Wikipedia] Transfer-Encoding=chunked trailer X-Trailer=done
200 OK [until the end] Content-Type=text/plain
200 OK (160 bytes) Content-Type=text/plain
200 OK [not compressed] Content-Type=text/plain Content-Length=14
200 OK (160 bytes) Content-Type=text/plain Transfer-Encoding=chunked
200 OK [deflated text deflated text deflated text ] Content-Type=text/plain
200 OK [plain text] Content-Type=text/plain Content-Length=10
302 Found [] Content-Length=0 Location=/plain
error: too many redirects
200 OK [GET len=0 body= custom=] Content-Length=23
200 OK [POST len=11 body=posted body custom=] Content-Length=36
200 OK [PUT len=3 body=put custom=a,b] Content-Length=29
200 OK [] Content-Type=text/plain Content-Length=10
200 OK [cookies] Content-Length=7 Set-Cookie=a=1 Set-Cookie=b=2
404 Not Found [missing] Content-Length=7
200 OK (300000 bytes) Content-Length=300000
one connection: true
200 OK [dropped after this] Content-Length=18
200 OK [plain text] Content-Type=text/plain Content-Length=10
a new connection after the drop: true
200 OK [Wikipedia] Transfer-Encoding=chunked trailer X-Trailer=done
200 OK [POST len=10 body=async body custom=] Content-Length=35
async keep-alive: true
error: malformed request or status line
error: connection closed inside a message
error: malformed chunked body
error: headers too large
200 OK [after the hints] Content-Length=15
error: headers too large
error: headers too large
error: body too large
error: body too large
error: timed out
error: timed out
error: timed out
error: connection failed: ConnectionRefused
error: connection failed: ConnectionRefused
error: unsupported: https
error: invalid URL: not a url
error: invalid URL: http:///nohost
"""


class Handler(http.server.BaseHTTPRequestHandler):
    """The endpoints the Myla client is tested against."""

    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def answer(self, status: int, body: bytes, headers=(), content_type: str | None = None):
        self.send_response(status)
        if content_type:
            self.send_header("Content-Type", content_type)
        for name, value in headers:
            self.send_header(name, value)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def body(self) -> bytes:
        n = int(self.headers.get("Content-Length", "0"))
        return self.rfile.read(n)

    def raw(self, data: bytes):
        self.wfile.write(data)
        self.wfile.flush()
        self.close_connection = True

    def chunked(self, chunks: list[bytes], headers=(), trailers=()):
        self.send_response(200)
        for name, value in headers:
            self.send_header(name, value)
        self.send_header("Transfer-Encoding", "chunked")
        self.end_headers()
        for c in chunks:
            self.wfile.write(b"%x\r\n%s\r\n" % (len(c), c))
        self.wfile.write(b"0\r\n")
        for name, value in trailers:
            self.wfile.write(f"{name}: {value}\r\n".encode())
        self.wfile.write(b"\r\n")

    def do_HEAD(self):
        self.do_GET()

    def do_PUT(self):
        self.do_POST()

    def do_POST(self):
        path = self.path.split("?")[0]
        body = self.body()
        if path == "/see-other":
            self.answer(303, b"", [("Location", "/echo")])
        else:
            self.echo(body)

    def echo(self, body: bytes):
        custom = ",".join(self.headers.get_all("X-Custom") or [])
        text = f"{self.command} len={len(body)} body={body.decode()} custom={custom}".encode()
        self.answer(200, text)

    def do_GET(self):
        path, _, query = self.path.partition("?")
        if path == "/plain":
            self.answer(200, b"plain text", content_type="text/plain")
        elif path == "/chunked":
            self.chunked([b"Wiki", b"pedia"], trailers=[("X-Trailer", "done")])
        elif path == "/close":
            self.send_response(200)
            self.send_header("Content-Type", "text/plain")
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(b"until the end")
            self.close_connection = True
        elif path == "/gzip":
            if "gzip" in self.headers.get("Accept-Encoding", ""):
                self.answer(200, gzip.compress(b"compressed text " * 10), [("Content-Encoding", "gzip")],
                            content_type="text/plain")
            else:
                self.answer(200, b"not compressed", content_type="text/plain")
        elif path == "/gzip-chunked":
            data = gzip.compress(b"compressed text " * 10)
            self.chunked([data[:7], data[7:30], data[30:]],
                         headers=[("Content-Type", "text/plain"), ("Content-Encoding", "gzip")])
        elif path == "/deflate":
            self.answer(200, zlib.compress(b"deflated text " * 3), [("Content-Encoding", "deflate")],
                        content_type="text/plain")
        elif path == "/redirect":
            self.answer(302, b"", [("Location", "/plain")])
        elif path == "/loop":
            self.answer(302, b"", [("Location", "/loop")])
        elif path == "/echo":
            self.echo(b"")
        elif path == "/cookies":
            self.answer(200, b"cookies", [("Set-Cookie", "a=1"), ("Set-Cookie", "b=2")])
        elif path == "/status/404":
            self.answer(404, b"missing")
        elif path == "/big":
            n = int(query.split("=")[1])
            self.answer(200, b"x" * n)
        elif path == "/whoami":
            self.answer(200, str(self.client_address[1]).encode())
        elif path == "/drop":
            # answered as if the connection stays, then closed
            self.answer(200, b"dropped after this")
            self.close_connection = True
        elif path == "/bomb":
            c = zlib.compressobj(9, zlib.DEFLATED, 31)
            data = b"".join(c.compress(bytes(1 << 20)) for _ in range(64)) + c.flush()
            self.answer(200, data, [("Content-Encoding", "gzip")])
        elif path == "/slow":
            time.sleep(1.0)
            self.answer(200, b"late")
        elif path == "/malformed":
            self.raw(b"HTTP/1.1 OK nope\r\n\r\n")
        elif path == "/truncated":
            self.raw(b"HTTP/1.1 200 OK\r\nContent-Length: 100\r\n\r\nonly ten b")
        elif path == "/badchunk":
            self.raw(b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\nzz\r\n")
        elif path == "/hugeheader":
            self.raw(b"HTTP/1.1 200 OK\r\nX-Big: " + b"a" * 70000 + b"\r\nContent-Length: 0\r\n\r\n")
        elif path == "/hints":
            self.raw(b"HTTP/1.1 103 Early Hints\r\nLink: </style.css>; rel=preload\r\n\r\n" * 3
                     + b"HTTP/1.1 100 Continue\r\n\r\nHTTP/1.1 200 OK\r\nContent-Length: 15\r\n\r\nafter the hints")
        elif path == "/many-1xx":
            self.raw(b"HTTP/1.1 100 Continue\r\n\r\n" * 30000 + b"HTTP/1.1 200 OK\r\nContent-Length: 5\r\n\r\nafter")
        else:
            self.answer(404, b"no such page")


class QuietServer(http.server.ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address):
        # a client that gave up (the timeouts) is a broken pipe here
        pass


class PythonServer:
    """Python's threading HTTP server on 127.0.0.1, in a thread."""

    def __init__(self):
        self.server = QuietServer(("127.0.0.1", 0), Handler)
        self.server.daemon_threads = True
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()


def stop(proc: subprocess.Popen) -> None:
    """The server `proc` killed and waited for: on Windows a program still
    running (TerminateProcess doesn't wait) can't have its file removed with
    the test's directory."""
    proc.kill()
    proc.wait()


def free_port() -> int:
    """A port nothing listens on (bound, then closed)."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def run_both(source: str, args=()) -> tuple[str, str, int]:
    """`source` in the self-hosted interpreter and built for the test's
    target, which must agree; their (stdout, stderr, exit)."""
    with tempfile.TemporaryDirectory() as tmp:
        path = write_program(tmp, source)
        interp = selfhost_run(path, list(args))
        native = build_and_run_full(Program(path), args=list(args), argv0=path)
    assert interp == native, f"interpreter {interp!r} != native {native!r}"
    return interp


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
@unittest.skipIf(NO_SOCKETS, NO_SOCKETS_WHY)
class MylaClient(unittest.TestCase):
    def test_against_pythons_http_server(self):
        server = PythonServer()
        # a listener that never accepts: a connection is made (the backlog),
        # and nothing ever answers
        silent = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        silent.bind(("127.0.0.1", 0))
        silent.listen(8)
        try:
            args = [str(server.port), str(free_port()), str(silent.getsockname()[1])]
            self.assertEqual(run_both(CLIENT, args), (CLIENT_OUT, "", 0))
        finally:
            silent.close()
            server.close()


# --- the Myla server against Python's clients --------------------------------------

SERVER = PRELUDE + r"""from std.io import println

fun handle(r: Request) -> Response {
    let path = r.path()
    if path == "/hello" {
        return http.response(200, "hello\n").with_header("Content-Type", "text/plain")
    }
    if path == "/echo" {
        var sb = StringBuilder()
        sb.append(f"{r.method} {r.version} body={r.body} len={r.body.len()}")
        for q in r.query() {
            sb.append(f" q[{q.0}={q.1}]")
        }
        for kv in r.headers.items {
            if kv.0.len() > 2 && (kv.0[0] == 'X' || kv.0[0] == 'x') && kv.0[1] == '-' {
                sb.append(f" h[{kv.0}={kv.1}]")
            }
        }
        for kv in r.trailers.items {
            sb.append(f" t[{kv.0}={kv.1}]")
        }
        let from_here = match r.peer {
            Some(a) => a.ip.is_loopback()
            None => false
        }
        sb.append(f" loopback={from_here}")
        return http.response(200, sb.build())
    }
    if path == "/trailers" {
        return http.response(200, "with trailers").with_trailer("X-Checksum", "42")
    }
    if path == "/big" {
        var n = 0
        for q in r.query() {
            if q.0 == "n" {
                n = int_of(q.1)
            }
        }
        var sb = StringBuilder()
        for i in 0..n {
            sb.append_byte(120)
        }
        return http.response(200, sb.build())
    }
    if path == "/bye" {
        return http.response(200, "bye").with_header("Connection", "close")
    }
    if path == "/bad-header" {
        return http.response(200, "x").with_header("X-Bad", "a\r\nInjected: 1")
    }
    return http.response(404, "no such page")
}

#main
async fun main() {
    let n = int_of(args()[1])
    var l = match net.listen(net.addr(net.loopback(), 0)) {
        Ok(l) => l
        Err(e) => { panic("listen") }
    }
    match l.local_addr() {
        Ok(a) => println(f"{a.port}")
        Err(e) => panic("local_addr")
    }
    var o = http.server_options()
    o.max_requests = n
    o.max_header_bytes = 8192
    o.max_body_bytes = 1000000
    o.workers = 8
    match await http.serve_with(l, o, async (r: Request) => handle(r)) {
        Ok(k) => println(f"served {k}")
        Err(e) => println(f"server: {e}")
    }
    let c = l.close()
}
"""

# The requests the Python side makes that the server counts (the last one
# ends it).
SERVER_REQUESTS = 19


def recv_all(s: socket.socket) -> bytes:
    """What `s` receives until the peer closes."""
    out = b""
    while True:
        b = s.recv(65536)
        if not b:
            return out
        out += b


def recv_response(s: socket.socket) -> bytes:
    """One response with a Content-Length, read from `s`."""
    data = b""
    while b"\r\n\r\n" not in data:
        b = s.recv(65536)
        if not b:
            return data
        data += b
    head, _, rest = data.partition(b"\r\n\r\n")
    n = 0
    for line in head.split(b"\r\n")[1:]:
        name, _, value = line.partition(b":")
        if name.strip().lower() == b"content-length":
            n = int(value)
    while len(rest) < n:
        b = s.recv(65536)
        if not b:
            break
        rest += b
    return head + b"\r\n\r\n" + rest


def python_clients(test: unittest.TestCase, port: int) -> None:
    """Python's clients against the Myla server: SERVER_REQUESTS requests
    that reach the handler, and those its limits refuse."""
    def raw(data: bytes, wait_close: bool = True) -> bytes:
        with socket.create_connection(("127.0.0.1", port), timeout=30) as s:
            s.sendall(data)
            return recv_all(s) if wait_close else recv_response(s)

    # what the limits and the parser refuse, answered and closed (none of
    # them is counted)
    for request, status in [
        (b"BLAH\r\n\r\n", b"400 Bad Request"),
        (b"GET / HTTP/1.1\r\nBad Header\r\n\r\n", b"400 Bad Request"),
        (b"GET / HTTP/1.1\r\nHost: x\r\nX-Big: " + b"a" * 9000 + b"\r\n\r\n", b"431 Request Header Fields Too Large"),
        (b"POST / HTTP/1.1\r\nHost: x\r\nContent-Length: 2000000\r\n\r\n", b"413 Content Too Large"),
        (b"POST / HTTP/1.1\r\nHost: x\r\nTransfer-Encoding: gzip\r\n\r\n", b"501 Not Implemented"),
        (b"GET / HTTP/2.0\r\n\r\n", b"505 HTTP Version Not Supported"),
        (b"POST / HTTP/1.1\r\nHost: x\r\nContent-Length: 1x\r\n\r\n", b"400 Bad Request"),
        # a length beside chunked must still be one (MYLA-549)
        (b"POST / HTTP/1.1\r\nHost: x\r\nContent-Length: zz\r\nTransfer-Encoding: chunked\r\n\r\n1\r\nx\r\n0\r\n\r\n",
         b"400 Bad Request"),
        # H7 (MYLA-422): a chunk size that would take body_len + size past
        # int32 is 413, on every runner (it killed a checked server, and a
        # plain one waited for 2 GiB past its limit)
        (b"POST / HTTP/1.1\r\nHost: x\r\nTransfer-Encoding: chunked\r\n\r\n1\r\nx\r\n7fffffff\r\n", b"413 Content Too Large"),
        (b"POST / HTTP/1.1\r\nHost: x\r\nTransfer-Encoding: chunked\r\n\r\n1 junk\r\nx\r\n0\r\n\r\n", b"400 Bad Request"),
        # two Host fields, a NUL and a bare CR in a value
        (b"GET / HTTP/1.1\r\nHost: x\r\nHost: y\r\n\r\n", b"400 Bad Request"),
        (b"GET / HTTP/1.1\r\nHost: x\r\nX-A: a\x00b\r\n\r\n", b"400 Bad Request"),
        (b"GET / HTTP/1.1\r\nHost: x\r\nX-A: a\rX-B: b\r\n\r\n", b"400 Bad Request"),
    ]:
        out = raw(request)
        test.assertTrue(out.startswith(b"HTTP/1.1 " + status + b"\r\n"), (request[:40], out))
        test.assertIn(b"Connection: close\r\n", out)

    # http.client: keep-alive on one connection (6 requests)
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=30)
    conn.request("GET", "/hello")
    r = conn.getresponse()
    test.assertEqual((r.status, r.reason, r.read(), r.getheader("Content-Type")), (200, "OK", b"hello\n", "text/plain"))
    sock = conn.sock
    conn.request("POST", "/echo?a=1&b=x+y", body=b"data", headers={"X-One": "1", "x-two": "2"})
    r = conn.getresponse()
    test.assertEqual(r.read(), b"POST HTTP/1.1 body=data len=4 q[a=1] q[b=x y] h[X-One=1] h[x-two=2] loopback=true")
    conn.request("GET", "/trailers")
    r = conn.getresponse()
    test.assertEqual((r.getheader("Transfer-Encoding"), r.read()), ("chunked", b"with trailers"))
    conn.request("HEAD", "/hello")
    r = conn.getresponse()
    test.assertEqual((r.status, r.getheader("Content-Length"), r.read()), (200, "6", b""))
    conn.request("PUT", "/echo", body=iter([b"ab", b"cd"]), encode_chunked=True)
    r = conn.getresponse()
    test.assertEqual(r.read(), b"PUT HTTP/1.1 body=abcd len=4 loopback=true")
    conn.request("GET", "/big?n=200000")
    r = conn.getresponse()
    test.assertEqual(r.read(), b"x" * 200000)
    test.assertIs(conn.sock, sock, "one connection for all six")
    conn.close()

    # urllib (a connection of its own, closed after) and a 404 (2)
    with urllib.request.urlopen(f"http://127.0.0.1:{port}/hello", timeout=30) as u:
        test.assertEqual((u.status, u.read()), (200, b"hello\n"))
    try:
        urllib.request.urlopen(f"http://127.0.0.1:{port}/nowhere", timeout=30)
        test.fail("a 404 is an HTTPError")
    except urllib.error.HTTPError as e:
        test.assertEqual((e.code, e.read()), (404, b"no such page"))

    # Expect: 100-continue: the head, `100 Continue`, then the body (1)
    with socket.create_connection(("127.0.0.1", port), timeout=30) as s:
        s.sendall(b"POST /echo HTTP/1.1\r\nHost: x\r\nExpect: 100-continue\r\nContent-Length: 4\r\n\r\n")
        test.assertEqual(s.recv(100), b"HTTP/1.1 100 Continue\r\n\r\n")
        s.sendall(b"late")
        test.assertTrue(recv_response(s).endswith(b"\r\n\r\nPOST HTTP/1.1 body=late len=4 loopback=true"))

    # two requests pipelined in one write (2), bare LF line ends (1)
    out = raw(b"GET /hello HTTP/1.1\r\nHost: x\r\n\r\nGET /echo HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n")
    test.assertEqual(out.count(b"HTTP/1.1 200 OK"), 2)
    test.assertTrue(out.endswith(b"GET HTTP/1.1 body= len=0 loopback=true"))
    test.assertIn(b"Connection: close\r\n", out)
    out = raw(b"GET /hello HTTP/1.1\nHost: x\nConnection: close\n\n")
    test.assertTrue(out.startswith(b"HTTP/1.1 200 OK\r\n") and out.endswith(b"\r\n\r\nhello\n"))

    # HTTP/1.0: closed after the answer, or kept with keep-alive (3)
    out = raw(b"GET /hello HTTP/1.0\r\n\r\n")
    test.assertTrue(out.startswith(b"HTTP/1.1 200 OK\r\n") and b"Connection: close\r\n" in out)
    with socket.create_connection(("127.0.0.1", port), timeout=30) as s:
        s.sendall(b"GET /hello HTTP/1.0\r\nConnection: keep-alive\r\n\r\n")
        first = recv_response(s)
        test.assertIn(b"Connection: keep-alive\r\n", first)
        s.sendall(b"GET /echo HTTP/1.0\r\n\r\n")
        test.assertTrue(recv_all(s).endswith(b"GET HTTP/1.0 body= len=0 loopback=true"))

    # a response that asks to close (1); one whose header can't be sent (1)
    out = raw(b"GET /bye HTTP/1.1\r\nHost: x\r\n\r\n")
    test.assertTrue(b"Connection: close\r\n" in out and out.endswith(b"bye"))
    out = raw(b"GET /bad-header HTTP/1.1\r\nHost: x\r\n\r\n")
    test.assertTrue(out.startswith(b"HTTP/1.1 500 Internal Server Error\r\n"), out)

    # a chunked upload with a trailer (1), and last a request without Host
    # (1), answered 400 and counted: the server ends after it
    out = raw(b"POST /echo HTTP/1.1\r\nHost: x\r\nTransfer-Encoding: chunked\r\nConnection: close\r\n\r\n"
              b"3\r\nabc\r\n0\r\nX-Sum: 3\r\n\r\n")
    test.assertTrue(out.endswith(b"body=abc len=3 t[X-Sum=3] loopback=true"), out)
    out = raw(b"GET /hello HTTP/1.1\r\n\r\n")
    test.assertTrue(out.startswith(b"HTTP/1.1 400 Bad Request\r\n"), out)


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
@unittest.skipIf(NO_SOCKETS, NO_SOCKETS_WHY)
class MylaServer(unittest.TestCase):
    def test_answers_pythons_clients(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_program(tmp, SERVER, "server.my")
            binary = os.path.join(tmp, "server")
            native_build(Program(path), binary)
            checked = os.path.join(tmp, "server-checked")
            native_build(Program(path), checked, checked=True)
            forms = {
                "interpreted": ([selfhost_tool("main"), "interp", path, str(SERVER_REQUESTS), "--stdlib", STDLIB_ROOT],
                                None),
                "built": run_argv(binary, binary, [str(SERVER_REQUESTS)]),
                "built --checked": run_argv(checked, checked, [str(SERVER_REQUESTS)]),
            }
            for name, (argv, exe) in forms.items():
                with self.subTest(server=name):
                    proc = subprocess.Popen(argv, executable=exe, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                            text=True)
                    try:
                        port = proc.stdout.readline().strip()
                        if not port.isdigit():
                            proc.kill()
                            self.fail(port + proc.stderr.read())
                        python_clients(self, int(port))
                        rest, err = proc.communicate(timeout=60)
                    finally:
                        stop(proc)
                    self.assertEqual((rest, err, proc.returncode), (f"served {SERVER_REQUESTS}\n", "", 0))


# --- how long the server keeps a connection ----------------------------------------

KEEP_SERVER = PRELUDE + r"""from std.io import println
import std.task as task

#main
async fun main() {
    var l = match net.listen(net.addr(net.loopback(), 0)) {
        Ok(l) => l
        Err(e) => { panic("listen") }
    }
    match l.local_addr() {
        Ok(a) => println(f"{a.port}")
        Err(e) => panic("local_addr")
    }
    var o = http.server_options()
    o.keep_alive_ms = int_of(args()[1])
    o.workers = 2
    let f = async () => await http.serve_with(l, o, async (r: Request) => http.response(200, "ok"))
    match await task.timeout(int_of(args()[2]), f) {
        Some(_) => println("ended")
        None => println("stopped")
    }
}
"""


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
@unittest.skipIf(NO_SOCKETS, NO_SOCKETS_WHY)
class KeepAlive(unittest.TestCase):
    def test_idle_and_busy_connections_are_closed_in_time(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_program(tmp, KEEP_SERVER, "keep.my")
            binary = os.path.join(tmp, "keep")
            native_build(Program(path), binary)
            args = ["400", "4000"]
            forms = {
                "interpreted": ([selfhost_tool("main"), "interp", path, *args, "--stdlib", STDLIB_ROOT], None),
                "built": run_argv(binary, binary, args),
            }
            for name, (argv, exe) in forms.items():
                with self.subTest(server=name):
                    proc = subprocess.Popen(argv, executable=exe, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                            text=True)
                    try:
                        port = int(proc.stdout.readline())
                        get = b"GET / HTTP/1.1\r\nHost: x\r\n\r\n"
                        # idle after one request: closed by the keeper
                        with socket.create_connection(("127.0.0.1", port), timeout=10) as s:
                            s.sendall(get)
                            first = recv_response(s)
                            t0 = time.monotonic()
                            self.assertNotIn(b"Connection: close", first)
                            self.assertEqual(s.recv(100), b"")
                            self.assertLess(time.monotonic() - t0, 3)
                        # busy: told to close with a response once the time
                        # is (nearly) up, then closed
                        with socket.create_connection(("127.0.0.1", port), timeout=10) as s:
                            t0 = time.monotonic()
                            count = 0
                            while True:
                                s.sendall(get)
                                r = recv_response(s)
                                self.assertTrue(r.startswith(b"HTTP/1.1 200 OK\r\n"), r)
                                count += 1
                                if b"Connection: close\r\n" in r:
                                    break
                                time.sleep(0.02)
                            elapsed = time.monotonic() - t0
                            self.assertEqual(s.recv(100), b"")
                            self.assertGreater(count, 3)
                            self.assertTrue(0.25 < elapsed < 3, elapsed)
                        rest, err = proc.communicate(timeout=30)
                    finally:
                        stop(proc)
                    self.assertEqual((rest, err, proc.returncode), ("stopped\n", "", 0))


# --- the server's time limits (MYLA-422) -------------------------------------------

TIME_SERVER = PRELUDE + r"""from std.io import println
import std.task as task
import std.time as time

fun handle(r: Request) -> Response {
    if r.path() == "/big" {
        // 8 MiB, doubled up
        var s = "x"
        while s.len() < 8388608 {
            s = s + s
        }
        return http.response(200, s)
    }
    if r.path() == "/huge" {
        // 16 MiB (MYLA-927)
        var s = "y"
        while s.len() < 16777216 {
            s = s + s
        }
        return http.response(200, s)
    }
    if r.path() == "/echo" {
        return http.response(200, r.body)
    }
    if r.path() == "/file" {
        // the file `?p=` names, sent from the file (`Response.file`)
        var f = http.response(200, "")
        f.file = r.query_param("p").unwrap_or("")
        return f
    }
    return http.response(200, "ok")
}

async fun answer(r: Request, over: task.Notifier) -> Response {
    if r.path() == "/stop" {
        over.notify_one()
    }
    if r.path() == "/sleep" {
        await task.sleep(700)
    }
    if r.path() == "/busy" {
        // its worker held 700 ms, no other task run on it meanwhile
        let end = time.now_ms() + 700
        while time.now_ms() < end {
        }
    }
    return handle(r)
}

fun time_of(s: str) -> int {
    return if s == "-" { -1 } else { int_of(s) }
}

// args: how long it runs at most (a GET of /stop ends it before, as its
// time does), then `d` for the default options or the workers, keep_alive_ms, idle_ms, read_ms and write_ms (`-`: none), and
// maybe max_connections and max_body_bytes
#main
async fun main() {
    var l = match net.listen(net.addr(net.loopback(), 0)) {
        Ok(l) => l
        Err(e) => { panic("listen") }
    }
    match l.local_addr() {
        Ok(a) => println(f"{a.port}")
        Err(e) => panic("local_addr")
    }
    var o = http.server_options()
    let a = args()
    if a[2] != "d" {
        o.workers = int_of(a[2])
        o.keep_alive_ms = time_of(a[3])
        o.idle_ms = time_of(a[4])
        o.read_ms = time_of(a[5])
        o.write_ms = time_of(a[6])
        if a.len() > 7 {
            o.max_connections = int_of(a[7])
        }
        if a.len() > 8 {
            o.max_body_bytes = int_of(a[8])
        }
    }
    let over = task.notifier()
    let f = async () => {
        let served = await http.serve_with(l, o, async (r: Request) => await answer(r, over))
        over.notify_one()
        return task.cancelled()
    }
    async let stopped = f()
    let asked = await over.wait_timeout(int_of(a[1]))
    task.cancel(stopped)
    println(if await stopped { "stopped" } else { "ended" })
}
"""


# How long TIME_SERVER runs at most, in ms, should its test not end it: long
# past what any test needs, on a busy machine too (one of 10 s cut a slow
# reader's response there)
AT_MOST = "600000"

# A server's time limit, in ms, that no test reaches: what holds a worker holds
# it that long. So a request answered within a client's own SOON was answered
# by a worker nothing held, whatever the machine took for it; one that a held
# worker keeps from its answer fails by its client's timeout (MYLA-2600: with
# limits of 5 s and answers wanted within one, a busy machine failed both ways)
NEVER_MS = "120000"
SOON = 40       # seconds


def ask_to_stop(port: int) -> None:
    """TIME_SERVER told that its test is done (`/stop`), so that nobody waits
    for its time to pass (MYLA-2051: 300 of the suite's 350 s were such waits).
    It is cancelled as its time cancels it; the answer may be cut by that."""
    try:
        quick_get(port, timeout=10, path="/stop")
    except OSError:
        pass


def quick_get(port: int, timeout: float = 3, path: str = "/") -> tuple[bytes, float]:
    """A GET (of `path`) on a connection of its own, closed after: the response and how
    long it took."""
    t0 = time.monotonic()
    with socket.create_connection(("127.0.0.1", port), timeout=timeout) as s:
        s.sendall(f"GET {path} HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n".encode())
        return recv_all(s), time.monotonic() - t0


def sockets_of(pid: int) -> int:
    """How many sockets the process `pid` has open (Linux's /proc)."""
    n = 0
    for fd in os.listdir(f"/proc/{pid}/fd"):
        try:
            n += os.readlink(f"/proc/{pid}/fd/{fd}").startswith("socket:")
        except OSError:   # closed meanwhile
            pass
    return n


def socket_states(pid: int) -> str:
    """The TCP sockets of the process `pid` (Linux's /proc): each one's
    local and remote port, state and bytes queued to send and to read, for
    a test's message."""
    inodes = set()
    for fd in os.listdir(f"/proc/{pid}/fd"):
        try:
            link = os.readlink(f"/proc/{pid}/fd/{fd}")
        except OSError:
            continue
        if link.startswith("socket:["):
            inodes.add(link[8:-1])
    states = {"01": "ESTABLISHED", "06": "TIME_WAIT", "07": "CLOSE", "08": "CLOSE_WAIT", "0A": "LISTEN"}
    out = []
    for table in ("tcp", "tcp6"):
        try:
            with open(f"/proc/{pid}/net/{table}", encoding="ascii") as fh:
                rows = fh.read().splitlines()[1:]
        except OSError:
            continue
        for row in rows:
            w = row.split()
            if w[9] in inodes:
                tx, rx = (int(x, 16) for x in w[4].split(":"))
                out.append(f"{int(w[1].split(':')[1], 16)}->{int(w[2].split(':')[1], 16)} "
                           f"{states.get(w[3], w[3])} tx {tx} rx {rx}")
    return "; ".join(out) or "none"


def windows_cpu_seconds(pid: int) -> float:
    """The CPU time (user and kernel) the Windows process `pid` has used,
    from GetProcessTimes (MYLA-926: no /proc there)."""
    import ctypes
    from ctypes import wintypes
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.OpenProcess.restype = wintypes.HANDLE
    k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    k32.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
    k32.CloseHandle.argtypes = [wintypes.HANDLE]
    handle = k32.OpenProcess(0x1000, False, pid)      # PROCESS_QUERY_LIMITED_INFORMATION
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        times = [wintypes.FILETIME() for _ in range(4)]   # created, exited, kernel, user
        if not k32.GetProcessTimes(handle, *(ctypes.byref(t) for t in times)):
            raise ctypes.WinError(ctypes.get_last_error())
        return sum(t.dwHighDateTime << 32 | t.dwLowDateTime for t in times[2:]) / 1e7   # 100 ns units
    finally:
        k32.CloseHandle(handle)


def wait_for_sockets(pid: int, n: int, limit: float) -> int:
    """Waits, at most `limit` seconds, until the process `pid` has at most
    `n` sockets open; how many it has."""
    deadline = time.monotonic() + limit
    while (have := sockets_of(pid)) > n and time.monotonic() < deadline:
        time.sleep(0.02)
    return have


def end_of(s: socket.socket, limit: float) -> tuple[bytes, float]:
    """What `s` receives until it ends (the end of the stream or a reset),
    and when, at most `limit` seconds from now."""
    t0 = time.monotonic()
    s.settimeout(limit)
    out = b""
    try:
        while True:
            b = s.recv(65536)
            if not b:
                break
            out += b
    except ConnectionResetError:
        pass
    return out, time.monotonic() - t0


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
@unittest.skipIf(NO_SOCKETS, NO_SOCKETS_WHY)
class TimeLimits(unittest.TestCase):
    """The server's `idle_ms`, `read_ms`, `write_ms` and `keep_alive_ms`
    against Python's raw sockets: slow, silent and non-reading clients (the
    review's t_slow.py, M23)."""

    def forms(self, tmp: str, args: list[str]):
        path = os.path.join(tmp, "times.my")
        if not os.path.exists(path):
            write_program(tmp, TIME_SERVER, "times.my")
            native_build(Program(path), os.path.join(tmp, "times"))
        binary = os.path.join(tmp, "times")
        return {
            "interpreted": ([selfhost_tool("main"), "interp", path, AT_MOST, *args, "--stdlib", STDLIB_ROOT], None),
            "built": run_argv(binary, binary, [AT_MOST, *args]),
        }

    def serve(self, argv, exe, check, env=None, trace=False):
        """The server `argv` run, `check(port)` against it, and its output
        checked once it stopped. With `trace`, the server writes its lot's
        trace (MYLA_HTTP_TRACE, MYLA-863) to its standard error, which a
        thread reads as it comes (`self.trace`: each line with the test's
        time since the port came) and which isn't its output."""
        if trace:
            env = dict(env or {}, MYLA_HTTP_TRACE="1")
        # (no standard input of this process's: where that is a socket, the
        # count of the server's sockets had one too many, MYLA-2061)
        proc = subprocess.Popen(argv, executable=exe, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, text=True,
                                env=dict(os.environ, **env) if env else None)
        self.server_pid = proc.pid
        self.trace = []
        reader = None
        try:
            port = int(proc.stdout.readline())
            self.trace_t0 = time.monotonic()
            if trace:
                def read_trace():
                    for line in proc.stderr:
                        self.trace.append((time.monotonic() - self.trace_t0, line.rstrip("\n")))
                reader = threading.Thread(target=read_trace, daemon=True)
                reader.start()
            check(port)
            ask_to_stop(port)
            if trace:
                rest = proc.stdout.read()
                proc.wait(timeout=60)
                reader.join(10)
                err = "".join(line + "\n" for _, line in self.trace if not line.startswith("http-trace "))
            else:
                rest, err = proc.communicate(timeout=60)
        finally:
            stop(proc)
            if trace:
                if reader is not None:
                    reader.join(10)
                proc.stdout.close()
                proc.stderr.close()
        self.assertEqual((rest, err, proc.returncode), ("stopped\n", "", 0))

    def closed_late(self, closed_at: list, t2: float) -> str:
        """What a test whose server closed every connection, but late, knows
        (MYLA-863): when the test saw each tenth socket closed (seconds after
        its wait began at `t2`), and the server's trace of its keeper."""
        lines = [f"{len(closed_at)} sockets closed; the wait began {t2 - self.trace_t0:.2f} s after the server's port came",
                 "closed, seconds into the wait, every 30th socket: "
                 + " ".join(f"{t:.2f}" for t in closed_at[::30]) + f" … {closed_at[-1]:.2f}"]
        time.sleep(0.3)
        keeper = [(t, line) for t, line in list(self.trace) if "keeper" in line]
        lines.append(f"{len(keeper)} keeper lines, {len(self.trace)} trace lines in all; the keeper's:")
        lines += [f"  [{t:7.2f}] {line}" for t, line in keeper[-60:]]
        return "\n".join(lines)

    def kept_too_long(self, socks: list, i: int, t2: float, port: int) -> str:
        """What a test that found `socks[i]` still open 7 s after it began
        to wait for the server to close them all (at `t2`) knows (MYLA-863):
        which of `socks` are still open, whether the server still answers,
        when `socks[i]` was closed if it was within 35 s more, and the
        server's trace (`serve`'s `trace`) of those connections and of its
        keeper."""
        lines = [f"socket {i} of {len(socks)} not closed {time.monotonic() - t2:.2f} s after the wait began,"
                 f" {t2 - self.trace_t0:.2f} s after the server's port came"]
        still = []
        for j in range(i, len(socks)):
            socks[j].settimeout(0)
            try:
                state = "data" if socks[j].recv(65536) else "closed"
            except BlockingIOError:
                state = "open"
            except OSError as e:
                state = type(e).__name__
            if state != "closed":
                still.append(f"{j}@{socks[j].getsockname()[1]}:{state}")
        lines.append(f"{len(still)} of sockets {i}.. not closed: {' '.join(still[:20])}")
        try:
            out, took = quick_get(port, timeout=5)
            lines.append(f"a new request: {out[:15]!r} in {took:.2f} s")
        except OSError as e:
            lines.append(f"a new request: {type(e).__name__} {e}")
        out, took = end_of(socks[i], 35)
        lines.append(f"socket {i}: {'closed' if out == b'' else repr(out[:40])} after {took:.2f} s more")
        time.sleep(0.3)   # (the server notes a close after it)
        ports = {f"port={s.getsockname()[1]} " for s in socks[i:i + 3]}
        for t, line in list(self.trace):
            if "keeper" in line or any(p in line + " " for p in ports):
                lines.append(f"  [{t:7.2f}] {line}")
        return "\n".join(lines[:400])

    def test_idle_non_reading_and_slow_handled_connections(self):
        def check(port):
            # two silent connections hold both workers until idle_ms: then
            # they are closed without an answer, and a request is served
            idle = [socket.create_connection(("127.0.0.1", port), timeout=10) for _ in range(2)]
            time.sleep(0.1)
            out, _ = quick_get(port, timeout=SOON)
            self.assertTrue(out.startswith(b"HTTP/1.1 200 OK\r\n"), out)
            for s in idle:
                self.assertEqual(end_of(s, SOON)[0], b"")
                s.close()
            # two clients that never read an 8 MiB response hold both
            # workers until write_ms passes without progress
            hold = []
            for _ in range(2):
                s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                s.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 4096)
                s.connect(("127.0.0.1", port))
                s.sendall(b"GET /big HTTP/1.1\r\nHost: x\r\n\r\n")
                hold.append(s)
            time.sleep(0.2)
            out, _ = quick_get(port, timeout=SOON)
            self.assertTrue(out.startswith(b"HTTP/1.1 200 OK\r\n"), out)
            # read them once the server has closed both (it keeps its
            # listener only): reading is progress, and a holder read before
            # its write_ms passed gets the whole response (MYLA-555: once in
            # 9 runs under load, the second holder's handler started late)
            # (the condition waited for, at most 30 s: 10 s once weren't
            # enough under a full run's load, MYLA-745; the sockets left
            # say which connection the server kept)
            if BUILD_TARGET == "x86_64-windows":
                # (Wine keeps a socket parked on the reactor in its server,
                # not always among the program's descriptors, MYLA-833; and
                # Windows itself has no /proc to count them in: so the time
                # the server takes, write_ms and its keeper's look)
                time.sleep(2)
            else:
                self.assertEqual(wait_for_sockets(self.server_pid, 1, 30), 1, socket_states(self.server_pid))
            for s in hold:
                got, _ = end_of(s, 5)
                self.assertLess(len(got), 8 << 20, "closed before the whole response")
                s.close()
            # a handler slower than idle_ms and read_ms isn't cut, and its
            # connection is kept
            with socket.create_connection(("127.0.0.1", port), timeout=10) as s:
                s.sendall(b"GET /sleep HTTP/1.1\r\nHost: x\r\n\r\n")
                first = recv_response(s)
                self.assertTrue(first.startswith(b"HTTP/1.1 200 OK\r\n") and first.endswith(b"\r\n\r\nok"), first)
                self.assertNotIn(b"Connection: close", first)
                s.sendall(b"GET / HTTP/1.1\r\nHost: x\r\n\r\n")
                self.assertTrue(recv_response(s).endswith(b"\r\n\r\nok"))

        with tempfile.TemporaryDirectory() as tmp:
            for name, (argv, exe) in self.forms(tmp, ["2", "-", "300", "300", "300"]).items():
                with self.subTest(server=name):
                    self.serve(argv, exe, check)

    def test_slow_readers_hold_no_worker(self):
        # MYLA-833 (M8 of the review of 2026-11-17): a response larger than
        # the socket takes held its worker while its client read slowly,
        # for write_ms each 64 KiB: as many slow readers as workers held
        # them all. A response that doesn't go out at once waits parked
        # until its socket takes more, holding no worker: two slow readers
        # of 8 MiB and two of a 3 MiB file beside a 4-worker server, and a
        # request on a connection of its own is answered; each slow reader
        # then gets its whole response, on a connection kept. (No limit of
        # the server's ends within the test, NEVER_MS: the fourth reader has
        # idled as long as the three before it took, MYLA-2600.)
        data = bytes((i * 7 + (i >> 9)) & 255 for i in range(3 * 1024 * 1024 + 123))

        def check(port, big_file):
            slow = []
            for i in range(4):
                s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                s.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 4096)
                s.settimeout(SOON)
                s.connect(("127.0.0.1", port))
                path = b"/big" if i % 2 == 0 else b"/file?p=" + urllib.parse.quote(big_file).encode()
                s.sendall(b"GET " + path + b" HTTP/1.1\r\nHost: x\r\n\r\n")
                slow.append(s)
            time.sleep(0.3)
            for _ in range(3):
                out, _ = quick_get(port, timeout=SOON)
                self.assertTrue(out.startswith(b"HTTP/1.1 200 OK\r\n"), out)
                time.sleep(0.2)
            for i, s in enumerate(slow):
                r = recv_response(s)
                head, _, body = r.partition(b"\r\n\r\n")
                self.assertTrue(head.startswith(b"HTTP/1.1 200 OK\r\n"), head)
                if i % 2 == 0:
                    self.assertEqual((len(body), body.count(b"x")), (8 << 20, 8 << 20), head)
                else:
                    self.assertEqual((len(body), body == data), (len(data), True), head[-200:])
                s.sendall(b"GET / HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n")
                out, _ = end_of(s, SOON)
                self.assertTrue(out.startswith(b"HTTP/1.1 200 OK\r\n") and out.endswith(b"\r\n\r\nok"), out)
                s.close()

        with tempfile.TemporaryDirectory() as tmp:
            big_file = os.path.join(tmp, "big.bin")
            with open(big_file, "wb") as f:
                f.write(data)
            for name, (argv, exe) in self.forms(tmp, ["4", "-", NEVER_MS, NEVER_MS, NEVER_MS]).items():
                with self.subTest(server=name):
                    self.serve(argv, exe, lambda port: check(port, big_file))

    def test_parked_responses_get_a_worker_past_their_room(self):
        # MYLA-927: past the room for parked responses (`workers` times
        # `max_body_bytes`, here 2 times 10 MB) a worker sent its response
        # itself, waiting on its socket; with both workers so held by
        # clients that read another connection's parked response first,
        # the parked one had no worker to go on with it, and the held ones
        # were cut after write_ms. Three responses of 16 MiB to clients
        # with a receive buffer of 64 KiB, asked one after another and read
        # in that order: the first parked, the second past the room, the
        # third too, which held the last worker. Each comes whole (before:
        # the first after write_ms, then 5 s, the others cut, 6 runs of 6).
        size = 16 << 20

        def check(port):
            socks = []
            for _ in range(3):
                s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                s.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 65536)
                s.settimeout(SOON)
                s.connect(("127.0.0.1", port))
                s.sendall(b"GET /huge HTTP/1.1\r\nHost: x\r\n\r\n")
                socks.append(s)
                time.sleep(0.4)
            for i, s in enumerate(socks):
                r = recv_response(s)
                head, _, body = r.partition(b"\r\n\r\n")
                self.assertTrue(head.startswith(b"HTTP/1.1 200 OK\r\n"), (i, head[:200]))
                self.assertEqual(len(body), size, f"response {i} cut after {len(body)} bytes")
                s.close()

        with tempfile.TemporaryDirectory() as tmp:
            for name, (argv, exe) in self.forms(tmp, ["2", "-", NEVER_MS, NEVER_MS, NEVER_MS, "100",
                                                      "10000000"]).items():
                with self.subTest(server=name):
                    self.serve(argv, exe, check)

    def test_what_the_server_opens_is_what_it_checks(self):
        # MYLA-842: a response's file was looked at by `static_files` and
        # opened later, when it was sent, and only then checked: a FIFO
        # swapped in meanwhile blocked the worker in its open until
        # something wrote to it, and a link was followed. The server opens
        # the file without waiting and without following a link at the
        # end, then checks what it opened: the FIFO and the link are 404 at
        # once, on a one-worker server, and a regular file is served.
        def check(port, d):
            cases = [("fifo", b"HTTP/1.1 404 Not Found\r\n"), ("link", b"HTTP/1.1 404 Not Found\r\n"),
                     ("a.txt", b"HTTP/1.1 200 OK\r\n")]
            if BUILD_TARGET == "x86_64-windows" and not ON_WINDOWS:
                # Wine shows a Unix link as what it names (the Windows
                # runner's `files/links` opens a link on Windows itself)
                cases = [c for c in cases if c[0] != "link"]
            if ON_WINDOWS:
                # (Windows has no FIFOs)
                cases = [c for c in cases if c[0] != "fifo"]
            for name, want in cases:
                path = urllib.parse.quote(os.path.join(d, name)).encode()
                with socket.create_connection(("127.0.0.1", port), timeout=SOON) as s:
                    s.sendall(b"GET /file?p=" + path + b" HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n")
                    out, _ = end_of(s, SOON)
                    self.assertTrue(out.startswith(want), (name, out))
                    if name == "a.txt":
                        self.assertTrue(out.endswith(b"\r\n\r\nhello"), out)

        with tempfile.TemporaryDirectory() as tmp:
            d = os.path.join(tmp, "www")
            os.mkdir(d)
            with open(os.path.join(d, "a.txt"), "w") as f:
                f.write("hello")
            if not ON_WINDOWS:
                os.mkfifo(os.path.join(d, "fifo"))
            os.symlink("a.txt", os.path.join(d, "link"))
            for name, (argv, exe) in self.forms(tmp, ["1", "-", "5000", "5000", "5000"]).items():
                with self.subTest(server=name):
                    self.serve(argv, exe, lambda port: check(port, d), {"MYLA_THREADS": "1"})

    def test_a_request_that_came_while_the_server_was_busy(self):
        # MYLA-756: a parked connection whose request came before its idle
        # time ran out, while the program's one worker was held, is served
        # once the worker is free, not dropped unread by the keeper (which
        # ran before the poller had said the connection was readable)
        def check(port):
            with socket.create_connection(("127.0.0.1", port), timeout=10) as quiet:
                time.sleep(0.1)
                with socket.create_connection(("127.0.0.1", port), timeout=10) as busy:
                    busy.sendall(b"GET /busy HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n")
                    time.sleep(0.1)
                    quiet.sendall(b"GET / HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n")
                    first, _ = end_of(busy, 10)
                second, _ = end_of(quiet, 10)
            self.assertTrue(first.startswith(b"HTTP/1.1 200 OK\r\n"), first)
            self.assertTrue(second.startswith(b"HTTP/1.1 200 OK\r\n") and second.endswith(b"\r\n\r\nok"), second)

        with tempfile.TemporaryDirectory() as tmp:
            for name, (argv, exe) in self.forms(tmp, ["1", "-", "400", "5000", "5000"]).items():
                with self.subTest(server=name):
                    self.serve(argv, exe, check, {"MYLA_THREADS": "1"})

    def test_slow_requests(self):
        def check(port):
            # an upload slower than keep_alive_ms, within read_ms: read
            # whole, answered, then the connection closes
            with socket.create_connection(("127.0.0.1", port), timeout=10) as s:
                s.sendall(b"POST /echo HTTP/1.1\r\nHost: x\r\nContent-Length: 6\r\n\r\n")
                for _ in range(6):
                    s.sendall(b"z")
                    time.sleep(0.1)
                out, _ = end_of(s, SOON)
                self.assertTrue(out.startswith(b"HTTP/1.1 200 OK\r\n") and out.endswith(b"\r\n\r\n" + b"z" * 6), out)
                self.assertIn(b"Connection: close\r\n", out)
            # a head dribbled a byte at a time: 408 once read_ms passed
            with socket.create_connection(("127.0.0.1", port), timeout=10) as s:
                t0 = time.monotonic()
                s.sendall(b"GET / HTTP/1.1\r\nHost: x\r\nX-Slow: ")
                s.settimeout(0.1)
                out = b""
                while time.monotonic() - t0 < SOON and not out:
                    try:
                        s.sendall(b"a")
                        out = s.recv(65536)
                    except socket.timeout:
                        pass
                    except OSError:
                        break
                took = time.monotonic() - t0
                self.assertTrue(out.startswith(b"HTTP/1.1 408 Request Timeout\r\n"), out)
                self.assertGreater(took, 1.9, "before its time had passed")

        with tempfile.TemporaryDirectory() as tmp:
            for name, (argv, exe) in self.forms(tmp, ["2", "400", "300", "2000", "500"]).items():
                with self.subTest(server=name):
                    self.serve(argv, exe, check)

    def test_silent_connections_renewed_do_not_stop_a_default_server(self):
        # the review's case (MYLA-422): 64 silent connections took every
        # worker of a default server for keep_alive_ms (60 s), then for
        # idle_ms (5 s); renewed every 4.5 s, they stopped it for good
        # (MYLA-468). A connection waiting for a request is parked on the
        # reactor and holds no worker.
        def check(port):
            stop = threading.Event()
            renewed = threading.Event()

            def renew():
                held = []
                while not stop.is_set():
                    fresh = [socket.create_connection(("127.0.0.1", port), timeout=10) for _ in range(64)]
                    for s in held:
                        s.close()
                    held = fresh
                    renewed.set()
                    stop.wait(4.5)
                for s in held:
                    s.close()

            attacker = threading.Thread(target=renew)
            attacker.start()
            try:
                took = []
                for _ in range(3):
                    # just after a renewal: every worker holds a fresh
                    # silent connection
                    renewed.wait()
                    renewed.clear()
                    time.sleep(0.2)
                    out, t = quick_get(port, timeout=15)
                    self.assertTrue(out.startswith(b"HTTP/1.1 200 OK\r\n"), out)
                    took.append(t)
                # at once (it was two looks of a guard, about a second, after
                # the first follow-up), not the 4.5 s until the next renewal
                self.assertLess(max(took), 3.2, took)
            finally:
                stop.set()
                attacker.join()

        with tempfile.TemporaryDirectory() as tmp:
            for name, (argv, exe) in self.forms(tmp, ["d"]).items():
                with self.subTest(server=name):
                    self.serve(argv, exe, check)


    def test_kept_connections_wait_parked(self):
        # MYLA-468: a connection waiting for its next request is parked on
        # the reactor and holds no worker. 200 kept connections and 100
        # silent new ones beside a 2-worker server: a request on a new
        # connection is answered at once, every kept one's next request is
        # served, and `idle_ms` still closes them all. Before, each held a
        # worker until a guard's look gave it up for a waiting connection,
        # closing it: the first 200 requests ended in a reset.
        def check(port):
            # the 200 first requests sent at once, then their answers read:
            # one after the other, the first connections waited for their
            # next request as long as the last ones took, past `idle_ms`
            # when a full run's load slowed the interpreted server
            # (MYLA-745: the next request found its connection closed)
            t0 = time.monotonic()
            kept = [socket.create_connection(("127.0.0.1", port), timeout=5) for _ in range(200)]
            for s in kept:
                s.sendall(b"GET / HTTP/1.1\r\nHost: x\r\n\r\n")
            for s in kept:
                r = recv_response(s)
                self.assertTrue(r.startswith(b"HTTP/1.1 200 OK\r\n") and r.endswith(b"\r\n\r\nok"), r)
            first = time.monotonic() - t0
            silent = [socket.create_connection(("127.0.0.1", port), timeout=5) for _ in range(100)]
            time.sleep(0.2)
            out, took = quick_get(port, timeout=5)
            self.assertTrue(out.startswith(b"HTTP/1.1 200 OK\r\n"), out)
            # every kept connection's next request, on the connection
            t1 = time.monotonic()
            for s in kept:
                s.sendall(b"GET / HTTP/1.1\r\nHost: x\r\n\r\n")
            for s in kept:
                r = recv_response(s)
                self.assertTrue(r.startswith(b"HTTP/1.1 200 OK\r\n") and r.endswith(b"\r\n\r\nok"), r)
            again = time.monotonic() - t1
            self.assertLess(first, 10, "200 first requests")
            self.assertLess(took, 1, "a request beside 300 connections")
            self.assertLess(again, 10, "200 kept connections' next requests")
            # quiet from now on: closed by the server within idle_ms (3 s)
            # and a look of its keeper
            # (MYLA-863: twice on CI's Windows one wasn't closed within 7 s;
            # the report then says what the server did with it)
            t2 = time.monotonic()
            closed_at = []
            for i, s in enumerate(kept + silent):
                try:
                    out, _ = end_of(s, 7)
                except TimeoutError:
                    self.fail(self.kept_too_long(kept + silent, i, t2, port))
                self.assertEqual(out, b"")
                closed_at.append(time.monotonic() - t2)
            took = time.monotonic() - t2
            # (MYLA-863: once all were closed, but in 12.4 s, with other
            # suites running beside this one: the report says when the
            # sockets closed and when the keeper looked)
            self.assertLess(took, 4.5, self.closed_late(closed_at, t2))
            for s in kept + silent:
                s.close()

        with tempfile.TemporaryDirectory() as tmp:
            for name, (argv, exe) in self.forms(tmp, ["2", "-", "3000", "5000", "5000"]).items():
                with self.subTest(server=name):
                    self.serve(argv, exe, check, trace=True)

    def test_requests_begun_wait_parked_on_a_default_server(self):
        # B7 of the review of 2026-11-12 (MYLA-549): 64 connections that
        # each sent one byte held every worker of a default server for
        # read_ms (20 s); renewed every 19 s they stopped it. A request
        # begun waits for its next bytes parked, its parser kept, and holds
        # no worker: 64 one-byte heads, 64 heads without their end and 64
        # bodies cut short beside a default server, and a request on a
        # connection of its own is answered at once; then each of them
        # ends its request and is answered as if it had come whole.
        def check(port):
            def opened(first: bytes) -> list:
                socks = [socket.create_connection(("127.0.0.1", port), timeout=10) for _ in range(64)]
                for s in socks:
                    s.sendall(first)
                return socks
            one = opened(b"G")
            heads = opened(b"GET /x HTTP/1.1\r\nHost: x\r\nX-A: b")
            bodies = opened(b"POST /echo HTTP/1.1\r\nHost: x\r\nContent-Length: 10\r\n\r\nabc")
            time.sleep(0.3)
            # (a default server's read_ms is 20 s: a worker held is held longer
            # than these wait)
            for _ in range(3):
                out, _ = quick_get(port, timeout=10)
                self.assertTrue(out.startswith(b"HTTP/1.1 200 OK\r\n"), out)
            # each request ended in two more pieces, a while apart
            for s in one:
                s.sendall(b"ET / HTTP/1.1\r\nHo")
            for s in heads:
                s.sendall(b"c\r\nConnection: cl")
            for s in bodies:
                s.sendall(b"defg")
            time.sleep(0.2)
            for s in one:
                s.sendall(b"st: x\r\nConnection: close\r\n\r\n")
            for s in heads:
                s.sendall(b"ose\r\n\r\n")
            for s in bodies:
                s.sendall(b"hij")
            for s in one + heads:
                out, _ = end_of(s, SOON)
                self.assertTrue(out.startswith(b"HTTP/1.1 200 OK\r\n") and out.endswith(b"\r\n\r\nok"), out)
                s.close()
            for s in bodies:
                r = recv_response(s)
                self.assertTrue(r.startswith(b"HTTP/1.1 200 OK\r\n") and r.endswith(b"\r\n\r\nabcdefghij"), r)
                s.close()

        with tempfile.TemporaryDirectory() as tmp:
            for name, (argv, exe) in self.forms(tmp, ["d"]).items():
                with self.subTest(server=name):
                    self.serve(argv, exe, check)

    def test_dribbled_heads_do_not_take_the_workers(self):
        # the review's t_park2.py, case 3 (MYLA-549): 200 connections
        # dribbling a head a byte a second against 2 workers; each freed
        # worker took the next dribbler, even with read_ms 2,000. They wait
        # parked: fresh requests are answered at once, and every dribbler
        # is answered 408 once read_ms passed since its head began.
        def check(port):
            slow = [socket.create_connection(("127.0.0.1", port), timeout=10) for _ in range(200)]
            t0 = time.monotonic()
            for s in slow:
                s.sendall(b"GET / HTTP/1.1\r\nHost: x\r\nX-Slow: ")
            for _ in range(3):
                time.sleep(0.3)
                for s in slow:
                    s.sendall(b"a")
                out, _ = quick_get(port, timeout=SOON)
                self.assertTrue(out.startswith(b"HTTP/1.1 200 OK\r\n"), out)
            for s in slow:
                out, _ = end_of(s, SOON)
                self.assertTrue(out.startswith(b"HTTP/1.1 408 Request Timeout\r\n"), out)
                s.close()
            # (two workers taking one after the other would be at it for
            # 100 times read_ms)
            ended = time.monotonic() - t0
            self.assertTrue(1.5 < ended < SOON, ended)

        with tempfile.TemporaryDirectory() as tmp:
            for name, (argv, exe) in self.forms(tmp, ["2", "-", "5000", "1500", "5000"]).items():
                with self.subTest(server=name):
                    self.serve(argv, exe, check)

    def test_one_byte_requests_filling_the_connections_give_way_to_new_ones(self):
        # H7 of the review of 2026-11-17 (MYLA-794): max_connections filled
        # by connections that each sent one byte (a request begun, parked
        # for read_ms), then clients at once: the eviction took the one
        # whose time runs out first, the newcomer's (idle_ms), and closed
        # 99 of 100 unanswered. It takes the one that has waited longest
        # since it last got on: an attacker's.
        def check(port):
            held = [socket.create_connection(("127.0.0.1", port), timeout=10) for _ in range(32)]
            for s in held:
                s.sendall(b"G")
            time.sleep(0.3)
            for _ in range(2):
                cs = [socket.create_connection(("127.0.0.1", port), timeout=10) for _ in range(10)]
                time.sleep(0.05)
                for s in cs:
                    s.sendall(b"GET / HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n")
                for s in cs:
                    out, _ = end_of(s, 5)
                    self.assertTrue(out.startswith(b"HTTP/1.1 200 OK\r\n"), out)
                    s.close()
            # each newcomer closed an attacker's
            gone = 0
            for s in held:
                s.settimeout(0.05)
                try:
                    gone += s.recv(100) == b""
                except socket.timeout:
                    pass
                except OSError:
                    gone += 1
                s.close()
            self.assertGreaterEqual(gone, 10)

        with tempfile.TemporaryDirectory() as tmp:
            for name, (argv, exe) in self.forms(tmp, ["4", "60000", "5000", "20000", "5000", "32"]).items():
                with self.subTest(server=name):
                    self.serve(argv, exe, check)

    def test_bodies_kept_parked_stay_within_the_room_for_them(self):
        # M8 of the review of 2026-11-17 (MYLA-794): every parked
        # connection kept its body so far, max_connections times
        # max_body_bytes (100 bodies of 4 MB: 598 MB, where the workers
        # held 17 MB before they were parked). The bodies kept parked share
        # what the workers held, workers times max_body_bytes (here 2 MB):
        # past it a body is answered 503 and its connection closed, and
        # those kept are answered once they end.
        def check(port):
            body = b"b" * 600000
            socks = [socket.create_connection(("127.0.0.1", port), timeout=10) for _ in range(12)]
            for s in socks:
                try:
                    s.sendall(b"POST /echo HTTP/1.1\r\nHost: x\r\nConnection: close\r\nContent-Length: 600001\r\n\r\n" + body)
                except OSError:   # answered 503 and closed meanwhile
                    pass
            time.sleep(0.5)
            out, _ = quick_get(port, timeout=5)
            self.assertTrue(out.startswith(b"HTTP/1.1 200 OK\r\n"), out)
            kept = 0
            for s in socks:
                try:
                    s.sendall(b"z")
                    out, _ = end_of(s, 5)
                except OSError:
                    out = b""
                if out.startswith(b"HTTP/1.1 200 OK\r\n"):
                    self.assertTrue(out.endswith(b"\r\n\r\n" + body + b"z"), out[:200])
                    kept += 1
                else:
                    self.assertTrue(out == b"" or out.startswith(b"HTTP/1.1 503 Service Unavailable\r\n"), out[:200])
                s.close()
            # 2 MB of room: three bodies of 600,000 bytes
            self.assertTrue(1 <= kept <= 3, kept)

        with tempfile.TemporaryDirectory() as tmp:
            for name, (argv, exe) in self.forms(tmp, ["2", "60000", "5000", "20000", "5000", "1024", "1000000"]).items():
                with self.subTest(server=name):
                    self.serve(argv, exe, check)

    def test_a_body_dribbled_costs_its_pieces_not_its_size(self):
        # M8 (MYLA-794): each piece of a body waiting parked took it out of
        # the server's `Pending` actor and put it back, two copies of the
        # body so far: a byte dribbled after 15 MB cost two copies of
        # 15 MB, and an upload of 16 MB in pieces of 1,460 bytes ten times
        # the CPU it costs now. It is read on where it is kept: a piece
        # costs about the same after 4 MB as after 4 KB.
        def cpu_seconds(pid: int) -> float:
            if ON_WINDOWS:
                return windows_cpu_seconds(pid)
            with open(f"/proc/{pid}/stat") as f:
                fields = f.read().rsplit(")", 1)[1].split()
            return (int(fields[11]) + int(fields[12])) / os.sysconf("SC_CLK_TCK")

        def dribbled(size: int):
            used = []

            def check(port):
                socks = [socket.create_connection(("127.0.0.1", port), timeout=10) for _ in range(4)]
                for s in socks:
                    s.sendall(f"POST /echo HTTP/1.1\r\nHost: x\r\nContent-Length: {size + 200}\r\n\r\n".encode() + b"b" * size)
                time.sleep(0.5)
                before = cpu_seconds(self.server_pid)
                for _ in range(200):
                    for s in socks:
                        s.sendall(b"x")
                    time.sleep(0.002)
                for s in socks:
                    r = recv_response(s)
                    # what came, should it fail: a short body (the connection closed
                    # under it) or one of its length whose end isn't the bytes sent
                    self.assertTrue(r.startswith(b"HTTP/1.1 200 OK\r\n") and r.endswith(b"x" * 200),
                                    f"{len(r)} bytes, {r.count(b'x')} of them x, the first x at {r.find(b'x')}: "
                                    f"{r[:100]!r} ... {r[-120:]!r}")
                    s.close()
                used.append(cpu_seconds(self.server_pid) - before)

            argv, exe = run_argv(binary, binary, [AT_MOST, "2", "60000", "5000", "5000", "5000"])
            self.serve(argv, exe, check, {"MYLA_THREADS": "2"})
            return used[0]

        with tempfile.TemporaryDirectory() as tmp:
            path = write_program(tmp, TIME_SERVER, "times.my")
            binary = os.path.join(tmp, "times")
            native_build(Program(path), binary)
            small = min(dribbled(4000) for _ in range(2))
            big = min(dribbled(4000000) for _ in range(2))
            self.assertLess(big, 2 * small + 0.1, f"{big:.2f} s of CPU for 800 bytes after 4 MB, {small:.2f} s after 4 KB")


# --- what a client sends again on a new connection (MYLA-422) ---------------------

REPLAY_CLIENT = PRELUDE + r"""import std.task as task

#main
async fun main() {
    let base = f"http://127.0.0.1:{int_of(args()[1])}"
    var c = http.client()
    print(show(c.get(base + "/a")))
    // the server reads this POST and drops the kept connection without an
    // answer: it may have acted on it, so it isn't sent again
    print(show(c.post(base + "/swallow", "once")))
    print(show(c.get(base + "/a")))
    // a GET dropped so is sent again, once, on a new connection
    print(show(c.get(base + "/swallow-get")))
    // a kept connection the server closed before the POST: seen, and the
    // POST goes on a new one
    print(show(c.get(base + "/close-after")))
    await task.sleep(200)
    print(show(c.post(base + "/echo", "fresh")))
    c.close()
    var a = http.client()
    print(show(await a.get_async(base + "/a")))
    print(show(await a.post_async(base + "/swallow-async", "once")))
    print(show(await a.get_async(base + "/close-after")))
    await task.sleep(200)
    print(show(await a.post_async(base + "/echo", "fresh async")))
    a.close()
}
"""

REPLAY_OUT = """200 OK [a] Content-Length=1
error: connection closed
200 OK [a] Content-Length=1
200 OK [answered the second time] Content-Length=24
200 OK [closing] Content-Length=7
200 OK [POST fresh] Content-Length=10
200 OK [a] Content-Length=1
error: connection closed
200 OK [closing] Content-Length=7
200 OK [POST fresh async] Content-Length=16
"""


class ReplayServer:
    """A raw HTTP/1.1 server on 127.0.0.1 whose connections are kept, logging
    each request it reads: `/swallow…` paths are read and their connection
    closed without an answer (`/swallow-get` only the first time),
    `/close-after` is answered and its connection closed."""

    def __init__(self):
        self.log = []
        self.lock = threading.Lock()
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.bind(("127.0.0.1", 0))
        self.sock.listen(16)
        self.port = self.sock.getsockname()[1]
        threading.Thread(target=self.accept, daemon=True).start()

    def accept(self):
        while True:
            try:
                s, _ = self.sock.accept()
            except OSError:
                return
            threading.Thread(target=self.serve, args=(s,), daemon=True).start()

    def serve(self, s: socket.socket):
        data = b""
        with s:
            while True:
                while b"\r\n\r\n" not in data:
                    b = s.recv(65536)
                    if not b:
                        return
                    data += b
                head, _, data = data.partition(b"\r\n\r\n")
                lines = head.decode().split("\r\n")
                method, path, _ = lines[0].split(" ")
                n = 0
                for line in lines[1:]:
                    name, _, value = line.partition(":")
                    if name.strip().lower() == "content-length":
                        n = int(value)
                while len(data) < n:
                    data += s.recv(65536)
                body, data = data[:n], data[n:]
                with self.lock:
                    self.log.append(f"{method} {path}")
                    seen = self.log.count(f"{method} {path}")
                if path.startswith("/swallow") and not (path == "/swallow-get" and seen > 1):
                    return
                text = {"/a": b"a", "/swallow-get": b"answered the second time", "/close-after": b"closing"}.get(
                    path, method.encode() + b" " + body)
                s.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: %d\r\n\r\n%s" % (len(text), text))
                if path == "/close-after":
                    return

    def close(self):
        self.sock.close()


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
@unittest.skipIf(NO_SOCKETS, NO_SOCKETS_WHY)
class NoReplay(unittest.TestCase):
    def test_only_idempotent_requests_are_sent_again(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_program(tmp, REPLAY_CLIENT, "replay.my")
            binary = os.path.join(tmp, "replay")
            native_build(Program(path), binary)
            for name in ["interpreted", "built"]:
                with self.subTest(client=name):
                    server = ReplayServer()
                    try:
                        if name == "interpreted":
                            out = selfhost_run(path, [str(server.port)])
                        else:
                            argv, exe = run_argv(binary, binary, [str(server.port)])
                            proc = subprocess.run(argv, executable=exe, capture_output=True, text=True, timeout=60)
                            out = (proc.stdout, proc.stderr, proc.returncode)
                    finally:
                        server.close()
                    self.assertEqual(out, (REPLAY_OUT, "", 0))
                    # each POST reached the server once; the dropped GET twice
                    self.assertEqual(server.log, [
                        "GET /a", "POST /swallow", "GET /a", "GET /swallow-get", "GET /swallow-get",
                        "GET /close-after", "POST /echo",
                        "GET /a", "POST /swallow-async", "GET /close-after", "POST /echo"])


# --- a Myla client and server in one program ---------------------------------------

ONE_PROGRAM = PRELUDE + r"""import std.task as task
from std.process import exit
import std.compress as compress
import std.bytes as bytes

fun handle(r: Request) -> Response {
    if r.path() == "/hello" {
        return http.response(200, f"hello {r.method} {r.body}").with_header("Content-Type", "text/plain")
    }
    if r.path() == "/redirect" {
        return http.response(302, "").with_header("Location", "/hello")
    }
    if r.path() == "/gzip" {
        let gz = compress_text("squeeze me, squeeze me, squeeze me")
        return http.response(200, gz).with_header("Content-Encoding", "gzip")
    }
    return http.response(404, "no such page")
}

fun compress_text(s: str) -> str {
    return bytes.to_str(compress.gzip(bytes.from_str(s)))
}

async fun client(port: int, name: str) -> str {
    let base = f"http://127.0.0.1:{port}"
    var c = http.client()
    var out = f"{name}:"
    for p in ["/hello", "/missing", "/redirect", "/gzip"] {
        match await c.get_async(base + p) {
            Ok(r) => { out = out + f" {r.status} [{r.text()}]" }
            Err(e) => { out = out + f" error {e}" }
        }
        await task.yield()
    }
    match await c.post_async(base + "/hello", name) {
        Ok(r) => { out = out + f" {r.status} [{r.text()}]" }
        Err(e) => { out = out + f" error {e}" }
    }
    c.close()
    return out
}

#main
async fun main() {
    var l = match net.listen(net.addr(net.loopback(), 0)) {
        Ok(l) => l
        Err(e) => { panic("listen") }
    }
    let port = match l.local_addr() {
        Ok(a) => a.port
        Err(e) => { panic("addr") }
    }
    async let served = http.serve_n(l, 18, handle)
    async let a = client(port, "a")
    async let b = client(port, "b")
    async let c = client(port, "c")
    let got = [await a, await b, await c]
    for line in got {
        print(line)
    }
    for line in got {
        if line.contains(" error ") {
            // (the server would wait for the request that failed for ever)
            exit(1)
        }
    }
    match await served {
        Ok(n) => print(f"served {n}")
        Err(e) => print(f"server: {e}")
    }
    // the listener is still open: a server of its own, stopped by a timeout
    let forever = async () => await http.serve_with(l, http.server_options(), async (r: Request) => handle(r))
    match await task.timeout(50, forever) {
        Some(r) => print("ended on its own")
        None => print("stopped by its timeout")
    }
    let closed = l.close()
}
"""
ONE_PROGRAM_OUT = "".join(
    f"{n}: 200 [hello GET ] 404 [no such page] 200 [hello GET ] 200 [squeeze me, squeeze me, squeeze me] 200 [hello POST {n}]\n"
    for n in "abc") + "served 18\nstopped by its timeout\n"


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
@unittest.skipIf(NO_SOCKETS, NO_SOCKETS_WHY)
class OneProgram(unittest.TestCase):
    def test_a_client_and_a_server_on_the_reactor(self):
        self.assertEqual(run_both(ONE_PROGRAM), (ONE_PROGRAM_OUT, "", 0))


# MYLA-863: `serve_n`'s server counts what its client got. A connection
# closed under its answer (a client that asks for 8 MiB and closes without
# reading) is no answer: the server's count reached its limit one request
# early, and the kept-alive client's last request, sent again on a new
# connection (the old one closed with the server), waited in the
# listener's backlog until its time ran out. Then the client sends exactly
# the server's limit over one kept connection: both counts must agree.
TO_THE_LIMIT = PRELUDE + r"""import std.task as task
import std.bytes as bytes

actor Seen {
    big: bool,
}

impl Seen {
    fun saw_big(var self) {
        self.big = true
    }

    fun big_seen(self) -> bool {
        return self.big
    }
}

async fun handle(seen: Seen, r: Request) -> Response {
    if r.path() == "/big" {
        await seen.saw_big()
        var piece = StringBuilder()
        for i in 0..64 {
            piece.append("0123456789abcdef")
        }
        let k = piece.build()
        var sb = StringBuilder(8388608)
        for i in 0..8192 {
            sb.append(k)
        }
        return http.response(200, sb.build())
    }
    return http.response(200, f"hello {r.path()}")
}

// a request for 8 MiB on a connection of its own, closed unread once the
// server has the request
async fun gone(port: int, seen: Seen) -> str {
    var s = match await net.connect_async(net.addr(net.loopback(), port)) {
        Ok(s) => s
        Err(e) => { return f"connect: {e}" }
    }
    match await s.write_async(bytes.from_str("GET /big HTTP/1.1\r\nHost: x\r\n\r\n")) {
        Ok(_) => {}
        Err(e) => { return f"write: {e}" }
    }
    while !(await seen.big_seen()) {
        await task.sleep(1)
    }
    let c = s.close()
    return "gone"
}

// `n` requests over one kept connection: those answered right
async fun ask(port: int, n: int) -> int {
    var c = http.client()
    var right = 0
    for i in 0..n {
        match await c.send_async(http.request("GET", f"http://127.0.0.1:{port}/p{i}").with_timeout(10000)) {
            Ok(r) => {
                if r.status == 200 && r.text() == f"hello /p{i}" {
                    right += 1
                }
            }
            Err(e) => { print(f"ask {i}: {e}, {right} answered before") }
        }
    }
    c.close()
    return right
}

#main
async fun main() {
    let n = 20
    var l = match net.listen(net.addr(net.loopback(), 0)) {
        Ok(l) => l
        Err(e) => { panic("listen") }
    }
    let port = match l.local_addr() {
        Ok(a) => a.port
        Err(e) => { panic("addr") }
    }
    let seen = Seen { big: false }
    var o = http.server_options()
    o.max_requests = n
    let serve = async () => await http.serve_with(l, o, async (r: Request) => await handle(seen, r))
    async let served = task.timeout(20000, serve)
    print(await gone(port, seen))
    let right = await ask(port, n)
    let count = match await served {
        Some(Ok(k)) => f"{k}"
        Some(Err(e)) => f"{e}"
        None => "still serving after 20 s"
    }
    print(f"client {right} of {n}, server {count}")
    let c = l.close()
}
"""
TO_THE_LIMIT_OUT = "gone\nclient 20 of 20, server 20\n"


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
@unittest.skipIf(NO_SOCKETS, NO_SOCKETS_WHY)
class ToTheLimit(unittest.TestCase):
    def test_the_servers_count_is_what_its_clients_got(self):
        self.assertEqual(run_both(TO_THE_LIMIT), (TO_THE_LIMIT_OUT, "", 0))


# --- wasm32: no sockets ------------------------------------------------------------

ON_WASM = PRELUDE + r"""
#main
async fun main() {
    print(show(http.fetch("http://127.0.0.1:8080/")))
    print(show(await http.fetch_async("http://127.0.0.1:8080/")))
    match await http.serve(net.addr(net.loopback(), 0), (r: Request) => http.response(200, "")) {
        Ok(_) => print("served")
        Err(e) => print(f"serve: {e}")
    }
    // the pure parts work
    match http.parse_response("HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nok") {
        Ok(r) => print(f"{r.status} {r.body}")
        Err(e) => print(f"{e}")
    }
}
"""
ON_WASM_OUT = "error: unsupported: sockets\nerror: unsupported: sockets\nserve: unsupported: sockets\n200 ok\n"


@unittest.skipUnless(CAN_BUILD_NATIVE, SKIP_REASON)
@unittest.skipUnless(NO_SOCKETS, "the suites of a target without sockets (wasm32)")
class HttpOnWasm(unittest.TestCase):
    def test_every_exchange_is_unsupported(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_program(tmp, ON_WASM)
            out = build_and_run_full(Program(path), argv0=path)
        self.assertEqual(out, (ON_WASM_OUT, "", 0))


if __name__ == "__main__":
    unittest.main()

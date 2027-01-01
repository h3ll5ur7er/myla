---
id: MYLA-549
title: "R7 std.http: a request that has begun holds a worker; the client's redirect and write checks"
type: bug
status: done
priority: high
labels: [std, http, security, round-6]
---
Work package R7 of [[Project/Review-2026-11-12]]. Files: `lib/std/http.my`, `tests/burn/test_http.py`. The other half of [[MYLA-468]], which declared it as what remains.

- [x] **One byte per socket stops a default server** (high). 64 connections each send `G` and nothing more, renewed every 19 s: a normal request went unanswered for the 38 s watched (`python3 t_onebyte.py ./server` in `repro-r5/http/`, with `h.py` and `server.my`). The same with 200 header dribblers against 2 workers, even with `read_ms` 2,000: each freed worker takes the next dribbler (`t_park2.py`, case 3). A connection whose request has begun holds a worker for `read_ms`. Keep the parser with the parked socket and park again while a head is incomplete, so that a worker is held only for a complete head or an arriving body; or cap the workers that partial heads may hold (`serve_ready`, `read_request`)
- [x] The client keeps `Proxy-Authorization` across hosts
- [x] A redirect drops the original fragment when `Location` has none (RFC 9110, section 10.2.2: it is inherited)
- [x] 30,000 `100 Continue` responses are skipped without a bound
- [x] `format_request` writes two `Host` fields, or a `Content-Length` that disagrees with the body, when the caller set them (`hclient2.my`, `fmt.my`)
- [x] The server ignores `Content-Length: zz` when `Transfer-Encoding: chunked` is present (200, connection closed)
- [x] Body sizes are `int`: a `Content-Length` of 3000000000 is 413 and `BodyTooLarge` even with the limit at 2147483647. Document it, or count in `int64`
- [x] An older leak: a program that starts a server and a client 12,000 times grows 555 bytes a round on one worker (`manyserve3.my`). Not std.http's: every call of an actor's method from outside leaks 8 bytes natively, and a server makes one per worker when it stops (64 by default) and two per request with a limit. Filed as [[MYLA-576]] (the runtime's or the lowering's), left open here until it is fixed. Fixed there (a worker's ready queue walked along its 8 MiB ring): 568 kB at round 10 and 572 kB at round 11,999, where it was 7,224 kB

## What changed

**A request begun waits parked (B7).** `Link.read_request` no longer waits: it reads what the socket has, and when the request isn't all there it gives its `Reading` back (the parser, which part is coming, the time limit's start and end). `serve_ready` then keeps the reading and the bytes not taken yet in the server's `Pending` actor (by the connection's handle) and parks the connection on the lot with the tag `BEGUN` (-2) and the request's `read_ms` end as its deadline; the worker goes on with the next socket. The worker that takes the connection up when more comes (`__sock_tag(h) == BEGUN`) takes the reading back and goes on where it stopped, the connection's time's end with it. This holds for the head and for the body: a worker is held only while a request is complete and handled, or while bytes are there to read. The keeper answers 408 (as far as the socket takes it at once) and closes a parked request whose time ran out, and looks every quarter of `read_ms` too (`poll_ms`); one that gets bytes after its time is answered 408 by its worker, as before. An eviction past `max_connections` forgets its request. `Link.fill_until`, the `task.timeout` around a read, is gone. A request that comes whole costs what it did: no actor call, no new allocation but the `Reading` around its parser.

**The client.** A redirect to another host drops `Proxy-Authorization` with `Authorization` and `Cookie`; a `Location` without a fragment inherits the request's. The heads of informational responses count against the response's head limit (`after_informational`), so 30,000 `100 Continue` are `HeadersTooLarge`. Every request written (`format_request`, `Client`) has the body's framing and one `Host`: a caller's `Content-Length` is replaced by the body's (left out beside chunked, and when there is no body to frame), two `Host` fields or one that isn't a host and port are `BadHeader`, a transfer coding other than chunked is `Unsupported`.

**The parser.** A request's `Content-Length` beside `Transfer-Encoding` must still be a length (`content_length`, shared with the plain case): `zz` or `1, 2` is `BadLength` (400), past the largest `int` `BodyTooLarge` (413); a response's stays ignored, as before. Body sizes stay `int`s, documented: a body is a `str`, so it can't be longer than 2,147,483,647 bytes whatever the limit.

## Proposals (open decisions)

1. **Park a request begun with its parser, head and body alike** (the task's first option, extended to bodies), the parser kept in an actor of the server's by handle, the socket's tag saying it has one. Alternatives: park only incomplete heads and hold a worker for a body (a body dribbler, `Content-Length: 10` and one byte, would still hold one for `read_ms` each 16 KiB); cap the workers partial requests may hold (the task's second option: a bound, but past it the partial ones must wait or be closed, and the cap's workers are still lost to dribblers); keep the state in the runtime beside the parked socket (a value slot in a lot, a new primitive and a change to `lib/std/rt.my` and the interpreter: the tag is a number). Recommended: as built. It extends D190 (parked connections hold no worker) to connections whose request has begun; D190's "`read_ms` and `write_ms` apply only while a read or write waits" now reads: `read_ms` bounds a request's arrival whether it waits parked or not.
2. **`read_ms` of a parked request is kept by the keeper's look**, to within a quarter of the shortest of `idle_ms`, `keep_alive_ms` and `read_ms` (at most a second; 20 s by default is kept to within 1 s), and exactly when bytes come after it. Alternative: a timer per parked request in the runtime. Recommended: as built (as D190 did for `idle_ms`).
3. **The keeper's 408 is sent without waiting**: what the socket takes at once (the answer is about 100 bytes), then the connection is closed. Recommended.
4. **1xx responses are bounded by the head limit**, not by a count: their heads and the final head share `max_header_bytes` (64 KiB by default, about 2,600 `100 Continue`). Alternative: a fixed count of informational responses. Recommended: as built, as the limit already exists and a count would be a new constant.
5. **A request's framing is always the body's.** The caller's `Content-Length` is replaced (as `format_response` already does for a response); a non-chunked transfer coding is `Unsupported`. Alternative: refuse a caller's `Content-Length` that disagrees (`BadLength`) and keep one that agrees. Recommended: as built, the same rule as the server's responses.
6. **A request with both `Content-Length` and chunked is still read by the chunks** (and its connection closed after), its length checked to be one. Alternative: refuse every request with both (RFC 9112, section 6.1 allows it; it would change the pinned "chunked wins" behaviour). Recommended: as built.
7. **Body sizes as `int`**: documented, not counted in `int64`, as a body is a `str`. Recommended.

## Evidence

Tests first, each failing before:
- `TimeLimits.test_requests_begun_wait_parked_on_a_default_server` (new, `tests/burn/test_http.py`): 64 one-byte heads, 64 heads without their end and 64 bodies cut short beside a default server; a request on its own connection must be answered within 1.5 s (three times), then every request begun is ended in two more pieces 0.2 s apart and must be answered as if it came whole. Before (6e699ca): `TimeoutError` interpreted and built (every worker held). After: passes.
- `TimeLimits.test_dribbled_heads_do_not_take_the_workers` (new): the review's `t_park2.py` case 3, 200 heads dribbled a byte every 0.3 s against 2 workers with `read_ms` 1,500: fresh requests within 1 s, and every dribbler answered 408 between 1.5 and 4 s after its head began (the keeper's answer). Before: `TimeoutError` interpreted and built. After: passes.
- `MylaClient`: `/hints` (three `103` and a `100` before the response: answered) and `/many-1xx` (30,000 `100 Continue`, sync and async): before `200 OK [after]` twice; after `headers too large`.
- `MylaServer`: `Content-Length: zz` beside chunked, 400 (it was 200 and reached the handler).
- `http.my` cases: `redirects` (another host's `Proxy-Authorization`, the fragment inherited or not), `requests_formatted` (two `Host`, a bad `Host`, a caller's length replaced or left out, beside chunked, chunked twice, `gzip, chunked`), `framing` (a malformed or listed length beside chunked, a response's ignored), `limits` (3,000,000,000 with the largest limit), `after_informational`, `poll_ms` (`read_ms` alone). Each failed before its change (`redirects`: "another host's credentials"; `requests_formatted`: "two Host fields"; `framing`).

The review's reproducers (built, `repro-r5/http/`):
- `t_onebyte.py`: before, every normal request `open(timeout) after 5.50s` for the 38 s; after, `[200] closed after 0.00s` to `0.02s` at every point.
- `t_park2.py` case 3: 200 dribblers with `read_ms` 20,000 and 2,000, fresh requests at 0, 1, 2, 3 s all `[200] after 0.00s`; with 2,000 every dribbler answered or closed by then. Cases 1, 5 and 6 give what they gave before (case 5: the 3 s upload, the 2 KB/s upload, the body cut short and the lone `G` all 408 at 2.0 to 2.1 s; case 6: 53 of 53 pipelined, the half-closes).
- `t_client2.py` with `hclient2.my`, against base: four lines change, as they should: `many 1xx: ERR headers too large`, `redirect to localhost`: no `Proxy-Authorization`, `fragment kept`: `url=…/echo#top`, `two Host headers on a request: ERR malformed header`. `fmt.my`: `request two hosts: ERR malformed header`, `request own CL: … Content-Length: 3 …abc`, `request CL + TE: … Transfer-Encoding: chunked …` without `Content-Length`.
- `manyserve3.my`: 555 bytes a round before and after (1,664 kB over 9,000 rounds both), the `Pending` actor adding nothing measurable; the cause is [[MYLA-576]].
- Requests begun past `max_connections` (a scratch `t_evict.py`: 30 heads cut short, `max_connections` 10): 21 closed, the 9 kept ones answered when they end, a fresh request answered, built and interpreted.

Cost:
- Instructions a request (callgrind, the server on one worker thread, 2,000 keep-alive GETs and 2,000 from four async clients, startup subtracted, three runs each): base 25,520 to 26,350, after 26,031 to 26,443: the same within the executor's idle loop's noise.
- The client's instructions a request (callgrind, the same 4,000 requests): base 26,400; with the framing checks as first written 27,200 (two rebuilds of the header list a GET), then, with the fields looked at only when the request has them, 25,800.
- Throughput (MYLA-468's method: lane D's `http_srv.my`/`http_cli.my`, 4 workers, interleaved, best of 5, a 4-core machine shared with five lanes): at load 3.5 with the server's change, one keep-alive client 37,383 a second before and 37,453 after, four async clients 48,192 and 46,511. At load 5 to 13 the runs scatter more (one client 27,472 and 24,600, four 23,980 and 27,972; ten more rounds: 28,011 and 25,608, 39,682 and 28,248); with the base's client against both servers, at load 6: one client 27,510 and 27,510, four 33,388 and 38,684. So the instruction counts are the steadier measure, and they show no cost.
- A request that comes a byte at a time (the slow path, a scratch `t_drip_paced.py`: 2 heads of 16 KB, a byte a send every 0.5 ms): about a sixth more server CPU than before on one worker thread (1.39 s before, 1.57 s after, the client's address kept with the request begun rather than asked for again), the same on four (6.2 and 6.4 s, mostly the idle workers' spinning). Each wait parks with an `epoll_ctl` where the base's `task.timeout` read waited on its own watch.

Suites: `scripts/test.sh fast` (867 tests, the one failure `test_embedded_std`, as expected until the seed commit); `scripts/test.sh` (1,549 tests, 341 skipped; failures `test_embedded_std` and `test_children_run_in_parallel`, the known timing test, which passes alone); `tests.burn.test_http` natively (12 tests, `HttpOnWasm` skipped), with `MYLA_TEST_TARGET=aarch64-linux` (12, the same skip) and `scripts/test-target.py wasm32-wasi tests.burn.test_http` (`HttpOnWasm`); `build/myla test lib/std/http.my --stdlib lib`: 225/225 interpreted, `--native`, `--target aarch64-linux` and `--target wasm32-wasi` (Node). After the last commit (the client's framing looked at only when it is there) again: `tests.burn.test_http` natively (12, OK), `MylaClient` and `MylaServer` on aarch64, the 225 cases `--native`, on aarch64 and on wasm32.

Reopened by [[Project/Review-2026-11-17]]: section 2 names the blocker, and its round 7 package (section 5) the work.

## Round 7 (2026-11-17, [[MYLA-794]])

- [x] H7: with `max_connections` filled by one-byte requests, eviction closed every newcomer (`http_evict_dos.py`: 99 of 100 clients unanswered in every wave). Eviction closes the parked connection that has waited longest since it last got on (`Pending.evicted`): every wave answered, 100 of 100
- [x] M8: every parked connection kept its body (100 of 4 MB: 598 MB); each piece of one waiting copied its body so far twice. The bodies kept share `workers` times `max_body_bytes` (past it 503), and a piece is read on inside `Pending` (`resume`): 16 MB in pieces of 1,460 bytes cost 0.63 s of CPU where it cost 6.52 s
- [x] The slow readers (the write side, "old"): [[MYLA-833]]

The changes, the proposals and the evidence are in [[MYLA-794]].

Reviewed 2026-12-31 (D975): test_http: requests_begun, one_byte_requests, MylaServer and MylaClient OK. Box 11 is MYLA-833 (done): slow_readers fails here at load 10 as its 4th client idles 5.7 s, past write_ms 5000; passes with 20000.

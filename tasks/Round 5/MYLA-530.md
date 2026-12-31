---
id: MYLA-530
title: "std.http: a keep-alive request through the lot costs about a tenth more than a worker waiting on its connection"
type: improvement
status: done
priority: low
labels: [std, http, runtime, concurrency, round-5]
---
Found by [[MYLA-468]] (lane R of the second follow-up batch). A kept connection now waits for its next request parked on the server's lot: when it becomes readable the reactor puts it on the lot's ready list and notifies the lot's notifier, a worker parked on the notifier is queued, takes the socket (`__sock_ready`) and serves it. Before, the worker waited on the connection itself (`read_async`, a watch with its frame). With one keep-alive client against a server of 4 workers on a 4-core machine shared with other work, the parked way served about a tenth fewer requests a second (best of five: 24,400 against 28,600; medians 23,300 against 25,900); with 2 workers, or four async clients, the two are within the noise.

A round trip measured without std.http shows the same: one task serving a connection through a lot against one waiting in `read_async` (`lotrt.my` in lane R's scratchpad: `direct`, `lot1`, `watched`, and `yield` for the lot with the notifier's wait inlined), 4 workers: `direct` 12 to 27 µs, `lot1` 23 to 37 µs, but `watched` (a frame waiting in `__wait_socket`, then a blocking read) 24 to 51 µs, so the difference may be in how soon the woken frame runs, not in the lot. Sampling with gdb showed one worker blocked in `epoll_wait` (`exec_poll`) and the others asleep on the futex far more often on the lot's way, where on the direct way the workers caught the readiness in their spin's glances.

```myla fragment
// the worker's wait, as std.http has it
let h = __sock_ready(lot.id)
if h == 0 {
    let w = __waiter(lot.ready.id, -1i64, -1)
    await __park(w)
    let how = __woken(w)
}
```

- [x] (Settled by the check of 2026-12-02 below.) Find where the time goes (which worker runs the woken frame, how often a sleeping one is woken, the spin's length and glances against the client's round trip)
- [x] (Settled by the check of 2026-12-02 below.) If it is the notifier's hop: an awaited `__sock_lot_wait(lot)` the reactor wakes directly (a frame watching the lot), or a worker that lingers on its own connection while another worker waits on the lot
- [x] (Settled by the check of 2026-12-02 below.) Lane D's HTTP benchmark: one keep-alive client within the noise of a worker waiting on its connection

**Checked 2026-12-02 (round 8, lane M, on `a2004e9`): it no longer holds.** Lane D's benchmark isn't in the repository, so the same measurement again: a std.http server of 4 workers (`MYLA_THREADS=4`, handler `http.response(200, "hello, world\n")`) against one keep-alive `http.client()` making 20,000 `GET`s one after the other, both native, on loopback, with six lanes' work beside them (load 2 to 3.5 on 4 CPUs). Against it the same server with the worker waiting on its connection, as before [[MYLA-468]] (in `serve_ready`, `await link.w.fill_async()` where the connection is parked, in a copy of the library), the two interleaved run by run:

| Server | Best | Median | Runs |
| --- | --- | --- | --- |
| parked on the lot (std.http as it is) | 36,697 a second | 30,843 | 10 |
| the worker waiting on its connection | 35,587 | 30,770 | 10 |
| (an earlier series of 8) parked / waiting | 29,368 / 26,773 | 22,511 / 22,990 | 8 each |

The two are within the noise (the runs of each range from 13,600 to 36,700 under the load), so the tenth that [[MYLA-468]] measured isn't there any more (since then [[MYLA-518]]'s and [[MYLA-531]]'s reactor work, among others). For scale, a task answering the same bytes with `read_async`/`write_async` and no HTTP parsing did 35,971 to 113,636 a second: what a keep-alive request costs is std.http's reading and writing, not the lot.

- [x] Find where the time goes: nothing to find at today's numbers (above); not pursued further
- [x] The notifier's hop: not needed; the poller's own changes ([[MYLA-531]], [[MYLA-885]]) are lane T's this round
- [x] One keep-alive client within the noise of a worker waiting on its connection: yes, measured above (the programs in lane M's scratchpad: `server.my`, a copy with the waiting worker, `client.my`, an interleaving runner)

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).

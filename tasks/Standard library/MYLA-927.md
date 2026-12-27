---
id: MYLA-927
title: "std.http: past the room for parked responses, workers sending themselves can starve the parked ones"
type: bug
status: done
priority: low
labels: [std, http]
---
Found by [[MYLA-833]]. A response its socket doesn't take at once waits parked, its bytes within `workers` × `max_body_bytes` (`send_room`); past that room the worker sends the response itself, as every response was sent before, waiting with `write_ms` for each 64 KiB. A parked response needs a worker to go on with it once its socket takes more. When every worker is sending a response past the room to a client that reads another connection's parked response first, the parked one has no worker: the held workers time out (`TimedOut`, the connections cut) before the client reads their responses.

Reproduction: a server with 2 workers and `max_body_bytes` 4,000,000 (a room of 8 MB); four connections whose requests each ask for a 4 MB response (test_http's `/echo` of a 4 MB body) on loopback under load (four busy processes beside it, so that no response goes out at once); the client reads the connections in order. The first two are parked, the other two held by the workers, and if the client reads a parked one first, the held ones are cut after `write_ms`. With a room of `workers` responses `test_a_body_dribbled_costs_its_pieces_not_its_size` failed so 5 of 5 under that load (MYLA-833's evidence).

Checked 2026-12-02 (round 8, lane M, on `e70eda2`): it still held, the test below failed 6 runs of 6 (3 interpreted, 3 native).

- [x] A worker past the room doesn't hold itself against a parked response: the room grows while every other worker sends. `Sends` ([[lib/std/http/http.my]]) counts the workers `put` turned away (`selves`, given back by `sent_itself` when a worker has sent its response itself); for the last worker not so held the room is twice `send_room`, so it parks its response and goes back to the lot, and a parked response always has a worker to go on with it. The bytes kept stay within twice the room, about what the parked responses and the held workers' responses held before. The comment of `ServerOptions` and [[Language/Standard-library/Http]] say so.
- [x] A test with the reproduction: `test_parked_responses_get_a_worker_past_their_room` in [[tests/burn/test_http.py]] (TimeLimits, interpreted and built): 2 workers, `max_body_bytes` 10,000,000 (a room of 20 MB), `write_ms` 5 s, three connections with a receive buffer of 64 KiB each asking for 16 MiB (`/huge`, new in the test's server), 0.4 s apart, read in that order: the first is parked, the second past the room (its worker sends it), the third the last worker's. Before: 6 of 6 runs failed, the first response waiting about 5 s (4.5 to 5.1) with no worker until write_ms cut the held ones (`response 1 cut after 3950763 bytes`); after: 9 of 9 runs pass, the three read within 0.8 to 1.2 s. Measured 2026-12-02 with six lanes running (load 2 to 4 on 4 CPUs). (A 4 MB `/echo` as in the task's reproduction depended on how much the kernel took at once and failed only 1 run in 3 under a load of 9; 32 MiB responses with fourteen lanes running may have been what ran the machine out of memory once.) `myla test lib/std/http.my --stdlib lib` 318/318 and `--native` 318/318; `python3 -m unittest tests.burn.test_http` 20 tests OK (1 skipped) in 376 s.

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).

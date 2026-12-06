---
id: MYLA-628
title: "The other library panics that are the caller's mistake point at the caller"
type: improvement
status: done
priority: low
labels: [std, diagnostics]
---
Follows [[MYLA-435]], which built `#track_caller` ([[Language/Attributes-and-testing#track_caller]]) and gave it to std.option's `expect`s and std.args' checks. Other functions of the standard library end in a `panic` that is their caller's mistake, and still point into their own file:

- std.list ([[lib/std/list.my]]): `xs.insert(i, x)` and `xs.remove_at(i)` with an index out of bounds (`insert: index 5 out of bounds for a list of 2`), `xs.chunks(n)` and `xs.windows(n)` with `n < 1`. They are `var self` methods of a built-in type, whose receiver is passed by address (D144): check that the hidden argument comes after it on every target.
- std.test ([[lib/std/test.my]]): `test.expect`, `expect_eq`, `expect_ne`, `fail`; under `myla test` the report shows no position, but a program run with `myla run` that uses them (a check in a script) would point at its own line.
- Any other `panic` in `lib/std/` whose message names an argument of the call (grep `panic(f"` there).

Reproducer (2026-11-13, after [[MYLA-435]]):

```myla fragment
fun main() {
    var xs = [1, 2]
    xs.insert(5, 3)
}
```

`myla run` reports `  --> <myla>/std/list.my:42:34`, not the call's `(` in `main`.

[[tests/burn/test_std_cache.py]]'s `PANIC` program fails inside `xs.chunks(0)` to have a runtime error inside a library body read late: if `chunks` takes `#track_caller`, give that test another failure inside a body (an index out of range in a std function keeps its own position).

Checked 2026-12-02 (round 8, lane M, on `e70eda2`): it still held, e.g. `test.expect_eq(1 + 1, 3)` under `myla run` failed at `lib/std/test.my:21:30`, `5.clamp(3, 1)` at `lib/std/int.my:1298:18`, interpreted and natively alike.

- [x] Mark the functions whose panic is the caller's mistake `#track_caller`, with an error-corpus file for one of each module, interpreted and natively. Every `panic` of `lib/std/` (321 outside the modules other lanes held) was read; those whose message names an argument of the call got the attribute, with the helpers that raise it for their callers (a call from one tracked function to another passes the position on):
  - std.test `expect`, `expect_eq`, `expect_ne`, `fail`; std.str `repeat`, `pad_start`, `pad_end` (`padding`); std.char `to_digit`, `from_digit`; std.int `clamp`, `mulmod`, `powmod`, `modinv` of every width (through [[scripts/gen_std_int.py]]'s `TRACK_CALLER`, `int.my` regenerated); std.num `format_fixed`, `parse_int_radix`, `parse_uint64_radix`, `to_radix`, `to_radix_u64`, `to_hex`, `to_binary` (`check_radix`, `check_width`); std.bigint `parse_radix`, `to_str_radix` (`check_radix`), `pow`, `shl`, `shr`
  - std.bitset `fixed`, `insert` (`reserve`), `complemented`; std.bytes both `put_bits`; std.deque `with_capacity`, `set`; std.grid `new`, `set`, `index`, `pos`, `row`, `column`; std.graph `dijkstra`, `dijkstra_path`, `astar` (`search`, `step_cost`), `bfs_dense`, `dijkstra_dense` (`check_dense`, `bad_neighbour`); std.unionfind `new`, `find`, `union`, `same`, `size_of` (`check`); std.random `below`, `int_in`, `int64_in`; std.text `wrap`; std.time `micros` … `hours` (`scaled`), `mul_int`, `div_int`, `since` (`in_range`); std.uuid's `Generator.v7` (`check_ms`; the free `v7`'s failure is the clock's and stays inside)
  - std.http `Request.with_limits`, `router`, the `Router`'s `route`, `get`, `post`, `put`, `patch`, `delete`, `static_files` (`add_route`); std.csv `parse_with`, `parse_records_with`, `stream_reader_with`, `write_with` (`new_reader`, `stream_reader_sized`); std.compress `inflate`, `gunzip`, `zlib_decompress`, `lzw_decode_gif`, `lzw_decode_tiff`, `packbits_decode` (`limit`), `lzw_encode_gif`, `lzw_encode_tiff` (`lzw_encode`, `gif_code_size`); std.archive `zip_data`, `zip_read`; std.gif `encode_all`; std.png `encode`, `encode16`, `encode_indexed`; std.imageio `encode`, `encode16`; std.imgproc `pad`, `pyr_up` (`side`), `from_hsv`, `histogram`, `adaptive_threshold`, `resize`, `warp_affine`, `warp_perspective`, `kernel`, `sobel`, `scharr`, `rect`, `integral`, `min_max`, `components`, `hough_lines`, `hough_segments` (`hough_angles`), `optical_flow`, `watershed`, `clahe`
  - Left as they are, not the caller's mistake or out of reach: a method of a trait's impl can't take it (BigInt's `Format` spec and `mul`'s size, the `Div` by zero, `Hash` of a NaN float, `Iterator`s); std.fmt's `pad`, `fmt_int`, `fmt_float` are called by the compiler's lowering, which passes no position; resource limits (std.deque's `MOST` elements, std.bigint's `MAX_BITS` in `make`); failures of the system (`from_os`, the free `uuid.v7`'s clock, std.process); `f64_literal_bits` (the compiler's); the panics of test functions and `#test` helpers.
  - Evidence: 22 new error-corpus files `examples/errors/runtime_<module>_at_the_caller.my` (test, str, char, int, num, bigint, bitset, bytes, deque, grid, graph, unionfind, random, text, time, uuid, http, csv, compress, archive, imgproc, png), each pinned with its `.stderr`. Before the attributes all 44 runs (interpreted and native) reported the position inside `lib/std/<m>.my` (e.g. `--> lib/std/grid.my:143:18`); after, all 44 report the call in the file (`--> examples/errors/runtime_test_at_the_caller.my:9:19`). `python3 -m unittest tests.burn.test_error_corpus`: 412 tests OK. `build/myla test lib/std/<m>.my --stdlib lib` and `--native` pass for all 24 changed modules (int 1826/1826, http 318/318, imgproc 175/175, compress 209/209, …). The bootstrap's fixed point holds (std.int, std.num and std.bytes are the compiler's).
  - Cost, natively: the hidden position argument on a tight accessor, best of three, 2026-12-02 under a load of about 5 on 4 CPUs: 20 M `grid.set` 60 → 68 ms, 5 M `uf.union` 73 → 76 ms, 10 M `put_bits` 43 → 44 ms.
- [x] std.list (owned by another lane in round 8, for the coordinator to apply): `#track_caller` above `insert`, `remove_at`, `chunks` and `windows` in [[lib/std/list.my]]. Tried on a copy of the library: their `var self` receiver goes by address and the hidden argument after it on every target — `xs.insert(5, 3)` fails at the call (`--> ins.my:6:14`) under `myla run`, x86-64, aarch64 (qemu) and wasm32 (node); list's tests 24/24 both runners. With `chunks` tracked, [[tests/burn/test_std_cache.py]]'s `PANIC` program (`xs.chunks(0)`, expecting `std/list.my` in its position) needs another failure inside a library body. Then a corpus file `runtime_list_at_the_caller.my` like the others.
  - Done in round 8's wave 2 (lane L3, on `a4defa7b`): the four methods carry `#track_caller`. Test first: `examples/errors/runtime_list_at_the_caller.my` (`xs.insert(5, 3)`) failed before at `--> <myla>/std/list.my:72:34`; after, at `--> examples/errors/runtime_list_at_the_caller.my:8:14` under `myla run`, x86-64, aarch64 (qemu) and wasm32 (node); `xs.windows(0)` likewise at the caller. [[tests/burn/test_std_cache.py]]'s `PANIC` program now fails inside `swap` (`ys.swap(0, xs.len() + 4)`: `list index 7 out of bounds (len 3)` at `std/list.my`), an index std.list doesn't check for its caller. `type_duplicate_list_method_names_the_list.stderr` re-pinned (`list.my:106:5` → `109:5`, the lines the attributes add). `tests.burn.test_error_corpus` 430 OK, `tests.burn.test_std_cache` 3 OK, list's cases 24/24 both runners, the bootstrap's fixed point holds (37,964,581 bytes).

**Accepted by the owner on 2026-12-03** after the board audit ([[Project/Board-audit-2026-12-03]]).

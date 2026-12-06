import { test } from "node:test";
import assert from "node:assert/strict";
import { paramList, withDefaults } from "../lib/signature.mjs";

test("a parameter list split at its top-level commas", () => {
  const text = 'fun f(a: int, b: str = "x, y", c: (int, int) = (1, 2), m: Map<str, int>) -> int {';
  const r = paramList(text, 0);
  assert.deepEqual(r.params, ["a: int", 'b: str = "x, y"', "c: (int, int) = (1, 2)", "m: Map<str, int>"]);
  assert.equal(text.slice(r.open, r.end + 1), text.slice(5, text.indexOf(" ->")));
  assert.deepEqual(paramList("fun g<T: Eq>(xs: [T], f: fun(T) -> bool = keep) {", 0).params, ["xs: [T]", "f: fun(T) -> bool = keep"]);
  assert.deepEqual(paramList("fun h() {", 0).params, []);
  assert.deepEqual(paramList("fun c(x: char = ')') {", 0).params, ["x: char = ')'"]);
});

test("the defaults the outline drops come back from the source (MYLA-799)", () => {
  const src = [
    "// a spec",
    'pub fun spec(name: str, about: str = "") -> Spec {',
    "    return Spec {}",
    "}",
    "#track_caller",
    "pub fun zip_read(",
    "    b: [uint8],",
    "    max_output: int = 0x7FFFFFFF,",
    ") -> Result<[Entry], ArchiveError> {",
  ];
  assert.equal(withDefaults("fun spec(name: str, about: str) -> Spec", src, 2), 'fun spec(name: str, about: str = "") -> Spec');
  assert.equal(
    withDefaults("fun zip_read(b: [uint8], max_output: int) -> Result<[Entry], ArchiveError>", src, 5),
    "fun zip_read(b: [uint8], max_output: int = 0x7FFFFFFF) -> Result<[Entry], ArchiveError>",
  );
  // without defaults, or when the source doesn't match, as it was
  assert.equal(withDefaults("fun spec(name: str) -> Spec", src, 2), "fun spec(name: str) -> Spec");
  assert.equal(withDefaults("struct Spec", src, 2), "struct Spec");
  assert.equal(withDefaults("fun other(a: int) -> int", src, 2), "fun other(a: int) -> int");
});

test("a method's default, after self", () => {
  const src = ["impl Reader {", "    pub fun read(var self, max: int = 4096) -> [uint8] {", "    }", "}"];
  assert.equal(withDefaults("fun read(var self, max: int) -> [uint8]", src, 2), "fun read(var self, max: int = 4096) -> [uint8]");
});

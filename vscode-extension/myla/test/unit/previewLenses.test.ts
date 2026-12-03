// The "Preview" code lenses' places (src/preview/lenses.ts): from the text
// and from a `myla preview --list` listing.
import { test } from "node:test";
import assert from "node:assert/strict";
import { hasPreviewAttribute, lensesFromListing, scanPreviews } from "../../src/preview/lenses.ts";

// the plan page's two examples
const TEXT = `import ui

#preview
fun counter_at_three() -> View {
    return counter_view(3)
}

#preview("Settings, dark", width: 380, height: 520)
// a model: the whole app loop runs
fun settings_dark() -> ui.Preview {
    return ui.preview(Settings.defaults(), ())
        .theme(dark())
}

// #preview in a comment, and a #preview that isn't on a function
#preview
let x = 1
`;

test("the cheap test: a #preview attribute at a line's start", () => {
  assert.ok(hasPreviewAttribute(TEXT));
  assert.ok(!hasPreviewAttribute("fun main() {\n    print(\"#preview\")\n}\n// see #preview\n"));
  assert.ok(!hasPreviewAttribute("#previews\n"));
});

test("the text scan: the attribute's line, the function's name, the title", () => {
  assert.deepEqual(scanPreviews(TEXT), [
    { line: 2, name: "counter_at_three", title: "counter_at_three" },
    { line: 7, name: "settings_dark", title: "Settings, dark" },
  ]);
  assert.deepEqual(scanPreviews("#preview(\"a \\\"b\\\"\")\r\npub fun p() -> View {}\r\n"), [{ line: 0, name: "p", title: 'a "b"' }]);
});

test("the listing's places: at the attribute above the function's line", () => {
  const list = [
    { name: "settings_dark", title: "Settings, dark", line: 10, width: 380, height: 520, kind: "model" as const },
    { name: "counter_at_three", title: "counter_at_three", line: 4, width: 0, height: 0, kind: "view" as const },
    // the attribute's own line works too, and a line past the end is dropped
    { name: "same", title: "same", line: 3, width: 0, height: 0, kind: "view" as const },
    { name: "gone", title: "gone", line: 400, width: 0, height: 0, kind: "view" as const },
  ];
  assert.deepEqual(lensesFromListing(list, TEXT), [
    { line: 2, name: "counter_at_three", title: "counter_at_three" },
    { line: 2, name: "same", title: "same" },
    { line: 7, name: "settings_dark", title: "Settings, dark" },
  ]);
});

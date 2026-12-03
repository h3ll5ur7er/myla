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

test("the text scan: the attribute's line and column, the function's name, the title", () => {
  assert.deepEqual(scanPreviews(TEXT), [
    { line: 2, column: 0, name: "counter_at_three", title: "counter_at_three" },
    { line: 7, column: 0, name: "settings_dark", title: "Settings, dark" },
  ]);
  assert.deepEqual(scanPreviews("  #preview(\"a \\\"b\\\"\")\r\npub fun p() -> View {}\r\n"), [{ line: 0, column: 2, name: "p", title: 'a "b"' }]);
});

test("the listing's places: the #preview attribute's line and column, as `myla preview --list` gives them", () => {
  // examples/ui_settings.my's listing, and two more; a line past the end (the file changed since) is dropped
  const list = [
    { name: "section_preview", title: "A section", line: 165, column: 1, width: 320, height: 140, kind: "view" as const },
    { name: "settings_preview", title: "Settings", line: 160, column: 1, width: 360, height: 520, kind: "model" as const },
    { name: "indented", title: "indented", line: 3, column: 5, width: 0, height: 0, kind: "view" as const },
    { name: "gone", title: "gone", line: 400, column: 1, width: 0, height: 0, kind: "view" as const },
  ];
  assert.deepEqual(lensesFromListing(list, 200), [
    { line: 2, column: 4, name: "indented", title: "indented" },
    { line: 159, column: 0, name: "settings_preview", title: "Settings" },
    { line: 164, column: 0, name: "section_preview", title: "A section" },
  ]);
});

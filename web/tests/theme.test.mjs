import assert from "node:assert/strict";
import { test } from "node:test";

import { parseTheme, THEMES } from "../src/theme.ts";

test("тем три, наша идёт первой", () => {
  assert.deepEqual(THEMES.map(([code]) => code), ["jardam", "light", "dark"]);
});

test("без выбора и с мусором в памяти — наша тема", () => {
  for (const stored of [null, "", "blue"]) assert.equal(parseTheme(stored), "jardam");
});

test("выбранная тема сохраняется", () => {
  assert.equal(parseTheme("light"), "light");
  assert.equal(parseTheme("dark"), "dark");
});

import assert from "node:assert/strict";
import { test } from "node:test";

import { mapQuery } from "../src/mapQuery.ts";

const base = { bbox: null, categories: [], privileged: false, showClosed: false };

test("служба и админ по умолчанию не получают закрытые", () => {
  assert.deepEqual(mapQuery({ ...base, privileged: true }), { status: "new,verified,in_progress" });
});

test("после включения «показать закрытые» приходят все", () => {
  assert.deepEqual(mapQuery({ ...base, privileged: true, showClosed: true }), {});
});

test("жителю статус не задаётся: закрытое скрывает сервер", () => {
  assert.deepEqual(mapQuery(base), {});
});

test("рамка карты и категории сохраняются", () => {
  const query = mapQuery({ ...base, privileged: true, bbox: "1,2,3,4", categories: ["fire", "flood"] });
  assert.deepEqual(query, { bbox: "1,2,3,4", categories: "fire,flood", status: "new,verified,in_progress" });
});

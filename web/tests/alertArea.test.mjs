import assert from "node:assert/strict";
import { test } from "node:test";

import { alertRings } from "../src/alertArea.ts";

const square = (lon, lat) => [
  [
    [lon, lat],
    [lon + 1, lat],
    [lon + 1, lat + 1],
    [lon, lat],
  ],
];

test("без зоны (на весь город) на карте ничего не рисуем", () => {
  assert.deepEqual(alertRings(null), []);
});

test("Polygon даёт одно кольцо в порядке [широта, долгота]", () => {
  const rings = alertRings({ type: "Polygon", coordinates: square(74, 42) });
  assert.equal(rings.length, 1);
  assert.deepEqual(rings[0][0], [42, 74]);
  assert.deepEqual(rings[0][1], [42, 75]);
});

test("MultiPolygon даёт кольцо на каждую часть района", () => {
  const rings = alertRings({ type: "MultiPolygon", coordinates: [square(74, 42), square(76, 42)] });
  assert.equal(rings.length, 2);
  assert.deepEqual(rings[1][0], [42, 76]);
});

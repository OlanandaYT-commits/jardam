import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { findDistrict } from "../src/district.ts";
import { mapQuery } from "../src/mapQuery.ts";

const square = (x, y, size) => [[x, y], [x + size, y], [x + size, y + size], [x, y + size], [x, y]];
const feature = (name, type, coordinates) => ({ properties: { name }, geometry: { type, coordinates } });
// «Первый» — квадрат с дыркой, «Второй» — два отдельных куска
const features = [
  feature("Первый", "Polygon", [square(0, 0, 10), square(4, 4, 2)]),
  feature("Второй", "MultiPolygon", [[square(20, 0, 5)], [square(4.5, 4.5, 1)]]),
];

test("точка внутри района (широта и долгота не перепутаны)", () => {
  assert.equal(findDistrict(features, 2, 8), "Первый");
  assert.equal(findDistrict(features, 2, 22), "Второй");
});

test("дырка не относится к району, а кусок внутри неё — относится к другому", () => {
  assert.equal(findDistrict(features, 4.2, 4.2), null);
  assert.equal(findDistrict(features, 5, 5), "Второй");
});

test("вне всех районов — null", () => {
  assert.equal(findDistrict(features, 50, 50), null);
});

test("настоящие границы: центр Бишкека попадает в район, Ош — нет", () => {
  const real = JSON.parse(readFileSync(new URL("../../backend/data/districts.geojson", import.meta.url))).features;
  assert.match(findDistrict(real, 42.8746, 74.5698) ?? "", /район$/);
  assert.equal(findDistrict(real, 40.5283, 72.7985), null);
});

test("новости района: вместо рамки карты уходит название района", () => {
  const query = mapQuery({ bbox: "1,2,3,4", categories: [], privileged: false, showClosed: false, district: "Первый" });
  assert.deepEqual(query, { district: "Первый" });
});

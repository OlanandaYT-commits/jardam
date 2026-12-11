import assert from "node:assert/strict";
import { test } from "node:test";

import { createTranslations } from "../src/translationStore.ts";

const fire = { kind: "incident", id: "1", texts: { title: "Пожар на складе", description: "Дым" } };
const row = (field, text, extra = {}) => ({ kind: "incident", id: "1", field, text, translated: true, pending: false, ...extra });

test("перевод запоминается и второй раз не запрашивается", () => {
  const store = createTranslations();
  const sent = store.missing("en", [fire]);
  assert.deepEqual(sent, [fire]);
  store.remember("en", sent, [row("title", "Warehouse fire"), row("description", "Smoke")]);
  assert.equal(store.lookup("en", "Пожар на складе"), "Warehouse fire");
  assert.deepEqual(store.missing("en", [fire]), []);
  assert.deepEqual(store.missing("ky", [fire]), [fire]); // другой язык — отдельный кэш
});

test("пока переводчик не ответил, спросим ещё раз", () => {
  const store = createTranslations();
  store.remember("en", store.missing("en", [fire]), [
    row("title", "Пожар на складе", { translated: false, pending: true }),
    row("description", "Дым", { translated: false, pending: true }),
  ]);
  assert.equal(store.lookup("en", "Дым"), undefined);
  assert.deepEqual(store.missing("en", [fire]), [fire]);
});

test("то, что сервер не переводит, остаётся как есть и не запрашивается снова", () => {
  const store = createTranslations();
  store.remember("en", store.missing("en", [fire]), []);
  assert.equal(store.lookup("en", "Дым"), undefined);
  assert.deepEqual(store.missing("en", [fire]), []);
});

test("уже отправленное не уходит второй раз, неудача снимает пометку", () => {
  const store = createTranslations();
  const sent = store.missing("en", [fire]);
  store.start("en", sent);
  assert.deepEqual(store.missing("en", [fire]), []);
  store.fail("en", sent);
  assert.deepEqual(store.missing("en", [fire]), [fire]);
});

test("за раз не больше 50 объектов, пустые не считаются", () => {
  const store = createTranslations();
  const many = Array.from({ length: 60 }, (_, i) => ({ kind: "incident", id: String(i), texts: { title: `Событие ${i}` } }));
  assert.equal(store.missing("en", many).length, 50);
  assert.deepEqual(store.missing("en", [{ kind: "alert", id: "x", texts: { headline: " " } }]), []);
});

/** Автоперевод того, что написали люди: названия, описания и объявления. */
import { useEffect, useSyncExternalStore } from "react";

import { api } from "./api/client";
import { t, useLang } from "./i18n";
import { Icon } from "./icons";
import { createTranslations, type TextSource } from "./translationStore";

const store = createTranslations();
const listeners = new Set<() => void>();
let version = 0;
let original = false; // «показать оригинал» действует на всю страницу

const notify = () => {
  version += 1;
  listeners.forEach((listener) => listener());
};
const subscribe = (listener: () => void) => {
  listeners.add(listener);
  return () => listeners.delete(listener);
};

/** Спрашивает у сервера перевод того, чего ещё нет. Новый список (опрос карты) повторяет неудачное. */
export function useAutoTranslate(sources: TextSource[]) {
  const lang = useLang();
  useEffect(() => {
    const sent = store.missing(lang, sources);
    if (sent.length === 0) return;
    store.start(lang, sent);
    void api
      .POST("/api/v1/translate/", { body: { target: lang, items: sent.map(({ kind, id }) => ({ kind, id })) } })
      .then(({ data }) => {
        if (!data) return store.fail(lang, sent);
        store.remember(lang, sent, data);
        notify();
      })
      .catch(() => store.fail(lang, sent));
  }, [lang, sources]);
}

/** tr(текст) — перевод, если он есть и не просили оригинал; иначе сам текст. */
export function useTr() {
  const lang = useLang();
  useSyncExternalStore(subscribe, () => version);
  return (text: string) => (original ? text : (store.lookup(lang, text) ?? text));
}

/** Пометка рядом с переведённым текстом и переключатель на оригинал. */
export function TranslationNote({ texts }: { texts: (string | undefined)[] }) {
  const lang = useLang();
  useSyncExternalStore(subscribe, () => version);
  if (!texts.some((text) => text && store.lookup(lang, text) !== undefined)) return null;
  return (
    <button
      type="button"
      className="translation-note"
      onClick={(e) => {
        e.stopPropagation();
        original = !original;
        notify();
      }}
    >
      <Icon name="translate" size={14} />
      {original ? t("Показать перевод") : t("Переведено · показать оригинал")}
    </button>
  );
}

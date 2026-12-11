/** Что уже переведено и что ещё спросить у сервера. Без React, чтобы проверять тестами. */

export type Field = "title" | "description" | "headline";

export interface TextSource {
  kind: "incident" | "alert";
  id: string;
  texts: Partial<Record<Field, string>>;
}

export interface TranslationRow {
  kind: string;
  id: string;
  field: string;
  text: string;
  translated: boolean;
  pending: boolean;
}

export const BATCH = 50; // больше сервер за раз не принимает

export function createTranslations() {
  // null — переводить нечего: тот же язык или сервер такое не переводит
  const done = new Map<string, string | null>();
  const sending = new Set<string>();
  const key = (lang: string, text: string) => `${lang}\n${text}`;
  const keys = (lang: string, source: TextSource) =>
    Object.values(source.texts)
      .filter((text) => text.trim())
      .map((text) => key(lang, text));

  return {
    missing: (lang: string, sources: TextSource[]) =>
      sources.filter((s) => keys(lang, s).some((k) => !done.has(k) && !sending.has(k))).slice(0, BATCH),

    start(lang: string, sent: TextSource[]) {
      sent.forEach((s) => keys(lang, s).forEach((k) => sending.add(k)));
    },

    fail(lang: string, sent: TextSource[]) {
      sent.forEach((s) => keys(lang, s).forEach((k) => sending.delete(k)));
    },

    remember(lang: string, sent: TextSource[], rows: TranslationRow[]) {
      for (const source of sent) {
        for (const [field, text] of Object.entries(source.texts)) {
          if (!text.trim()) continue;
          const k = key(lang, text);
          sending.delete(k);
          const row = rows.find((r) => r.kind === source.kind && r.id === source.id && r.field === field);
          if (row?.pending) continue; // спросим позже
          if (row?.translated) done.set(k, row.text);
          else if (!done.has(k)) done.set(k, null);
        }
      }
    },

    lookup: (lang: string, text: string) => done.get(key(lang, text)) ?? undefined,
  };
}

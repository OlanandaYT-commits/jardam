import { useEffect, useRef, useState } from "react";

import { type Lang, LANGS, setLang, t, useLang } from "../i18n";
import { Icon } from "../icons";
import { setTheme, THEMES, useTheme } from "../theme";

/** Кнопка «Настройки»: тема и язык. */
export function Settings() {
  const lang = useLang();
  const theme = useTheme();
  const [open, setOpen] = useState(false);
  const root = useRef<HTMLDivElement>(null);

  // Закрываем по клику мимо и по Escape
  useEffect(() => {
    if (!open) return;
    const away = (e: Event) => {
      if (!root.current?.contains(e.target as Node)) setOpen(false);
    };
    const escape = (e: KeyboardEvent) => {
      if (e.key === "Escape") setOpen(false);
    };
    document.addEventListener("pointerdown", away);
    document.addEventListener("keydown", escape);
    return () => {
      document.removeEventListener("pointerdown", away);
      document.removeEventListener("keydown", escape);
    };
  }, [open]);

  return (
    <div className="settings" ref={root}>
      <button type="button" className="settings-button" aria-expanded={open} aria-label={t("Настройки")} title={t("Настройки")} onClick={() => setOpen(!open)}>
        <Icon name="settings" />
      </button>
      {open && (
        <div className="settings-panel" role="dialog" aria-label={t("Настройки")}>
          <fieldset>
            <legend>{t("Тема")}</legend>
            {THEMES.map(([code, name]) => (
              <label key={code}>
                <input type="radio" name="theme" checked={theme === code} onChange={() => setTheme(code)} />
                <span className={`swatch swatch-${code}`} aria-hidden="true" />
                {code === "jardam" ? name : t(name)}
              </label>
            ))}
          </fieldset>
          <label className="settings-lang">
            {t("Язык")}
            <select value={lang} onChange={(e) => setLang(e.target.value as Lang)}>
              {LANGS.map(([code, name]) => (
                <option key={code} value={code}>
                  {name}
                </option>
              ))}
            </select>
          </label>
        </div>
      )}
    </div>
  );
}

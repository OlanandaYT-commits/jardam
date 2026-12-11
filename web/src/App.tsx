import { useEffect, useState } from "react";

import { isOperator, useAuth } from "./auth";
import { type Lang, LANGS, setLang, t, useLang } from "./i18n";
import { ROLE_LABELS } from "./labels";
import { ConsolePage } from "./pages/ConsolePage";
import { LandingPage } from "./pages/LandingPage";
import { LoginPage } from "./pages/LoginPage";
import { MapPage } from "./pages/MapPage";

type Page = "about" | "map" | "console" | "login";

// Экран хранится в адресе после «#»: без него открывается страница о приложении,
// обновление страницы и кнопка «Назад» не выбрасывают с карты.
const pageFromHash = (): Page => {
  const name = window.location.hash.slice(1);
  return name === "map" || name === "console" || name === "login" ? name : "about";
};

export function App() {
  const { user, loading, logout } = useAuth();
  const [page, setPage] = useState<Page>(pageFromHash);
  const lang = useLang();

  useEffect(() => {
    const onChange = () => setPage(pageFromHash());
    window.addEventListener("popstate", onChange);
    return () => window.removeEventListener("popstate", onChange);
  }, []);

  const go = (next: Page) => {
    window.history.pushState(null, "", next === "about" ? window.location.pathname : `#${next}`);
    window.scrollTo(0, 0);
    setPage(next);
  };

  if (loading) return <div className="center">{t("Загрузка…")}</div>;

  const current = (page === "console" && !isOperator(user)) || (page === "login" && user) ? "map" : page;

  if (current === "about") {
    return <LandingPage onMap={() => go("map")} onLogin={() => go("login")} onConsole={() => go("console")} />;
  }

  return (
    <div className="app">
      <header className="topbar">
        <button className="logo" title={t("О приложении")} onClick={() => go("about")}>
          Jardam
        </button>
        <nav>
          <button className={current === "map" ? "active" : ""} onClick={() => go("map")}>
            {t("Карта")}
          </button>
          {isOperator(user) && (
            <button className={current === "console" ? "active" : ""} onClick={() => go("console")}>
              {t("Пульт")}
            </button>
          )}
        </nav>
        <div className="grow" />
        <select className="lang" aria-label={t("Язык")} value={lang} onChange={(e) => setLang(e.target.value as Lang)}>
          {LANGS.map(([code, name]) => (
            <option key={code} value={code}>
              {name}
            </option>
          ))}
        </select>
        {user ? (
          <>
            <span className="who">
              <b>{user.agency_name || user.first_name || user.username}</b>
              {ROLE_LABELS[user.role ?? ""] && t(ROLE_LABELS[user.role ?? ""])}
            </span>
            <button onClick={logout}>{t("Выйти")}</button>
          </>
        ) : (
          <button className="primary" onClick={() => go("login")}>
            {t("Войти")}
          </button>
        )}
      </header>
      <main>
        {current === "login" && <LoginPage onDone={() => go("map")} />}
        {current === "map" && <MapPage onLogin={() => go("login")} />}
        {current === "console" && <ConsolePage />}
      </main>
    </div>
  );
}
